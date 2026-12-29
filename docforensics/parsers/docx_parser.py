from __future__ import annotations

import hashlib
from datetime import datetime
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from docx import Document
from docx.blkcntnr import BlockItemContainer
from docx.oxml.ns import qn
from docx.table import _Cell
from docx.text.paragraph import Paragraph
from docx.text.run import Run

from docforensics.parsers.ooxml import (
    numbering_definitions,
    package_inventory,
    paragraph_numbering,
    style_definitions,
    xml_value,
)

SCHEMA_VERSION = "normalized-document-v1"


def parse_docx(path: str | Path) -> dict[str, Any]:
    docx_path, content = _read_docx(path)
    document = Document(BytesIO(content))
    body = _extract_blocks(document, "", {"scope": "body"})
    return {
        "schema_version": SCHEMA_VERSION,
        "source": _source(docx_path, content),
        "metadata": _extract_core_metadata(document),
        "body": body,
        "sections": _extract_sections(document, body["blocks"]),
        "styles": style_definitions(document),
        "numbering": numbering_definitions(document),
        "package": package_inventory(content),
    }


def inspect_docx(path: str | Path) -> dict[str, Any]:
    """Inspect the ZIP package and its metadata without normalizing the body."""
    docx_path, content = _read_docx(path)
    document = Document(BytesIO(content))
    return {
        "source": _source(docx_path, content),
        "metadata": _extract_core_metadata(document),
        "package": package_inventory(content),
    }


def _read_docx(path: str | Path) -> tuple[Path, bytes]:
    docx_path = Path(path)
    if docx_path.suffix.lower() != ".docx":
        raise ValueError(f"Expected a .docx file, got: {docx_path}")
    return docx_path, docx_path.read_bytes()


def _source(path: Path, content: bytes) -> dict[str, str]:
    return {"filename": path.name, "sha256": hashlib.sha256(content).hexdigest()}


def _extract_blocks(
    container: Any, prefix: str, location: dict[str, Any]
) -> dict[str, Any]:
    paragraphs = []
    tables = []
    blocks = []
    for item in container.iter_inner_content():
        if isinstance(item, Paragraph):
            index = len(paragraphs)
            block_id = f"{prefix}p-{index:04d}"
            paragraphs.append(
                _extract_paragraph(
                    item, block_id, index, {**location, "paragraph_index": index}
                )
            )
            kind = "paragraph"
        else:
            index = len(tables)
            block_id = f"{prefix}tbl-{index:04d}"
            table_location = {**location, "table_index": index}
            if location["scope"] == "table_cell":
                table_location["parent_cell_id"] = prefix.removesuffix("-")
            tables.append(_extract_table(item, block_id, index, table_location))
            kind = "table"
        blocks.append({"id": block_id, "type": kind, "order": len(blocks)})
    return {"paragraphs": paragraphs, "tables": tables, "blocks": blocks}


def _extract_paragraph(
    paragraph: Any, paragraph_id: str, order: int, location: dict[str, Any]
) -> dict[str, Any]:
    text = paragraph.text
    return {
        "id": paragraph_id,
        "order": order,
        "location": location,
        "text": text,
        "text_length": len(text),
        "style": _extract_paragraph_style(paragraph),
        "numbering": paragraph_numbering(paragraph),
        "runs": _extract_runs(paragraph, paragraph_id),
        "images": _extract_images(paragraph, paragraph_id),
        "page_hints": {
            "break_before": paragraph.paragraph_format.page_break_before,
            "explicit_break_count": len(paragraph._p.xpath('.//w:br[@w:type="page"]')),
            "rendered_break_count": len(
                paragraph._p.xpath(".//w:lastRenderedPageBreak")
            ),
        },
    }


def _extract_runs(paragraph: Any, paragraph_id: str) -> list[dict[str, Any]]:
    runs: list[dict[str, Any]] = []
    char_offset = 0
    ordered_runs = [
        run
        for item in paragraph.iter_inner_content()
        for run in ([item] if isinstance(item, Run) else item.runs)
    ]
    for run_index, run in enumerate(ordered_runs):
        text = run.text
        char_start = char_offset
        char_end = char_start + len(text)
        runs.append(
            {
                "id": f"{paragraph_id}-r-{run_index:04d}",
                "order": run_index,
                "text": text,
                "char_start": char_start,
                "char_end": char_end,
                "text_length": len(text),
                "style": _extract_run_style(run),
            }
        )
        char_offset = char_end
    return runs


