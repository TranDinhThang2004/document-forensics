"""Materialize authorized and unauthorized synthetic comparison workflows."""

import json
import re
import shutil
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from docx.shared import Inches

from .dataset_io import new_output, read_json, write_json
from .docx_io import open_docx, write_docx
from .generator import sha256
from .graphics import progress_image
from .risk_features import extract_risk_features
from .semantic_experiment import load_corpus
from .structure_edits import edit_section, edit_story
from .structured_edits import CellAddress, FormatEdit, ImageEdit, TableEdit
from .templates import ID_PATTERN

LABELS = {"normal", "tampered"}
REVIEW_CHART_BEFORE = 60
REVIEW_CHART_AFTER = 80


def _file(dataset: Path, row: dict, side: str) -> Path:
    path = (dataset / row[side]).resolve()
    if (
        not path.is_relative_to(dataset.resolve())
        or sha256(path) != row[f"{side}_sha256"]
    ):
        raise ValueError(f"Unverified source DOCX for {row['row_id']}")
    return path


def _with_chart(path: Path, vietnamese: bool) -> int:
    document = open_docx(path)
    index = len(document.inline_shapes)
    document.add_paragraph(
        "Tiến độ rà soát hồ sơ" if vietnamese else "Review progress", style="Caption"
    )
    document.add_picture(progress_image(REVIEW_CHART_BEFORE), width=Inches(2))
    write_docx(document, path)
    return index


def _table_case(document, vietnamese: bool) -> TableEdit:
    candidates = []
    for number, row in enumerate(document.tables[0].rows):
        if number == 0:
            continue
        for column, cell in enumerate(row.cells):
            if cell.grid_span != 1 or cell._tc.vMerge is not None or cell.tables:
                continue
            if (
                len(cell.paragraphs) == 1
                and len(cell.paragraphs[0].runs) == 1
                and cell.text
            ):
                candidates.append(
                    (CellAddress(0, number, column + row.grid_cols_before), cell.text)
                )
    if not candidates:
        raise ValueError("No editable source table cell")
    for address, value in candidates:
        if re.search(r"\d+", value):
            after = re.sub(
                r"\d+",
                lambda match: str(int(match[0]) + 1).zfill(len(match[0])),
                value,
                count=1,
            )
            return TableEdit((address,), value, after)
    address, value = candidates[-1]
    return TableEdit(
        (address,), value, "Đang đối chiếu" if vietnamese else "Review pending"
    )


def _extra(
    kind: str, current: Path, updated: Path, vietnamese: bool, image_index: int | None
) -> dict:
    document = open_docx(current)
    if kind == "header":
        old = document.sections[0].header.paragraphs[0].text
        return edit_story(
            current,
            updated,
            "header",
            old + (" | Bản rà soát" if vietnamese else " | Review copy"),
        )
    if kind == "section":
        margin = document.sections[0].top_margin
        return edit_section(current, updated, "top_margin", margin.twips + 240)
    if kind == "format":
        edit = FormatEdit(document.paragraphs[0].text, 0, "bold", True)
    elif kind == "table":
        edit = _table_case(document, vietnamese)
    elif kind == "image" and image_index is not None:
        edit = ImageEdit(image_index, REVIEW_CHART_BEFORE, REVIEW_CHART_AFTER)
    else:
        raise ValueError(f"Unrecognized or incomplete scenario edit: {kind}")
    return {"change_type": edit.change_type, **edit.apply(current, updated)}


