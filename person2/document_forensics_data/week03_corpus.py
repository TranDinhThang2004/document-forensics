"""Assemble Week 3 ground truth without depending on a forensics parser."""

import shutil
from collections import Counter
from collections.abc import Iterator
from pathlib import Path
from tempfile import TemporaryDirectory

from .corpus import EDIT_KINDS
from .dataset_io import new_output, read_json, write_json
from .generator import EditSpec, Operation, sha256
from .image_fixtures import ImageGeometryEdit, ImageRelationshipEdit
from .multi_text import MultiTextEdit, TextInstruction
from .structured_edits import ImageEdit, StructuredEdit, generate_structured_pair
from .table_rows import TableRowEdit
from .templates import ID_PATTERN, SOURCE_ID, catalog_sources

CONTROL_EVENTS = {"image_relationship_change", "run_formatting"}


def _within(root: Path, relative: str) -> Path:
    path = Path(relative)
    if path.anchor or ".." in path.parts:
        raise ValueError(
            f"Expected an artifact path relative to its dataset directory: {relative}"
        )
    resolved = (root / path).resolve()
    if not resolved.is_relative_to(root.resolve()):
        raise ValueError(f"Artifact path escapes its dataset directory: {relative}")
    return resolved


def _case_id(value: str) -> str:
    if not ID_PATTERN.fullmatch(value):
        raise ValueError(f"Invalid fixture ID: {value}")
    return value


def _normalize_changes(truth: dict) -> list[dict]:
    if "changes" in truth:
        return [
            {
                "change_type": change["change_type"],
                "location": change["location"],
                "before": change["original_span"],
                "after": change["modified_span"],
            }
            if "original_span" in change
            else change
            for change in truth["changes"]
        ]
    kind = truth["change_type"]
    if kind.startswith("text_"):
        return [
            {
                "change_type": kind,
                "location": truth["location"],
                "before": {
                    key: truth["original"][key] for key in ("start", "end", "text")
                },
                "after": {
                    key: truth["modified"][key] for key in ("start", "end", "text")
                },
            }
        ]
    return [
        {
            "change_type": kind,
            "location": truth["location"],
            "before": truth["before"],
            "after": truth["after"],
        }
    ]


def _publish(
    root: Path,
    pair_id: str,
    source: Path,
    modified: Path,
    template_id: str,
    changes: list[dict],
    provenance: str,
    *,
    expected_hashes: tuple[str, str] | None = None,
) -> dict:
    target = root / pair_id
    target.mkdir(parents=True)
    original_file, modified_file = target / "original.docx", target / "modified.docx"
    shutil.copyfile(source, original_file)
    shutil.copyfile(modified, modified_file)
    original_hash, modified_hash = sha256(original_file), sha256(modified_file)
    if expected_hashes and expected_hashes != (original_hash, modified_hash):
        raise ValueError(f"Published files differ from expected SHA-256: {pair_id}")
    if bool(changes) == (original_hash == modified_hash):
        raise ValueError(f"Expected changes disagree with pair identity: {pair_id}")
    content_count = sum(
        change["change_type"] not in CONTROL_EVENTS for change in changes
    )
    report = target / "ground_truth.json"
    write_json(
        report,
        {
            "schema_version": "0.1.0",
            "annotation_method": provenance,
            "pair_id": pair_id,
            "template_id": template_id,
            "source_id": SOURCE_ID,
            "original": {"file": original_file.name, "sha256": original_hash},
            "modified": {"file": modified_file.name, "sha256": modified_hash},
            "changes": changes,
            "content_event_count": content_count,
        },
    )
    return {
        "pair_id": pair_id,
        "template_id": template_id,
        "source_id": SOURCE_ID,
        "ground_truth": report.relative_to(root).as_posix(),
        "original": original_file.relative_to(root).as_posix(),
        "modified": modified_file.relative_to(root).as_posix(),
        "original_sha256": original_hash,
        "modified_sha256": modified_hash,
        "change_types": [change["change_type"] for change in changes],
        "change_count": len(changes),
        "content_event_count": content_count,
    }


def _reuse_week02(
    stage: Path, dataset: Path, sources: dict[str, Path]
) -> Iterator[dict]:
    manifest = read_json(dataset / "manifest.json")
    if manifest["purpose"] != "week02_controlled_synthetic_fixture_pairs":
        raise ValueError("Expected the Week 2 curated dataset")
    for row in manifest["pairs"]:
        group, case = row["pair_id"].split("/")
        if group not in ("text", *EDIT_KINDS):
            raise ValueError(f"Unknown Week 2 fixture group: {group}")
        pair_id = f"week02/{group}/{_case_id(case)}"
        old_truth = read_json(_within(dataset, row["ground_truth"]))
        template_id = row["template_id"]
        hashes = (row["original_sha256"], row["modified_sha256"])
        if (
            template_id != old_truth["template_id"]
            or old_truth["source_id"] != SOURCE_ID
            or old_truth["change_type"] != row["change_type"]
            or hashes
            != (old_truth["original"]["sha256"], old_truth["modified"]["sha256"])
            or hashes[0] != sha256(sources[template_id])
        ):
            raise ValueError(
                f"Week 2 provenance does not match the current corpus: {row['pair_id']}"
            )
        yield _publish(
            stage,
            pair_id,
            _within(dataset, row["original"]),
            _within(dataset, row["modified"]),
            template_id,
            _normalize_changes(old_truth),
            "week02_synthetic_fixture",
            expected_hashes=hashes,
        )