def _extract_table(
    table: Any, table_id: str, order: int, location: dict[str, Any]
) -> dict[str, Any]:
    rows = []
    column_count = len(table.columns)
    for row_index, row in enumerate(table.rows):
        row_id = f"{table_id}-row-{row_index:04d}"
        cells = []
        column = row.grid_cols_before
        for tc in row._tr.tc_lst:
            cell = _Cell(tc, table)
            cell_id = f"{row_id}-cell-{column:04d}"
            cell_location = {
                **location,
                "scope": "table_cell",
                "row_index": row_index,
                "column_index": column,
            }
            width = cell.width
            cells.append(
                {
                    "id": cell_id,
                    "location": cell_location,
                    "row": row_index,
                    "column": column,
                    "text": cell.text,
                    "text_length": len(cell.text),
                    "grid_span": cell.grid_span,
                    "vertical_merge": tc.vMerge,
                    "width_twips": width.twips if width is not None else None,
                    **_extract_blocks(cell, f"{cell_id}-", cell_location),
                }
            )
            column += cell.grid_span
        column_count = max(column_count, column + row.grid_cols_after)
        rows.append(
            {"id": row_id, "order": row_index, "cell_count": len(cells), "cells": cells}
        )
    return {
        "id": table_id,
        "order": order,
        "location": location,
        "style": _extract_table_style(table),
        "row_count": len(rows),
        "column_count": column_count,
        "rows": rows,
    }


def _extract_images(paragraph: Paragraph, paragraph_id: str) -> list[dict[str, Any]]:
    images = []
    for drawing in paragraph._p.xpath(
        ".//w:drawing/wp:inline | .//w:drawing/wp:anchor"
    ):
        extent = drawing.find(qn("wp:extent"))
        properties = drawing.find(qn("wp:docPr"))
        for blip in drawing.iter(qn("a:blip")):
            for attribute in ("embed", "link"):
                relationship_id = blip.get(qn(f"r:{attribute}"))
                if relationship_id is None:
                    continue
                relationship = paragraph.part.rels.get(relationship_id)
                external = relationship.is_external if relationship else None
                asset = (
                    relationship.target_part if relationship and not external else None
                )
                target = None
                if external:
                    target = relationship.target_ref
                elif asset is not None:
                    target = str(asset.partname).lstrip("/")
                images.append(
                    {
                        "id": f"{paragraph_id}-img-{len(images):04d}",
                        "relationship_id": relationship_id,
                        "reference_type": attribute,
                        "placement": "inline"
                        if drawing.tag == qn("wp:inline")
                        else "floating",
                        "target": target,
                        "external": external,
                        "sha256": hashlib.sha256(asset.blob).hexdigest()
                        if asset
                        else None,
                        "content_type": asset.content_type if asset else None,
                        "width_emu": int(extent.get("cx"))
                        if extent is not None
                        else None,
                        "height_emu": int(extent.get("cy"))
                        if extent is not None
                        else None,
                        "alt_text": properties.get("descr")
                        if properties is not None
                        else None,
                    }
                )
    return images


