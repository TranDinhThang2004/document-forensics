"""Exercise fingerprint test contracts and real transactional SQLite history."""

import shutil
import sqlite3
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from zipfile import ZipFile

from jsonschema import Draft202012Validator

from document_forensics_data.dataset_io import read_json, write_json
from document_forensics_data.fingerprint_corpus import (
    COMPONENTS,
    _metadata,
    _repack,
    verify_fingerprint_corpus,
)
from document_forensics_data.generator import sha256
from document_forensics_data.provenance import ProvenanceRepository, VersionConflict
from document_forensics_data.structural_corpus import changed_package_parts

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/week_01/fixtures/original.docx"
EVENT = {"id": "event-01", "type": "text_replacement", "before": "one", "after": "two"}


class FingerprintTests(unittest.TestCase):
    def test_repack_changes_bytes_but_not_parts(self) -> None:
        folder = Path(self.enterContext(TemporaryDirectory()))
        repacked = folder / "repacked.docx"
        _repack(SOURCE, repacked)
        self.assertNotEqual(sha256(SOURCE), sha256(repacked))
        self.assertFalse(any(changed_package_parts(SOURCE, repacked).values()))
        with ZipFile(repacked) as archive:
            self.assertTrue(
                all(
                    entry.date_time == (1980, 1, 1, 0, 0, 0)
                    for entry in archive.infolist()
                )
            )
        metadata = folder / "metadata.docx"
        _metadata(SOURCE, metadata, "last_modified_by")
        self.assertEqual(
            changed_package_parts(SOURCE, metadata)["changed_parts"],
            ["docProps/core.xml"],
        )

    def test_oracle_uses_real_file_hashes_and_detects_wrong_components(self) -> None:
        folder = Path(self.enterContext(TemporaryDirectory()))
        first, second = folder / "a.docx", folder / "b.docx"
        shutil.copyfile(SOURCE, first)
        shutil.copyfile(ROOT / "data/week_01/fixtures/text.docx", second)
        raw = {"original": sha256(first), "modified": sha256(second)}
        case = {
            "case_id": "test-text",
            "original": first.name,
            "modified": second.name,
            "raw_sha256": raw,
            "proposed_components": {
                "changed": ["content"],
                "same": ["media", "style", "structure"],
                "any_changed": [],
            },
        }
        write_json(folder / "manifest.json", {"cases": [case]})
        pending = verify_fingerprint_corpus(folder)
        self.assertEqual(
            (pending["status"], pending["raw_verified"], pending["missing"]),
            ("incomplete", 1, 1),
        )
        reference = {
            "algorithm_version": "test-only",
            **{key: "a" * 64 for key in COMPONENTS},
        }
        response = {
            "case_id": "test-text",
            "original": {"raw_sha256": raw["original"], "fingerprint": reference},
            "modified": {
                "raw_sha256": raw["modified"],
                "fingerprint": {**reference, "content": "b" * 64},
            },
        }
        observations = folder / "observations.json"
        write_json(observations, {"cases": [response]})
        self.assertEqual(verify_fingerprint_corpus(folder, observations)["passed"], 1)
        response["modified"]["fingerprint"]["content"] = "a" * 64
        write_json(observations, {"cases": [response]})
        self.assertEqual(
            verify_fingerprint_corpus(folder, observations)["cases"][0]["errors"],
            ["Expected change: content"],
        )


class ProvenanceTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = Path(self.enterContext(TemporaryDirectory()))
        self.database = folder / "history.sqlite"
        self.repo = ProvenanceRepository(self.database)
        self.repo.initialize()
        self.repo.create_document("demo", "Biên bản")
        self.repo.append_version(
            document_id="demo",
            version_id="v1",
            parent_version_id=None,
            file_name="one.docx",
            raw_sha256="a" * 64,
            events=[],
        )

    def _append(self, identity: str, *, parent: str = "v1", events=None) -> int:
        return self.repo.append_version(
            document_id="demo",
            version_id=identity,
            parent_version_id=parent,
            file_name="two.docx",
            raw_sha256="b" * 64,
            events=[EVENT] if events is None else events,
        )

    def test_version_history_persists_events_and_retries(self) -> None:
        self.repo.initialize()
        self.assertEqual(self._append("v2"), 2)
        self.assertEqual(self._append("v2"), 2)
        history = self.repo.history("demo")
        self.assertEqual(
            [entry["parent_version_id"] for entry in history["versions"]], [None, "v1"]
        )
        self.assertEqual(
            [entry["change_count"] for entry in history["versions"]], [0, 1]
        )
        self.assertEqual(self.repo.changes("v2"), [EVENT])
        self.assertIsNone(history["versions"][1]["fingerprint"])
        Draft202012Validator(
            read_json(ROOT / "contracts/proposals/provenance_history.v1.schema.json")
        ).validate(history)
        with self.assertRaises(VersionConflict):
            self._append("v2", events=[])

    def test_concurrent_appends_accept_only_one_expected_parent(self) -> None:
        barrier = Barrier(2)

        def append(identity: str) -> int:
            barrier.wait()
            try:
                return self._append(identity)
            except VersionConflict:
                return 0

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(append, ("v2-one", "v2-other")))
        self.assertEqual(sorted(results), [0, 2])
        self.assertEqual(len(self.repo.history("demo")["versions"]), 2)

    def test_failed_change_write_rolls_back_version(self) -> None:
        with closing(sqlite3.connect(self.database)) as connection:
            connection.execute(
                "CREATE TRIGGER reject_test_event BEFORE INSERT ON provenance_changes "
                "BEGIN SELECT RAISE(ABORT, 'test-only failure'); END"
            )
        with self.assertRaises(sqlite3.IntegrityError):
            self._append("v2")
        self.assertEqual(
            [entry["version_id"] for entry in self.repo.history("demo")["versions"]],
            ["v1"],
        )
        with self.assertRaises(KeyError):
            self.repo.changes("v2")

    def test_append_rejects_parent_from_a_different_document(self) -> None:
        self.repo.create_document("other", "Different")
        with self.assertRaises(VersionConflict):
            self.repo.append_version(
                document_id="other",
                version_id="v2",
                parent_version_id="v1",
                file_name="two.docx",
                raw_sha256="b" * 64,
                events=[EVENT],
            )
