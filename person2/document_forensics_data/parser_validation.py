"""Validate NormalizedDocument JSON emitted by the shared parser."""

import json
from pathlib import Path

from jsonschema.validators import validator_for
from referencing import Registry
from referencing.exceptions import Unresolvable

from .dataset_io import read_json
from .generator import sha256
from .templates import catalog_sources


def validate_parser_outputs(templates: Path, json_dir: Path, schema_path: Path) -> dict:
    """Check one parser result per source, using the caller-supplied standalone schema."""
    sources = catalog_sources(templates)
    schema = read_json(schema_path)
    validator_type = validator_for(schema)
    validator_type.check_schema(schema)
    validator = validator_type(schema, registry=Registry())
    records = []
    for template_id in sources:
        path = json_dir / f"{template_id}.json"
        if not path.is_file():
            records.append({"template_id": template_id, "status": "missing"})
            continue
        try:
            first_error = next(validator.iter_errors(read_json(path)), None)
        except (UnicodeError, json.JSONDecodeError) as exc:
            records.append(
                {"template_id": template_id, "status": "invalid", "error": str(exc)}
            )
            continue
        except Unresolvable as exc:
            raise ValueError(
                f"Schema reference cannot be resolved offline: {exc}"
            ) from exc
        if first_error is None:
            records.append({"template_id": template_id, "status": "valid"})
        else:
            records.append(
                {
                    "template_id": template_id,
                    "status": "invalid",
                    "path": first_error.json_path,
                    "rule": first_error.validator,
                }
            )
    valid = sum(row["status"] == "valid" for row in records)
    invalid = sum(row["status"] == "invalid" for row in records)
    missing = len(records) - valid - invalid
    return {
        "status": "failed" if invalid else "incomplete" if missing else "passed",
        "schema_sha256": sha256(schema_path),
        "expected": len(records),
        "valid": valid,
        "invalid": invalid,
        "missing": missing,
        "results": records,
    }