def _extract_sections(
    document: Any, blocks: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    sections = []
    part_content = {}
    stories = {"header": {}, "footer": {}}
    block_start = 0
    for index, section in enumerate(document.sections):
        block_end = block_start + sum(1 for _ in section.iter_inner_content())
        normalized = {
            "id": f"sec-{index:04d}",
            "order": index,
            "body_block_ids": [block["id"] for block in blocks[block_start:block_end]],
            "start_type": str(section.start_type),
            "orientation": str(section.orientation),
            "different_first_page": section.different_first_page_header_footer,
            "odd_and_even_pages": document.settings.odd_and_even_pages_header_footer,
            "page_numbering": xml_value(section._sectPr.find(qn("w:pgNumType"))),
            "columns": xml_value(section._sectPr.find(qn("w:cols"))),
        }
        for dimension in (
            "page_width",
            "page_height",
            "top_margin",
            "bottom_margin",
            "left_margin",
            "right_margin",
            "header_distance",
            "footer_distance",
            "gutter",
        ):
            normalized[f"{dimension}_pt"] = _length_to_points(
                getattr(section, dimension)
            )
        for kind, inherited in stories.items():
            explicit = {
                ref.get(qn("w:type")): ref.get(qn("r:id"))
                for ref in section._sectPr.findall(qn(f"w:{kind}Reference"))
            }
            variants = {}
            for variant in ("default", "first", "even"):
                if variant in explicit:
                    inherited[variant] = explicit[variant]
                relationship_id = inherited.get(variant)
                part = document.part.related_parts.get(relationship_id)
                if part is None:
                    variants[variant] = None
                    continue
                part_name = str(part.partname).lstrip("/")
                if part_name not in part_content:
                    part_content[part_name] = _extract_blocks(
                        BlockItemContainer(part.element, SimpleNamespace(part=part)),
                        f"{Path(part_name).stem}-",
                        {"scope": kind, "part": part_name},
                    )
                variants[variant] = {
                    "relationship_id": relationship_id,
                    "part": part_name,
                    "inherited": variant not in explicit,
                    **part_content[part_name],
                }
            normalized[f"{kind}s"] = variants
        sections.append(normalized)
        block_start = block_end
    return sections


def _extract_core_metadata(document: Document) -> dict[str, Any]:
    props = document.core_properties
    return {
        "author": props.author or None,
        "category": props.category or None,
        "comments": props.comments or None,
        "content_status": props.content_status or None,
        "created": _format_datetime(props.created),
        "identifier": props.identifier or None,
        "keywords": props.keywords or None,
        "language": props.language or None,
        "last_modified_by": props.last_modified_by or None,
        "modified": _format_datetime(props.modified),
        "subject": props.subject or None,
        "title": props.title or None,
        "version": props.version or None,
        "revision": props.revision,
        "last_printed": _format_datetime(props.last_printed),
    }


def _extract_paragraph_style(paragraph: Any) -> dict[str, Any]:
    fmt = paragraph.paragraph_format
    alignment = paragraph.alignment
    spacing_rule = fmt.line_spacing_rule
    return {
        "style_id": paragraph.style.style_id if paragraph.style else None,
        "style_name": paragraph.style.name if paragraph.style else None,
        "alignment": str(alignment) if alignment is not None else None,
        "left_indent_pt": _length_to_points(fmt.left_indent),
        "right_indent_pt": _length_to_points(fmt.right_indent),
        "first_line_indent_pt": _length_to_points(fmt.first_line_indent),
        "space_before_pt": _length_to_points(fmt.space_before),
        "space_after_pt": _length_to_points(fmt.space_after),
        "line_spacing": fmt.line_spacing,
        "line_spacing_rule": str(spacing_rule) if spacing_rule is not None else None,
    }


def _extract_run_style(run: Any) -> dict[str, Any]:
    font = run.font
    color = font.color.rgb if font.color and font.color.rgb else None
    underline = font.underline
    rpr = run._r.rPr
    return {
        "bold": font.bold,
        "italic": font.italic,
        "underline": bool(underline) if underline is not None else None,
        "underline_type": str(underline) if underline is not None else None,
        "font_name": font.name,
        "font_size_pt": font.size.pt if font.size else None,
        "color_rgb": str(color) if color else None,
        "color_properties": xml_value(rpr.find(qn("w:color")))
        if rpr is not None
        else None,
        "font_properties": xml_value(rpr.find(qn("w:rFonts")))
        if rpr is not None
        else None,
        "strike": font.strike,
        "double_strike": font.double_strike,
        "all_caps": font.all_caps,
        "small_caps": font.small_caps,
        "superscript": font.superscript,
        "subscript": font.subscript,
        "style_id": run.style.style_id if run.style else None,
        "style_name": run.style.name if run.style else None,
    }


def _extract_table_style(table: Any) -> dict[str, Any]:
    alignment = table.alignment
    return {
        "style_id": table.style.style_id if table.style else None,
        "style_name": table.style.name if table.style else None,
        "alignment": str(alignment) if alignment is not None else None,
    }


def _length_to_points(value: Any) -> float | None:
    if value is None:
        return None
    return value.pt


def _format_datetime(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.isoformat()
