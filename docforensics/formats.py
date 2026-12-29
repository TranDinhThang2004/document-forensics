"""Common evidence contract for spreadsheets, presentations and PDFs."""

import json
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from .fingerprint import fingerprint_document
from .inspection import file_hash, now, signature_report
from .render import RenderError, _run


class FormatError(ValueError):
    """Safe diagnostic for an unsupported or oversized document."""


def read_document(path):
    # Isolate native PDF operations (including OCR) from ASGI worker threads.
    with TemporaryDirectory() as temp:
        output = Path(temp) / "parsed.json"
        try:
            _run(
                [
                    sys.executable,
                    "-m",
                    "docforensics.format_worker",
                    str(path.resolve()),
                    str(output),
                ],
                Path(__file__).resolve().parents[1],
                stage="Phân tích tài liệu",
            )
        except RenderError as error:
            raise FormatError(
                "Không đọc được tài liệu hoặc quá thời gian 90 giây."
            ) from error
        data = json.loads(output.read_bytes())
    if "error" in data:
        raise FormatError(data["error"])
    data["source"] = {"filename": path.name, "sha256": file_hash(path)}
    data["body"] = {
        "paragraphs": [
            {"id": k, "text": r["value"]}
            for k, r in data["records"].items()
            if r["category"] == "text"
        ],
        "tables": [],
    }
    return data


def inspect_document(path, name, case):
    doc = read_document(path)
    check = doc.get("signature_check")
    if doc["counts"].get("signature_part") and path.suffix != ".pdf":
        check = signature_report(path, doc["source"]["sha256"])
    return {
        "schema_version": "inspection-v1",
        "analysis_id": str(case),
        "filename": name,
        "sha256": doc["source"]["sha256"],
        "metadata": doc["metadata"],
        "format": doc["format"],
        "fingerprint": fingerprint_document(doc),
        "findings": doc["findings"],
        "counts": doc["counts"],
        "total": sum(doc["counts"].values()),
        "signature_check": check,
        "signature_status": "checked"
        if check
        else "present_unverified"
        if doc["counts"].get("signature_part")
        else "not_detected",
        "warnings": doc["warnings"],
        "summary": doc["summary"],
        "created_at": now(),
    }


def _content(item, type_changed):
    if not item:
        return None
    value = item["value"]
    if type_changed:
        value += f" [Excel: {item.get('cell_type')}]"
    return {"text": value}


def compare_records(left, right):
    if left["format"] != right["format"]:
        raise FormatError("Hai phiên bản phải cùng định dạng.")
    changes = []
    for key in sorted(left["records"].keys() | right["records"].keys()):
        a, b = left["records"].get(key), right["records"].get(key)
        if (
            a
            and b
            and a["value"] == b["value"]
            and a.get("cell_type") == b.get("cell_type")
            and a["category"] == b["category"]
        ):
            continue
        row = b or a
        category = (
            "formula"
            if any(r and r["category"] == "formula" for r in (a, b))
            else row["category"]
        )

        type_changed = a and b and a.get("cell_type") != b.get("cell_type")
        action = "added" if not a else "removed" if not b else "modified"
        kind = f"{category}.{action}"
        if category == "text":
            kind = (
                "text."
                + {
                    "added": "insertion",
                    "removed": "deletion",
                    "modified": "replacement",
                }[action]
            )
        node_id = sha256(key.encode()).hexdigest()[:20]
        loc = {}
        for side, item in (("original", a), ("modified", b)):
            loc[side] = (
                {
                    "id": node_id,
                    "label": item["label"],
                    "scope": left["format"].lower(),
                    "field": item["field"],
                }
                if item
                else None
            )
        changes.append(
            {
                "id": f"chg-{len(changes):06d}",
                "type": kind,
                "location": loc,
                "original": _content(a, type_changed),
                "modified": _content(b, type_changed),
                "evidence": {
                    "method": "structured_record",
                    "key": key,
                    "field": row["field"],
                },
                "source": "exact_diff",
            }
        )
        if len(changes) > 3000:
            raise FormatError("Có hơn 3.000 thay đổi. Vui lòng chia nhỏ tài liệu.")
    return {
        "schema_version": "change-report-v1",
        "event_schema_version": "change-event-v1",
        "original": left["source"],
        "modified": right["source"],
        "options": {"ignore_metadata": []},
        "summary": {
            "total": len(changes),
            "by_type": dict(Counter(e["type"] for e in changes)),
        },
        "changes": changes,
    }
