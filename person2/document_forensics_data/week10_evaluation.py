"""Re-run the pinned synthetic evaluations without altering held-out membership."""

import csv
from pathlib import Path

from .dataset_io import new_output, read_json, write_json
from .generator import sha256
from .risk_experiment import run_risk_experiment
from .semantic_experiment import run_experiment
from .week09_release import SPLITS, corpus_path


def frozen_split(release: Path, task: str, split: str) -> dict:
    """Read a split only after validating it against the release digest."""
    entry = read_json(release)["tasks"][task]["splits"][split]
    path = corpus_path(release.parent, entry["path"])
    if sha256(path) != entry["sha256"]:
        raise ValueError(f"Frozen split hash differs: {task}/{split}")
    return read_json(path)


def _verify_metrics(
    release: Path, task: str, directory: Path, metrics: dict, label: str
) -> None:
    """Confirm the generated predictions cover every frozen test case once."""
    locked = {
        row["row_id"]: (row["template_id"], row["label"])
        for row in frozen_split(release, task, "test")["rows"]
    }
    with (directory / "test_predictions.csv").open(
        encoding="utf-8", newline=""
    ) as stream:
        rows = list(csv.DictReader(stream))
    if (
        len(rows) != len(locked)
        or {row["row_id"]: (row["template_id"], row[label]) for row in rows} != locked
    ):
        raise ValueError(
            f"Benchmark predictions differ from the existing holdout: {task}"
        )
    entry = read_json(release)["tasks"][task]
    if (
        metrics["dataset_sha256"] != entry["source_index_sha256"]
        or metrics["counts_by_split"]
        != {split: len(frozen_split(release, task, split)["rows"]) for split in SPLITS}
        or metrics["test_templates"] != entry["splits"]["test"]["templates"]
    ):
        raise ValueError(f"Benchmark metrics do not match the frozen release: {task}")


def run_evaluation(
    release: Path,
    semantic: Path,
    anomaly: Path,
    semantic_config: Path,
    model_dir: Path,
    policy: Path,
    anomaly_config: Path,
    output: Path,
) -> Path:
    """Measure both established models and export separate synthetic result tables."""
    release_index = read_json(release)
    for task, dataset in (("semantic", semantic), ("anomaly", anomaly)):
        source = release_index["tasks"][task]
        if (
            sha256(dataset / "manifest.json") != source["source_manifest_sha256"]
            or sha256(corpus_path(dataset, source["source_index"]))
            != source["source_index_sha256"]
        ):
            raise ValueError(f"Source dataset differs from the frozen release: {task}")
    with new_output(output) as stage:
        semantic_path = run_experiment(
            semantic, semantic_config, model_dir, stage / "semantic", "cpu"
        )
        anomaly_path = run_risk_experiment(
            anomaly, policy, anomaly_config, stage / "anomaly"
        )
        table = []
        for task, path, label in (
            ("semantic", semantic_path, "true_label"),
            ("anomaly", anomaly_path, "target"),
        ):
            metrics = read_json(path)
            _verify_metrics(release, task, path.parent, metrics, label)
            for method, scores in metrics["test_metrics"].items():
                table.append(
                    {
                        "scope": metrics["scope"],
                        "task": task,
                        "method": method,
                        "support": metrics["counts_by_split"]["test"],
                        **{
                            name: scores.get(name)
                            for name in (
                                "macro_precision",
                                "macro_recall",
                                "macro_f1",
                                "precision",
                                "recall",
                                "f1",
                                "balanced_accuracy",
                                "roc_auc",
                                "average_precision",
                            )
                        },
                    }
                )
        with (stage / "summary.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(table[0]))
            writer.writeheader()
            writer.writerows(table)
        write_json(
            stage / "summary.json",
            {
                "release_manifest_sha256": sha256(release),
                "synthetic": table,
                "manual": {
                    "metrics": None,
                    "status": "reported_separately_in_manual_audit",
                },
                "shared_exact_diff": {
                    "metrics": None,
                    "status": "awaiting_comparator_outputs",
                },
                "shared_visual_localization": {
                    "iou": None,
                    "status": "awaiting_renderer_outputs",
                },
            },
        )
    return output / "summary.json"
