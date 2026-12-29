"""Attach rule-based risk and an optional anomaly observation."""

import logging

from .anomaly_model import AnomalyModel
from .risk_features import extract_risk_features
from .risk_scoring import RuleRiskScorer

LOGGER = logging.getLogger(__name__)


class RiskService:
    """Assess backend evidence with optional novelty scoring."""

    def __init__(
        self, scorer: RuleRiskScorer, anomaly: AnomalyModel | None = None
    ) -> None:
        self.scorer = scorer
        self.anomaly = anomaly

    def assess(
        self, events: list[dict], original_body_paragraph_count: int | None
    ) -> dict:
        """Create the optional Analyze risk block."""
        if original_body_paragraph_count is None:
            return {"status": "unavailable", "reason": "missing_document_stats"}
        features = extract_risk_features(events, original_body_paragraph_count)
        result = self.scorer.score(features)
        if result["status"] != "scored":
            return result
        if features.unsupported_event_count:
            result["anomaly"] = {"status": "unavailable", "reason": "partial_features"}
        elif self.anomaly is None:
            result["anomaly"] = {"status": "unavailable", "reason": "not_enabled"}
        else:
            try:
                result["anomaly"] = self.anomaly.score(features.values)
            except (RuntimeError, ValueError) as exc:
                LOGGER.warning("Anomaly inference unavailable: %s", exc)
                result["anomaly"] = {
                    "status": "unavailable",
                    "reason": "inference_failed",
                }
        return result
