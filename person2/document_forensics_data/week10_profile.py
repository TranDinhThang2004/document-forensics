"""Measure inference stages in isolated processes with fixed held-out workloads."""

import platform
import statistics
import subprocess
import sys
from collections.abc import Callable
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

from .anomaly_model import AnomalyModel, feature_vector
from .dataset_io import new_output, read_json, write_json
from .generator import sha256
from .risk_experiment import load_risk_dataset
from .risk_scoring import RuleRiskScorer
from .risk_service import RiskService
from .semantic_experiment import load_corpus
from .semantic_features import SemanticInput
from .semantic_service import SemanticImpactService
from .week10_evaluation import frozen_split

BATCHES = (1, 8, 24, 48)
REPEATS = 3


def _resource_sample() -> dict:
    import psutil

    memory = psutil.Process().memory_info()
    return {
        "rss_bytes": memory.rss,
        "peak_working_set_bytes": getattr(memory, "peak_wset", None),
    }


def _time_calls[T](call: Callable[[], list[T]]) -> tuple[dict, list[T]]:
    call()
    times = []
    result = []
    for _ in range(REPEATS):
        start = perf_counter()
        result = call()
        times.append(perf_counter() - start)
    return {
        "seconds": times,
        "median_seconds": statistics.median(times),
        **_resource_sample(),
    }, result


def _semantic(args: dict) -> dict:
    before_init = perf_counter()
    service = SemanticImpactService.load(
        Path(args["config"]),
        Path(args["model_dir"]),
        Path(args["model"]),
        "cpu",
    )
    init_seconds = perf_counter() - before_init
    if service.encoder is None:
        raise ValueError("Performance profile requires the real encoder and classifier")
    service.encoder.batch_size = args["batch"]
    manifest, rows = load_corpus(Path(args["dataset"]))
    rows = [row for row in rows if row["split"] == "test"]
    expected = frozen_split(Path(args["release"]), "semantic", "test")["rows"]
    if manifest["corpus_sha256"] != args["source_sha256"] or {
        row["row_id"] for row in rows
    } != {row["row_id"] for row in expected}:
        raise ValueError("Wrong semantic profile workload")
    events = [{"id": row["row_id"], "type": row["change_type"]} for row in rows]
    contexts = {row["row_id"]: SemanticInput.from_row(row) for row in rows}
    measurement, results = _time_calls(lambda: service.score(events, contexts))
    if any(item["status"] != "scored" for item in results):
        raise ValueError("Some semantic events could not be scored")
    return {
        "cases": len(rows),
        "encoder_batch_size": args["batch"],
        "initialization_seconds": init_seconds,
        "providers": service.encoder.providers,
        **measurement,
        "predictions": results,
    }


def _risk(args: dict) -> dict:
    manifest, rows = load_risk_dataset(Path(args["dataset"]))
    rows = [row for row in rows if row["split"] == "test"]
    frozen = frozen_split(Path(args["release"]), "anomaly", "test")["rows"]
    if manifest["features_sha256"] != args["source_sha256"] or {
        row["row_id"] for row in rows
    } != {row["row_id"] for row in frozen}:
        raise ValueError("Wrong anomaly profile workload")
    scorer = RuleRiskScorer(read_json(Path(args["policy"])))
    anomaly = AnomalyModel.load(Path(args["model"]), Path(args["model_manifest"]))
    rule, with_anomaly = RiskService(scorer), RiskService(scorer, anomaly)

    def assess(service: RiskService) -> list[dict]:
        return [
            service.assess(row["events"], row["body_paragraph_count"]) for row in rows
        ]

    result = {"cases": len(rows)}
    for name, service in (
        ("rules", rule),
        ("rules_with_isolation_forest", with_anomaly),
    ):
        measurement, outputs = _time_calls(lambda: assess(service))
        if any(item["status"] != "scored" for item in outputs):
            raise ValueError(f"Risk stage failed: {name}")
        if service.anomaly and any(
            item["anomaly"]["status"] != "scored" for item in outputs
        ):
            raise ValueError("Isolation Forest stage failed")
        result[name] = measurement
    vectors = [feature_vector(row["features"]) for row in rows]
    bulk, scores = _time_calls(lambda: anomaly.scores(vectors))
    single = [item["anomaly"]["score"] for item in outputs]
    result["isolation_forest_batch_only"] = {
        **bulk,
        "max_absolute_delta_vs_service": max(
            abs(first - second) for first, second in zip(single, scores, strict=True)
        ),
    }
    return result


def profile(
    release: Path,
    semantic: Path,
    config: Path,
    model_dir: Path,
    classifier: Path,
    anomaly: Path,
    policy: Path,
    model: Path,
    model_manifest: Path,
    output: Path,
) -> Path:
    """Compare encoder batch sizes using the same input rows and risk service timings."""
    reference = read_json(release)["tasks"]
    with new_output(output) as stage:

        def measure(name: str, task: str, dataset: Path, **options) -> dict:
            request = stage / f"{name}-input.json"
            response = stage / f"{name}.json"
            write_json(
                request,
                {
                    "task": task,
                    "dataset": str(dataset),
                    "release": str(release),
                    "source_sha256": reference[task]["source_index_sha256"],
                    **{
                        key: str(value) if isinstance(value, Path) else value
                        for key, value in options.items()
                    },
                },
            )
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "document_forensics_data.week10_profile",
                    str(request),
                    str(response),
                ],
                check=True,
            )
            request.unlink()
            return read_json(response)

        default_batch = int(read_json(config)["batch_size"])
        results = [
            measure(
                f"semantic-{batch}",
                "semantic",
                semantic,
                batch=batch,
                config=config,
                model_dir=model_dir,
                model=classifier,
            )
            for batch in sorted({*BATCHES, default_batch})
        ]
        baseline = next(
            row["predictions"]
            for row in results
            if row["encoder_batch_size"] == default_batch
        )
        for row in results:
            predictions = row.pop("predictions")
            row["label_changes_vs_default"] = sum(
                item["label"] != expected["label"]
                for item, expected in zip(predictions, baseline, strict=True)
            )
            row["max_cosine_delta_vs_default"] = max(
                abs(item[key] - expected[key])
                for item, expected in zip(predictions, baseline, strict=True)
                for key in ("similarity", "context_similarity")
            )
        risk = measure(
            "risk",
            "anomaly",
            anomaly,
            policy=policy,
            model=model,
            model_manifest=model_manifest,
        )
        write_json(
            stage / "profile.json",
            {
                "scope": "local_frozen_synthetic_inference",
                "release_manifest_sha256": sha256(release),
                "median_repeats": REPEATS,
                "semantic_config_sha256": sha256(config),
                "classifier_sha256": sha256(classifier),
                "risk_policy_sha256": sha256(policy),
                "isolation_forest_sha256": sha256(model),
                "environment": {
                    "system": platform.system(),
                    "machine": platform.machine(),
                    "python": platform.python_version(),
                    **{
                        package: version(package)
                        for package in ("onnxruntime", "scikit-learn", "psutil")
                    },
                },
                "semantic": results,
                "risk": risk,
            },
        )
    return output / "profile.json"


if __name__ == "__main__":
    request_path, response_path = map(Path, sys.argv[1:])
    request_payload = read_json(request_path)
    worker = {"semantic": _semantic, "anomaly": _risk}[request_payload["task"]]
    write_json(response_path, worker(request_payload))
