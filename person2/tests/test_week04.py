"""Check actual structural DOCX, Evidence and bounded baseline metrics."""

import csv
import shutil
import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from jsonschema import Draft202012Validator
from lxml import etree

from document_forensics_data.dataset_io import read_json, write_json
from document_forensics_data.docx_io import MAIN_PART
from document_forensics_data.exact_baselines import binary_metrics, run_baselines
from document_forensics_data.format_features import (
    FormatOrigin,
    FormatValue,
    formatting_features,
)
from document_forensics_data.generator import EditSpec, Operation, generate_pair, sha256
from document_forensics_data.metadata_policy import normalize_metadata
from document_forensics_data.structural_corpus import (
    build_structural_corpus,
    changed_package_parts,
)

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "data/week_02/templates"
W = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}


def body_text(path: Path) -> list[str]:
    """Read body w:t values to check that structural fixtures preserve text."""
    with ZipFile(path) as archive:
        root = etree.fromstring(archive.read(MAIN_PART))
    return root.xpath("./w:body//w:t/text()", namespaces=W)


class Week04Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.root = Path(cls.enterClassContext(TemporaryDirectory()))
        cls.structural = cls.root / "structural"
        cls.manifest = read_json(
            build_structural_corpus(
                ROOT / "configs/week_04_cases.json", TEMPLATES, cls.structural
            )
        )

    def test_all_20_fixture_pairs_and_evidence_reproduce(self) -> None:
        self.assertEqual(
            self.manifest, read_json(ROOT / "data/week_04/dataset_manifest.json")
        )
        self.assertEqual(self.manifest["pair_count"], 20)
        schema = read_json(ROOT / "contracts/proposals/change_evidence.schema.json")
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        observed = Counter()
        for row in self.manifest["pairs"]:
            with self.subTest(pair=row["pair_id"]):
                before, after = (
                    self.structural / row[side] for side in ("original", "modified")
                )
                truth = read_json(self.structural / row["ground_truth"])
                evidence = truth["evidence"]
                validator.validate(evidence)
                self.assertEqual(
                    evidence["documents"],
                    {
                        "original_sha256": sha256(before),
                        "modified_sha256": sha256(after),
                    },
                )
                self.assertNotEqual(sha256(before), sha256(after))
                self.assertEqual(body_text(before), body_text(after))
                self.assertNotEqual(
                    evidence["values"]["original"], evidence["values"]["modified"]
                )
                self.assertEqual(
                    truth["package_delta"], changed_package_parts(before, after)
                )
                if row["source_profile"] == "catalog_docx_with_activated_numbering":
                    self.assertEqual(evidence["location"]["kind"], "numbering")
                    self.assertNotEqual(truth["template_sha256"], sha256(before))
                observed[evidence["observation_type"]] += 1
        self.assertEqual(observed, self.manifest["counts_by_change_type"])

    def test_evidence_requires_typed_locations_and_event_traceability(self) -> None:
        row = self.manifest["pairs"][0]
        evidence = read_json(self.structural / row["ground_truth"])["evidence"]
        validator = Draft202012Validator(
            read_json(ROOT / "contracts/proposals/change_evidence.schema.json")
        )
        self.assertFalse(validator.is_valid({**evidence, "source": "exact_diff"}))
        exact = {**evidence, "source": "exact_diff", "change_event_id": "exact-event-1"}
        self.assertTrue(validator.is_valid(exact))
        exact["location"]["section_index"] = -1
        self.assertFalse(validator.is_valid(exact))

    def test_format_vector_differentiates_unknown_origin_and_value(self) -> None:
        before = {
            "bold": FormatValue(True, FormatOrigin.INHERITED),
            "font_size_pt": FormatValue(11, FormatOrigin.DIRECT),
        }
        after = {
            "bold": FormatValue(True, FormatOrigin.DIRECT),
            "font_size_pt": FormatValue(13.5, FormatOrigin.DIRECT),
            "italic": FormatValue(False, FormatOrigin.DIRECT),
        }
        features = formatting_features(before, after)
        self.assertFalse(features["bold_changed"])
        self.assertTrue(features["bold_origin_changed"])
        self.assertIsNone(features["italic_changed"])
        self.assertEqual(features["font_size_delta_pt"], 2.5)
        self.assertEqual(features["attributes_compared"], 2)
        self.assertEqual(features["attributes_changed"], 1)
        self.assertIsNone(formatting_features({}, {})["attributes_changed"])
        with self.assertRaises(ValueError):
            formatting_features(
                {"font_size_pt": FormatValue(float("nan"), FormatOrigin.DIRECT)}, {}
            )

    def test_metadata_normalization_preserves_raw_and_quarantines_volatile_fields(
        self,
    ) -> None:
        policy = read_json(ROOT / "configs/week_04_metadata.json")
        normalized = normalize_metadata(
            {
                "title": "  Biên bản  ",
                "modified": "2026-10-28T08:00:00+07:00",
                "created": "2026-10-28T08:00:00",
                "last_printed": "invalid",
                "last_modified_by": "Repository user",
                "identifier": None,
                "custom": "  untouched  ",
            },
            policy,
        )
        self.assertEqual(normalized["stable"]["title"]["value"], "Biên bản")
        self.assertEqual(normalized["stable"]["title"]["raw"], "  Biên bản  ")
        self.assertEqual(normalized["stable"]["identifier"]["status"], "unavailable")
        self.assertEqual(
            normalized["volatile"]["modified"]["value"], "2026-10-28T01:00:00Z"
        )
        self.assertEqual(
            normalized["volatile"]["created"]["status"], "timezone_missing"
        )
        self.assertEqual(
            normalized["volatile"]["last_printed"]["status"], "invalid_timestamp"
        )
        self.assertIn("last_modified_by", normalized["volatile"])
        self.assertIn("custom", normalized["unclassified"])

    def test_metrics_report_actual_detections_and_csv(self) -> None:
        source = TEMPLATES / "en-hosting-contract.docx"
        mini = self.root / "week03-mini"
        pair = mini / "text"
        original_report = generate_pair(
            source,
            pair,
            EditSpec(Operation.REPLACEMENT, "30 calendar days", "9 days"),
            template_id="en-hosting-contract",
            source_id="original_synthetic_week02",
            seed=27,
        )
        earlier = read_json(original_report)
        write_json(
            original_report,
            {
                "changes": [
                    {
                        "change_type": earlier["change_type"],
                        "location": earlier["location"],
                    }
                ]
            },
        )
        control = mini / "control.docx"
        shutil.copyfile(source, control)
        write_json(mini / "control.json", {"changes": []})
        write_json(
            mini / "manifest.json",
            {
                "purpose": "week03_exact_diff_regression",
                "pairs": [
                    {
                        "pair_id": "changed",
                        "original": "text/original.docx",
                        "modified": "text/modified.docx",
                        "ground_truth": "text/ground_truth.json",
                        "original_sha256": sha256(pair / "original.docx"),
                        "modified_sha256": sha256(pair / "modified.docx"),
                    },
                    {
                        "pair_id": "unchanged",
                        "original": control.name,
                        "modified": control.name,
                        "ground_truth": "control.json",
                        "original_sha256": sha256(control),
                        "modified_sha256": sha256(control),
                    },
                ],
            },
        )
        path = run_baselines(mini, self.structural, self.root / "metrics")
        scores = read_json(path)["scores"]
        self.assertEqual(scores["body_paragraph_text"]["tp"], 1)
        self.assertEqual(scores["body_paragraph_text"]["fp"], 0)
        self.assertEqual(scores["structural_pair_membership"]["recall"], 0.15)
        with (path.parent / "structural_pair_membership.csv").open(
            encoding="utf-8", newline=""
        ) as stream:
            self.assertEqual(len(list(csv.DictReader(stream))), 21)
        self.assertIsNone(
            binary_metrics([{"expected": True, "predicted": False}])["precision"]
        )
