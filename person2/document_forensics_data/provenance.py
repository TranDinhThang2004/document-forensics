"""Persist a linear, transactional history for DOCX analysis results."""

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .fingerprint_corpus import DIGEST, parse_fingerprint

SCHEMA_VERSION = 1
SCHEMA_PATH = Path(__file__).with_name("provenance_v1.sql")


class VersionConflict(ValueError):
    """The requested parent or idempotency key conflicts with stored history."""


def _text(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip() or "\0" in value:
        raise ValueError(f"{field} must be non-empty text")
    return value


def _timestamp(value: str | None) -> str:
    timestamp = (
        datetime.now(timezone.utc) if value is None else datetime.fromisoformat(value)
    )
    if timestamp.tzinfo is None:
        raise ValueError("Provenance timestamps require a timezone")
    return (
        timestamp.astimezone(timezone.utc)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )


def _canonical(value: object) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def _changes(events: list[dict]) -> list[tuple]:
    ordered, ids = [], set()
    for position, event in enumerate(events):
        event_id = _text(event.get("event_id", event.get("id")), "event ID")
        event_type = _text(event.get("change_type", event.get("type")), "event type")
        if event_id in ids:
            raise ValueError("Change events must have distinct IDs within a version")
        ids.add(event_id)
        ordered.append((event_id, position, event_type, _canonical(event)))
    return ordered


def _version(row: sqlite3.Row) -> dict:
    return {
        "version_id": row["version_id"],
        "version_number": row["version_number"],
        "parent_version_id": row["parent_version_id"],
        "file_name": row["file_name"],
        "recorded_at": row["recorded_at"],
        "raw_sha256": row["raw_sha256"],
        "fingerprint": json.loads(row["fingerprint_json"])
        if row["fingerprint_json"]
        else None,
        "change_count": row["change_count"],
    }


class ProvenanceRepository:
    """SQLite adapter; a successful append records the version and its changes together."""

    def __init__(self, database: Path) -> None:
        self.database = database

    @contextmanager
    def _connection(self):
        connection = sqlite3.connect(self.database, timeout=10)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("PRAGMA foreign_keys = ON")
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self) -> None:
        """Initialize a dedicated provenance database or reopen schema v1."""
        self.database.parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as connection:
            current = connection.execute("PRAGMA user_version").fetchone()[0]
            if current == SCHEMA_VERSION:
                names = {
                    row[0]
                    for row in connection.execute(
                        "SELECT name FROM sqlite_schema WHERE type = 'table' AND name LIKE 'provenance_%'"
                    )
                }
                if names != {
                    "provenance_documents",
                    "provenance_versions",
                    "provenance_changes",
                }:
                    raise ValueError(
                        "The SQLite file does not contain the complete provenance schema"
                    )
                return
            if (
                current != 0
                or connection.execute(
                    "SELECT 1 FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%' LIMIT 1"
                ).fetchone()
            ):
                raise ValueError(
                    "Expected a new or versioned provenance SQLite database"
                )
            connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

    def create_document(
        self, document_id: str, title: str, *, created_at: str | None = None
    ) -> None:
        """Create the logical document used to group versions."""
        with self._connection() as connection:
            connection.execute(
                "INSERT INTO provenance_documents VALUES (?, ?, ?)",
                (
                    _text(document_id, "document ID"),
                    _text(title, "title"),
                    _timestamp(created_at),
                ),
            )

    def append_version(
        self,
        *,
        document_id: str,
        version_id: str,
        parent_version_id: str | None,
        file_name: str,
        raw_sha256: str,
        events: list[dict],
        fingerprint: dict | None = None,
        recorded_at: str | None = None,
    ) -> int:
        """Append to the expected head, or return the original number for an identical retry."""
        _text(document_id, "document ID")
        _text(version_id, "version ID")
        if parent_version_id is not None:
            _text(parent_version_id, "parent version ID")
        if (
            _text(file_name, "file name") != Path(file_name).name
            or "/" in file_name
            or "\\" in file_name
        ):
            raise ValueError("Provide an uploaded file name, without a path")
        if not isinstance(raw_sha256, str) or not DIGEST.fullmatch(raw_sha256):
            raise ValueError("Raw SHA-256 must be a lowercase hex digest")
        entries = _changes(events)
        if entries and parent_version_id is None:
            raise ValueError("The initial version cannot have comparison events")
        normalized = parse_fingerprint(fingerprint)
        encoded = _canonical(normalized) if normalized else None
        timestamp = _timestamp(recorded_at)
        expected = (document_id, parent_version_id, file_name, raw_sha256, encoded)
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            existing = connection.execute(
                "SELECT * FROM provenance_versions WHERE version_id = ?", (version_id,)
            ).fetchone()
            if existing:
                keys = (
                    "document_id",
                    "parent_version_id",
                    "file_name",
                    "raw_sha256",
                    "fingerprint_json",
                )
                previous = [
                    tuple(row)
                    for row in connection.execute(
                        "SELECT event_id, ordinal, event_type, event_json FROM provenance_changes "
                        "WHERE version_id = ? ORDER BY ordinal",
                        (version_id,),
                    )
                ]
                if (
                    tuple(existing[key] for key in keys) != expected
                    or previous != entries
                    or (
                        recorded_at is not None and existing["recorded_at"] != timestamp
                    )
                ):
                    raise VersionConflict(
                        "Version ID already exists with different provenance"
                    )
                return existing["version_number"]
            head = connection.execute(
                "SELECT version_id, version_number, recorded_at FROM provenance_versions "
                "WHERE document_id = ? ORDER BY version_number DESC LIMIT 1",
                (document_id,),
            ).fetchone()
            if parent_version_id != (head["version_id"] if head else None):
                raise VersionConflict("Parent version is no longer the current head")
            if head and timestamp < head["recorded_at"]:
                raise VersionConflict("The recorded time precedes the parent version")
            number = head["version_number"] + 1 if head else 1
            connection.execute(
                "INSERT INTO provenance_versions "
                "(version_id, document_id, version_number, parent_version_id, file_name, recorded_at, raw_sha256, fingerprint_json) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    version_id,
                    document_id,
                    number,
                    parent_version_id,
                    file_name,
                    timestamp,
                    raw_sha256,
                    encoded,
                ),
            )
            connection.executemany(
                "INSERT INTO provenance_changes (version_id, event_id, ordinal, event_type, event_json) "
                "VALUES (?, ?, ?, ?, ?)",
                [(version_id, *entry) for entry in entries],
            )
            return number

    def changes(self, version_id: str) -> list[dict]:
        """Load the exact ordered change payloads recorded for a version."""
        with self._connection() as connection:
            connection.execute("BEGIN")
            if not connection.execute(
                "SELECT 1 FROM provenance_versions WHERE version_id = ?", (version_id,)
            ).fetchone():
                raise KeyError(version_id)
            return [
                json.loads(row[0])
                for row in connection.execute(
                    "SELECT event_json FROM provenance_changes WHERE version_id = ? ORDER BY ordinal",
                    (version_id,),
                )
            ]

    def history(self, document_id: str) -> dict:
        """Read a stable, ordered snapshot with change counts and optional fingerprints."""
        with self._connection() as connection:
            connection.execute("BEGIN")
            document = connection.execute(
                "SELECT * FROM provenance_documents WHERE document_id = ?",
                (document_id,),
            ).fetchone()
            if document is None:
                raise KeyError(document_id)
            rows = connection.execute(
                "SELECT v.*, (SELECT count(*) FROM provenance_changes AS c WHERE c.version_id = v.version_id) AS change_count "
                "FROM provenance_versions AS v WHERE v.document_id = ? ORDER BY v.version_number",
                (document_id,),
            )
            return {
                "schema_version": "1.0.0",
                "document": dict(document),
                "versions": [_version(row) for row in rows],
            }
