"""Normalize supplied core metadata while keeping volatile evidence available."""

from collections.abc import Mapping
from datetime import datetime, timezone


def normalize_metadata(observed: Mapping[str, str | None], policy: Mapping) -> dict:
    """Keep observed stable, volatile and unclassified keys in separate buckets."""
    stable, volatile, timestamps = (
        set(policy[name]) for name in ("stable", "volatile", "timestamps")
    )
    if stable & volatile or not timestamps <= stable | volatile:
        raise ValueError("Metadata policy has overlapping or unclassified keys")
    output = {
        "policy_version": policy["policy_version"],
        "stable": {},
        "volatile": {},
        "unclassified": {},
    }
    for key, raw in sorted(observed.items()):
        if raw is not None and not isinstance(raw, str):
            raise ValueError(f"Expected a string or null for metadata key {key}")
        group = (
            "stable"
            if key in stable
            else "volatile"
            if key in volatile
            else "unclassified"
        )
        value = raw.strip() if raw is not None else None
        entry = {
            "raw": raw,
            "value": value,
            "status": "observed" if raw is not None else "unavailable",
        }
        if raw is not None and key in timestamps:
            try:
                timestamp = datetime.fromisoformat(value)
                if "T" not in value and " " not in value:
                    raise ValueError("Expected a timestamp with a time component")
            except ValueError:
                entry["status"] = "invalid_timestamp"
            else:
                if timestamp.tzinfo is None:
                    entry["status"] = "timezone_missing"
                else:
                    entry["value"] = (
                        timestamp.astimezone(timezone.utc)
                        .isoformat()
                        .replace("+00:00", "Z")
                    )
        output[group][key] = entry
    return output
