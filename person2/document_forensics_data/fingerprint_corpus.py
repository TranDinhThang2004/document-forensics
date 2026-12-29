"""Build and check fingerprint regression fixtures with a pluggable comparator."""

import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

from docx.opc.constants import RELATIONSHIP_TYPE

from .dataset_io import new_output, read_json, write_json
from .docx_io import open_docx, replace_package_part
from .generator import sha256
from .structural_corpus import changed_package_parts
from .templates import ID_PATTERN

COMPONENTS = ("content", "structure", "style", "media")
DIGEST = re.compile(r"[a-f0-9]{64}")
VOLATILE_VALUES = {
    "last_modified_by": "Archive reviewer",
    "modified": datetime(2026, 11, 23, 14, tzinfo=timezone.utc),
    "revision": 12,
}


def _from_manifest(root: Path, index: dict, side: str) -> Path:
    path = (root / index[side]).resolve()
    if (
        not path.is_relative_to(root.resolve())
        or sha256(path) != index[f"{side}_sha256"]
    ):
        raise ValueError(f"Unverified fixture source: {index['pair_id']}")
    return path


def _metadata(original: Path, output: Path, field: str) -> None:
    document = open_docx(original)
    value = VOLATILE_VALUES[field]
    if getattr(document.core_properties, field) == value:
        raise ValueError(f"Selected metadata already equals its fixture value: {field}")
    setattr(document.core_properties, field, value)
    core = document.part.package.part_related_by(RELATIONSHIP_TYPE.CORE_PROPERTIES)
    replace_package_part(original, output, str(core.partname).lstrip("/"), core.blob)


def _repack(original: Path, output: Path) -> None:
    with ZipFile(original) as old, ZipFile(output, "w") as new:
        for name in reversed(old.namelist()):
            entry = ZipInfo(name)
            new.writestr(entry, old.read(name), compress_type=ZIP_STORED)


def _expectations(case: dict) -> dict[str, list[str]]:
    rules = {key: case.get(key, []) for key in ("same", "changed", "any_changed")}
    union = set().union(*rules.values())
    if (
        not union <= set(COMPONENTS)
        or sum(len(value) for value in rules.values()) != len(union)
        or case["relation"] not in {"equal", "different"}
    ):
        raise ValueError(f"Invalid fingerprint rule: {case['id']}")
    return rules


def build_fingerprint_corpus(
    config: Path, source: Path, week03: Path, week04: Path, output: Path
) -> Path:
    """Publish real DOCX pairs and pinned fingerprint expectations."""
    cases = read_json(config)
    groups = {"week03": week03, "week04": week04}
    indices = {
        key: {
            row["pair_id"]: row for row in read_json(folder / "manifest.json")["pairs"]
        }
        for key, folder in groups.items()
    }
    open_docx(source)
    with new_output(output) as stage:
        rows = []
        seen = set()
        for case in cases:
            case_id, operation = case["id"], case["operation"]
            if not ID_PATTERN.fullmatch(case_id) or case_id in seen:
                raise ValueError(f"Duplicate or invalid case ID: {case_id}")
            rules = _expectations(case)
            seen.add(case_id)
            folder = stage / "pairs" / case_id
            folder.mkdir(parents=True)
            original = folder / "original.docx"
            modified = folder / (
                "same-document-new-name.docx"
                if operation == "rename"
                else "modified.docx"
            )
            if operation in groups:
                existing = indices[operation][case["pair_id"]]
                for side, target in (("original", original), ("modified", modified)):
                    shutil.copyfile(
                        _from_manifest(groups[operation], existing, side), target
                    )
            else:
                shutil.copyfile(source, original)
                if operation in {"copy", "rename"}:
                    shutil.copyfile(original, modified)
                elif operation == "repack":
                    _repack(original, modified)
                elif operation == "metadata":
                    _metadata(original, modified, case["field"])
                else:
                    raise ValueError(f"Unknown fixture operation: {operation}")
            open_docx(modified)
            hashes = {
                side: sha256(path)
                for side, path in (("original", original), ("modified", modified))
            }
            relation = (
                "equal" if hashes["original"] == hashes["modified"] else "different"
            )
            delta = changed_package_parts(original, modified)
            if relation != case["relation"]:
                raise ValueError(
                    f"Fixture byte identity differs from its design: {case_id}"
                )
            if operation in {"copy", "rename", "repack"} and any(delta.values()):
                raise ValueError(f"Unexpected OPC part bytes difference: {case_id}")
            if operation == "metadata" and delta != {
                "added_parts": [],
                "removed_parts": [],
                "changed_parts": ["docProps/core.xml"],
            }:
                raise ValueError("Volatile metadata fixture changed other parts")
            truth = folder / "ground_truth.json"
            row = {
                "case_id": case_id,
                "origin": operation,
                "source_pair_id": case.get("pair_id"),
                "metadata_field": case.get("field"),
                "raw_relation": relation,
                "raw_sha256": hashes,
                "original": original.relative_to(stage).as_posix(),
                "modified": modified.relative_to(stage).as_posix(),
                "ground_truth": truth.relative_to(stage).as_posix(),
                "package_delta": delta,
                "proposed_components": rules,
            }
            rows.append(row)
            write_json(truth, row)
        write_json(
            stage / "manifest.json",
            {
                "dataset_version": "1.0.0",
                "policy_state": "proposal_pending_shared_fingerprint",
                "case_count": len(rows),
                "config_sha256": sha256(config),
                "cases": rows,
            },
        )
    return output / "manifest.json"


