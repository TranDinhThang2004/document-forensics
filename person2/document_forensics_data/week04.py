"""Run Week 4 fixture generation, evidence checks and baseline evaluation."""

import argparse
import json
import logging
from pathlib import Path

from .dataset_io import read_json
from .exact_baselines import run_baselines
from .format_features import FormatOrigin, FormatValue, formatting_features
from .metadata_policy import normalize_metadata
from .structural_corpus import build_structural_corpus

LOGGER = logging.getLogger(__name__)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    options = {
        "fixtures": ("config", "templates", "output"),
        "baseline": ("week03", "structural", "output"),
        "format-features": ("input",),
        "metadata": ("input", "policy"),
        "validate-evidence": ("input", "schema"),
    }
    for command, arguments in options.items():
        subparser = commands.add_parser(command)
        for name in arguments:
            subparser.add_argument(f"--{name}", type=Path, required=True)
    return parser


def _format(path: Path) -> dict:
    observed = read_json(path)
    sides = []
    for side in ("original", "modified"):
        sides.append(
            {
                name: FormatValue(item["value"], FormatOrigin(item["origin"]))
                for name, item in observed[side].items()
            }
        )
    return formatting_features(*sides)


def _validate_evidence(path: Path, schema: Path) -> None:
    try:
        from jsonschema import Draft202012Validator
        from jsonschema.exceptions import SchemaError, ValidationError
        from referencing import Registry
        from referencing.exceptions import Unresolvable
    except ModuleNotFoundError as exc:
        raise ValueError("Install requirements-dev.txt to verify evidence") from exc
    proposal = read_json(schema)
    try:
        Draft202012Validator.check_schema(proposal)
        data = read_json(path)
        if isinstance(data, dict) and "evidence" in data:
            data = data["evidence"]
        Draft202012Validator(proposal, registry=Registry()).validate(data)
    except (SchemaError, ValidationError) as exc:
        raise ValueError(exc.message) from exc
    except Unresolvable as exc:
        raise ValueError(f"Unresolved schema reference: {exc}") from exc


def main() -> int:
    """Dispatch a documented Week 4 task."""
    args = _parser().parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        if args.command == "fixtures":
            print(build_structural_corpus(args.config, args.templates, args.output))
        elif args.command == "baseline":
            print(run_baselines(args.week03, args.structural, args.output))
        elif args.command == "format-features":
            print(json.dumps(_format(args.input), indent=2))
        elif args.command == "metadata":
            print(
                json.dumps(
                    normalize_metadata(read_json(args.input), read_json(args.policy)),
                    indent=2,
                )
            )
        else:
            _validate_evidence(args.input, args.schema)
            print(f"Evidence validated: {args.input}")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        LOGGER.error("%s", exc)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
