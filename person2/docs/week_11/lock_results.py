"""Recompute the main report metrics from the frozen prediction rows."""

import csv
import json
import math
from pathlib import Path

from sklearn.metrics import (
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

from document_forensics_data.generator import sha256

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = Path(__file__).resolve().parent


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def read_rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def main() -> None:
    week = ROOT / "docs/week_10"
    release = ROOT / "data/week_09/release/manifest.json"
    sources = [
        release,
        week / "summary.csv",
        week / "profile.json",
        week / "manual-audit.json",
    ]
    summary = {
        (row["task"], row["method"]): row for row in read_rows(week / "summary.csv")
    }
    results = []
    for task in ("semantic", "anomaly"):
        score_path, prediction_path = (
            week / task / "metrics.json",
            week / task / "test_predictions.csv",
        )
        locked = load(release)["tasks"][task]["splits"]["test"]
        split = release.parent / locked["path"]
        sources.extend((score_path, prediction_path, split))
        if sha256(split) != locked["sha256"]:
            raise ValueError(f"Split digest mismatch: {task}")
        prediction_rows = read_rows(prediction_path)
        semantic = task == "semantic"
        target = "true_label" if semantic else "target"
        membership = {
            row["row_id"]: (row["template_id"], row["label"])
            for row in load(split)["rows"]
        }
        if (
            len(prediction_rows) != len(membership)
            or {
                row["row_id"]: (row["template_id"], row[target])
                for row in prediction_rows
            }
            != membership
        ):
            raise ValueError(f"Prediction membership mismatch: {task}")
        measured = load(score_path)
        actual = [
            row[target] if semantic else int(row[target] == "tampered")
            for row in prediction_rows
        ]
        average = "macro" if semantic else "binary"
        keys = (
            ("macro_precision", "macro_recall", "macro_f1")
            if semantic
            else ("precision", "recall", "f1")
        )
        for method, recorded in measured["test_metrics"].items():
            predicted = [
                row[method] if semantic else int(row[f"{method}_flag"] == "True")
                for row in prediction_rows
            ]
            scalars = {
                key: fn(actual, predicted, average=average, zero_division=0)
                for key, fn in zip(
                    keys, (precision_score, recall_score, f1_score), strict=True
                )
            }
            if not semantic:
                scalars["roc_auc"] = roc_auc_score(
                    actual, [float(row[f"{method}_score"]) for row in prediction_rows]
                )
                scalars["balanced_accuracy"] = balanced_accuracy_score(
                    actual, predicted
                )
            labels = measured["label_order"] if semantic else [0, 1]
            table = confusion_matrix(actual, predicted, labels=labels).tolist()
            if table != recorded["confusion_matrix"] or any(
                not math.isclose(value, recorded[key], abs_tol=1e-12)
                or not math.isclose(
                    value, float(summary[task, method][key]), abs_tol=1e-12
                )
                for key, value in scalars.items()
            ):
                raise ValueError(f"Metric mismatch: {task}/{method}")
            results.append(
                {
                    "task": task,
                    "method": method,
                    "scope": measured["scope"],
                    "support": len(actual),
                    "confusion_matrix": table,
                    "label_order": measured["label_order"],
                    **scalars,
                }
            )
    manual = load(week / "manual-audit.json")
    profile = load(week / "profile.json")
    payload = {
        "scope": "person2_frozen_docx_evidence",
        "metrics": results,
        "manual": manual,
        "performance_source": "docs/week_10/profile.json",
        "performance": {"semantic": profile["semantic"], "risk": profile["risk"]},
        "unmeasured_shared_metrics": [
            "exact_diff_precision_recall_f1",
            "visual_iou",
            "full_pipeline_latency",
        ],
        "source_sha256": {
            path.relative_to(ROOT).as_posix(): sha256(path) for path in sources
        },
    }
    (OUTPUT / "RESULTS_LOCK.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    lines = [
        "# Bảng số liệu thực nghiệm đã đối chiếu",
        "",
        "| Phương pháp | Mẫu test | Precision | Recall | F1 | ROC-AUC |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    labels = {
        "cosine_threshold": "Cosine threshold (macro)",
        "context_logistic": "Contextual logistic (macro)",
        "rule": "Weighted risk rules",
        "anomaly": "Isolation Forest",
    }
    for row in results:
        values = [
            row.get(f"macro_{key}", row.get(key))
            for key in ("precision", "recall", "f1")
        ]
        auc = f"{row['roc_auc']:.3f}" if "roc_auc" in row else "—"
        lines.append(
            f"| {labels[row['method']]} | {row['support']} | "
            + " | ".join(f"{value:.3f}" for value in values)
            + f" | {auc} |"
        )
    lines.extend(
        [
            "",
            "Các tập kiểm thử là dữ liệu tổng hợp theo template. Bộ manual có 0 cặp và chưa có chỉ số đánh giá.",
            "",
            "[Nguồn CSV Tuần 10](../week_10/summary.csv) · [Khóa kết quả JSON](RESULTS_LOCK.json)",
            "",
        ]
    )
    (OUTPUT / "REPORT_TABLES.md").write_text("\n".join(lines), encoding="utf-8")
    print("Four methods and prediction membership verified against the frozen release.")


if __name__ == "__main__":
    main()
