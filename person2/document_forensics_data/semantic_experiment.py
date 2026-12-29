"""Train and evaluate a grouped semantic-impact benchmark with real embeddings."""

import csv
import json
import platform
from collections import Counter
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

from .dataset_io import new_output, read_json, write_json
from .generator import sha256
from .semantic_dataset import LABELS, SPLITS
from .semantic_embeddings import MiniLMEncoder
from .semantic_features import FEATURES, SemanticInput, extract_features


def load_corpus(dataset: Path) -> tuple[dict, list[dict]]:
    """Verify provenance, split assignment and cross-split overlap before evaluation."""
    manifest = read_json(dataset / "manifest.json")
    path = dataset / "changes.jsonl"
    if sha256(path) != manifest["corpus_sha256"]:
        raise ValueError("Semantic corpus hash differs from its manifest")
    with path.open(encoding="utf-8") as stream:
        rows = [json.loads(line) for line in stream if line.strip()]
    if len(rows) != manifest["row_count"] or len(
        {row["row_id"] for row in rows}
    ) != len(rows):
        raise ValueError("Semantic rows are missing or duplicated")
    owners: dict[tuple, str] = {}
    for row in rows:
        split = row["split"]
        if split not in SPLITS or split != manifest["template_splits"].get(
            row["template_id"]
        ):
            raise ValueError(f"Unexpected template split: {row['row_id']}")
        if row["label"] not in LABELS:
            raise ValueError(f"Unsupported semantic label: {row['row_id']}")
        for item in (
            ("intent", row["intent_id"]),
            ("document_sha256", row["original_sha256"]),
            ("document_sha256", row["modified_sha256"]),
            ("clause", row["before_clause"], row["after_clause"]),
            ("paragraph", row["before_paragraph"], row["after_paragraph"]),
        ):
            if owners.setdefault(item, split) != split:
                raise ValueError(f"Found cross-split overlap at {row['row_id']}")
    for split in SPLITS:
        if {row["label"] for row in rows if row["split"] == split} != set(LABELS):
            raise ValueError(f"Missing an impact class in {split}")
    return manifest, rows


def threshold_predict(score: float, high_max: float, low_min: float) -> str:
    """Classify from cosine thresholds calibrated on the validation set."""
    return "HIGH" if score <= high_max else "LOW" if score >= low_min else "MEDIUM"


def _calibrate(similarities, labels, grid_size: int) -> tuple[float, float, float]:
    import numpy as np
    from sklearn.metrics import f1_score

    if grid_size < 3:
        raise ValueError("Threshold grid must have at least three points")
    values = np.unique(np.quantile(similarities, np.linspace(0, 1, grid_size)))
    if len(values) < 2:
        raise ValueError("Cannot calibrate two thresholds from invariant similarities")
    best = (-1.0, 0.0, 0.0)
    for i, high_max in enumerate(values[:-1]):
        for low_min in values[i + 1 :]:
            predicted = [
                threshold_predict(item, high_max, low_min) for item in similarities
            ]
            score = f1_score(
                labels, predicted, labels=LABELS, average="macro", zero_division=0
            )
            if score > best[0]:
                best = (float(score), float(high_max), float(low_min))
    return best


def _fit_classifier(
    x_train, y_train, x_validation, y_validation, candidates: list[float], seed: int
):
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import f1_score
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    best_model, best_score, best_strength = None, -1.0, None
    for strength in sorted(set(candidates)):
        if strength <= 0:
            raise ValueError("Regularization candidates must be positive")
        pipeline = make_pipeline(
            StandardScaler(),
            LogisticRegression(C=strength, max_iter=500, random_state=seed),
        )
        pipeline.fit(x_train, y_train)
        predicted = pipeline.predict(x_validation)
        score = f1_score(
            y_validation, predicted, labels=LABELS, average="macro", zero_division=0
        )
        if score > best_score:
            best_model, best_score, best_strength = pipeline, float(score), strength
    if best_model is None:
        raise ValueError("At least one classifier candidate is required")
    return best_model, best_score, best_strength


def _score(labels, predictions) -> dict:
    from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

    values = classification_report(
        labels, predictions, labels=LABELS, output_dict=True, zero_division=0
    )
    return {
        "accuracy": float(accuracy_score(labels, predictions)),
        "macro_precision": values["macro avg"]["precision"],
        "macro_recall": values["macro avg"]["recall"],
        "macro_f1": values["macro avg"]["f1-score"],
        "by_label": {label: values[label] for label in LABELS},
        "confusion_matrix": confusion_matrix(
            labels, predictions, labels=LABELS
        ).tolist(),
        "high_predicted_low": sum(
            bool(a == "HIGH" and b == "LOW")
            for a, b in zip(labels, predictions, strict=True)
        ),
        "low_predicted_high": sum(
            bool(a == "LOW" and b == "HIGH")
            for a, b in zip(labels, predictions, strict=True)
        ),
    }


