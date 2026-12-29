"""Freeze synthetic experiment splits and record the artifacts used to evaluate them."""

from collections import Counter
from pathlib import Path

from .dataset_io import new_output, read_json, write_json
from .generator import sha256
from .risk_experiment import load_risk_dataset
from .semantic_experiment import load_corpus
from .templates import ID_PATTERN

SPLITS = ("train", "validation", "test")
SIDES = ("original", "modified")


def corpus_path(root: Path, relative: str) -> Path:
    """Resolve a portable corpus path within its declared root."""
    if not relative or any(
        part in {"", ".", ".."} or ":" in part or "\\" in part
        for part in relative.split("/")
    ):
        raise ValueError(f"Invalid corpus path: {relative}")
    base = root.resolve()
    path = (base / relative).resolve()
    if not path.is_relative_to(base) or not path.is_file():
        raise ValueError(f"Corpus path is missing or outside its root: {relative}")
    return path


def verify_pair(root: Path, row: dict) -> dict:
    """Bind input bytes to the same hashes stored in the authored ground truth."""
    truth = read_json(corpus_path(root, row["ground_truth"]))
    for side in SIDES:
        recorded = truth.get(f"{side}_sha256")
        if recorded is None:
            recorded = truth[side]["sha256"]
        if (
            recorded != row[f"{side}_sha256"]
            or sha256(corpus_path(root, row[side])) != row[f"{side}_sha256"]
        ):
            raise ValueError(f"Pair hash mismatch for {row[side]}")
    return truth


def freeze_splits(semantic: Path, anomaly: Path, output: Path) -> Path:
    """Keep the original held-out templates across both tasks and verify input bytes."""
    semantic_manifest, semantic_rows = load_corpus(semantic)
    anomaly_manifest, anomaly_rows = load_risk_dataset(anomaly)
    template_splits = semantic_manifest["template_splits"]
    if (
        anomaly_manifest["template_splits"] != template_splits
        or anomaly_manifest["source_corpus_sha256"]
        != semantic_manifest["corpus_sha256"]
    ):
        raise ValueError("Anomaly corpus must derive from the same semantic release")
    releases = {
        "semantic": (semantic, semantic_manifest, semantic_rows, "changes.jsonl"),
        "anomaly": (anomaly, anomaly_manifest, anomaly_rows, "features.jsonl"),
    }
    owners = {}
    keys = (
        "row_id",
        "template_id",
        "language",
        "label",
        "original",
        "modified",
        "original_sha256",
        "modified_sha256",
        "ground_truth",
    )
    with new_output(output) as stage:
        summary = {"schema_version": "1.0.0", "scope": "synthetic", "tasks": {}}
        for task, (root, parent, rows, index) in releases.items():
            grouped = {split: [] for split in SPLITS}
            for row in sorted(rows, key=lambda item: item["row_id"]):
                split = row["split"]
                truth = verify_pair(root, row)
                if any(
                    truth[key] != row[key]
                    for key in ("row_id", "template_id", "split", "label")
                ):
                    raise ValueError(f"Ground-truth identity mismatch: {row['row_id']}")
                for side in SIDES:
                    digest = row[f"{side}_sha256"]
                    if owners.setdefault(digest, split) != split:
                        raise ValueError(f"Cross-task split overlap: {row['row_id']}")
                grouped[split].append({key: row[key] for key in keys})
            detail = {
                "source_index": index,
                "source_index_sha256": sha256(root / index),
                "source_manifest_sha256": sha256(root / "manifest.json"),
                "source_version": parent["dataset_version"],
                "splits": {},
            }
            for split, items in grouped.items():
                name = f"{task}-{split}.json"
                write_json(
                    stage / name,
                    {"task": task, "split": split, "rows": items},
                )
                detail["splits"][split] = {
                    "path": name,
                    "sha256": sha256(stage / name),
                    "count": len(items),
                    "templates": sorted({row["template_id"] for row in items}),
                    "labels": dict(
                        sorted(Counter(row["label"] for row in items).items())
                    ),
                }
            summary["tasks"][task] = detail
        write_json(stage / "manifest.json", summary)
    return output / "manifest.json"


def experiment_record(
    run_id: str, task: str, release: Path, metrics: Path, model: Path, config: Path
) -> dict:
    """Summarize an existing experiment with verified metrics-to-corpus linkage."""
    if not ID_PATTERN.fullmatch(run_id) or task not in {"semantic", "anomaly"}:
        raise ValueError("Invalid experiment run or task ID")
    release_index = read_json(release)
    dataset = release_index["tasks"][task]
    measured = read_json(metrics)
    config_field = {
        "semantic": "model_config_sha256",
        "anomaly": "rule_policy_sha256",
    }[task]
    if (
        measured["dataset_sha256"] != dataset["source_index_sha256"]
        or measured["counts_by_split"]
        != {name: value["count"] for name, value in dataset["splits"].items()}
        or sorted(measured["test_templates"]) != dataset["splits"]["test"]["templates"]
        or measured[config_field] != sha256(config)
    ):
        raise ValueError("Existing metrics do not match the selected release or config")
    return {
        "schema_version": "1.0.0",
        "run_id": run_id,
        "task": task,
        "scope": measured["scope"],
        "environment": measured["environment"],
        "counts_by_split": measured["counts_by_split"],
        "dataset_index_sha256": dataset["source_index_sha256"],
        "release_manifest_sha256": sha256(release),
        "metrics_sha256": sha256(metrics),
        "model_sha256": sha256(model),
        "config_sha256": sha256(config),
        "test_metrics": measured["test_metrics"],
    }
