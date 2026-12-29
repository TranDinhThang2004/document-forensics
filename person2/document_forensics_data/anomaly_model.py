"""Fit and load the local Isolation Forest reference model."""

from importlib.metadata import version
from math import isfinite
from pathlib import Path

from .dataset_io import read_json
from .generator import sha256
from .risk_features import FEATURE_NAMES


def feature_vector(features: dict[str, float]) -> list[float]:
    """Return an ordered vector shared by training and inference."""
    values = [features[name] for name in FEATURE_NAMES]
    if any(
        type(item) not in {int, float} or item < 0 or not isfinite(item)
        for item in values
    ):
        raise ValueError("Anomaly features must be finite and non-negative")
    return values


class AnomalyModel:
    """Report a raw novelty score increasing with abnormality."""

    def __init__(self, estimator, threshold: float, model_version: str) -> None:
        self.estimator = estimator
        self.threshold = threshold
        self.model_version = model_version

    def scores(self, vectors: list[list[float]]) -> list[float]:
        """Flip the sklearn score_samples direction."""
        return [-float(value) for value in self.estimator.score_samples(vectors)]

    def score(self, features: dict[str, float]) -> dict:
        """Return the raw score and alert as experimental output."""
        value = self.scores([feature_vector(features)])[0]
        return {
            "status": "scored",
            "method": "isolation_forest",
            "model_version": self.model_version,
            "score": value,
            "threshold": self.threshold,
            "flagged": value > self.threshold,
            "experimental": True,
        }

    @classmethod
    def load(cls, model_path: Path, manifest_path: Path) -> "AnomalyModel":
        """Load the trusted project archive after version and hash checks."""
        import joblib
        from sklearn.ensemble import IsolationForest

        metadata = read_json(manifest_path)
        if (
            metadata["feature_names"] != list(FEATURE_NAMES)
            or metadata["sklearn_version"] != version("scikit-learn")
            or metadata["model_sha256"] != sha256(model_path)
            or not isfinite(metadata["threshold"])
        ):
            raise ValueError("Anomaly model version, feature order or hash mismatch")
        estimator = joblib.load(model_path)
        if not isinstance(
            estimator, IsolationForest
        ) or estimator.n_features_in_ != len(FEATURE_NAMES):
            raise ValueError("Unexpected anomaly model")
        return cls(estimator, metadata["threshold"], metadata["model_version"])


def fit_normal_reference(
    train_normal: list[list[float]],
    validation_normal: list[list[float]],
    config: dict,
    seed: int,
) -> AnomalyModel:
    """Fit only normal train rows and calibrate on normal validation rows."""
    import numpy as np
    from sklearn.ensemble import IsolationForest

    if (
        len(train_normal) < config["minimum_train_normals"]
        or len(validation_normal) < config["minimum_validation_normals"]
    ):
        raise ValueError(
            "Insufficient normal observations for the configured experimental floor"
        )
    rate = config["validation_normal_alert_rate"]
    if not 0 < rate < 1:
        raise ValueError("Validation alert target must be between zero and one")
    estimator = IsolationForest(
        n_estimators=config["n_estimators"],
        random_state=seed,
        contamination="auto",
        n_jobs=1,
    ).fit(train_normal)
    scores = -estimator.score_samples(validation_normal)
    threshold = float(np.quantile(scores, 1 - rate, method="higher"))
    return AnomalyModel(estimator, threshold, config["model_version"])
