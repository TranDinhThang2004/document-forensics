"""Protect frozen evaluation membership, mixed-fixture labels and manual intake."""

import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from document_forensics_data.dataset_io import read_json, write_json
from document_forensics_data.docx_io import open_docx
from document_forensics_data.generator import sha256
from document_forensics_data.manual_intake import audit_manual
from document_forensics_data.week10_evaluation import _verify_metrics, frozen_split
from document_forensics_data.week10_robustness import _add_noise, _visible_body

ROOT = Path(__file__).resolve().parents[1]
RELEASE = ROOT / "data/week_09/release/manifest.json"


class Week10Tests(unittest.TestCase):
    def setUp(self) -> None:
        self.folder = Path(self.enterContext(TemporaryDirectory()))

    def test_empty_manual_intake_has_no_metrics(self) -> None:
        audit = audit_manual(ROOT / "data/week_10/manual/intake.json", RELEASE)
        self.assertEqual(audit["status"], "unavailable")
        self.assertEqual(audit["pair_count"], 0)
        self.assertIsNone(audit["metrics"])

    def test_manual_audit_rejects_repeated_pairs_and_self_review(self) -> None:
        fixture = ROOT / "data/week_01/fixtures"
        for name in ("original.docx", "text.docx"):
            shutil.copyfile(fixture / name, self.folder / name)
        index, truth = self.folder / "index.json", self.folder / "truth.json"
        record = {
            "pair_id": "unit-test-only",
            "template_id": "unit-test-template",
            "language": "vi",
            "source": "fixture for audit unit test",
            "permission": "workspace fixture",
            "editor_id": "unit-test-editor",
            "reviewer_id": "unit-test-reviewer",
            "original": "original.docx",
            "modified": "text.docx",
            "ground_truth": "truth.json",
        }
        annotation = {
            "pair_id": record["pair_id"],
            "annotation_method": "human_edited_and_reviewed",
            "workflow": "unauthorized_edit",
            "original": {"sha256": sha256(self.folder / "original.docx")},
            "modified": {"sha256": sha256(self.folder / "text.docx")},
            "changes": [
                {
                    "type": "text_replacement",
                    "location": {"paragraph": 7},
                    "before": "5 ngày",
                    "after": "10 ngày",
                    "semantic_impact": "HIGH",
                    "label_reason": "Thay đổi thời hạn trong ca kiểm thử.",
                }
            ],
        }
        write_json(truth, annotation)
        write_json(index, {"cases": [record]})
        self.assertEqual(
            audit_manual(index, RELEASE)["labeled_impact_events"], {"HIGH": 1}
        )
        write_json(index, {"cases": [{**record, "reviewer_id": "Unit-test-editor"}]})
        with self.assertRaisesRegex(ValueError, "self-review"):
            audit_manual(index, RELEASE)
        write_json(
            self.folder / "truth-2.json", {**annotation, "pair_id": "another-id"}
        )
        write_json(
            index,
            {
                "cases": [
                    record,
                    {**record, "pair_id": "another-id", "ground_truth": "truth-2.json"},
                ]
            },
        )
        with self.assertRaisesRegex(ValueError, "Duplicate or inconsistent"):
            audit_manual(index, RELEASE)

    def test_prediction_audit_rejects_duplicate_or_missing_frozen_test_rows(
        self,
    ) -> None:
        held_out = frozen_split(RELEASE, "semantic", "test")["rows"]
        row = held_out[0]
        (self.folder / "test_predictions.csv").write_text(
            "row_id,template_id,true_label\n"
            + (f"{row['row_id']},{row['template_id']},{row['label']}\n")
            * len(held_out),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "predictions differ"):
            _verify_metrics(RELEASE, "semantic", self.folder, {}, "true_label")

    def test_minor_format_keeps_text_and_is_reproducible(self) -> None:
        source = ROOT / "data/week_01/fixtures/text.docx"
        first, second = self.folder / "first.docx", self.folder / "second.docx"
        _add_noise(source, first, "format")
        _add_noise(source, second, "format")
        self.assertEqual(sha256(first), sha256(second))
        self.assertNotEqual(sha256(first), sha256(source))
        before, after = open_docx(source), open_docx(first)
        self.assertEqual(_visible_body(before), _visible_body(after))
        self.assertNotEqual(
            before.paragraphs[0].runs[0].italic, after.paragraphs[0].runs[0].italic
        )

    def test_modified_release_split_is_rejected(self) -> None:
        shutil.copyfile(RELEASE, self.folder / "manifest.json")
        spec = read_json(RELEASE)["tasks"]["anomaly"]["splits"]["test"]
        write_json(self.folder / spec["path"], {"rows": []})
        with self.assertRaisesRegex(ValueError, "hash differs"):
            frozen_split(self.folder / "manifest.json", "anomaly", "test")
