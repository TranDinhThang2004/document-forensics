"""Exercise pre-merge service wiring and evidence-based acceptance metrics."""

import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from document_forensics_data.acceptance_metrics import (
    exact_counts,
    score_capture,
    visual_overlap,
)
from document_forensics_data.analyze_integration import attach_history, enrich_analysis
from document_forensics_data.dataset_io import read_json, write_json
from document_forensics_data.provenance import ProvenanceRepository
from document_forensics_data.risk_scoring import RuleRiskScorer
from document_forensics_data.risk_service import RiskService
from document_forensics_data.semantic_features import SemanticInput
from document_forensics_data.semantic_service import SemanticImpactService

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / "frontend/public/fixtures/week05/deadline/result.json"


class IntegrationTests(unittest.TestCase):
    def test_joins_risk_and_semantics_by_id_without_mutating_analyze_result(
        self,
    ) -> None:
        payload = read_json(SCENE)
        payload["source"] = "exact_diff"
        first = payload["changes"][0]
        payload["changes"] += [{**first, "id": "additional", "type": "run_formatting"}]
        raw = [
            {"event_id": "additional", "change_type": "run_formatting"},
            {
                "event_id": first["id"],
                "change_type": first["type"],
                "original": {"text": first["before"]},
                "modified": {"text": first["after"]},
            },
        ]
        context = SemanticInput(
            first["before"],
            first["after"],
            "Hoàn thành trong 5 ngày làm việc",
            "Hoàn thành trong 10 ngày làm việc",
        )
        options = {
            "comparator_events": raw,
            "contexts": {first["id"]: context},
            "original_body_paragraph_count": 8,
            "semantic": SemanticImpactService(),
            "risk": RiskService(
                RuleRiskScorer(read_json(ROOT / "configs/week_07_weights.json"))
            ),
        }
        model_dir = os.environ.get("WEEK06_TEST_MODEL_DIR")
        if model_dir:
            options["semantic"] = SemanticImpactService.load(
                ROOT / "configs/week_06_model.json",
                Path(model_dir),
                ROOT / "data/week_06/classifier.json",
                "cpu",
            )
        result = enrich_analysis(payload, **options)
        self.assertNotIn("semantic", first)
        self.assertEqual(
            [item["id"] for item in result["changes"]], [first["id"], "additional"]
        )
        self.assertEqual(
            result["changes"][0]["semantic"]["status"],
            "scored" if model_dir else "unavailable",
        )
        self.assertEqual(result["changes"][1]["semantic"]["status"], "not_applicable")
        sensitive = next(
            row
            for row in result["risk"]["contributions"]
            if row["feature"] == "sensitive_text_events"
        )
        self.assertEqual(sensitive["event_ids"], [first["id"]])
        with self.assertRaisesRegex(ValueError, "same distinct IDs"):
            enrich_analysis(payload, **{**options, "comparator_events": raw[:1]})

    def test_history_uses_persisted_events_and_rejects_unrelated_hashes(self) -> None:
        payload = read_json(SCENE)
        payload["source"] = "exact_diff"
        folder = Path(self.enterContext(TemporaryDirectory()))
        path = folder / "provenance.sqlite"
        repo = ProvenanceRepository(path)
        repo.initialize()
        repo.create_document("demo-doc", "Deadline")
        for side, version_id, parent in (
            ("original", "v1", None),
            ("modified", "v2", "v1"),
        ):
            doc = payload["documents"][side]
            repo.append_version(
                document_id="demo-doc",
                version_id=version_id,
                parent_version_id=parent,
                file_name=doc["name"],
                raw_sha256=doc["sha256"],
                events=payload["changes"] if parent else [],
            )
        reopened = ProvenanceRepository(path)
        options = {
            "document_id": "demo-doc",
            "original_version_id": "v1",
            "modified_version_id": "v2",
        }
        linked = attach_history(payload, reopened, **options)
        self.assertEqual(linked["provenance"]["versions"][-1]["change_count"], 1)
        self.assertEqual(reopened.changes("v2"), payload["changes"])
        payload["documents"]["modified"]["sha256"] = payload["documents"]["original"][
            "sha256"
        ]
        with self.assertRaisesRegex(ValueError, "stored version"):
            attach_history(payload, reopened, **options)


class MetricsTests(unittest.TestCase):
    def test_exact_metrics_require_evidence_and_count_duplicates_and_wrong_position(
        self,
    ) -> None:
        evidence = {
            "location": {"body_paragraph_index": 4},
            "before": "15",
            "after": "45",
        }
        kind = "text_replacement"
        truth = {"changes": [{"change_type": kind, **evidence}]}
        good = {"id": "good", "type": kind, "evaluation": evidence}
        self.assertIsNone(exact_counts(truth, [{"id": "counts-only", "type": kind}]))
        result = exact_counts(truth, [good, {**good, "id": "repeat"}])
        self.assertEqual(dict(result[kind]), {"tp": 1, "fp": 1, "fn": 0})
        wrong = {
            **good,
            "evaluation": {**evidence, "location": {"body_paragraph_index": 5}},
        }
        result = exact_counts(truth, [wrong])
        self.assertEqual(dict(result[kind]), {"tp": 0, "fp": 1, "fn": 1})

    def test_iou_normalizes_page_identity_and_penalizes_missing_regions(self) -> None:
        truth = read_json(SCENE)
        response = read_json(SCENE)
        response["pages"][0]["id"] = "different-server-page-id"
        region = {
            **response["changes"][0]["regions"][0],
            "page_id": "different-server-page-id",
        }
        response["changes"][0]["regions"] = [region]
        result = visual_overlap(truth, response)
        self.assertEqual(result["expected_regions"], 2)
        self.assertAlmostEqual(result["mean_iou"], 0.5)
        response["pages"][0]["original"]["width"] += 1
        self.assertIsNone(visual_overlap(truth, response))

    def test_missing_capture_produces_coverage_and_no_fabricated_scores(self) -> None:
        scratch = Path(self.enterContext(TemporaryDirectory()))
        for corpus in ("week03", "week04"):
            folder = scratch / corpus
            folder.mkdir()
            write_json(folder / "manifest.json", {"pairs": [{"pair_id": "example"}]})
        path = scratch / "capture.json"
        write_json(
            path,
            {
                "scope": "analyze_api_response",
                "cases": [
                    {
                        "corpus": "week03",
                        "pair_id": "example",
                        "status": "failed",
                        "error": "no response",
                    },
                ],
            },
        )
        report = score_capture(
            path,
            scratch / "week03",
            scratch / "week04",
            ROOT / "frontend/public/fixtures/week05",
            scratch / "report",
        )
        self.assertEqual(report["exact"]["expected_pairs"], 2)
        self.assertIsNone(report["exact"]["micro"])
        self.assertIsNone(report["visual"]["mean_iou"])
        self.assertEqual(report["cases"][0]["status"], "missing_response")
