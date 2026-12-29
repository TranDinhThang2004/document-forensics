"""Build fingerprint fixtures, check engine output and export real SQLite history."""

import argparse
import logging
import sqlite3
from pathlib import Path

from .dataset_io import read_json, write_json
from .fingerprint_corpus import build_fingerprint_corpus, verify_fingerprint_corpus
from .generator import sha256
from .provenance import ProvenanceRepository

LOGGER = logging.getLogger(__name__)


def _history_preview(args: argparse.Namespace) -> Path:
    fixture = read_json(args.fixture)
    if fixture["source"] != "fixture" or args.database.exists() or args.output.exists():
        raise ValueError("Use an authored fixture and new demo database/output paths")
    hashes = {}
    filenames = {}
    for side in ("original", "modified"):
        source = getattr(args, side)
        info = fixture["documents"][side]
        if info["name"] != source.name or info["sha256"] != sha256(source):
            raise ValueError(f"Scene DOCX bytes do not match the fixture: {side}")
        hashes[side], filenames[side] = info["sha256"], info["name"]
    document_id = f"fixture-{fixture['analysis_id']}"
    original_id, modified_id = f"{document_id}-1", f"{document_id}-2"
    repo = ProvenanceRepository(args.database)
    repo.initialize()
    repo.create_document(
        document_id, "Biên bản nghiệm thu thiết bị", created_at="2026-11-23T08:00:00Z"
    )
    repo.append_version(
        document_id=document_id,
        version_id=original_id,
        parent_version_id=None,
        file_name=filenames["original"],
        raw_sha256=hashes["original"],
        events=[],
        recorded_at="2026-11-23T08:00:00Z",
    )
    repo.append_version(
        document_id=document_id,
        version_id=modified_id,
        parent_version_id=original_id,
        file_name=filenames["modified"],
        raw_sha256=hashes["modified"],
        events=fixture["changes"],
        recorded_at="2026-11-25T08:00:00Z",
    )
    history = repo.history(document_id)
    history["comparison"] = {
        "original_version_id": original_id,
        "modified_version_id": modified_id,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    write_json(
        args.output,
        {
            "source": "week08_local_sqlite",
            "analysis_id": fixture["analysis_id"],
            "document_sha256": hashes,
            "provenance": history,
        },
    )
    return args.output


def main() -> int:
    """Dispatch the fixture and provenance tasks."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    arguments = {
        "fingerprint-corpus": ("config", "source", "week03", "week04", "output"),
        "verify-fingerprint": ("dataset", "report"),
        "history-preview": ("fixture", "original", "modified", "database", "output"),
    }
    for command, fields in arguments.items():
        sub = commands.add_parser(command)
        for field in fields:
            sub.add_argument(f"--{field}", type=Path, required=True)
        if command == "verify-fingerprint":
            sub.add_argument("--observations", type=Path)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        if args.command == "fingerprint-corpus":
            print(
                build_fingerprint_corpus(
                    args.config, args.source, args.week03, args.week04, args.output
                )
            )
        elif args.command == "history-preview":
            print(_history_preview(args))
        else:
            report = verify_fingerprint_corpus(args.dataset, args.observations)
            if args.report.exists():
                raise FileExistsError(args.report)
            args.report.parent.mkdir(parents=True, exist_ok=True)
            write_json(args.report, report)
            print(
                f"{report['status']}: {report['passed']}/{report['expected']} component checks; {report['raw_verified']} raw pairs verified"
            )
            return 0 if report["status"] == "passed" else 1
    except (OSError, ValueError, KeyError, sqlite3.Error) as exc:
        LOGGER.error("%s", exc)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
