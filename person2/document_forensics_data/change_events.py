"""Serialize the Week 3 ChangeEvent proposal and validate supplied events."""

import hashlib
import json
from dataclasses import asdict
from pathlib import Path

from .dataset_io import read_json
from .string_baseline import compare_text

PROPOSAL_VERSION = "1.0.0"


def baseline_events(
    original: str,
    modified: str,
    *,
    original_document_id: str,
    modified_document_id: str,
    original_paragraph_id: str,
    modified_paragraph_id: str,
) -> list[dict]:
    """Serialize character-alignment observations for one matched paragraph pair."""
    identifiers = (
        original_document_id,
        modified_document_id,
        original_paragraph_id,
        modified_paragraph_id,
    )
    if any(not identifier.strip() for identifier in identifiers):
        raise ValueError("Document and paragraph IDs must be non-empty")
    namespace = hashlib.sha256(json.dumps(identifiers).encode("utf-8")).hexdigest()[:24]
    return [
        {
            "schema_version": PROPOSAL_VERSION,
            "event_id": f"baseline-{namespace}-{index:04d}",
            "source": "string_baseline",
            "confidence_source": "string_alignment",
            "change_type": event.change_type.value,
            "original": {
                "document_id": original_document_id,
                "paragraph_id": original_paragraph_id,
                **asdict(event.original),
            },
            "modified": {
                "document_id": modified_document_id,
                "paragraph_id": modified_paragraph_id,
                **asdict(event.modified),
            },
        }
        for index, event in enumerate(compare_text(original, modified), start=1)
    ]


def validate_events(events: object, schema_path: Path) -> int:
    """Check shape, unique event IDs and invariants needing more than JSON Schema."""
    from jsonschema.exceptions import SchemaError
    from jsonschema.validators import validator_for
    from referencing import Registry
    from referencing.exceptions import Unresolvable

    if not isinstance(events, list):
        raise ValueError("Expected a JSON list of ChangeEvents")
    schema = read_json(schema_path)
    validator_type = validator_for(schema)
    try:
        validator_type.check_schema(schema)
    except SchemaError as exc:
        raise ValueError(f"Invalid JSON Schema: {exc.message}") from exc
    validator = validator_type(schema, registry=Registry())
    ids = set()
    for index, event in enumerate(events):
        try:
            error = next(validator.iter_errors(event), None)
        except Unresolvable as exc:
            raise ValueError(f"Unresolved schema reference: {exc}") from exc
        if error is not None:
            raise ValueError(f"Event {index}, {error.json_path}: {error.message}")
        if event["event_id"] in ids:
            raise ValueError(f"Duplicate event ID at event {index}")
        ids.add(event["event_id"])
        _validate_observation(event)
    return len(events)


def _validate_observation(event: dict) -> None:
    original, modified = event["original"], event["modified"]
    kind = event["change_type"]
    if kind.startswith("text_"):
        for side in (original, modified):
            if side["end"] - side["start"] != len(side["text"]):
                raise ValueError(
                    f"Span length differs from Unicode fragments in {event['event_id']}"
                )
        if original["text"] == modified["text"]:
            raise ValueError("A text event must contain an observed difference")
    elif kind == "table_cell_edit" and original["text"] == modified["text"]:
        raise ValueError("A table cell edit must contain an observed difference")
    elif kind == "image_replacement" and original["sha256"] == modified["sha256"]:
        raise ValueError("An image replacement requires different media digests")
    elif kind == "image_geometry_change":
        if (original["width_emu"], original["height_emu"]) == (
            modified["width_emu"],
            modified["height_emu"],
        ):
            raise ValueError("An image geometry event requires a size difference")
    elif kind == "image_relationship_change":
        if not original.get("relationship_id") or not modified.get("relationship_id"):
            raise ValueError(
                "An image relationship event requires both relationship IDs"
            )
        if (original["relationship_id"], original["part"]) == (
            modified["relationship_id"],
            modified["part"],
        ):
            raise ValueError(
                "An image relationship event requires different IDs or targets"
            )