def _case(profile: dict, row: dict, source: Path, folder: Path) -> dict:
    folder.mkdir(parents=True)
    original, modified = folder / "original.docx", folder / "modified.docx"
    shutil.copyfile(_file(source, row, "original"), original)
    shutil.copyfile(
        _file(source, row, "modified" if profile["use_modified"] else "original"),
        modified,
    )
    vietnamese = row["language"] == "vi"
    events = []
    if profile["use_modified"]:
        events.append(
            {
                "change_type": row["change_type"],
                "location": row["location"],
                "before": row["before_clause"],
                "after": row["after_clause"],
                "original_span": row["original_span"],
                "modified_span": row["modified_span"],
            }
        )
    image_index = None
    if "image" in profile["extras"]:
        image_index = _with_chart(original, vietnamese)
        if _with_chart(modified, vietnamese) != image_index:
            raise ValueError("Prepared chart indices differ")
    with TemporaryDirectory(dir=folder) as current:
        updated = Path(current) / "next.docx"
        for kind in profile["extras"]:
            events.append(_extra(kind, modified, updated, vietnamese, image_index))
            updated.replace(modified)
    for index, event in enumerate(events, start=1):
        event["event_id"] = f"change-{index:02}"
    old, new = open_docx(original), open_docx(modified)
    position = row["location"]["body_paragraph_index"]
    paragraph = (
        row["after_paragraph"] if profile["use_modified"] else row["before_paragraph"]
    )
    if (
        old.paragraphs[position].text != row["before_paragraph"]
        or new.paragraphs[position].text != paragraph
    ):
        raise ValueError(
            "The persisted semantic evidence differs from source ground truth"
        )
    old_hash, new_hash = sha256(original), sha256(modified)
    if bool(events) != (old_hash != new_hash):
        raise ValueError("Edited DOCX and generated evidence disagree")
    features = extract_risk_features(events, len(old.paragraphs))
    if features.unsupported_event_count:
        raise ValueError("A generated change has no risk feature mapping")
    return {
        "original_sha256": old_hash,
        "modified_sha256": new_hash,
        "body_paragraph_count": len(old.paragraphs),
        "events": events,
        "features": features.values,
    }


def build_risk_dataset(config_path: Path, semantic_dataset: Path, output: Path) -> Path:
    """Create verified pairs with scenario provenance outside features."""
    semantic_manifest, source_rows = load_corpus(semantic_dataset)
    config = read_json(config_path)
    profiles = config["profiles"]
    if (
        Counter(item["label"] for item in profiles) != {"normal": 6, "tampered": 6}
        or len({item["id"] for item in profiles}) != len(profiles)
        or not all(ID_PATTERN.fullmatch(item["id"]) for item in profiles)
    ):
        raise ValueError("Expected twelve distinct, balanced scenario profiles")
    lookup = {(row["intent_id"], row["view"]): row for row in source_rows}
    with new_output(output) as stage:
        rows, ownership, pairs = [], {}, set()
        for template_id, split in semantic_manifest["template_splits"].items():
            if not ID_PATTERN.fullmatch(template_id):
                raise ValueError("Template ID is not portable")
            for profile in profiles:
                severity, intent_number, view = profile["selection"]
                source = lookup[
                    (f"{template_id}-{severity.lower()}-{intent_number:02}", view)
                ]
                row_id = f"{template_id}-{profile['id']}"
                folder = stage / "pairs" / row_id
                row = {
                    "row_id": row_id,
                    "template_id": template_id,
                    "split": split,
                    "language": source["language"],
                    "label": profile["label"],
                    "scenario": profile["id"],
                    "scenario_provenance": profile["provenance"],
                    "source_row_id": source["row_id"],
                    "annotation_method": "authored_authorization_scenario",
                    "original": (folder / "original.docx")
                    .relative_to(stage)
                    .as_posix(),
                    "modified": (folder / "modified.docx")
                    .relative_to(stage)
                    .as_posix(),
                    "ground_truth": (folder / "ground_truth.json")
                    .relative_to(stage)
                    .as_posix(),
                    **_case(profile, source, semantic_dataset, folder),
                }
                key = (row["original_sha256"], row["modified_sha256"])
                if key in pairs or any(
                    ownership.setdefault(digest, split) != split for digest in key
                ):
                    raise ValueError(
                        "Risk corpus contains duplicate pairs or documents across splits"
                    )
                pairs.add(key)
                write_json(folder / "ground_truth.json", row)
                rows.append(row)
        index = stage / "features.jsonl"
        with index.open("w", encoding="utf-8", newline="\n") as stream:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        write_json(
            stage / "manifest.json",
            {
                "dataset_version": "1.0.0",
                "scope": "controlled_synthetic_authorization_workflows",
                "feature_rows": len(rows),
                "template_count": len(semantic_manifest["template_splits"]),
                "counts_by_label": dict(Counter(row["label"] for row in rows)),
                "counts_by_split": dict(Counter(row["split"] for row in rows)),
                "template_splits": semantic_manifest["template_splits"],
                "profile_count": len(profiles),
                "model_seed": config["seed"],
                "profiles_sha256": sha256(config_path),
                "source_corpus_sha256": semantic_manifest["corpus_sha256"],
                "features_sha256": sha256(index),
            },
        )
    return output / "manifest.json"
