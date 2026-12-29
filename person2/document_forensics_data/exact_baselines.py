"""Measure bounded text and structural baselines against authored fixture truth."""

import csv
from pathlib import Path
from zipfile import ZipFile

from .dataset_io import new_output, read_json, write_json
from .docx_io import open_docx
from .generator import sha256
from .string_baseline import compare_text


def binary_metrics(observations: list[dict]) -> dict:
    """Compute counts and nullable ratios where a denominator is absent."""
    tp = sum(row["expected"] and row["predicted"] for row in observations)
    fp = sum(not row["expected"] and row["predicted"] for row in observations)
    fn = sum(row["expected"] and not row["predicted"] for row in observations)
    tn = len(observations) - tp - fp - fn
    return {
        "observations": len(observations),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
        "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None,
    }


def _pair_files(dataset: Path, row: dict) -> tuple[Path, Path]:
    files = tuple((dataset / row[side]).resolve() for side in ("original", "modified"))
    for path, side in zip(files, ("original", "modified"), strict=True):
        if (
            not path.is_relative_to(dataset.resolve())
            or sha256(path) != row[f"{side}_sha256"]
        ):
            raise ValueError(f"Invalid file path or SHA-256: {row['pair_id']} ({side})")
    return files


def _text_samples(dataset: Path, rows: list[dict]) -> list[dict]:
    samples = []
    for row in rows:
        original, modified = _pair_files(dataset, row)
        truth = read_json(dataset / row["ground_truth"])
        expected = {
            change["location"]["body_paragraph_index"]
            for change in truth["changes"]
            if change["change_type"].startswith("text_")
        }
        before = [paragraph.text for paragraph in open_docx(original).paragraphs]
        after = [paragraph.text for paragraph in open_docx(modified).paragraphs]
        if len(before) != len(after) or not expected <= set(range(len(before))):
            raise ValueError(
                f"Corpus does not have paired paragraph positions: {row['pair_id']}"
            )
        for index, (a, b) in enumerate(zip(before, after, strict=True)):
            samples.append(
                {
                    "pair_id": row["pair_id"],
                    "body_paragraph_index": index,
                    "expected": index in expected,
                    "predicted": bool(compare_text(a, b)),
                }
            )
    return samples


def _inventory_samples(
    structural: Path, fixtures: list[dict], week03: Path, controls: list[dict]
) -> list[dict]:
    samples = []
    for dataset, rows, expected in (
        (structural, fixtures, True),
        (week03, controls, False),
    ):
        for row in rows:
            original, modified = _pair_files(dataset, row)
            with ZipFile(original) as before, ZipFile(modified) as after:
                predicted = set(before.namelist()) != set(after.namelist())
            samples.append(
                {
                    "pair_id": row["pair_id"],
                    "expected": expected,
                    "predicted": predicted,
                }
            )
    return samples


def run_baselines(week03: Path, structural: Path, output: Path) -> Path:
    """Save per-observation CSV and actual JSON precision/recall for both baselines."""
    w3_index, w4_index = week03 / "manifest.json", structural / "manifest.json"
    w3, w4 = read_json(w3_index), read_json(w4_index)
    if (
        w3["purpose"] != "week03_exact_diff_regression"
        or w4["purpose"] != "week04_structural_regression"
    ):
        raise ValueError(
            "Use the Week 3 exact-diff corpus and Week 4 structural corpus"
        )
    controls = [
        row for row in w3["pairs"] if row["original_sha256"] == row["modified_sha256"]
    ]
    if not controls:
        raise ValueError(
            "The structural baseline requires byte-identical negative controls"
        )
    results = {
        "body_paragraph_text": _text_samples(week03, w3["pairs"]),
        "structural_pair_membership": _inventory_samples(
            structural, w4["pairs"], week03, controls
        ),
    }
    with new_output(output) as stage:
        for name, samples in results.items():
            with (stage / f"{name}.csv").open(
                "w", encoding="utf-8", newline=""
            ) as stream:
                writer = csv.DictWriter(stream, fieldnames=list(samples[0]))
                writer.writeheader()
                writer.writerows(samples)
        write_json(
            stage / "metrics.json",
            {
                "scope": "independent_baselines",
                "week03_manifest_sha256": sha256(w3_index),
                "week04_manifest_sha256": sha256(w4_index),
                "definitions": {
                    "body_paragraph_text": "Detect any text change in a pre-aligned body paragraph using the Week 3 exact string baseline.",
                    "structural_pair_membership": "Predict structural change if the sets of OPC parts differ, evaluated on 20 structural positives and byte-identical controls.",
                },
                "scores": {
                    name: binary_metrics(samples) for name, samples in results.items()
                },
            },
        )
    return output / "metrics.json"
