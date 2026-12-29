"""Wire the comparator's output to Person 2 services without changing Analyze v0."""

from collections.abc import Mapping, Sequence

from .provenance import ProvenanceRepository
from .risk_service import RiskService
from .semantic_features import SemanticInput
from .semantic_service import SemanticImpactService


def _event_id(event: Mapping) -> str:
    event_id = event.get("event_id", event.get("id"))
    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("A stable change event ID is required")
    return event_id


def _analysis_changes(payload: Mapping) -> list[dict]:
    if (
        payload.get("schema_version") != "0.1.0"
        or payload.get("source") != "exact_diff"
    ):
        raise ValueError("An exact_diff Analyze v0 response is required")
    changes = payload.get("changes")
    if not isinstance(changes, list) or any(
        not isinstance(item, dict) for item in changes
    ):
        raise ValueError("Analyze changes must be a list of objects")
    return changes


def enrich_analysis(
    payload: Mapping,
    *,
    comparator_events: Sequence[dict],
    contexts: Mapping[str, SemanticInput],
    original_body_paragraph_count: int | None,
    semantic: SemanticImpactService,
    risk: RiskService,
) -> dict:
    """Join SemanticImpact and Risk to real comparator events by their stable IDs."""
    changes = _analysis_changes(payload)
    raw = {}
    for item in comparator_events:
        event_id = _event_id(item)
        if event_id in raw:
            raise ValueError(f"Duplicate comparator change ID: {event_id}")
        raw[event_id] = item
    analysis_ids = [_event_id(item) for item in changes]
    if len(set(analysis_ids)) != len(analysis_ids) or set(analysis_ids) != raw.keys():
        raise ValueError(
            "Comparator and Analyze changes must use the same distinct IDs"
        )
    if contexts.keys() - raw.keys():
        raise ValueError("Semantic contexts must refer to the current comparison")
    ordered_events = [raw[event_id] for event_id in analysis_ids]
    for presented, source in zip(changes, ordered_events, strict=True):
        if presented.get("type") != source.get("change_type", source.get("type")):
            raise ValueError(f"Change type mismatch for {_event_id(presented)}")
    predictions = semantic.score(ordered_events, dict(contexts))
    return {
        **payload,
        "changes": [
            {**event, "semantic": prediction}
            for event, prediction in zip(changes, predictions, strict=True)
        ],
        "risk": risk.assess(ordered_events, original_body_paragraph_count),
    }


def attach_history(
    payload: Mapping,
    repository: ProvenanceRepository,
    *,
    document_id: str,
    original_version_id: str,
    modified_version_id: str,
) -> dict:
    """Attach existing SQLite history once both versions have been persisted."""
    _analysis_changes(payload)
    history = repository.history(document_id)
    versions = {item["version_id"]: item for item in history["versions"]}
    original = versions.get(original_version_id)
    modified = versions.get(modified_version_id)
    if (
        original is None
        or modified is None
        or original["version_number"] >= modified["version_number"]
    ):
        raise ValueError(
            "The selected versions must be ordered within the document history"
        )
    for side, version in (("original", original), ("modified", modified)):
        digest = payload.get("documents", {}).get(side, {}).get("sha256")
        if digest != version["raw_sha256"]:
            raise ValueError(f"The {side} DOCX hash does not match its stored version")
    return {
        **payload,
        "provenance": {
            **history,
            "comparison": {
                "original_version_id": original_version_id,
                "modified_version_id": modified_version_id,
            },
        },
    }
