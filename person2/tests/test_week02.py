"""Regression and integration tests for the real Week 2 fixture corpus."""

import json
import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from docx import Document

from document_forensics_data.corpus import build_pairs
from document_forensics_data.dataset_io import read_json, write_json
from document_forensics_data.docx_io import MAIN_PART
from document_forensics_data.generator import sha256
from document_forensics_data.parser_validation import validate_parser_outputs
from document_forensics_data.structured_edits import (
    CellAddress,
    TableEdit,
    generate_structured_pair,
)
from document_forensics_data.templates import build_templates, catalog_sources

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/week_02_templates.json"
EDITS = ROOT / "configs/week_02_edits.json"


class Week02Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        scratch = cls.enterClassContext(TemporaryDirectory())
        cls.root = Path(scratch)
        cls.templates = cls.root / "templates"
        cls.catalog = read_json(build_templates(CONFIG, cls.templates))
        cls.sources = catalog_sources(cls.templates)
        cls.dataset = cls.root / "dataset"
        cls.manifest = read_json(
            build_pairs(CONFIG, EDITS, cls.templates, cls.dataset, seed=27)
        )

    def test_all_source_documents_and_catalog_are_reproducible(self) -> None:
        shipped = ROOT / "data/week_02/templates"
        self.assertEqual(self.catalog, read_json(shipped / "catalog.json"))
        self.assertEqual(len(self.sources), 20)
        languages = Counter()
        categories = set()
        for row in self.catalog["templates"]:
            with self.subTest(template=row["template_id"]):
                path = self.sources[row["template_id"]]
                self.assertEqual(sha256(path), sha256(shipped / path.name))
                document = Document(path)
                self.assertEqual(document.core_properties.title, row["title"])
                self.assertEqual(document.core_properties.language, row["language"])
                self.assertTrue(document.sections[0].header.paragraphs[0].text)
                self.assertTrue(document.sections[0].footer.paragraphs[0].text)
                self.assertGreater(len(document.paragraphs), 4)
                self.assertEqual(len(document.inline_shapes), row["inline_images"])
                self.assertEqual(len(document.tables), 1)
                if row["body_table"] == "merged":
                    self.assertGreater(document.tables[0].cell(0, 0).grid_span, 1)
                if row["body_table"] == "nested":
                    self.assertTrue(
                        any(
                            cell.tables
                            for table_row in document.tables[0].rows
                            for cell in table_row.cells
                        )
                    )
                languages[row["language"]] += 1
                categories.add(row["category"])
        self.assertEqual(languages, {"vi": 10, "en": 10})
        self.assertEqual(len(categories), 6)

    def test_all_pairs_match_truth_and_only_expected_package_parts_change(self) -> None:
        self.assertEqual(self.manifest["pair_count"], 30)
        self.assertEqual(self.manifest["unique_modified_count"], 30)
        for row in self.manifest["pairs"]:
            with self.subTest(pair=row["pair_id"]):
                truth = read_json(self.dataset / row["ground_truth"])
                original = self.dataset / row["original"]
                modified = self.dataset / row["modified"]
                self.assertEqual(sha256(original), row["original_sha256"])
                self.assertEqual(sha256(modified), row["modified_sha256"])
                self.assertEqual(
                    sha256(self.sources[row["template_id"]]), row["original_sha256"]
                )
                self.assertEqual(truth["change_type"], row["change_type"])
                before, after = Document(original), Document(modified)
                location = truth["location"]
                changed_part = MAIN_PART
                if row["change_type"].startswith("text_"):
                    index = location["body_paragraph_index"]
                    fragments = []
                    for key, doc in (("original", before), ("modified", after)):
                        span = truth[key]
                        content = doc.paragraphs[index].text
                        self.assertEqual(
                            content[span["start"] : span["end"]], span["text"]
                        )
                        fragments.append(
                            (content[: span["start"]], content[span["end"] :])
                        )
                    self.assertEqual(*fragments)
                elif row["change_type"] == "table_cell_edit":
                    for key, doc in (("before", before), ("after", after)):
                        tables = doc.tables
                        for position in location["table_path"]:
                            cell = tables[position["table"]].cell(
                                position["row"], position["column"]
                            )
                            tables = cell.tables
                        self.assertEqual(cell.text, truth[key])
                elif row["change_type"] == "image_replacement":
                    changed_part = truth["before"]["part"]
                    self.assertNotEqual(
                        truth["before"]["sha256"], truth["after"]["sha256"]
                    )
                    for key, doc in (("before", before), ("after", after)):
                        shape = doc.inline_shapes[location["inline_index"]]
                        self.assertEqual(int(shape.width), truth[key]["width_emu"])
                        self.assertEqual(int(shape.height), truth[key]["height_emu"])
                else:
                    self.assertEqual(row["change_type"], "run_formatting")
                    index = location["body_paragraph_index"]
                    self.assertEqual(
                        before.paragraphs[index].text, after.paragraphs[index].text
                    )
                    run = after.paragraphs[index].runs[location["run_index"]]
                    key, expected = next(iter(truth["after"].items()))
                    if key == "size_pt":
                        actual = run.font.size.pt
                    elif key == "color_rgb":
                        actual = str(run.font.color.rgb)
                    else:
                        actual = getattr(run, key)
                    self.assertEqual(actual, expected)
                with ZipFile(original) as old, ZipFile(modified) as new:
                    self.assertEqual(set(old.namelist()), set(new.namelist()))
                    changed = {
                        name
                        for name in old.namelist()
                        if old.read(name) != new.read(name)
                    }
                    self.assertEqual(changed, {changed_part})

    def test_unsafe_table_target_is_rejected_without_creating_output(self) -> None:
        template_id = "en-freight-invoice"
        output = self.root / "merged-edit"
        edit = TableEdit((CellAddress(0, 0, 1),), "Consolidated shipments", "Other")
        with self.assertRaisesRegex(ValueError, "Merged target"):
            generate_structured_pair(
                self.sources[template_id], output, edit, template_id=template_id
            )
        self.assertFalse(output.exists())

    def test_parser_validation_separates_valid_invalid_and_missing_outputs(
        self,
    ) -> None:
        schema = ROOT / "contracts/normalized_document.schema.json"
        example = read_json(ROOT / "contracts/examples/normalized_document.json")
        folder = self.root / "validator-test-input"
        folder.mkdir()
        template_ids = list(self.sources)
        write_json(folder / f"{template_ids[0]}.json", example)
        write_json(folder / f"{template_ids[1]}.json", {"schema_version": "0.1.0"})
        (folder / f"{template_ids[2]}.json").write_text("{", encoding="utf-8")
        report = validate_parser_outputs(self.templates, folder, schema)
        self.assertEqual(
            (report["status"], report["valid"], report["invalid"], report["missing"]),
            ("failed", 1, 2, 17),
        )
        for template_id in template_ids:
            write_json(folder / f"{template_id}.json", example)
        report = validate_parser_outputs(self.templates, folder, schema)
        self.assertEqual(
            (report["status"], report["valid"], report["missing"]), ("passed", 20, 0)
        )

    def test_feature_manifest_is_explicit_about_missing_and_label_columns(self) -> None:
        config = json.loads(
            (ROOT / "configs/week_02_change_features.json").read_text(encoding="utf-8")
        )
        names = [feature["name"] for feature in config["features"]]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(config["missing_value"], "null")
        self.assertTrue(
            {"ground_truth", "tampered_label"} <= set(config["excluded_from_features"])
        )
        self.assertFalse(set(names) & set(config["excluded_from_features"]))
