"""Turn exact change events into traceable document-pair features."""

from dataclasses import dataclass

from .semantic_features import NEGATION, NUMBER, TOKEN

FEATURE_NAMES = (
    "text_events",
    "sensitive_text_events",
    "table_events",
    "format_events",
    "structure_events",
    "image_media_events",
    "image_layout_events",
    "multi_family_count",
    "change_density",
)
TYPE_FEATURE = {
    "text_insertion": "text_events",
    "text_deletion": "text_events",
    "text_replacement": "text_events",
    "table_cell_edit": "table_events",
    "table_cell_added": "table_events",
    "table_cell_removed": "table_events",
    "run_formatting": "format_events",
    "paragraph_formatting": "format_events",
    "style_change": "format_events",
    "header_edit": "structure_events",
    "footer_edit": "structure_events",
    "section_margin_edit": "structure_events",
    "numbering_definition_edit": "structure_events",
    "package_part_added": "structure_events",
    "package_part_removed": "structure_events",
    "image_replacement": "image_media_events",
    "image_geometry_change": "image_layout_events",
}


for name, feature in {
    "formula": "table_events",
    "visibility": "structure_events",
    "slide": "structure_events",
    "sheet": "structure_events",
    "page": "structure_events",
    "structure": "structure_events",
    "format": "format_events",
    "layout": "image_layout_events",
    "media": "image_media_events",
    "metadata": "structure_events",
}.items():
    for action in ("added", "removed", "modified"):
        TYPE_FEATURE[f"{name}.{action}"] = feature


@dataclass(frozen=True)
class RiskFeatures:
    """Numeric features and the exact change IDs supporting each positive value."""

    values: dict[str, float]
    evidence_ids: dict[str, tuple[str, ...]]
    unsupported_event_count: int


def _text(event: dict, side: str, short: str) -> str:
    value = event.get(side, event.get(short, ""))
    if isinstance(value, dict):
        value = value.get("text", "")
    return value if isinstance(value, str) else ""


def _sensitive(event: dict) -> bool:
    before, after = (
        _text(event, "original", "before"),
        _text(event, "modified", "after"),
    )
    before_negation = set(TOKEN.findall(before.casefold())) & NEGATION
    after_negation = set(TOKEN.findall(after.casefold())) & NEGATION
    return (
        NUMBER.findall(before) != NUMBER.findall(after)
        or before_negation != after_negation
    )


def extract_risk_features(
    events: list[dict], body_paragraph_count: int
) -> RiskFeatures:
    """Count supported evidence without label, split or provenance features."""
    if type(body_paragraph_count) is not int or body_paragraph_count < 0:
        raise ValueError("body_paragraph_count must be a non-negative integer")
    changed = {name: [] for name in FEATURE_NAMES}
    supported, observed = [], set()
    unsupported = 0
    families = set()
    for event in events:
        event_id = event.get("event_id", event.get("id"))
        if (
            not isinstance(event_id, str)
            or not event_id.strip()
            or event_id in observed
        ):
            raise ValueError("Risk requires unique, non-empty change event IDs")
        observed.add(event_id)
        feature = TYPE_FEATURE.get(event.get("change_type", event.get("type")))
        if feature is None:
            unsupported += 1
            continue
        changed[feature].append(event_id)
        supported.append(event_id)
        families.add("image" if feature.startswith("image_") else feature)
        if feature == "text_events" and _sensitive(event):
            changed["sensitive_text_events"].append(event_id)
    values = {name: float(len(items)) for name, items in changed.items()}
    values["multi_family_count"] = float(max(0, len(families) - 1))
    values["change_density"] = len(supported) / max(1, body_paragraph_count)
    if values["multi_family_count"]:
        changed["multi_family_count"] = supported.copy()
    changed["change_density"] = supported
    return RiskFeatures(
        values, {name: tuple(items) for name, items in changed.items()}, unsupported
    )
