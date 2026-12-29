"""Transparent anomaly features and risk scoring for forensic reports."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field
from math import isfinite
from typing import Any


@dataclass(frozen=True)
class RiskConfig:
    """Weights are explicit and sum to a configurable, inspectable model."""

    weights: dict[str, float] = field(
        default_factory=lambda: {
            "content_change_density": 0.28,
            "structural_change": 0.18,
            "formatting_change": 0.14,
            "metadata_change": 0.10,
            "media_change": 0.14,
            "semantic_impact": 0.16,
        }
    )
    low_max: float = 29.0
    medium_max: float = 59.0
    saturation_count: int = 5

    def __post_init__(self) -> None:
        if self.saturation_count < 1:
            raise ValueError("Saturation count must be positive.")
        if not self.weights or any(
            not isfinite(value) or value < 0 for value in self.weights.values()
        ):
            raise ValueError("Risk weights must be non-empty and non-negative.")
        if sum(self.weights.values()) <= 0:
            raise ValueError("At least one risk weight must be positive.")
        if not 0 <= self.low_max < self.medium_max <= 100:
            raise ValueError("Risk thresholds must satisfy 0 <= low < medium <= 100.")


def extract_features(
    report: dict[str, Any],
    semantic_events: Iterable[dict[str, Any]] = (),
    *,
    config: RiskConfig | None = None,
) -> dict[str, float]:
    """Convert exact events into stable, bounded features in the [0, 1] range."""
    config = config or RiskConfig()
    if not isinstance(report, dict) or not isinstance(report.get("changes"), list):
        raise TypeError("Expected an exact diff report with a changes list.")
    events = report["changes"]
    if any(
        not isinstance(event, dict) or not isinstance(event.get("type"), str)
        for event in events
    ):
        raise ValueError("Invalid change event.")
    total = len(events)
    by_type = Counter(event["type"] for event in events)
    semantic = list(semantic_events)
    changed_categories = {
        "content_change_density": sum(
            count
            for name, count in by_type.items()
            if name.startswith(("text.", "table.cell.", "formula."))
        ),
        "structural_change": sum(
            count
            for name, count in by_type.items()
            if name.startswith(
                (
                    "section.",
                    "package.",
                    "numbering.",
                    "table.",
                    "header.",
                    "footer.",
                    "sheet.",
                    "slide.",
                    "visibility.",
                    "structure.",
                    "layout.",
                    "page.",
                )
            )
        ),
        "formatting_change": sum(
            count
            for name, count in by_type.items()
            if name.startswith(("format.", "style."))
        ),
        "metadata_change": sum(
            count for name, count in by_type.items() if name.startswith("metadata.")
        ),
        "media_change": sum(
            count
            for name, count in by_type.items()
            if name.startswith(("image.", "media."))
        ),
    }
    features = {
        key: min(1.0, value / config.saturation_count)
        for key, value in changed_categories.items()
    }
    impacts = {"LOW": 0.2, "MEDIUM": 0.6, "HIGH": 1.0}
    features["semantic_impact"] = max(
        (
            impacts.get(str(event.get("semantic_impact", "")).upper(), 0.0)
            for event in semantic
        ),
        default=0.0,
    )
    features["change_event_count"] = float(total)
    features["changed_category_count"] = float(
        sum(value > 0 for value in changed_categories.values())
    )
    return features


def score_risk(
    features: dict[str, float],
    *,
    config: RiskConfig | None = None,
    evidence: Iterable[dict[str, Any]] = (),
) -> dict[str, Any]:
    config = config or RiskConfig()
    contributions = []
    weight_total = sum(config.weights.values())
    score = 0.0
    for name, weight in sorted(config.weights.items()):
        value = max(0.0, min(1.0, float(features.get(name, 0.0))))
        contribution = 100 * weight * value / weight_total
        score += contribution
        if value > 0:
            contributions.append(
                {
                    "feature": name,
                    "value": round(value, 6),
                    "weight": round(weight / weight_total, 6),
                    "contribution": round(contribution, 6),
                }
            )
    score = round(score, 6)
    severity = (
        "LOW"
        if score <= config.low_max
        else "MEDIUM"
        if score <= config.medium_max
        else "HIGH"
    )
    ranked = sorted(
        contributions, key=lambda item: (-item["contribution"], item["feature"])
    )
    supplied = list(evidence)
    return {
        "schema_version": "risk-report-v1",
        "score": score,
        "severity": severity,
        "features": {
            name: round(float(value), 6) for name, value in sorted(features.items())
        },
        "contributions": ranked,
        "evidence": supplied,
        "config": {
            "weights": dict(sorted(config.weights.items())),
            "low_max": config.low_max,
            "medium_max": config.medium_max,
            "saturation_count": config.saturation_count,
        },
        "method": "weighted_rule_score",
    }


def analyze_report(
    report: dict[str, Any],
    *,
    semantic_events: Iterable[dict[str, Any]] = (),
    config: RiskConfig | None = None,
) -> dict[str, Any]:
    semantic_events = list(semantic_events)
    features = extract_features(report, semantic_events, config=config)
    evidence = [
        {
            "change_id": event.get("id"),
            "type": event.get("type"),
            "location": event.get("location"),
        }
        for event in report.get("changes", [])
    ]
    result = score_risk(features, config=config, evidence=evidence)
    prefixes = {
        "content_change_density": ("text.", "table.cell.", "formula."),
        "structural_change": (
            "section.",
            "package.",
            "numbering.",
            "table.",
            "header.",
            "footer.",
            "sheet.",
            "slide.",
            "visibility.",
            "structure.",
            "layout.",
            "page.",
        ),
        "formatting_change": ("format.", "style."),
        "metadata_change": ("metadata.",),
        "media_change": ("image.", "media."),
    }
    for contribution in result["contributions"]:
        feature = contribution["feature"]
        if feature == "semantic_impact":
            contribution["change_ids"] = [
                identifier
                for item in semantic_events
                if {"LOW": 0.2, "MEDIUM": 0.6, "HIGH": 1.0}.get(
                    item.get("semantic_impact")
                )
                == features[feature]
                for identifier in item.get("change_ids", [])
            ]
        else:
            contribution["change_ids"] = [
                item["change_id"]
                for item in evidence
                if item["type"].startswith(prefixes.get(feature, ()))
            ]
    result["source"] = {
        "original": report.get("original"),
        "modified": report.get("modified"),
    }
    return result


def isolation_forest_score(rows: list[dict[str, float]]) -> list[float]:
    """Optional unsupervised score. Returns [0, 1] anomaly scores."""
    if len(rows) < 2:
        raise ValueError("Isolation Forest needs at least two rows.")
    try:
        from sklearn.ensemble import IsolationForest
    except ImportError as error:
        raise RuntimeError("Install scikit-learn to use Isolation Forest.") from error
    names = sorted({name for row in rows for name in row})
    matrix = [[float(row.get(name, 0.0)) for name in names] for row in rows]
    model = IsolationForest(random_state=0, contamination="auto")
    model.fit(matrix)
    raw = [-float(value) for value in model.score_samples(matrix)]
    lower, upper = min(raw), max(raw)
    if upper == lower:
        return [0.0] * len(raw)
    return [(value - lower) / (upper - lower) for value in raw]
