"""Run the Week 1 data tools from a Windows or POSIX shell."""

import argparse
import json
import logging
import sys
from pathlib import Path

from .benchmark import run_benchmark
from .docx_io import inspect_docx
from .fixtures import build_fixtures
from .generator import EditSpec, Operation, generate_pair

LOGGER = logging.getLogger(__name__)


def main() -> int:
    """Parse command-line arguments and run the selected data operation."""
    if sys.stdout.encoding and hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    logging.basicConfig(format="%(levelname)s: %(message)s", level=logging.INFO)
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    fixtures = commands.add_parser("fixtures", help="Write the five Week 1 fixtures")
    fixtures.add_argument("--output", type=Path, required=True)
    inspect = commands.add_parser("inspect", help="Report the DOCX ZIP part inventory")
    inspect.add_argument("path", type=Path)
    generate = commands.add_parser("generate", help="Generate a labelled DOCX pair")
    generate.add_argument("path", type=Path)
    generate.add_argument("--output", type=Path, required=True)
    generate.add_argument(
        "--operation", type=Operation, choices=list(Operation), required=True
    )
    generate.add_argument("--anchor", required=True)
    generate.add_argument("--text", default="")
    generate.add_argument("--template-id", required=True)
    generate.add_argument("--source-id", required=True)
    generate.add_argument("--seed", type=int, required=True)
    benchmark = commands.add_parser("benchmark", help="Measure generator runtime")
    benchmark.add_argument("path", type=Path)
    benchmark.add_argument("--workload", type=Path, required=True)
    benchmark.add_argument("--output", type=Path, required=True)
    benchmark.add_argument("--repeat", type=int, required=True)
    benchmark.add_argument("--seed", type=int, required=True)
    args = parser.parse_args()
    try:
        if args.command == "fixtures":
            print(build_fixtures(args.output))
        elif args.command == "inspect":
            print(json.dumps(inspect_docx(args.path), ensure_ascii=False, indent=2))
        elif args.command == "generate":
            print(
                generate_pair(
                    args.path,
                    args.output,
                    EditSpec(args.operation, args.anchor, args.text),
                    template_id=args.template_id,
                    source_id=args.source_id,
                    seed=args.seed,
                )
            )
        else:
            print(
                run_benchmark(
                    args.path,
                    args.workload,
                    args.output,
                    repeat=args.repeat,
                    seed=args.seed,
                )
            )
    except (OSError, ValueError) as exc:
        LOGGER.error("%s", exc)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
