"""Benchmark fixed rules and normal-only Isolation Forest on held-out templates."""

import csv
import json
import platform
from collections import Counter
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

from .anomaly_model import AnomalyModel, feature_vector, fit_normal_reference
from .dataset_io import new_output, read_json, write_json
from .generator import sha256
from .risk_dataset import LABELS
from .risk_features import FEATURE_NAMES, extract_risk_features
from .risk_scoring import RuleRiskScorer

SPLITS = ("train", "validation", "test")


def load_risk_dataset(dataset: Path) -> tuple[dict, list[dict]]:
    """Check artifact identity, recomputed features and group separation."""
    manifest = read_json(dataset / "manifest.json")
    path = dataset / "features.jsonl"
    if manifest["features_sha256"] != sha256(path):
        raise ValueError("Risk dataset differs from its manifest")
    with path.open(encoding="utf-8") as stream:
        rows = [json.loads(line) for line in stream if line.strip()]
    if len(rows) != manifest["feature_rows"] or len(
        {row["row_id"] for row in rows}
    ) != len(rows):
        raise ValueError("Risk dataset has missing or duplicated rows")
    owners, pairs = {}, set()
    for row in rows:
        split = row["split"]
        hashes = (row["original_sha256"], row["modified_sha256"])
        if (
            split not in SPLITS
            or split != manifest["template_splits"].get(row["template_id"])
            or row["label"] not in LABELS
            or hashes in pairs
            or any(owners.setdefault(item, split) != split for item in hashes)
            or row["features"]
            != extract_risk_features(row["events"], row["body_paragraph_count"]).values
        ):
            raise ValueError(f"Invalid observation or split overlap: {row['row_id']}")
        pairs.add(hashes)
    if any(
        {row["label"] for row in rows if row["split"] == split} != LABELS
        for split in SPLITS
    ):
        raise ValueError("Every split must contain both scenario labels")
    return manifest, rows


def _metrics(labels: list[int], predictions: list[bool], scores: list[float]) -> dict:
    from sklearn.metrics import (
        average_precision_score,
        balanced_accuracy_score,
        confusion_matrix,
        f1_score,
        precision_score,
        recall_score,
        roc_auc_score,
    )

    return {
        "balanced_accuracy": float(balanced_accuracy_score(labels, predictions)),
        "precision": float(precision_score(labels, predictions, zero_division=0)),
        "recall": float(recall_score(labels, predictions, zero_division=0)),
        "f1": float(f1_score(labels, predictions, zero_division=0)),
        "roc_auc": float(roc_auc_score(labels, scores)),
        "average_precision": float(average_precision_score(labels, scores)),
        "confusion_matrix": confusion_matrix(
            labels, predictions, labels=[0, 1]
        ).tolist(),
    }


def _predictions(
    rows: list[dict], model: AnomalyModel, scorer: RuleRiskScorer, review: float
) -> list[dict]:
    predictions = []
    anomaly = model.scores([feature_vector(row["features"]) for row in rows])
    for row, raw in zip(rows, anomaly, strict=True):
        rule = scorer.score(
            extract_risk_features(row["events"], row["body_paragraph_count"])
        )
        predictions.append(
            {
                "row_id": row["row_id"],
                "template_id": row["template_id"],
                "language": row["language"],
                "scenario": row["scenario"],
                "target": row["label"],
                "rule_score": rule["score"],
                "rule_flag": rule["score"] >= review,
                "anomaly_score": raw,
                "anomaly_flag": raw > model.threshold,
                **row["features"],
            }
        )
    return predictions


def _csv(path: Path, rows: list[dict], columns: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def run_risk_experiment(
    dataset: Path, policy_path: Path, anomaly_path: Path, output: Path
) -> Path:
    """Save measured reports and a pinned Isolation Forest artifact."""
    import joblib
    import psutil

    started = perf_counter()
    manifest, rows = load_risk_dataset(dataset)
    policy, config = read_json(policy_path), read_json(anomaly_path)
    scorer = RuleRiskScorer(policy)
    groups = {split: [row for row in rows if row["split"] == split] for split in SPLITS}
    train, validation = [
        [
            feature_vector(row["features"])
            for row in groups[split]
            if row["label"] == "normal"
        ]
        for split in ("train", "validation")
    ]
    model = fit_normal_reference(train, validation, config, manifest["model_seed"])
    validation_scores = model.scores(validation)
    predictions = _predictions(
        groups["test"], model, scorer, policy["review_threshold"]
    )
    labels = [int(row["target"] == "tampered") for row in predictions]
    metrics = {
        name: _metrics(
            labels,
            [row[f"{name}_flag"] for row in predictions],
            [row[f"{name}_score"] for row in predictions],
        )
        for name in ("rule", "anomaly")
    }
    errors = [
        row
        for row in predictions
        if (row["target"] == "tampered") != row["rule_flag"]
        or (row["target"] == "tampered") != row["anomaly_flag"]
    ]
    memory = psutil.Process().memory_info()
    with new_output(output) as stage:
        model_path = stage / "isolation_forest.joblib"
        joblib.dump(model.estimator, model_path, compress=3)
        metadata = {
            "model_version": model.model_version,
            "threshold": model.threshold,
            "feature_names": list(FEATURE_NAMES),
            "sklearn_version": version("scikit-learn"),
            "model_sha256": sha256(model_path),
            "config_sha256": sha256(anomaly_path),
            "dataset_sha256": manifest["features_sha256"],
            "seed": manifest["model_seed"],
        }
        write_json(stage / "anomaly_manifest.json", metadata)
        _csv(stage / "test_predictions.csv", predictions, list(predictions[0]))
        _csv(stage / "test_errors.csv", errors, list(predictions[0]))
        write_json(
            stage / "metrics.json",
            {
                "scope": "held_out_synthetic_authorization_workflows",
                "label_order": ["normal", "tampered"],
                "counts_by_split": {split: len(groups[split]) for split in SPLITS},
                "normal_train_count": len(train),
                "normal_validation_count": len(validation),
                "validation_normal_flag_rate": sum(
                    value > model.threshold for value in validation_scores
                )
                / len(validation),
                "test_support": dict(Counter(row["target"] for row in predictions)),
                "test_templates": sorted({row["template_id"] for row in predictions}),
                "rule_review_threshold": policy["review_threshold"],
                "anomaly_threshold": model.threshold,
                "rule_policy_sha256": sha256(policy_path),
                "dataset_sha256": manifest["features_sha256"],
                "test_metrics": metrics,
                "elapsed_seconds": perf_counter() - started,
                "process_rss_bytes": memory.rss,
                "peak_working_set_bytes": getattr(memory, "peak_wset", None),
                "environment": {
                    "python": platform.python_version(),
                    "scikit_learn": metadata["sklearn_version"],
                },
            },
        )
    return output / "metrics.json"
