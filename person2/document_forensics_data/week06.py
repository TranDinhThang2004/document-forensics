"""Build, evaluate and preview the local Week 6 semantic-impact module."""

import argparse
import logging
from pathlib import Path

from .dataset_io import read_json, write_json
from .docx_io import open_docx
from .generator import sha256
from .semantic_dataset import build_semantic_corpus
from .semantic_embeddings import EncoderUnavailable, fetch_model
from .semantic_experiment import run_experiment
from .semantic_features import SemanticInput
from .semantic_service import SemanticImpactService


def _paragraph(path: Path, fragment: str) -> str:
    matches = [
        line.text
        for line in open_docx(path).paragraphs
        if fragment and fragment in line.text
    ]
    if len(matches) != 1:
        raise ValueError("Fixture fragment needs exactly one affected paragraph")
    return matches[0]


def _preview(args: argparse.Namespace) -> Path:
    result = read_json(args.fixture)
    if result["source"] != "fixture" or len(result["changes"]) != 1:
        raise ValueError("Preview expects one labelled change from the shipped fixture")
    event = result["changes"][0]
    hashes = {side: sha256(getattr(args, side)) for side in ("original", "modified")}
    if any(
        result["documents"][side]["sha256"] != digest for side, digest in hashes.items()
    ):
        raise ValueError("Fixture DOCX bytes do not match its published hashes")
    before, after = (
        _paragraph(args.original, event["before"]),
        _paragraph(args.modified, event["after"]),
    )
    service = SemanticImpactService.load(
        args.config, args.model_dir, args.classifier, args.device
    )
    prediction = service.score(
        [event], {event["id"]: SemanticInput(before, after, before, after)}
    )[0]
    if prediction["status"] != "scored":
        raise EncoderUnavailable(
            f"Cannot publish an unscored preview: {prediction['reason']}"
        )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.output.exists():
        raise FileExistsError(args.output)
    write_json(
        args.output,
        {
            "source": "week06_local_inference",
            "analysis_id": result["analysis_id"],
            "document_sha256": hashes,
            "event_id": event["id"],
            "semantic": prediction,
        },
    )
    return args.output


def main() -> int:
    """Dispatch the reproducible semantic workflow."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    definitions = {
        "dataset": ("cards", "template-config", "templates", "output"),
        "fetch-model": ("config", "model-dir"),
        "experiment": ("dataset", "config", "model-dir", "output"),
        "preview": (
            "fixture",
            "original",
            "modified",
            "config",
            "model-dir",
            "classifier",
            "output",
        ),
    }
    for command, paths in definitions.items():
        child = commands.add_parser(command)
        for path in paths:
            child.add_argument(f"--{path}", type=Path, required=True)
        if command in {"experiment", "preview"}:
            child.add_argument(
                "--device", choices=("cpu", "gpu", "auto"), default="cpu"
            )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        if args.command == "dataset":
            print(
                build_semantic_corpus(
                    args.cards, args.template_config, args.templates, args.output
                )
            )
        elif args.command == "fetch-model":
            fetch_model(read_json(args.config), args.model_dir)
            print(args.model_dir)
        elif args.command == "experiment":
            print(
                run_experiment(
                    args.dataset, args.config, args.model_dir, args.output, args.device
                )
            )
        else:
            print(_preview(args))
    except (
        OSError,
        ValueError,
        KeyError,
        EncoderUnavailable,
        ModuleNotFoundError,
    ) as exc:
        logging.error("%s", exc)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
