"""Check upload lifecycle and invariants of the published Week 9 artifacts."""

import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from jsonschema import Draft202012Validator

from document_forensics_data.dataset_io import read_json
from document_forensics_data.generator import sha256
from document_forensics_data.upload_inputs import UploadInput, stage_docx_pair
from document_forensics_data.week09_release import corpus_path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "data/week_01/fixtures/original.docx"
WEEK09 = ROOT / "data/week_09"


class UploadTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_root = Path(self.enterContext(TemporaryDirectory()))
        self.content = FIXTURE.read_bytes()

    def upload(self, name: str = "Hợp đồng.docx") -> UploadInput:
        return UploadInput(name, BytesIO(self.content))

    def test_safe_staging_keeps_separate_names_and_cleans_on_processing_failure(
        self,
    ) -> None:
        with self.assertRaisesRegex(RuntimeError, "processing failed"):
            with stage_docx_pair(
                self.upload(), self.upload(), temp_root=self.temp_root
            ) as pair:
                self.assertEqual(
                    [path.name for path in pair], ["original.docx", "modified.docx"]
                )
                self.assertTrue(all(path.read_bytes() == self.content for path in pair))
                raise RuntimeError("processing failed")
        self.assertEqual(list(self.temp_root.iterdir()), [])

    def test_partial_upload_cleanup_and_size_and_name_checks(self) -> None:
        invalid = [
            (self.upload("folder/record.docx"), "filename"),
            (UploadInput("document.docx", BytesIO()), "empty"),
            (UploadInput("document.docx", BytesIO(b"invalid")), "valid DOCX"),
        ]
        for upload, error in invalid:
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                with stage_docx_pair(self.upload(), upload, temp_root=self.temp_root):
                    self.fail("Invalid pair must be rejected before processing")
            self.assertEqual(list(self.temp_root.iterdir()), [])
        with patch("document_forensics_data.upload_inputs.MAX_PACKAGE_BYTES", 4):
            with self.assertRaisesRegex(ValueError, "compressed size"):
                with stage_docx_pair(
                    self.upload(), self.upload(), temp_root=self.temp_root
                ):
                    self.fail("Oversized pair must be rejected while writing")
        self.assertEqual(list(self.temp_root.iterdir()), [])

    def test_corpus_path_uses_only_relative_portable_files(self) -> None:
        self.assertEqual(
            corpus_path(ROOT, "data/week_01/fixtures/original.docx"), FIXTURE
        )
        for name in (
            FIXTURE.as_posix(),
            "../outside.docx",
            r"folder\file.docx",
            "missing.docx",
        ):
            with self.subTest(name=name), self.assertRaises(ValueError):
                corpus_path(ROOT, name)


class ReleaseTests(unittest.TestCase):
    def test_split_manifests_lock_rows_templates_and_hashes(self) -> None:
        directory = WEEK09 / "release"
        release = read_json(directory / "manifest.json")
        owners = {}
        for task, definition in release["tasks"].items():
            templates = set()
            for split, spec in definition["splits"].items():
                path = corpus_path(directory, spec["path"])
                data = read_json(path)
                self.assertEqual(sha256(path), spec["sha256"])
                self.assertEqual((data["task"], data["split"]), (task, split))
                self.assertEqual(len(data["rows"]), spec["count"])
                self.assertEqual(
                    len({item["row_id"] for item in data["rows"]}), spec["count"]
                )
                self.assertFalse(templates.intersection(spec["templates"]))
                templates.update(spec["templates"])
                for item in data["rows"]:
                    self.assertIn(item["template_id"], spec["templates"])
                    for side in ("original", "modified"):
                        self.assertEqual(
                            owners.setdefault(item[f"{side}_sha256"], split), split
                        )

    def test_published_experiment_records_follow_schema_and_release(self) -> None:
        release = WEEK09 / "release/manifest.json"
        schema = read_json(
            ROOT / "contracts/proposals/experiment_record.v1.schema.json"
        )
        Draft202012Validator.check_schema(schema)
        for task in ("semantic", "anomaly"):
            with self.subTest(task=task):
                record = read_json(WEEK09 / f"{task}-experiment.json")
                Draft202012Validator(schema).validate(record)
                self.assertEqual(record["release_manifest_sha256"], sha256(release))
                self.assertEqual(
                    record["dataset_index_sha256"],
                    read_json(release)["tasks"][task]["source_index_sha256"],
                )
