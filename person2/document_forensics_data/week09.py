"""Command-line entry points for the Week 9 release and regression deliverables."""

import argparse
import json
import logging
from pathlib import Path

from .week09_regression import run_regression
from .week09_release import experiment_record, freeze_splits

LOGGER = logging.getLogger(__name__)


def main() -> int:
    """Build local artifacts while keeping backend acceptance explicit."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    definitions = {
        "release": ("semantic", "anomaly", "output"),
        "experiment": ("release", "metrics", "model", "config", "output"),
        "regression": ("week03", "week04", "golden", "output"),
    }
    for name, flags in definitions.items():
        command = commands.add_parser(name)
        for flag in flags:
            command.add_argument(f"--{flag}", type=Path, required=True)
        if name == "experiment":
            command.add_argument("--run-id", required=True)
            command.add_argument(
                "--task", choices=("semantic", "anomaly"), required=True
            )
    args = parser.parse_args()
    try:
        if args.command == "release":
            print(freeze_splits(args.semantic, args.anomaly, args.output))
        elif args.command == "experiment":
            payload = experiment_record(
                args.run_id,
                args.task,
                args.release,
                args.metrics,
                args.model,
                args.config,
            )
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with args.output.open("x", encoding="utf-8") as stream:
                json.dump(payload, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
            print(args.output)
        else:
            report = run_regression(args.week03, args.week04, args.golden, args.output)
            print(f"{report['passed']}/{report['total']} offline pairs passed")
            return int(bool(report["failed"]))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        LOGGER.error("%s", exc)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
