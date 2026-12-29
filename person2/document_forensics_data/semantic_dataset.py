"""Author labelled semantic changes and materialize their DOCX ground truth."""

import json
import random
import shutil
from collections import Counter
from collections.abc import Iterator
from pathlib import Path

from .dataset_io import new_output, read_json, write_json
from .docx_io import open_docx, write_docx, write_edited_docx
from .generator import sha256
from .templates import catalog_sources

LABELS = ("LOW", "MEDIUM", "HIGH")
SPLITS = ("train", "validation", "test")
SOURCE = "original_synthetic_week06"


def _group_split(catalog: list[dict], seed: int) -> dict[str, str]:
    rng = random.Random(seed)
    result = {}
    for language in ("vi", "en"):
        group = sorted(
            row["template_id"] for row in catalog if row["language"] == language
        )
        if len(group) != 10:
            raise ValueError("The Week 6 split needs ten source templates per language")
        rng.shuffle(group)
        result.update(
            {
                template_id: SPLITS[0 if index < 6 else 1 if index < 8 else 2]
                for index, template_id in enumerate(group)
            }
        )
    return result


def _minimal_edit(before: str, after: str) -> tuple[int, str, str]:
    start = 0
    limit = min(len(before), len(after))
    while start < limit and before[start] == after[start]:
        start += 1
    end = 0
    while end < limit - start and before[-end - 1] == after[-end - 1]:
        end += 1
    return start, before[start : len(before) - end], after[start : len(after) - end]


def _rows(
    cards: dict, templates: dict[str, dict], groups: dict[str, str]
) -> Iterator[dict]:
    if Counter(card["id"] for card in cards["templates"]) != Counter(templates.keys()):
        raise ValueError("Every Week 2 template must have exactly one annotation card")
    for card in cards["templates"]:
        template_id = card["id"]
        template = templates[template_id]
        if Counter(rule["label"] for rule in card["rules"]) != Counter(LABELS):
            raise ValueError(
                f"Template needs one rule for each impact level: {template_id}"
            )
        contexts = [section[1] for section in template["sections"]]
        for rule in card["rules"]:
            label, frame, alternatives = rule["label"], rule["clause"], rule["after"]
            if (
                frame.count("{value}") != 1
                or len(set(alternatives)) != 5
                or rule["before"] in alternatives
            ):
                raise ValueError(
                    f"Expected a single placeholder and five effective alternatives: {template_id}"
                )
            before_clause = frame.format(value=rule["before"])
            for index, alternative in enumerate(alternatives, start=1):
                after_clause = frame.format(value=alternative)
                intent_id = f"{template_id}-{label.lower()}-{index:02}"
                for view, prefix in (
                    ("standalone", ""),
                    ("embedded", contexts[0] + " "),
                ):
                    before, after = prefix + before_clause, prefix + after_clause
                    start, removed, inserted = _minimal_edit(before, after)
                    operation = (
                        "text_replacement"
                        if removed and inserted
                        else "text_deletion"
                        if removed
                        else "text_insertion"
                    )
                    yield {
                        "row_id": f"{intent_id}-{view}",
                        "intent_id": intent_id,
                        "view": view,
                        "template_id": template_id,
                        "source_id": SOURCE,
                        "language": template["language"],
                        "category": template["category"],
                        "split": groups[template_id],
                        "annotation_method": "authored_synthetic_impact_rule",
                        "label": label,
                        "label_reason": rule["reason"],
                        "change_type": operation,
                        "before_clause": before_clause,
                        "after_clause": after_clause,
                        "before_paragraph": before,
                        "after_paragraph": after,
                        "context": contexts[1],
                        "original_span": {
                            "start": start,
                            "end": start + len(removed),
                            "text": removed,
                        },
                        "modified_span": {
                            "start": start,
                            "end": start + len(inserted),
                            "text": inserted,
                        },
                    }


