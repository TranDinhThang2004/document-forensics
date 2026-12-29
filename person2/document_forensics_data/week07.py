"""Generate risk evidence, run the benchmark and produce local preview outputs."""

import argparse
import logging
from pathlib import Path

from .anomaly_model import AnomalyModel
from .dataset_io import read_json, write_json
from .docx_io import open_docx
from .generator import sha256
from .risk_dataset import build_risk_dataset
from .risk_experiment import run_risk_experiment
from .risk_scoring import RuleRiskScorer
from .risk_service import RiskService

LOGGER = logging.getLogger(__name__)


def _preview(args: argparse.Namespace) -> Path:
    model = AnomalyModel.load(args.model, args.model_manifest)
    service = RiskService(RuleRiskScorer(read_json(args.policy)), model)
    index = read_json(args.fixture_root / "index.json")
    results = []
    for case in index["fixtures"]:
        result = read_json(args.fixture_root / case["url"])
        if result["source"] != "fixture":
            raise ValueError("Risk preview accepts authored DOCX fixtures")
        source = (
            args.multipage
            if result["analysis_id"] == "appendix-page"
            else args.documents
        )
        hashes, documents = {}, {}
        for side in ("original", "modified"):
            name = result["documents"][side]["name"]
            if Path(name).name != name:
                raise ValueError("Fixture document name must be portable")
            path = source / name
            documents[side], hashes[side] = path, sha256(path)
            if hashes[side] != result["documents"][side]["sha256"]:
                raise ValueError(
                    "Risk preview DOCX does not match published fixture digest"
                )
        risk = service.assess(
            result["changes"], len(open_docx(documents["original"]).paragraphs)
        )
        results.append(
            {
                "analysis_id": result["analysis_id"],
                "document_sha256": hashes,
                "risk": risk,
            }
        )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.output.exists():
        raise FileExistsError(args.output)
    write_json(args.output, {"source": "week07_local_inference", "results": results})
    return args.output


def main() -> int:
    """Execute the requested reproducible Week 7 step."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    arguments = {
        "dataset": ("config", "semantic-dataset", "output"),
        "experiment": ("dataset", "policy", "anomaly", "output"),
        "preview": (
            "fixture-root",
            "documents",
            "multipage",
            "policy",
            "model",
            "model-manifest",
            "output",
        ),
    }
    for command, fields in arguments.items():
        child = commands.add_parser(command)
        for name in fields:
            child.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        if args.command == "dataset":
            print(build_risk_dataset(args.config, args.semantic_dataset, args.output))
        elif args.command == "experiment":
            print(
                run_risk_experiment(
                    args.dataset, args.policy, args.anomaly, args.output
                )
            )
        else:
            print(_preview(args))
    except (OSError, ValueError, KeyError, ModuleNotFoundError) as exc:
        LOGGER.error("%s", exc)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