def parse_fingerprint(value: dict | None) -> dict | None:
    """Require all four algorithm-labelled digests when engine output is available."""
    if value is None:
        return None
    if (
        not isinstance(value, dict)
        or set(value) != {"algorithm_version", *COMPONENTS}
        or not isinstance(value["algorithm_version"], str)
        or not value["algorithm_version"].strip()
        or any(
            not isinstance(value[name], str) or not DIGEST.fullmatch(value[name])
            for name in COMPONENTS
        )
    ):
        raise ValueError(
            "Expected an algorithm version and four lowercase SHA-256 digests"
        )
    return {key: value[key] for key in ("algorithm_version", *COMPONENTS)}


def verify_fingerprint_corpus(dataset: Path, observations: Path | None = None) -> dict:
    """Verify real file hashes and optionally check component output from Person 1."""
    manifest = read_json(dataset / "manifest.json")
    fixtures = {case["case_id"]: case for case in manifest["cases"]}
    supplied = read_json(observations)["cases"] if observations else []
    observed = {row["case_id"]: row for row in supplied}
    if len(observed) != len(supplied) or set(observed) - fixtures.keys():
        raise ValueError("Engine output contains duplicate or unknown case IDs")
    output = []
    for case_id, fixture in fixtures.items():
        for side in ("original", "modified"):
            path = (dataset / fixture[side]).resolve()
            if (
                not path.is_relative_to(dataset.resolve())
                or sha256(path) != fixture["raw_sha256"][side]
            ):
                raise ValueError(f"Unverified corpus DOCX: {case_id}/{side}")
        if case_id not in observed:
            output.append({"case_id": case_id, "status": "missing", "errors": []})
            continue
        row = observed[case_id]
        errors = []
        try:
            a, b = (
                parse_fingerprint(row[side]["fingerprint"])
                for side in ("original", "modified")
            )
            if not a or not b or a["algorithm_version"] != b["algorithm_version"]:
                raise ValueError(
                    "Component fingerprints must use the same algorithm version"
                )
            for side in ("original", "modified"):
                if row[side]["raw_sha256"] != fixture["raw_sha256"][side]:
                    errors.append(f"Raw SHA-256 mismatch: {side}")
            differences = {name for name in COMPONENTS if a[name] != b[name]}
            rules = fixture["proposed_components"]
            errors.extend(
                f"Expected equal: {name}"
                for name in rules["same"]
                if name in differences
            )
            errors.extend(
                f"Expected change: {name}"
                for name in rules["changed"]
                if name not in differences
            )
            if rules["any_changed"] and differences.isdisjoint(rules["any_changed"]):
                errors.append(
                    "Expected a change among: " + ", ".join(rules["any_changed"])
                )
        except (KeyError, TypeError, ValueError) as exc:
            errors.append(str(exc))
        output.append(
            {
                "case_id": case_id,
                "status": "failed" if errors else "passed",
                "errors": errors,
            }
        )
    counts = {
        name: sum(row["status"] == name for row in output)
        for name in ("passed", "failed", "missing")
    }
    return {
        "status": "failed"
        if counts["failed"]
        else "incomplete"
        if counts["missing"]
        else "passed",
        "raw_verified": len(fixtures),
        "expected": len(fixtures),
        **counts,
        "cases": output,
    }
