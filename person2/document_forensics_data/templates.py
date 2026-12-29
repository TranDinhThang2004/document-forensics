"""Build the Week 2 DOCX corpus and generate its curated text pairs."""

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import NotRequired, TypedDict

from docx import Document
from docx.document import Document as WordDocument
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches

from .dataset_io import new_output, read_json, write_json
from .docx_io import write_docx
from .generator import EditSpec, Operation, generate_pair, sha256
from .graphics import progress_image

SOURCE_ID = "original_synthetic_week02"
CATALOG_NAME = "catalog.json"
CREATED_AT = datetime(2026, 10, 12, tzinfo=timezone.utc)
ID_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)+")
CATEGORY_STYLES = {
    "contract": "Light Shading Accent 1",
    "invoice": "Light List Accent 1",
    "report": "Light Shading Accent 2",
    "administrative": "Table Grid",
    "academic": "Medium Shading 1 Accent 1",
    "form": "Light Grid Accent 1",
}


class Template(TypedDict):
    """Content and scripted text change for one source document."""

    id: str
    language: str
    category: str
    title: str
    reference: str
    sections: list[tuple[str, str]]
    table: list[list[str]]
    text: tuple[str, str, str]
    visual: NotRequired[tuple[str, int]]
    nested_note: NotRequired[str]
    merge_header: NotRequired[str]


def load_templates(config: Path) -> list[Template]:
    """Check source IDs, tabular data and usable text anchors."""
    templates = read_json(config)
    if not isinstance(templates, list) or not templates:
        raise ValueError("Template configuration must be a non-empty list")
    seen = set()
    for item in templates:
        template_id = item["id"]
        if not ID_PATTERN.fullmatch(template_id) or template_id in seen:
            raise ValueError(f"Invalid or duplicate template ID: {template_id}")
        seen.add(template_id)
        if (
            item["language"] not in {"vi", "en"}
            or item["category"] not in CATEGORY_STYLES
        ):
            raise ValueError(f"Unknown language or category for {template_id}")
        table = item["table"]
        if not table or not table[0] or any(len(row) != len(table[0]) for row in table):
            raise ValueError(f"Expected a rectangular authored table for {template_id}")
        operation, anchor, value = item["text"]
        EditSpec(Operation(operation), anchor, value).validate()
        if sum(text.count(anchor) for _, text in item["sections"]) != 1:
            raise ValueError(f"Expected one authored text anchor for {template_id}")
        if not all(text.strip() for text in (item["title"], item["reference"])):
            raise ValueError(f"Empty title or reference for {template_id}")
    return templates


def _document(template: Template) -> WordDocument:
    document = Document()
    properties = document.core_properties
    properties.title = template["title"]
    properties.subject = template["category"]
    properties.language = template["language"]
    properties.identifier = template["reference"]
    properties.author = "Document Forensics Research Project"
    properties.created = properties.modified = CREATED_AT
    section = document.sections[0]
    section.header.paragraphs[0].text = template["reference"]
    section.footer.paragraphs[0].text = (
        "Hồ sơ minh họa" if properties.language == "vi" else "Research fixture"
    )
    title = document.add_heading(properties.title, level=0)
    if template["category"] in {"invoice", "form"}:
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for index, (heading, content) in enumerate(template["sections"]):
        document.add_heading(heading, level=1)
        paragraph = document.add_paragraph()
        if index == 0:
            first, separator, rest = content.partition(". ")
            paragraph.add_run(first + (separator[0] if separator else "")).bold = True
            if separator:
                paragraph.add_run(" " + rest)
        else:
            paragraph.add_run(content)
    table = document.add_table(rows=0, cols=len(template["table"][0]))
    table.style = CATEGORY_STYLES[template["category"]]
    if "merge_header" in template:
        cells = table.add_row().cells
        cells[0].merge(cells[-1]).text = template["merge_header"]
    for values in template["table"]:
        for cell, value in zip(table.add_row().cells, values, strict=True):
            cell.text = value
    if "nested_note" in template:
        host = table.cell(len(table.rows) - 1, 0)
        host.add_table(rows=1, cols=1).cell(0, 0).text = template["nested_note"]
    if "visual" in template:
        caption, percent = template["visual"]
        document.add_paragraph(f"{caption} ({percent}%)", style="Caption")
        document.add_picture(progress_image(percent), width=Inches(2.25))
    return document


def build_templates(config: Path, output: Path) -> Path:
    """Write the authored corpus and its SHA-256 catalog."""
    authored = load_templates(config)
    with new_output(output) as stage:
        records = []
        for template in authored:
            path = stage / f"{template['id']}.docx"
            write_docx(_document(template), path)
            records.append(
                {
                    "template_id": template["id"],
                    "language": template["language"],
                    "category": template["category"],
                    "title": template["title"],
                    "file": path.name,
                    "sha256": sha256(path),
                    "body_table": "merged"
                    if "merge_header" in template
                    else "nested"
                    if "nested_note" in template
                    else "rectangular",
                    "inline_images": int("visual" in template),
                }
            )
        write_json(
            stage / CATALOG_NAME,
            {
                "schema_version": "0.1.0",
                "source_id": SOURCE_ID,
                "authored_config_sha256": sha256(config),
                "templates": records,
            },
        )
    return output / CATALOG_NAME


def catalog_sources(templates: Path) -> dict[str, Path]:
    """Resolve corpus documents and verify their hashes before creating pairs."""
    catalog = read_json(templates / CATALOG_NAME)
    if catalog["source_id"] != SOURCE_ID:
        raise ValueError("Expected a Week 2 source catalog")
    sources = {}
    for record in catalog["templates"]:
        template_id = record["template_id"]
        if not ID_PATTERN.fullmatch(template_id) or template_id in sources:
            raise ValueError(f"Invalid or duplicate template ID: {template_id}")
        source = templates / f"{template_id}.docx"
        if source.name != record["file"] or sha256(source) != record["sha256"]:
            raise ValueError(f"Corpus file differs from catalog: {source.name}")
        sources[template_id] = source
    return sources


def write_text_pairs(
    config: Path, templates: Path, sources: dict[str, Path], output: Path, seed: int
) -> list[Path]:
    """Apply one curated text change per template using the Week 1 edit engine."""
    catalog = read_json(templates / CATALOG_NAME)
    if sha256(config) != catalog["authored_config_sha256"]:
        raise ValueError("Authored config differs from the source catalog")
    authored = load_templates(config)
    reports = []
    for template in authored:
        template_id = template["id"]
        operation, anchor, text = template["text"]
        reports.append(
            generate_pair(
                sources[template_id],
                output / template_id,
                EditSpec(Operation(operation), anchor, text),
                template_id=template_id,
                source_id=SOURCE_ID,
                seed=seed,
            )
        )
    return reports
