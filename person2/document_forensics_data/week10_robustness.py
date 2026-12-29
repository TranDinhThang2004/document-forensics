"""Build DOCX quality and mixed-edit fixtures for comparator acceptance."""

import shutil
from pathlib import Path

from .dataset_io import new_output, read_json, write_json
from .docx_io import open_docx, write_docx, write_edited_docx
from .fingerprint_corpus import _metadata, verify_fingerprint_corpus
from .generator import sha256
from .structural_corpus import changed_package_parts
from .templates import ID_PATTERN
from .week09_release import SIDES, corpus_path


def _visible_body(document) -> tuple:
    return (
        tuple(paragraph.text for paragraph in document.paragraphs),
        tuple(
            tuple(tuple(cell.text for cell in row.cells) for row in table.rows)
            for table in document.tables
        ),
    )


def _add_noise(source: Path, target: Path, noise: str) -> None:
    if noise == "metadata":
        _metadata(source, target, "last_modified_by")
        return
    doc = open_docx(source)
    if noise == "resave":
        write_docx(doc, target)
    elif noise == "format":
        run = doc.paragraphs[0].runs[0]
        run.italic = not bool(run.italic)
        write_edited_docx(source, doc, target)
    else:
        raise ValueError(f"Unsupported robustness operation: {noise}")


def build_robustness(
    fixtures: Path, fingerprint: Path, config: Path, output: Path
) -> Path:
    """Verify inherited noise controls and combine authored content edits with DOCX noise."""
    checked = verify_fingerprint_corpus(fingerprint)
    if checked["raw_verified"] != checked["expected"] or not checked["expected"]:
        raise ValueError("Run the Week 8 fixture generator before this suite")
    inherited = read_json(fingerprint / "manifest.json")["cases"]
    original = corpus_path(fixtures, "original.docx")
    base = _visible_body(open_docx(original))
    catalog = {
        row["modified"]: row for row in read_json(fixtures / "catalog.json")["cases"]
    }
    with new_output(output) as stage:
        entries = []
        ids = {row["case_id"] for row in inherited}
        for case in read_json(config):
            case_id = case["id"]
            if not ID_PATTERN.fullmatch(case_id) or case_id in ids:
                raise ValueError(f"Invalid or duplicate robustness case: {case_id}")
            ids.add(case_id)
            source = corpus_path(fixtures, case["source"])
            event = catalog[case["source"]]
            kind = (
                "none" if event["change_type"] == "unchanged" else event["change_type"]
            )
            if kind != case["content_change"]:
                raise ValueError(f"Wrong source label for {case_id}")
            folder = stage / "pairs" / case_id
            folder.mkdir(parents=True)
            before, after = folder / "original.docx", folder / "modified.docx"
            shutil.copyfile(original, before)
            _add_noise(source, after, case["noise"])
            changed = _visible_body(open_docx(after))
            if changed != _visible_body(open_docx(source)):
                raise ValueError(
                    f"Noise operation changed authored body content: {case_id}"
                )
            content_shape = (changed[0] != base[0], changed[1] != base[1])
            expected = (kind == "text_replacement", kind == "table_cell_edit")
            if content_shape != expected:
                raise ValueError(f"Body or table expectation failed: {case_id}")
            delta = changed_package_parts(source, after)
            if case["noise"] == "metadata" and delta != {
                "added_parts": [],
                "removed_parts": [],
                "changed_parts": ["docProps/core.xml"],
            }:
                raise ValueError(
                    f"Metadata changed unexpected package parts: {case_id}"
                )
            if case["noise"] == "format" and delta != {
                "added_parts": [],
                "removed_parts": [],
                "changed_parts": ["word/document.xml"],
            }:
                raise ValueError(
                    f"Formatting changed unexpected package parts: {case_id}"
                )
            record = {
                "case_id": case_id,
                "source_fixture": case["source"],
                "noise": case["noise"],
                "noise_package_delta": delta,
                "expected_content_events": [] if kind == "none" else [event],
                "original": before.relative_to(stage).as_posix(),
                "modified": after.relative_to(stage).as_posix(),
                "raw_sha256": {
                    side: sha256(path)
                    for side, path in zip(SIDES, (before, after), strict=True)
                },
            }
            truth = folder / "ground_truth.json"
            write_json(truth, record)
            entries.append(
                {**record, "ground_truth": truth.relative_to(stage).as_posix()}
            )
        write_json(
            stage / "manifest.json",
            {
                "scope": "authored_docx_robustness",
                "fingerprint_cases": checked["expected"],
                "fingerprint_manifest_sha256": sha256(fingerprint / "manifest.json"),
                "fingerprint_case_ids": [row["case_id"] for row in inherited],
                "mixed_and_control_cases": entries,
                "total_pairs": len(inherited) + len(entries),
                "comparator_checks": {"status": "not_run", "checked_pairs": 0},
            },
        )
    return output / "manifest.json"
