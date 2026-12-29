"""Deterministic component fingerprints for normalized documents."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from docforensics.parsers.docx_parser import parse_docx

VOLATILE_METADATA = {
    "created",
    "modified",
    "last_printed",
    "last_modified_by",
    "revision",
}


def _digest(value: Any) -> str:
    payload = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def containers(document):
    """Visit each story and nested cell once."""

    def visit(container):
        yield container
        for table in container.get("tables", []):
            for row in table["rows"]:
                for cell in row["cells"]:
                    yield from visit(cell)

    yield from visit(document.get("body", {}))
    seen = set()
    for section in document.get("sections", []):
        for kind in ("headers", "footers"):
            for story in section.get(kind, {}).values():
                if story and story["part"] not in seen:
                    seen.add(story["part"])
                    yield from visit(story)


def fingerprint_document(document: dict[str, Any]) -> dict[str, Any]:
    """Hash integrity-relevant components independently of volatile metadata."""
    if "records" in document:
        groups = {key: {} for key in ("content", "structure", "styles", "media")}
        for key, row in document["records"].items():
            category = row["category"]
            group = {
                "text": "content",
                "formula": "content",
                "format": "styles",
                "media": "media",
                "metadata": None,
            }.get(category, "structure")
            if group:
                groups[group][key] = [category, row.get("cell_type"), row["value"]]
        groups.update(
            metadata=document["metadata"],
            package=document["parts"] or document["source"]["sha256"],
        )
        hashes = {name: _digest(value) for name, value in groups.items()}
        return {
            "schema_version": "document-fingerprint-v1",
            "algorithm": "sha256-canonical-json",
            "profile": "normalized-" + document["format"].lower() + "-1",
            "components": hashes,
            "fingerprint": _digest(hashes),
            "volatile_metadata_ignored": [],
        }

    groups = list(containers(document))
    paragraphs = [p for group in groups for p in group.get("paragraphs", [])]
    tables = [t for group in groups for t in group.get("tables", [])]
    metadata = {
        key: value
        for key, value in document.get("metadata", {}).items()
        if key not in VOLATILE_METADATA
    }
    components = {
        "content": [p["text"] for p in paragraphs],
        "structure": {
            "parts": sorted(
                part["name"]
                for part in document.get("package", {}).get("parts", [])
                if not part["name"].startswith(("word/media/", "docProps/"))
            ),
            "image_layout": [
                [image.get(k) for k in ("placement", "width_emu", "height_emu")]
                for p in paragraphs
                for image in p.get("images", [])
            ],
            "blocks": [group.get("blocks", []) for group in groups],
            "sections": [
                {k: v for k, v in section.items() if k not in ("headers", "footers")}
                for section in document.get("sections", [])
            ],
            "stories": [
                [
                    (kind, variant, story["part"], story["inherited"])
                    for kind in ("headers", "footers")
                    for variant, story in section.get(kind, {}).items()
                    if story
                ]
                for section in document.get("sections", [])
            ],
            "grid": [
                [
                    [
                        (
                            cell["column"],
                            cell["grid_span"],
                            cell["vertical_merge"],
                            cell["width_twips"],
                        )
                        for cell in row["cells"]
                    ]
                    for row in t["rows"]
                ]
                for t in tables
            ],
            "lists": [p.get("numbering") for p in paragraphs],
            "numbering": document.get("numbering", {}),
        },
        "styles": {
            "definitions": document.get("styles", {}),
            "paragraphs": [p.get("style") for p in paragraphs],
            "runs": [[run["style"] for run in p.get("runs", [])] for p in paragraphs],
            "tables": [t.get("style") for t in tables],
        },
        "media": [
            {
                "sha256": image.get("sha256"),
                "external": image.get("external"),
                "target": image.get("target") if not image.get("sha256") else None,
            }
            for paragraph in paragraphs
            for image in paragraph.get("images", [])
        ],
        "metadata": metadata,
        "package": [
            {
                "name": part.get("name"),
                "sha256": part.get("sha256"),
                "size": part.get("size"),
            }
            for part in document.get("package", {}).get("parts", [])
            if part["name"] != "docProps/core.xml"
        ],
    }
    hashes = {name: _digest(value) for name, value in components.items()}
    return {
        "schema_version": "document-fingerprint-v1",
        "algorithm": "sha256-canonical-json",
        "profile": "normalized-components-3",
        "components": hashes,
        "fingerprint": _digest(hashes),
        "volatile_metadata_ignored": sorted(VOLATILE_METADATA),
    }


def fingerprint_docx(path: str | Path) -> dict[str, Any]:
    return fingerprint_document(parse_docx(path))
