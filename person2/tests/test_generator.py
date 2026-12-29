"""Verify synthetic truth against independently reopened DOCX pairs."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from docx import Document

from document_forensics_data.docx_io import MAIN_PART
from document_forensics_data.generator import EditSpec, Operation, generate_pair, sha256

ANCHOR = "15 ngày"


class GeneratorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.source = self.root / "input.docx"
        document = Document()
        paragraph = document.add_paragraph("📋 Thời hạn ")
        paragraph.add_run(ANCHOR).italic = True
        paragraph.add_run("; biên bản có hiệu lực.")
        document.add_paragraph(f"Thời hạn dự phòng {ANCHOR}.")
        document.add_table(rows=1, cols=1).cell(0, 0).text = ANCHOR
        document.save(self.source)

    def make_pair(self, name: str, spec: EditSpec, seed: int = 0) -> Path:
        return generate_pair(
            self.source,
            self.root / name,
            spec,
            template_id="test-template",
            source_id="test-source",
            seed=seed,
        )

    def test_operations_produce_truth_and_preserve_unrelated_parts(self) -> None:
        cases = (
            (EditSpec(Operation.REPLACEMENT, ANCHOR, "30 ngày"), ANCHOR, "30 ngày"),
            (EditSpec(Operation.INSERTION, ANCHOR, " làm việc"), "", " làm việc"),
            (EditSpec(Operation.DELETION, ANCHOR), ANCHOR, ""),
        )
        for spec, expected_before, expected_after in cases:
            with self.subTest(operation=spec.operation):
                truth_path = self.make_pair(spec.operation.value, spec)
                truth = json.loads(truth_path.read_text(encoding="utf-8"))
                self.assertEqual(truth["change_type"], spec.operation)
                index = truth["location"]["body_paragraph_index"]
                self.assertEqual(index, 0)
                para_offset = len("📋 Thời hạn ")
                if spec.operation == Operation.INSERTION:
                    para_offset += len(ANCHOR)
                for side, fragment in (
                    ("original", expected_before),
                    ("modified", expected_after),
                ):
                    entry = truth[side]
                    path = truth_path.parent / entry["file"]
                    document = Document(path)
                    paragraph = document.paragraphs[index]
                    self.assertEqual(entry["sha256"], sha256(path))
                    self.assertEqual(entry["start"], para_offset)
                    self.assertEqual(entry["end"], para_offset + len(fragment))
                    self.assertEqual(entry["text"], fragment)
                    self.assertEqual(
                        paragraph.text[entry["start"] : entry["end"]], fragment
                    )
                    self.assertTrue(paragraph.runs[1].italic)
                    self.assertEqual(document.tables[0].cell(0, 0).text, ANCHOR)
                    self.assertEqual(
                        document.paragraphs[1].text, f"Thời hạn dự phòng {ANCHOR}."
                    )
                original = truth_path.parent / "original.docx"
                self.assertEqual(original.read_bytes(), self.source.read_bytes())
                with (
                    ZipFile(original) as old,
                    ZipFile(truth_path.parent / "modified.docx") as new,
                ):
                    self.assertEqual(set(old.namelist()), set(new.namelist()))
                    self.assertEqual(
                        {
                            name
                            for name in old.namelist()
                            if old.read(name) != new.read(name)
                        },
                        {MAIN_PART},
                    )

    def test_repeated_seed_produces_identical_truth_and_files(self) -> None:
        spec = EditSpec(Operation.REPLACEMENT, ANCHOR, "30 ngày")
        first = self.make_pair("first", spec, seed=0)
        second = self.make_pair("second", spec, seed=0)
        for file in ("original.docx", "modified.docx", "ground_truth.json"):
            self.assertEqual(
                (first.parent / file).read_bytes(), (second.parent / file).read_bytes()
            )
        alternate = self.make_pair("alternate", spec, seed=1)
        self.assertNotEqual(
            (alternate.parent / "modified.docx").read_bytes(),
            (first.parent / "modified.docx").read_bytes(),
        )

    def test_unsupported_or_ineffective_edits_leave_no_pair(self) -> None:
        cases = (
            EditSpec(Operation.REPLACEMENT, ANCHOR, ANCHOR),
            EditSpec(Operation.DELETION, "hạn 15 ngày"),
            EditSpec(Operation.INSERTION, ANCHOR, "\n"),
        )
        for index, spec in enumerate(cases):
            with self.subTest(spec=spec):
                output = f"rejected-{index}"
                with self.assertRaises(ValueError):
                    self.make_pair(output, spec)
                self.assertFalse((self.root / output).exists())

    def test_existing_pair_is_preserved(self) -> None:
        spec = EditSpec(Operation.DELETION, ANCHOR)
        truth = self.make_pair("existing", spec)
        before = truth.read_bytes()
        with self.assertRaises(FileExistsError):
            self.make_pair("existing", spec, seed=1)
        self.assertEqual(truth.read_bytes(), before)
