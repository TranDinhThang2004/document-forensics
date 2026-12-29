"""Test the evidence-based risk policy, persistence and measured benchmark."""

import csv
import importlib.util
import tempfile
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

from document_forensics_data.anomaly_model import AnomalyModel
from document_forensics_data.dataset_io import read_json
from document_forensics_data.risk_features import FEATURE_NAMES, extract_risk_features
from document_forensics_data.risk_scoring import RuleRiskScorer
from document_forensics_data.risk_service import RiskService

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/week_07"
SCHEMA = ROOT / "contracts/proposals/risk_result.v1.schema.json"
POLICY = ROOT / "configs/week_07_weights.json"
EVENTS = [
    {
        "event_id": "txt-1",
        "change_type": "text_replacement",
        "original": {"text": "15 ngày"},
        "modified": {"text": "30 ngày"},
    },
    {"event_id": "img-1", "change_type": "image_replacement"},
]


class Week07Tests(unittest.TestCase):
    def test_features_use_exact_ids_and_ignore_labels(self) -> None:
        first = extract_risk_features(EVENTS, 5)
        modified = [
            {**event, "label": "normal", "semantic": {"label": "LOW"}}
            for event in EVENTS
        ]
        self.assertEqual(first, extract_risk_features(modified, 5))
        self.assertEqual(first.values["sensitive_text_events"], 1)
        self.assertEqual(first.values["multi_family_count"], 1)
        self.assertEqual(first.values["change_density"], 0.4)
        self.assertEqual(first.evidence_ids["change_density"], ("txt-1", "img-1"))
        self.assertEqual(tuple(first.values), FEATURE_NAMES)
        with self.assertRaises(ValueError):
            extract_risk_features(EVENTS + EVENTS, 5)

    def test_weighted_rules_trace_and_sum_contributions(self) -> None:
        scorer = RuleRiskScorer(read_json(POLICY))
        score = RiskService(scorer).assess(EVENTS, 5)
        Draft202012Validator(read_json(SCHEMA)).validate(score)
        self.assertAlmostEqual(
            score["score"],
            sum(row["points"] for row in score["contributions"]),
            places=6,
        )
        self.assertEqual(score["contributions"][0]["feature"], "image_media_events")
        self.assertEqual(
            score["anomaly"], {"status": "unavailable", "reason": "not_enabled"}
        )
        self.assertEqual(RiskService(scorer).assess([], 5)["score"], 0)

    def test_service_knows_unavailable_and_partial_observations(self) -> None:
        service = RiskService(RuleRiskScorer(read_json(POLICY)))
        self.assertEqual(
            service.assess(EVENTS, None)["reason"], "missing_document_stats"
        )
        unknown = {"event_id": "unknown-1", "change_type": "new_event"}
        self.assertEqual(service.assess([unknown], 7)["reason"], "unsupported_events")
        partial = service.assess([*EVENTS, unknown], 7)
        self.assertEqual(partial["unsupported_event_count"], 1)
        self.assertEqual(partial["anomaly"]["reason"], "partial_features")

    def test_published_metrics_match_held_out_predictions(self) -> None:
        docs = ROOT / "docs/week_07"
        report = read_json(docs / "metrics.json")
        with (docs / "test_predictions.csv").open(
            encoding="utf-8", newline=""
        ) as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 48)
        manifest = read_json(DATA / "dataset_manifest.json")
        self.assertEqual(manifest["counts_by_label"], {"normal": 120, "tampered": 120})
        for row in rows:
            self.assertEqual(manifest["template_splits"][row["template_id"]], "test")
        for name in ("rule", "anomaly"):
            groups = [
                [
                    sum(
                        row["target"] == ground and row[f"{name}_flag"] == tag
                        for row in rows
                    )
                    for tag in ("False", "True")
                ]
                for ground in ("normal", "tampered")
            ]
            self.assertEqual(groups, report["test_metrics"][name]["confusion_matrix"])

    @unittest.skipUnless(
        importlib.util.find_spec("sklearn"),
        "install the AI requirements to load the model",
    )
    def test_pinned_model_and_schema_preview(self) -> None:
        model = AnomalyModel.load(
            DATA / "isolation_forest.joblib", DATA / "anomaly_manifest.json"
        )
        value = model.score(extract_risk_features(EVENTS, 5).values)
        self.assertTrue(value["experimental"])
        self.assertEqual(value["flagged"], value["score"] > value["threshold"])
        with tempfile.TemporaryDirectory() as scratch:
            invalid = Path(scratch) / "untested.joblib"
            invalid.write_bytes(b"untrusted data")
            with self.assertRaisesRegex(ValueError, "hash"):
                AnomalyModel.load(invalid, DATA / "anomaly_manifest.json")
        preview = read_json(ROOT / "frontend/public/fixtures/week07/risk-preview.json")
        validator = Draft202012Validator(read_json(SCHEMA))
        self.assertEqual(len(preview["results"]), 6)
        for row in preview["results"]:
            validator.validate(row["risk"])
