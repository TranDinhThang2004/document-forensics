"""Build the Week 4 structural pairs and cross-check observed package changes."""

import shutil
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

from .dataset_io import new_output, read_json, write_json
from .generator import sha256
from .structure_edits import (
    edit_numbering,
    edit_section,
    edit_story,
    prepare_numbering_source,
)
from .structure_packages import (
    add_custom_xml,
    remove_thumbnail,
    renumber_media_relationship,
)
from .templates import ID_PATTERN, SOURCE_ID, catalog_sources


def changed_package_parts(original: Path, modified: Path) -> dict[str, list[str]]:
    """Observe names added/removed and writes to common members of two known packages."""
    with ZipFile(original) as before, ZipFile(modified) as after:
        a, b = set(before.namelist()), set(after.namelist())
        return {
            "added_parts": sorted(b - a),
            "removed_parts": sorted(a - b),
            "changed_parts": sorted(
                part for part in a & b if before.read(part) != after.read(part)
            ),
        }


def _edit(case: dict, original: Path, modified: Path) -> dict:
    operation = case["operation"]
    if operation in {"header", "footer"}:
        return edit_story(original, modified, operation, case["value"])
    if operation == "section":
        return edit_section(original, modified, case["field"], case["value"])
    if operation == "numbering":
        return edit_numbering(original, modified, case["field"], case["value"])
    if operation == "add_custom_xml":
        return add_custom_xml(original, modified, case["id"], case["value"])
    if operation == "remove_thumbnail":
        return remove_thumbnail(original, modified)
    if operation == "relationship":
        return renumber_media_relationship(original, modified, case["index"])
    raise ValueError(f"Unknown structural fixture operation: {operation}")


def build_structural_corpus(config: Path, templates: Path, output: Path) -> Path:
    """Create DOCX pairs, verify package deltas and publish ground truth."""
    cases = read_json(config)
    sources = catalog_sources(templates)
    if not isinstance(cases, list) or not cases:
        raise ValueError("Expected a non-empty list of structural cases")
    with new_output(output) as stage:
        records = []
        seen = set()
        for case in cases:
            case_id, template_id = case["id"], case["template_id"]
            if not ID_PATTERN.fullmatch(case_id) or case_id in seen:
                raise ValueError(f"Invalid or duplicate case ID: {case_id}")
            seen.add(case_id)
            folder = stage / "pairs" / case_id
            folder.mkdir(parents=True)
            original, modified = folder / "original.docx", folder / "modified.docx"
            source = sources[template_id]
            profile = "catalog_docx"
            if case["operation"] == "numbering":
                prepare_numbering_source(
                    source, original, vietnamese=template_id.startswith("vi-")
                )
                profile = "catalog_docx_with_activated_numbering"
            else:
                shutil.copyfile(source, original)
            change = _edit(case, original, modified)
            parts = changed_package_parts(original, modified)
            expected = {key: sorted(change.get(key, [])) for key in parts}
            if parts != expected:
                raise ValueError(f"Unexpected package delta in {case_id}: {parts}")
            evidence = {
                "schema_version": "0.1.0",
                "evidence_id": f"{case_id}-001",
                "source": "fixture_verification",
                "observation_type": change["change_type"],
                "location": change["location"],
                "values": {"original": change["before"], "modified": change["after"]},
                "documents": {
                    "original_sha256": sha256(original),
                    "modified_sha256": sha256(modified),
                },
            }
            if "unit" in change:
                evidence["unit"] = change["unit"]
            report = folder / "ground_truth.json"
            write_json(
                report,
                {
                    "annotation_method": "authored_structural_fixture",
                    "pair_id": case_id,
                    "template_id": template_id,
                    "source_id": SOURCE_ID,
                    "source_profile": profile,
                    "template_sha256": sha256(source),
                    "original": {
                        "file": original.name,
                        "sha256": evidence["documents"]["original_sha256"],
                    },
                    "modified": {
                        "file": modified.name,
                        "sha256": evidence["documents"]["modified_sha256"],
                    },
                    "package_delta": parts,
                    "evidence": evidence,
                },
            )
            records.append(
                {
                    "pair_id": case_id,
                    "template_id": template_id,
                    "source_profile": profile,
                    "change_type": change["change_type"],
                    "location_kind": change["location"]["kind"],
                    "original": original.relative_to(stage).as_posix(),
                    "modified": modified.relative_to(stage).as_posix(),
                    "ground_truth": report.relative_to(stage).as_posix(),
                    **evidence["documents"],
                }
            )
        hashes = {(row["original_sha256"], row["modified_sha256"]) for row in records}
        if len(hashes) != len(records) or any(
            before == after for before, after in hashes
        ):
            raise ValueError(
                "Structural fixtures contain duplicate or unmodified pairs"
            )
        write_json(
            stage / "manifest.json",
            {
                "manifest_version": "0.1.0",
                "purpose": "week04_structural_regression",
                "pair_count": len(records),
                "case_config_sha256": sha256(config),
                "catalog_sha256": sha256(templates / "catalog.json"),
                "counts_by_change_type": dict(
                    Counter(row["change_type"] for row in records)
                ),
                "pairs": records,
            },
        )
    return output / "manifest.json"