def _write_pairs(stage: Path, rows: list[dict], sources: dict[str, Path]) -> None:
    """Reuse each prepared Original across five edits, preserving DOCX package parts."""
    source_folder = stage / "originals"
    source_folder.mkdir()
    prepared = {}
    for row in rows:
        key = (row["template_id"], row["label"], row["view"])
        if key not in prepared:
            doc = open_docx(sources[row["template_id"]])
            doc.add_paragraph(row["before_paragraph"])
            original = source_folder / ("-".join(key).lower() + ".docx")
            write_docx(doc, original)
            prepared[key] = (original, sha256(original))
        original, original_hash = prepared[key]
        directory = stage / "pairs" / row["row_id"]
        directory.mkdir(parents=True)
        before, after = directory / "original.docx", directory / "modified.docx"
        shutil.copyfile(original, before)
        doc = open_docx(original)
        paragraph = doc.paragraphs[-1]
        if paragraph.text != row["before_paragraph"]:
            raise ValueError(f"Prepared Original differs from its row: {row['row_id']}")
        paragraph.runs[0].text = row["after_paragraph"]
        write_edited_docx(original, doc, after)
        if open_docx(after).paragraphs[-1].text != row["after_paragraph"]:
            raise ValueError(f"Reopened Modified differs from its row: {row['row_id']}")
        truth = directory / "ground_truth.json"
        row.update(
            {
                "original": before.relative_to(stage).as_posix(),
                "modified": after.relative_to(stage).as_posix(),
                "ground_truth": truth.relative_to(stage).as_posix(),
                "original_sha256": original_hash,
                "modified_sha256": sha256(after),
                "location": {
                    "body_paragraph_index": len(doc.paragraphs) - 1,
                    "run_index": 0,
                },
            }
        )
        write_json(truth, row)


def build_semantic_corpus(
    cards_path: Path, config_path: Path, templates: Path, output: Path
) -> Path:
    """Create 600 contextual rows and one independently reopened DOCX pair per row."""
    cards = read_json(cards_path)
    sources = catalog_sources(templates)
    catalog = read_json(templates / "catalog.json")
    if sha256(config_path) != catalog["authored_config_sha256"]:
        raise ValueError("Template configuration differs from the source DOCX catalog")
    source_details = {row["id"]: row for row in read_json(config_path)}
    groups = _group_split(catalog["templates"], cards["seed"])
    rows = list(_rows(cards, source_details, groups))
    if len(rows) != 600 or len(
        {(row["before_paragraph"], row["after_paragraph"]) for row in rows}
    ) != len(rows):
        raise ValueError("Expected 600 distinct paragraph change pairs")
    with new_output(output) as stage:
        _write_pairs(stage, rows, sources)
        if len(
            {(row["original_sha256"], row["modified_sha256"]) for row in rows}
        ) != len(rows):
            raise ValueError("Generated DOCX pairs are duplicated")
        corpus = stage / "changes.jsonl"
        with corpus.open("w", encoding="utf-8", newline="\n") as stream:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        hard = [
            row["row_id"]
            for row in rows
            if row["view"] == "standalone"
            and row["label"] == "HIGH"
            and max(
                len(row["original_span"]["text"]), len(row["modified_span"]["text"])
            )
            <= 4
        ]
        write_json(
            stage / "manifest.json",
            {
                "dataset_version": "0.1.0",
                "source_id": SOURCE,
                "seed": cards["seed"],
                "row_count": len(rows),
                "intent_count": len({row["intent_id"] for row in rows}),
                "template_count": len(groups),
                "counts_by_label": dict(Counter(row["label"] for row in rows)),
                "counts_by_change_type": dict(
                    Counter(row["change_type"] for row in rows)
                ),
                "counts_by_split": dict(Counter(row["split"] for row in rows)),
                "template_splits": dict(sorted(groups.items())),
                "context_fixture_ids": hard,
                "cards_sha256": sha256(cards_path),
                "corpus_sha256": sha256(corpus),
            },
        )
    return output / "manifest.json"