def _new_edits(config: dict) -> Iterator[tuple[str, str, StructuredEdit]]:
    for case in config["multi_text"]:
        instructions = tuple(
            TextInstruction(
                EditSpec(
                    Operation(edit["operation"]), edit["anchor"], edit.get("text", "")
                ),
                edit.get("occurrence"),
            )
            for edit in case["edits"]
        )
        yield (
            f"week03/multi-text/{_case_id(case['id'])}",
            case["template_id"],
            MultiTextEdit(instructions),
        )
    for case in config["table_rows"]:
        edit = TableRowEdit(
            case["table"], case["row"], tuple(case["values"]), case["add"]
        )
        yield f"week03/table/{_case_id(case['id'])}", case["template_id"], edit
    for case in config["images"]:
        kind, index = case["kind"], case["index"]
        if kind == "media":
            edit = ImageEdit(index, case["before_percent"], case["after_percent"])
        elif kind == "geometry":
            edit = ImageGeometryEdit(index, case["width_emu"], case["height_emu"])
        elif kind == "relationship":
            edit = ImageRelationshipEdit(index)
        else:
            raise ValueError(f"Unknown image fixture kind: {kind}")
        yield f"week03/image/{_case_id(case['id'])}", case["template_id"], edit


def _publish_reviews(stage: Path, config: dict, records: list[dict]) -> None:
    pair_ids = {row["pair_id"] for row in records}
    reviews = config["reviews"]
    review_ids = [row["pair_id"] for row in reviews]
    if len(review_ids) != len(set(review_ids)) or set(review_ids) - pair_ids:
        raise ValueError("Review annotations must refer to unique, published pair IDs")
    write_json(
        stage / "difficult_cases.json",
        {
            "annotation_method": "authored_synthetic_review_notes",
            "review_count": len(reviews),
            "pairs": reviews,
        },
    )


def build_week03_cases(
    config_path: Path, templates: Path, week02_dataset: Path, output: Path
) -> Path:
    """Publish the carried-forward and new exact-diff regression pairs."""
    config = read_json(config_path)
    sources = catalog_sources(templates)
    with new_output(output) as stage:
        records = list(_reuse_week02(stage, week02_dataset, sources))
        carried_count = len(records)
        with TemporaryDirectory(dir=stage) as scratch:
            for pair_id, template_id, edit in _new_edits(config):
                report = generate_structured_pair(
                    sources[template_id],
                    Path(scratch) / pair_id,
                    edit,
                    template_id=template_id,
                )
                truth = read_json(report)
                hashes = (truth["original"]["sha256"], truth["modified"]["sha256"])
                records.append(
                    _publish(
                        stage,
                        pair_id,
                        report.parent / truth["original"]["file"],
                        report.parent / truth["modified"]["file"],
                        template_id,
                        _normalize_changes(truth),
                        "week03_synthetic_fixture",
                        expected_hashes=hashes,
                    )
                )
        for case in config["unchanged"]:
            template_id = case["template_id"]
            source = sources[template_id]
            source_hash = sha256(source)
            records.append(
                _publish(
                    stage,
                    f"week03/unchanged/{_case_id(case['id'])}",
                    source,
                    source,
                    template_id,
                    [],
                    "byte_identical_control",
                    expected_hashes=(source_hash, source_hash),
                )
            )
        unique_pairs = {
            (row["original_sha256"], row["modified_sha256"]) for row in records
        }
        if (
            len(unique_pairs) != len(records)
            or len(records) != config["expected_pair_count"]
        ):
            raise ValueError(
                "Duplicate pairs or pair count differs from the case configuration"
            )
        _publish_reviews(stage, config, records)
        write_json(
            stage / "manifest.json",
            {
                "manifest_version": "0.1.0",
                "purpose": "week03_exact_diff_regression",
                "pair_count": len(records),
                "carried_forward_pair_count": carried_count,
                "new_pair_count": len(records) - carried_count,
                "template_count": len({row["template_id"] for row in records}),
                "byte_identical_count": sum(
                    row["change_count"] == 0 for row in records
                ),
                "zero_content_event_pair_count": sum(
                    row["content_event_count"] == 0 for row in records
                ),
                "counts_by_change_type": dict(
                    Counter(kind for row in records for kind in row["change_types"])
                ),
                "difficult_cases": "difficult_cases.json",
                "case_config_sha256": sha256(config_path),
                "week02_manifest_sha256": sha256(week02_dataset / "manifest.json"),
                "pairs": records,
            },
        )
    return output / "manifest.json"
