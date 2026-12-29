"""Compute a traceable, configured risk index over observed change features."""

from math import fsum, isclose, isfinite

from .risk_features import FEATURE_NAMES, RiskFeatures


def _number(value: object) -> bool:
    return type(value) in {float, int} and isfinite(value)


def validate_policy(policy: dict) -> None:
    """Confirm weights, caps and severity cutoffs before use."""
    if not policy.get("policy_version") or set(policy["features"]) != set(
        FEATURE_NAMES
    ):
        raise ValueError("Risk policy must define each supported feature")
    for entry in policy["features"].values():
        if (
            not _number(entry["weight"])
            or entry["weight"] < 0
            or not _number(entry["cap"])
            or entry["cap"] <= 0
            or not all(
                isinstance(entry[key], str) and entry[key].strip()
                for key in ("label", "reason")
            )
        ):
            raise ValueError(
                "Risk policy contains an invalid weight, cap or explanation"
            )
    if not isclose(fsum(entry["weight"] for entry in policy["features"].values()), 100):
        raise ValueError("Risk weights must total 100")
    medium, high = (policy["severity_thresholds"][band] for band in ("medium", "high"))
    review = policy["review_threshold"]
    if (
        not all(map(_number, (medium, high, review)))
        or not 0 < medium < high <= 100
        or not 0 < review <= 100
    ):
        raise ValueError("Risk thresholds are invalid")


class RuleRiskScorer:
    """Rank each additive contribution independently of anomaly model availability."""

    def __init__(self, policy: dict) -> None:
        validate_policy(policy)
        self.policy = policy

    def score(self, features: RiskFeatures) -> dict:
        """Return the index and the exact change IDs supporting it."""
        if set(features.values) != set(FEATURE_NAMES):
            raise ValueError("Risk feature names differ from the policy")
        contributions = []
        for name in FEATURE_NAMES:
            value = features.values[name]
            if not _number(value) or value < 0:
                raise ValueError(f"Invalid risk feature value: {name}")
            setting = self.policy["features"][name]
            points = setting["weight"] * min(value / setting["cap"], 1.0)
            if points:
                event_ids = features.evidence_ids.get(name, ())
                if not event_ids:
                    raise ValueError(f"Missing traceable evidence for feature: {name}")
                contributions.append(
                    {
                        "feature": name,
                        "label": setting["label"],
                        "reason": setting["reason"],
                        "observed": value,
                        "cap": setting["cap"],
                        "weight": setting["weight"],
                        "points": points,
                        "event_ids": list(event_ids),
                    }
                )
        if (
            not contributions
            and features.unsupported_event_count
            and not features.values["change_density"]
        ):
            return {"status": "unavailable", "reason": "unsupported_events"}
        contributions.sort(key=lambda row: (-row["points"], row["feature"]))
        score = round(fsum(row["points"] for row in contributions), 6)
        thresholds = self.policy["severity_thresholds"]
        severity = (
            "HIGH"
            if score >= thresholds["high"]
            else "MEDIUM"
            if score >= thresholds["medium"]
            else "LOW"
        )
        return {
            "status": "scored",
            "score": score,
            "severity": severity,
            "policy_version": self.policy["policy_version"],
            "method": "weighted_rules",
            "unsupported_event_count": features.unsupported_event_count,
            "contributions": contributions,
        }
