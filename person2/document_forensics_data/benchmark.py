"""Run a configurable generator workload and save both timings and a pair manifest."""

import json
import platform
from collections import Counter
from importlib.metadata import version
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from .generator import EditSpec, Operation, generate_pair, sha256


def _read_workload(path: Path) -> tuple[str, str, list[EditSpec]]:
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
        template_id, source_id = config["template_id"], config["source_id"]
        cases = [
            EditSpec(Operation(case["operation"]), case["anchor"], case.get("text", ""))
            for case in config["cases"]
        ]
        if not cases or not all(
            isinstance(value, str) for value in (template_id, source_id)
        ):
            raise ValueError(
                "workload must provide template_id, source_id and non-empty cases"
            )
        for case in cases:
            if not isinstance(case.anchor, str) or not isinstance(case.text, str):
                raise ValueError("anchor and text must be strings")
            case.validate()
    except (KeyError, TypeError, AttributeError, ValueError) as exc:
        raise ValueError(f"Invalid benchmark workload: {exc}") from exc
    return template_id, source_id, cases


def _write_json(path: Path, payload: dict) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def run_benchmark(
    source: Path, workload: Path, output: Path, *, repeat: int, seed: int
) -> Path:
    """Measure end-to-end pair generation, including re-open validation and hashing."""
    if repeat < 1:
        raise ValueError("Benchmark repeat count must be positive")
    template_id, source_id, cases = _read_workload(workload)
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(output)
    with TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp) / "run"
        stage.mkdir()
        rows = []
        samples = []
        source_hash = sha256(source)
        for repetition in range(repeat):
            for case_index, spec in enumerate(cases):
                pair_id = f"pair-{len(rows) + 1:04d}"
                pair_seed = seed + repetition
                started = perf_counter()
                truth_path = generate_pair(
                    source,
                    stage / "pairs" / pair_id,
                    spec,
                    template_id=template_id,
                    source_id=source_id,
                    seed=pair_seed,
                )
                samples.append(
                    {
                        "pair_id": pair_id,
                        "elapsed_ms": (perf_counter() - started) * 1000,
                    }
                )
                record = json.loads(truth_path.read_text(encoding="utf-8"))
                if record["original"]["sha256"] != source_hash:
                    raise ValueError("Benchmark source changed during the run")
                rows.append(
                    {
                        "pair_id": pair_id,
                        "case_index": case_index,
                        "seed": pair_seed,
                        "change_type": spec.operation.value,
                        "ground_truth": truth_path.relative_to(stage).as_posix(),
                        "original_sha256": source_hash,
                        "modified_sha256": record["modified"]["sha256"],
                    }
                )
        hashes = {row["modified_sha256"] for row in rows}
        _write_json(
            stage / "manifest.json",
            {
                "schema_version": "0.1.0",
                "purpose": "generator_runtime_benchmark",
                "template_id": template_id,
                "source_id": source_id,
                "workload_sha256": sha256(workload),
                "pair_count": len(rows),
                "unique_modified_document_count": len(hashes),
                "repeated_modified_document_count": len(rows) - len(hashes),
                "counts_by_change_type": dict(
                    Counter(row["change_type"] for row in rows)
                ),
                "pairs": rows,
            },
        )
        elapsed = [sample["elapsed_ms"] for sample in samples]
        _write_json(
            stage / "benchmark.json",
            {
                "python": platform.python_version(),
                "system": platform.system(),
                "machine": platform.machine(),
                "python_docx": version("python-docx"),
                "repeat": repeat,
                "initial_seed": seed,
                "timed_samples": len(samples),
                "min_ms": min(elapsed),
                "median_ms": median(elapsed),
                "max_ms": max(elapsed),
                "total_ms": sum(elapsed),
                "samples": samples,
            },
        )
        stage.rename(output)
    return output / "benchmark.json"
