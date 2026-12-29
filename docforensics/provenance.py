"""Small SQLite provenance repository for documents and versions."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from docforensics.fingerprint import fingerprint_document
from docforensics.parsers.docx_parser import parse_docx


class ProvenanceStore:
    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        with self._connect() as connection:
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS versions (
                    id TEXT PRIMARY KEY,
                    document_id TEXT NOT NULL REFERENCES documents(id),
                    parent_id TEXT REFERENCES versions(id),
                    sha256 TEXT NOT NULL,
                    fingerprint TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS versions_document_idx
                ON versions(document_id, created_at);
            """)

    @contextmanager
    def _connect(self):
        with closing(sqlite3.connect(self.path)) as connection, connection:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            yield connection

    def add_document(self, filename: str, document_id: UUID | None = None) -> UUID:
        identifier = document_id or uuid4()
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO documents(id, filename, created_at) VALUES (?, ?, ?)",
                (str(identifier), filename, _now()),
            )
        return identifier

    def add_version(
        self,
        document_id: UUID,
        docx_path: str | Path,
        *,
        parent_id: UUID | None = None,
    ) -> UUID:
        normalized = parse_docx(docx_path)
        return self.record(
            document_id,
            normalized["source"]["sha256"],
            fingerprint_document(normalized),
            parent_id,
        )

    def record(
        self,
        document_id: UUID,
        sha256: str,
        fingerprint: dict,
        parent_id: UUID | None = None,
    ) -> UUID:
        identifier = uuid4()
        with self._connect() as connection:
            if (
                parent_id
                and not connection.execute(
                    "SELECT 1 FROM versions WHERE id=? AND document_id=?",
                    (str(parent_id), str(document_id)),
                ).fetchone()
            ):
                raise ValueError("Parent version must belong to this document.")
            connection.execute(
                """INSERT INTO versions
                (id, document_id, parent_id, sha256, fingerprint, payload, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    str(identifier),
                    str(document_id),
                    str(parent_id) if parent_id else None,
                    sha256,
                    fingerprint["fingerprint"],
                    json.dumps(fingerprint, ensure_ascii=False, sort_keys=True),
                    _now(),
                ),
            )
        return identifier

    def history(self, document_id: UUID) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM versions WHERE document_id = ? ORDER BY created_at, rowid",
                (str(document_id),),
            ).fetchall()
        return [dict(row) for row in rows]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()
