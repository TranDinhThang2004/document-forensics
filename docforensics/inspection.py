"""Inspect OOXML traces without executing embedded content or following links."""

import hmac
import json
import os
import subprocess
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

from lxml import etree

from .fingerprint import fingerprint_document
from .parsers.docx_parser import parse_docx

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
TAGS = {
    "ins": "insert",
    "del": "delete",
    "moveFrom": "move_from",
    "moveTo": "move_to",
    "comment": "comment",
    "rPrChange": "format_revision",
    "pPrChange": "format_revision",
    "sectPrChange": "format_revision",
}


def now():
    return datetime.now(timezone.utc).isoformat()


def signature_report(path, digest):
    """Check OPC signature coverage on Windows. Never infer certificate trust."""
    if os.name != "nt":
        return None
    script = Path(__file__).resolve().parents[1] / "scripts/verify_signature.ps1"
    shell = (
        Path(os.environ["SystemRoot"])
        / "System32/WindowsPowerShell/v1.0/powershell.exe"
    )
    try:
        process = subprocess.run(
            [
                str(shell),
                "-NoProfile",
                "-NonInteractive",
                "-ExecutionPolicy",
                "RemoteSigned",
                "-File",
                str(script),
                "-Path",
                str(path.resolve()),
            ],
            timeout=15,
            check=True,
            capture_output=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        report = json.loads(process.stdout.decode("utf-8-sig"))
        if (
            report["sha256"].lower() == digest
            and report["signed"]
            and report["signatures"]
        ):
            return report
    except (OSError, subprocess.SubprocessError, ValueError, KeyError):
        return None
    return None


def inspect(path, name, case_id):
    doc = parse_docx(path)
    items = []
    counts = Counter()

    def add(kind, part, **fields):
        counts[kind] += 1
        if len(items) < 500:
            items.append(dict(kind=kind, part=part, **fields))

    with ZipFile(path) as package:
        for part in package.namelist():
            if (
                part.startswith("_xmlsignatures/") and part.endswith(".xml")
            ) or part.endswith(".psdsxs"):
                add("signature_part", part)
            if part.startswith("word/embeddings/") and not part.endswith("/"):
                add("embedded", part)
            if part.lower().endswith("vbaproject.bin"):
                add("macro", part)
            if not (part.startswith("word/") and part.endswith((".xml", ".rels"))):
                continue
            root = etree.fromstring(
                package.read(part),
                parser=etree.XMLParser(
                    resolve_entities=False, load_dtd=False, no_network=True
                ),
            )
            if root.getroottree().docinfo.doctype:
                raise ValueError("Unexpected DTD")
            for node in root.iter():
                if not isinstance(node.tag, str):
                    continue
                if part.endswith(".rels") and node.get("TargetMode") == "External":
                    add(
                        "external",
                        part,
                        target=node.get("Target", "")[:400],
                        id=node.get("Id"),
                    )
                if not node.tag.startswith(W):
                    continue
                tag = node.tag[len(W) :]
                if tag == "trackRevisions" and node.get(
                    W + "val", "true"
                ).lower() not in ("false", "off", "0"):
                    add("tracking_enabled", part)
                if tag == "r":
                    flags = [
                        node.find(W + "rPr/" + W + f)
                        for f in ("vanish", "webHidden", "specVanish")
                    ]
                    if any(
                        f is not None
                        and f.get(W + "val", "true").lower()
                        not in ("false", "off", "0")
                        for f in flags
                    ):
                        content = "".join(t.text or "" for t in node.iter(W + "t"))
                        if content:
                            add(
                                "hidden",
                                part,
                                text=content[:400],
                                location=root.getroottree().getpath(node),
                            )
                if tag in TAGS:
                    content = "".join(
                        t.text or ""
                        for t in node.iter()
                        if t.tag in (W + "t", W + "delText")
                    )
                    add(
                        TAGS[tag],
                        part,
                        text=content[:400],
                        author=node.get(W + "author"),
                        date=node.get(W + "date"),
                        id=node.get(W + "id"),
                        location=root.getroottree().getpath(node),
                    )
    metadata = doc["metadata"]
    if (
        metadata.get("modified")
        and metadata.get("created")
        and metadata["modified"] < metadata["created"]
    ):
        add("time_order", "docProps/core.xml")
    check = (
        signature_report(path, doc["source"]["sha256"])
        if counts["signature_part"]
        else None
    )
    return {
        "schema_version": "inspection-v1",
        "analysis_id": str(case_id),
        "filename": name,
        "sha256": doc["source"]["sha256"],
        "metadata": metadata,
        "fingerprint": fingerprint_document(doc),
        "counts": dict(counts),
        "signature_check": check,
        "findings": items,
        "total": sum(counts.values()),
        "signature_status": "checked"
        if check
        else "present_unverified"
        if counts["signature_part"]
        else "not_detected",
        "created_at": now(),
    }


def file_hash(path):
    digest = sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def key(create):
    folder = Path(os.getenv("DOCFORENSICS_KEY_DIR") or Path.home() / ".docforensics")
    path = folder / "evidence.key"
    if create:
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        if not path.exists():
            import tempfile

            with tempfile.NamedTemporaryFile(dir=folder, delete=False) as f:
                f.write(os.urandom(32))
            try:
                os.link(f.name, path)
            except FileExistsError:
                pass
            finally:
                Path(f.name).unlink()
    data = path.read_bytes()
    if len(data) != 32:
        raise ValueError("Invalid evidence key")
    return data


def mac(payload, create=False):
    return hmac.new(
        key(create),
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode(),
        sha256,
    ).hexdigest()


def inventory(folder):
    return {
        p.name: file_hash(p)
        for p in folder.iterdir()
        if p.name != "seal.json" and p.is_file() and not p.is_symlink()
    }


def seal(folder, case_id, received, inputs):
    payload = {
        "case_id": str(case_id),
        "algorithm": "HMAC-SHA256",
        "inputs": inputs,
        "files": inventory(folder),
        "events": [
            {"action": "received", "time": received},
            {"action": "sealed", "time": now()},
        ],
    }
    (folder / "seal.json").write_text(
        json.dumps({"payload": payload, "mac": mac(payload, True)}, indent=2),
        encoding="utf8",
    )


def verify(folder):
    path = folder / "seal.json"
    if not path.exists():
        return {"status": "unsealed"}
    try:
        data = json.loads(path.read_bytes())
        payload = data["payload"]
        if (
            not hmac.compare_digest(data["mac"], mac(payload))
            or payload["case_id"] != folder.name
        ):
            return {"status": "invalid_seal"}
        actual = inventory(folder)
        expected = payload["files"]
        altered = sorted(
            k for k in set(actual) | set(expected) if actual.get(k) != expected.get(k)
        )
        return {
            "status": "changed" if altered else "verified",
            "changed": altered,
            "checked_at": now(),
            **data,
        }
    except (OSError, ValueError, KeyError, TypeError):
        return {"status": "unverifiable"}
