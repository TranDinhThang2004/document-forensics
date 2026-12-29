"""Reproduce the Week 10 manual intake, synthetic evaluation and release checks."""

import argparse
import logging
import subprocess
from pathlib import Path

from jsonschema import ValidationError

from .dataset_io import new_output, write_json
from .manual_intake import audit_manual
from .release_candidate import candidate_manifest, verify_candidate
from .week10_evaluation import run_evaluation
from .week10_profile import profile
from .week10_robustness import build_robustness

LOGGER = logging.getLogger(__name__)


def main() -> int:
    """Dispatch Week 10 research tasks with explicit input and output paths."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    operations = {
        "manual-audit": (audit_manual, ("index", "release")),
        "evaluate": (
            run_evaluation,
            (
                "release",
                "semantic",
                "anomaly",
                "semantic-config",
                "model-dir",
                "policy",
                "anomaly-config",
            ),
        ),
        "robustness": (build_robustness, ("fixtures", "fingerprint", "config")),
        "profile": (
            profile,
            (
                "release",
                "semantic",
                "config",
                "model-dir",
                "classifier",
                "anomaly",
                "policy",
                "model",
                "model-manifest",
            ),
        ),
    }
    for name, (_, flags) in operations.items():
        command = commands.add_parser(name)
        for flag in (*flags, "output"):
            command.add_argument(f"--{flag}", type=Path, required=True)
    for name in ("candidate", "verify-candidate"):
        command = commands.add_parser(name)
        command.add_argument("--root", type=Path, required=True)
        command.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "candidate":
            if args.manifest.exists():
                raise FileExistsError(args.manifest)
            write_json(args.manifest, candidate_manifest(args.root))
            print(args.manifest)
            return 0
        if args.command == "verify-candidate":
            print(
                f"{verify_candidate(args.root, args.manifest)} release files verified"
            )
            return 0
        action, flags = operations[args.command]
        inputs = [getattr(args, flag.replace("-", "_")) for flag in flags]
        if args.command == "manual-audit":
            report = action(*inputs)
            with new_output(args.output) as stage:
                write_json(stage / "manual-audit.json", report)
            print(f"{report['pair_count']} audited manual pairs")
        else:
            print(action(*inputs, args.output))
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        ValidationError,
        subprocess.CalledProcessError,
    ) as exc:
        LOGGER.error("%s", exc)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
