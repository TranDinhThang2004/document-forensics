"""Run the Week 3 data deliverables and standalone text baseline."""

import argparse
import json
import logging
from pathlib import Path

from .change_events import baseline_events, validate_events
from .dataset_io import read_json
from .week03_corpus import build_week03_cases

LOGGER = logging.getLogger(__name__)


def main() -> int:
    """Parse and run the selected Week 3 task."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    dataset = commands.add_parser("dataset", help="Build the 50 labelled DOCX pairs")
    for argument in ("config", "templates", "week02", "output"):
        dataset.add_argument(f"--{argument}", type=Path, required=True)
    baseline = commands.add_parser(
        "baseline", help="Compare already-paired UTF-8 text files"
    )
    baseline.add_argument("original", type=Path)
    baseline.add_argument("modified", type=Path)
    baseline.add_argument("--original-document-id", required=True)
    baseline.add_argument("--modified-document-id", required=True)
    baseline.add_argument("--original-paragraph-id", required=True)
    baseline.add_argument("--modified-paragraph-id", required=True)
    baseline.add_argument("--output", type=Path, required=True)
    validator = commands.add_parser(
        "validate-events", help="Validate a supplied ChangeEvent array"
    )
    validator.add_argument("events", type=Path)
    validator.add_argument("--schema", type=Path, required=True)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        if args.command == "dataset":
            print(
                build_week03_cases(
                    args.config, args.templates, args.week02, args.output
                )
            )
        elif args.command == "baseline":
            rows = baseline_events(
                args.original.read_text(encoding="utf-8", newline=""),
                args.modified.read_text(encoding="utf-8", newline=""),
                original_document_id=args.original_document_id,
                modified_document_id=args.modified_document_id,
                original_paragraph_id=args.original_paragraph_id,
                modified_paragraph_id=args.modified_paragraph_id,
            )
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with args.output.open("x", encoding="utf-8") as stream:
                json.dump(rows, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
            print(f"Created {len(rows)} baseline events ({args.output})")
        else:
            total = validate_events(read_json(args.events), args.schema)
            print(f"Validated {total} events ({args.events})")
    except ModuleNotFoundError as exc:
        LOGGER.error(
            "Install requirements-dev.txt if event validation dependencies are missing: %s",
            exc,
        )
        return 2
    except (OSError, ValueError, TypeError, KeyError) as exc:
        LOGGER.error("%s", exc)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
