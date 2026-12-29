"""Publish the Week 2 pair manifest from actual generator outputs."""

from collections import Counter
from pathlib import Path

from .dataset_io import new_output, read_json, write_json
from .generator import sha256
from .structured_edits import (
    CellAddress,
    FormatEdit,
    ImageEdit,
    TableEdit,
    generate_structured_pair,
)
from .templates import CATALOG_NAME, catalog_sources, write_text_pairs

EDIT_KINDS = ("table", "image", "format")


def write_structured_pairs(
    cases: list[dict], kind: str, sources: dict[str, Path], output: Path
) -> list[Path]:
    """Resolve experiment specifications and apply each selected kind in isolation."""
    reports = []
    for case in cases:
        template_id = case["template_id"]
        if kind == "table":
            edit = TableEdit(
                tuple(CellAddress(*address) for address in case["path"]),
                case["before"],
                case["after"],
            )
        elif kind == "image":
            edit = ImageEdit(
                case["index"], case["before_percent"], case["after_percent"]
            )
        elif kind == "format":
            edit = FormatEdit(
                case["paragraph_text"],
                case["run_index"],
                case["attribute"],
                case["value"],
            )
        else:
            raise ValueError(f"Unsupported structured case family: {kind}")
        reports.append(
            generate_structured_pair(
                sources[template_id],
                output / template_id,
                edit,
                template_id=template_id,
            )
        )
    return reports


def build_pairs(
    config: Path, edits: Path, templates: Path, output: Path, seed: int
) -> Path:
    """Generate one complete Week 2 dataset and index all published artifacts."""
    sources = catalog_sources(templates)
    catalog = read_json(templates / CATALOG_NAME)
    edit_groups = read_json(edits)
    with new_output(output) as stage:
        reports = write_text_pairs(config, templates, sources, stage / "text", seed)
        for kind in EDIT_KINDS:
            reports.extend(
                write_structured_pairs(edit_groups[kind], kind, sources, stage / kind)
            )
        records = []
        for report in reports:
            truth = read_json(report)
            folder = report.parent.relative_to(stage)
            records.append(
                {
                    "pair_id": folder.as_posix(),
                    "template_id": truth["template_id"],
                    "source_id": truth["source_id"],
                    "ground_truth": report.relative_to(stage).as_posix(),
                    "change_type": truth["change_type"],
                    "original": (folder / truth["original"]["file"]).as_posix(),
                    "modified": (folder / truth["modified"]["file"]).as_posix(),
                    "original_sha256": truth["original"]["sha256"],
                    "modified_sha256": truth["modified"]["sha256"],
                }
            )
        if any(
            row["original_sha256"] != sha256(sources[row["template_id"]])
            for row in records
        ):
            raise ValueError("A source document changed during pair generation")
        modified_hashes = {row["modified_sha256"] for row in records}
        original_hashes = {row["original_sha256"] for row in records}
        if modified_hashes & original_hashes or len(modified_hashes) != len(records):
            raise ValueError(
                "Generated dataset contains duplicate or unchanged modified files"
            )
        write_json(
            stage / "manifest.json",
            {
                "manifest_version": "0.1.0",
                "purpose": "week02_controlled_synthetic_fixture_pairs",
                "template_count": len(sources),
                "pair_count": len(records),
                "unique_modified_count": len(modified_hashes),
                "text_seed": seed,
                "template_config_sha256": sha256(config),
                "structured_config_sha256": sha256(edits),
                "source_catalog_sha256": sha256(templates / CATALOG_NAME),
                "counts_by_source_language": dict(
                    Counter(row["language"] for row in catalog["templates"])
                ),
                "counts_by_change_type": dict(
                    Counter(row["change_type"] for row in records)
                ),
                "pairs": records,
            },
        )
    return output / "manifest.json"
