"""Test semantic annotations, fallback and locally authenticated model assets."""

import os
import unittest
from collections import Counter
from pathlib import Path

from jsonschema import Draft202012Validator

from document_forensics_data.dataset_io import read_json
from document_forensics_data.semantic_dataset import _group_split, _rows
from document_forensics_data.semantic_experiment import threshold_predict
from document_forensics_data.semantic_features import SemanticInput
from document_forensics_data.semantic_service import SemanticImpactService

ROOT = Path(__file__).resolve().parents[1]
MODEL_CONFIG = ROOT / "configs/week_06_model.json"
CLASSIFIER = ROOT / "data/week_06/classifier.json"
EXACT = {"id": "text-1", "type": "text_replacement"}
CONTEXT = SemanticInput(
    "The payment is due in 15 days.",
    "The payment is due in 30 days.",
    "The payment is due in 15 days.",
    "The payment is due in 30 days.",
)


class Week06Tests(unittest.TestCase):
    def test_authored_rows_reconstruct_paragraphs_and_group_by_template(self) -> None:
        cards = read_json(ROOT / "configs/week_06_impact_cards.json")
        templates = read_json(ROOT / "configs/week_02_templates.json")
        catalog = read_json(ROOT / "data/week_02/templates/catalog.json")
        manifest = read_json(ROOT / "data/week_06/dataset_manifest.json")
        groups = _group_split(catalog["templates"], cards["seed"])
        rows = list(_rows(cards, {row["id"]: row for row in templates}, groups))
        self.assertEqual(groups, manifest["template_splits"])
        self.assertEqual(
            Counter(row["split"] for row in rows),
            {"train": 360, "validation": 120, "test": 120},
        )
        self.assertEqual(
            Counter(row["label"] for row in rows),
            {"LOW": 200, "MEDIUM": 200, "HIGH": 200},
        )
        self.assertEqual(len({row["intent_id"] for row in rows}), 300)
        for row in rows:
            before, after = row["before_paragraph"], row["after_paragraph"]
            orig, modified = row["original_span"], row["modified_span"]
            self.assertEqual(before[orig["start"] : orig["end"]], orig["text"])
            self.assertEqual(
                after[modified["start"] : modified["end"]], modified["text"]
            )
            self.assertEqual(
                before[: orig["start"]] + modified["text"] + before[orig["end"] :],
                after,
            )
            self.assertEqual(row["split"], groups[row["template_id"]])

    def test_threshold_direction(self) -> None:
        self.assertEqual(threshold_predict(0.6, 0.7, 0.9), "HIGH")
        self.assertEqual(threshold_predict(0.8, 0.7, 0.9), "MEDIUM")
        self.assertEqual(threshold_predict(0.95, 0.7, 0.9), "LOW")

    def test_fallback_preserves_applicability_and_declines_to_invent_labels(
        self,
    ) -> None:
        with self.assertLogs("document_forensics_data.semantic_service", "WARNING"):
            service = SemanticImpactService.load(
                MODEL_CONFIG, ROOT / "no-model-cache", CLASSIFIER
            )
        self.assertEqual(
            service.score([EXACT], {"text-1": CONTEXT}),
            [{"status": "unavailable", "reason": "model_unavailable"}],
        )
        self.assertEqual(
            service.score([EXACT], {}),
            [{"status": "unavailable", "reason": "missing_context"}],
        )
        self.assertEqual(
            service.score([{"type": "image_replacement"}], {}),
            [{"status": "not_applicable", "reason": "non_text_change"}],
        )

    @unittest.skipUnless(
        os.environ.get("WEEK06_TEST_MODEL_DIR"), "pinned model cache not configured"
    )
    def test_real_cpu_model_returns_contract_valid_scores(self) -> None:
        service = SemanticImpactService.load(
            MODEL_CONFIG, Path(os.environ["WEEK06_TEST_MODEL_DIR"]), CLASSIFIER, "cpu"
        )
        result = service.score([EXACT], {"text-1": CONTEXT})[0]
        self.assertEqual(result["status"], "scored")
        schema = read_json(ROOT / "contracts/proposals/semantic_result.v1.schema.json")
        Draft202012Validator(schema).validate(result)
