"""Extract formatting comparison features from supplied observations."""

import math
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum


class FormatOrigin(StrEnum):
    """How the supplied value was observed."""

    DIRECT = "direct"
    INHERITED = "inherited"


FIELD_TYPES = {
    "font_family": str,
    "font_size_pt": float,
    "bold": bool,
    "italic": bool,
    "color": str,
    "alignment": str,
    "paragraph_style_id": str,
    "character_style_id": str,
}


@dataclass(frozen=True)
class FormatValue:
    """An available, normalized format value and its source."""

    value: str | float | bool
    origin: FormatOrigin


def _check_value(name: str, value: FormatValue) -> None:
    expected = FIELD_TYPES[name]
    if not isinstance(value.origin, FormatOrigin):
        raise ValueError(f"Expected a direct or inherited observation for {name}")
    if expected is float:
        if (
            type(value.value) not in {float, int}
            or not math.isfinite(value.value)
            or value.value <= 0
        ):
            raise ValueError(f"Expected a positive finite number for {name}")
    elif type(value.value) is not expected or (
        expected is str and not value.value.strip()
    ):
        raise ValueError(f"Invalid formatting observation for {name}")


def formatting_features(
    original: Mapping[str, FormatValue], modified: Mapping[str, FormatValue]
) -> dict[str, bool | int | float | None]:
    """Compare available attributes, leaving unknown values explicitly null."""
    for observations in (original, modified):
        for field, item in observations.items():
            if field not in FIELD_TYPES:
                raise ValueError(f"Unsupported formatting attribute: {field}")
            _check_value(field, item)
    features = {}
    for field in FIELD_TYPES:
        before, after = original.get(field), modified.get(field)
        features[f"{field}_changed"] = (
            before.value != after.value if before and after else None
        )
        features[f"{field}_origin_changed"] = (
            before.origin != after.origin if before and after else None
        )
    available = [
        features[f"{field}_changed"]
        for field in FIELD_TYPES
        if field in original and field in modified
    ]
    features["attributes_compared"] = len(available)
    features["attributes_changed"] = (
        sum(value is True for value in available) if available else None
    )
    before_size, after_size = original.get("font_size_pt"), modified.get("font_size_pt")
    features["font_size_delta_pt"] = (
        float(after_size.value) - float(before_size.value)
        if before_size and after_size
        else None
    )
    return features
