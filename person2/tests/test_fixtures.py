"""Check fixture payloads and verify unintended package changes."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from document_forensics_data.docx_io import MAIN_PART, inspect_docx, open_docx
from document_forensics_data.fixtures import build_fixtures


def parts(path: Path) -> dict[str, bytes]:
    """Read part contents independently of ZIP timestamps and compression."""
    with ZipFile(path) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


class FixtureTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = self.enterContext(TemporaryDirectory())
        self.directory = Path(temp) / "fixtures"
        path = build_fixtures(self.directory)
        self.catalog = json.loads(path.read_text(encoding="utf-8"))
        self.original = self.directory / self.catalog["original"]

    def test_fixture_catalog_matches_documents(self) -> None:
        self.assertEqual(len(list(self.directory.glob("*.docx"))), 5)
        original = open_docx(self.original)
        for case in self.catalog["cases"]:
            with self.subTest(change=case["change_type"]):
                modified_path = self.directory / case["modified"]
                modified = open_docx(modified_path)
                self.assertIn(
                    MAIN_PART, {part["name"] for part in inspect_docx(modified_path)}
                )
                kind = case["change_type"]
                if kind == "unchanged":
                    self.assertEqual(
                        modified_path.read_bytes(), self.original.read_bytes()
                    )
                elif kind == "text_replacement":
                    index = case["location"]["body_paragraph_index"]
                    self.assertIn(case["before"], original.paragraphs[index].text)
                    self.assertEqual(
                        modified.paragraphs[index].text,
                        original.paragraphs[index].text.replace(
                            case["before"], case["after"]
                        ),
                    )
                elif kind == "table_cell_edit":
                    location = case["location"]
                    indices = (location["row"], location["column"])
                    self.assertEqual(
                        original.tables[0].cell(*indices).text, case["before"]
                    )
                    self.assertEqual(
                        modified.tables[0].cell(*indices).text, case["after"]
                    )
                elif kind == "run_formatting":
                    index = case["location"]["body_paragraph_index"]
                    self.assertIsNone(original.paragraphs[index].runs[0].bold)
                    self.assertTrue(modified.paragraphs[index].runs[0].bold)
                    self.assertEqual(
                        original.paragraphs[index].text, modified.paragraphs[index].text
                    )
                else:
                    self.assertEqual(kind, "image_replacement")
                    self.assertEqual(len(modified.inline_shapes), 1)
                    original_images = [
                        v for k, v in parts(self.original).items() if "/media/" in k
                    ]
                    modified_images = [
                        v for k, v in parts(modified_path).items() if "/media/" in k
                    ]
                    self.assertEqual(len(modified_images), 1)
                    self.assertNotEqual(original_images, modified_images)

    def test_parts_outside_expected_edit_stay_unchanged(self) -> None:
        original = parts(self.original)
        for name in ("text", "table", "style", "image"):
            with self.subTest(name=name):
                modified = parts(self.directory / f"{name}.docx")
                changed = {
                    key
                    for key in original.keys() | modified.keys()
                    if original.get(key) != modified.get(key)
                }
                self.assertIn(MAIN_PART, changed)
                if name == "image":
                    self.assertTrue(
                        all(
                            key in {MAIN_PART, "word/_rels/document.xml.rels"}
                            or "/media/" in key
                            for key in changed
                        ),
                        changed,
                    )
                else:
                    self.assertEqual(changed, {MAIN_PART})

    def test_inspector_rejects_invalid_zip(self) -> None:
        malformed = self.directory / "bad.docx"
        malformed.write_bytes(b"not a docx")
        with self.assertRaises(ValueError):
            inspect_docx(malformed)
