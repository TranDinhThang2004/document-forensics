"""Generate the Week 2 corpus and its controlled DOCX edit pairs."""

import argparse
import json
import logging
from pathlib import Path

from .corpus import EDIT_KINDS, build_pairs, write_structured_pairs
from .dataset_io import new_output, read_json
from .templates import build_templates, catalog_sources, write_text_pairs

LOGGER = logging.getLogger(__name__)


def main() -> int:
    """Run an explicitly configured Week 2 data task."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    templates = commands.add_parser("templates", help="Create source DOCX templates")
    templates.add_argument("--config", type=Path, required=True)
    templates.add_argument("--output", type=Path, required=True)
    text_pairs = commands.add_parser("text-pairs", help="Create the curated text pairs")
    text_pairs.add_argument("--config", type=Path, required=True)
    text_pairs.add_argument("--templates", type=Path, required=True)
    text_pairs.add_argument("--output", type=Path, required=True)
    text_pairs.add_argument("--seed", type=int, required=True)
    for kind in EDIT_KINDS:
        edit_pairs = commands.add_parser(
            f"{kind}-pairs", help=f"Create controlled {kind} pairs"
        )
        edit_pairs.add_argument("--edits", type=Path, required=True)
        edit_pairs.add_argument("--templates", type=Path, required=True)
        edit_pairs.add_argument("--output", type=Path, required=True)
    dataset = commands.add_parser(
        "dataset", help="Create all pairs and the dataset manifest"
    )
    dataset.add_argument("--config", type=Path, required=True)
    dataset.add_argument("--edits", type=Path, required=True)
    dataset.add_argument("--templates", type=Path, required=True)
    dataset.add_argument("--output", type=Path, required=True)
    dataset.add_argument("--seed", type=int, required=True)
    parser_check = commands.add_parser(
        "validate-parser", help="Check JSON from the shared parser"
    )
    parser_check.add_argument("--templates", type=Path, required=True)
    parser_check.add_argument("--json-dir", type=Path, required=True)
    parser_check.add_argument("--schema", type=Path, required=True)
    parser_check.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        if args.command == "templates":
            print(build_templates(args.config, args.output))
        elif args.command == "text-pairs":
            with new_output(args.output) as stage:
                reports = write_text_pairs(
                    args.config,
                    args.templates,
                    catalog_sources(args.templates),
                    stage,
                    args.seed,
                )
            print(f"Created {len(reports)} text pairs in {args.output}")
        elif args.command == "dataset":
            print(
                build_pairs(
                    args.config, args.edits, args.templates, args.output, args.seed
                )
            )
        elif args.command == "validate-parser":
            return _validate_parser(args)
        else:
            sources = catalog_sources(args.templates)
            kind = args.command.removesuffix("-pairs")
            cases = read_json(args.edits)[kind]
            with new_output(args.output) as stage:
                write_structured_pairs(cases, kind, sources, stage)
            print(f"Created {len(cases)} {kind} pairs in {args.output}")
    except (OSError, ValueError, TypeError, KeyError) as exc:
        LOGGER.error("%s", exc)
        return 2
    return 0


def _validate_parser(args: argparse.Namespace) -> int:
    try:
        from jsonschema.exceptions import SchemaError

        from .parser_validation import validate_parser_outputs
    except ModuleNotFoundError as exc:
        raise ValueError(
            "Install requirements-dev.txt to validate parser outputs"
        ) from exc
    try:
        report = validate_parser_outputs(args.templates, args.json_dir, args.schema)
    except SchemaError as exc:
        raise ValueError(f"Invalid JSON Schema: {exc.message}") from exc
    args.report.parent.mkdir(parents=True, exist_ok=True)
    with args.report.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(
        f"{report['status']}: {report['valid']}/{report['expected']} valid ({args.report})"
    )
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