def _csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def run_experiment(
    dataset: Path, config_path: Path, model_dir: Path, output: Path, device: str
) -> Path:
    """Tune on validation only, then export held-out predictions and exact model parameters."""
    import numpy as np
    import psutil

    started = perf_counter()
    config = read_json(config_path)
    manifest, rows = load_corpus(dataset)
    encoder = MiniLMEncoder(config, model_dir, device)
    embedding_started = perf_counter()
    raw, unique_texts = extract_features(
        [SemanticInput.from_row(row) for row in rows], encoder
    )
    embedding_seconds = perf_counter() - embedding_started
    features = np.asarray(raw)
    labels = np.asarray([row["label"] for row in rows])
    parts = {
        split: np.asarray(
            [index for index, row in enumerate(rows) if row["split"] == split]
        )
        for split in SPLITS
    }
    train, validation, test = (parts[split] for split in SPLITS)
    grid_size = int(config["threshold_grid_size"])
    baseline_val, high_max, low_min = _calibrate(
        features[validation, 0], labels[validation], grid_size
    )
    model, classifier_val, strength = _fit_classifier(
        features[train],
        labels[train],
        features[validation],
        labels[validation],
        config["regularization_candidates"],
        manifest["seed"],
    )
    baseline = [
        threshold_predict(score, high_max, low_min) for score in features[test, 0]
    ]
    classifier = model.predict(features[test]).tolist()
    performance = {
        "cosine_threshold": _score(labels[test], baseline),
        "context_logistic": _score(labels[test], classifier),
    }
    predictions = [
        {
            "row_id": rows[index]["row_id"],
            "intent_id": rows[index]["intent_id"],
            "template_id": rows[index]["template_id"],
            "language": rows[index]["language"],
            "view": rows[index]["view"],
            "true_label": rows[index]["label"],
            "cosine_threshold": baseline[position],
            "context_logistic": classifier[position],
            **dict(zip(FEATURES, raw[index], strict=True)),
            "before": rows[index]["before_clause"],
            "after": rows[index]["after_clause"],
            "label_reason": rows[index]["label_reason"],
        }
        for position, index in enumerate(test)
    ]
    errors = [
        row
        for row in predictions
        if row["true_label"] != row["cosine_threshold"]
        or row["true_label"] != row["context_logistic"]
    ]
    sc, lr = model.steps[0][1], model.steps[1][1]
    encoder_info = {
        "id": config["model_id"],
        "revision": config["revision"],
        "assets": config["sha256"],
    }
    model_spec = {
        "schema_version": "1.0.0",
        "feature_names": list(FEATURES),
        "encoder": encoder_info,
        "max_tokens": config["max_tokens"],
        "method": "context_logistic",
        "classes": lr.classes_.tolist(),
        "scaler_mean": sc.mean_.tolist(),
        "scaler_scale": sc.scale_.tolist(),
        "coefficients": lr.coef_.tolist(),
        "intercept": lr.intercept_.tolist(),
    }
    memory = psutil.Process().memory_info()
    peak = getattr(memory, "peak_wset", None)
    with new_output(output) as stage:
        write_json(stage / "classifier.json", model_spec)
        _csv(stage / "test_predictions.csv", predictions, list(predictions[0]))
        _csv(stage / "test_errors.csv", errors, list(predictions[0]))
        write_json(
            stage / "metrics.json",
            {
                "scope": "held_out_synthetic_templates",
                "label_order": list(LABELS),
                "seed": manifest["seed"],
                "dataset_sha256": manifest["corpus_sha256"],
                "model_config_sha256": sha256(config_path),
                "counts_by_split": {split: len(parts[split]) for split in SPLITS},
                "test_support_by_language": dict(
                    Counter(row["language"] for row in predictions)
                ),
                "test_templates": sorted({row["template_id"] for row in predictions}),
                "validation_selection": {
                    "baseline_macro_f1": baseline_val,
                    "high_max": high_max,
                    "low_min": low_min,
                    "classifier_macro_f1": classifier_val,
                    "logistic_c": strength,
                },
                "test_metrics": performance,
                "encoder": encoder_info,
                "requested_device": device,
                "providers": encoder.providers,
                "unique_encoded_texts": unique_texts,
                "elapsed_embedding_seconds": embedding_seconds,
                "elapsed_total_seconds": perf_counter() - started,
                "process_rss_bytes": memory.rss,
                "process_peak_working_set_bytes": peak,
                "environment": {
                    "python": platform.python_version(),
                    "system": platform.system(),
                    **{
                        name: version(name)
                        for name in (
                            "onnxruntime",
                            "numpy",
                            "scikit-learn",
                            "tokenizers",
                        )
                    },
                },
            },
        )
    return output / "metrics.json"
