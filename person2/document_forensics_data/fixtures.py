"""Produce the five hand-designed Week 1 DOCX fixtures."""

import json
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from docx import Document
from docx.document import Document as WordDocument
from docx.shared import Inches

from .docx_io import open_docx, write_docx
from .graphics import progress_image

TEMPLATE_ID = "week01-acceptance-record-vi-en"
TEMPLATE_SOURCE = "original_synthetic"
ORIGINAL_FILENAME = "original.docx"
TEXT_ANCHOR = "5 ngày làm việc"
TEXT_REPLACEMENT = "10 ngày làm việc"
ORIGINAL_QUANTITY = "12"
TABLE_REPLACEMENT = "10"
ACCEPTED_ITEMS = 20
CREATED_AT = datetime(2026, 10, 9, tzinfo=timezone.utc)


def _original() -> WordDocument:
    document = Document()
    properties = document.core_properties
    properties.title = "Biên bản nghiệm thu thiết bị"
    properties.author = "Document Forensics Research Project"
    properties.created = properties.modified = CREATED_AT
    document.add_heading(properties.title, level=0)
    document.add_paragraph("Equipment acceptance record • Mã hồ sơ NT-2026-014")
    document.add_heading("Kết quả bàn giao", level=1)
    document.add_paragraph(
        "Tổ tiếp nhận đối chiếu danh mục thiết bị tại phòng thực hành. "
        "Số lượng bàn giao được ghi trong bảng dưới đây."
    )
    table = document.add_table(rows=0, cols=3)
    table.style = "Table Grid"
    for row in (
        ("Hạng mục", "Đơn vị", "Đã giao"),
        ("Bộ đo điện áp", "bộ", ORIGINAL_QUANTITY),
        ("Bộ dây đo", "bộ", "8"),
    ):
        for cell, value in zip(table.add_row().cells, row, strict=True):
            cell.text = value
    document.add_heading("Tiến độ nghiệm thu", level=1)
    document.add_paragraph("Biểu đồ thiết bị đạt yêu cầu so với số lượng bàn giao.")
    document.add_picture(progress_image(15, ACCEPTED_ITEMS), width=Inches(2))
    document.add_paragraph(
        f"Đơn vị cung cấp hoàn thành hiệu chuẩn trong {TEXT_ANCHOR}."
    )
    document.add_paragraph("Acceptance status: conditional pending calibration.")
    return document


def build_fixtures(output: Path) -> Path:
    """Create five DOCX files and an edit-intent catalog in a new directory."""
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(output)
    with TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp) / "fixtures"
        stage.mkdir()
        original = stage / ORIGINAL_FILENAME
        write_docx(_original(), original)

        text = open_docx(original)
        deadline = text.paragraphs[-2].runs[0]
        deadline.text = deadline.text.replace(TEXT_ANCHOR, TEXT_REPLACEMENT)
        write_docx(text, stage / "text.docx")

        table = open_docx(original)
        table.tables[0].cell(1, 2).paragraphs[0].runs[0].text = TABLE_REPLACEMENT
        write_docx(table, stage / "table.docx")

        style = open_docx(original)
        style.paragraphs[-1].runs[0].bold = True
        write_docx(style, stage / "style.docx")

        image = open_docx(original)
        image_paragraph = image.paragraphs[-3]
        image_paragraph.runs[0].clear()
        image_paragraph.runs[0].add_picture(
            progress_image(8, ACCEPTED_ITEMS), width=Inches(2)
        )
        # Remove the superseded image relationship and its now-unreferenced part.
        for rel_id, relationship in list(image.part.rels.items()):
            if relationship.reltype.endswith("/image") and not image.part.element.xpath(
                f'.//a:blip[@r:embed="{rel_id}"]'
            ):
                del image.part.rels[rel_id]
        write_docx(image, stage / "image.docx")

        catalog = {
            "template_id": TEMPLATE_ID,
            "source": TEMPLATE_SOURCE,
            "language": ["vi", "en"],
            "original": ORIGINAL_FILENAME,
            "cases": [
                {"modified": ORIGINAL_FILENAME, "change_type": "unchanged"},
                {
                    "modified": "text.docx",
                    "change_type": "text_replacement",
                    "location": {"body_paragraph_index": len(text.paragraphs) - 2},
                    "before": TEXT_ANCHOR,
                    "after": TEXT_REPLACEMENT,
                },
                {
                    "modified": "table.docx",
                    "change_type": "table_cell_edit",
                    "location": {"table_index": 0, "row": 1, "column": 2},
                    "before": ORIGINAL_QUANTITY,
                    "after": TABLE_REPLACEMENT,
                },
                {
                    "modified": "style.docx",
                    "change_type": "run_formatting",
                    "location": {
                        "body_paragraph_index": len(style.paragraphs) - 1,
                        "run_index": 0,
                    },
                    "before": {"direct_bold": None},
                    "after": {"direct_bold": True},
                },
                {
                    "modified": "image.docx",
                    "change_type": "image_replacement",
                    "location": {
                        "body_paragraph_index": len(image.paragraphs) - 3,
                        "image_index": 0,
                    },
                    "before": {"accepted_items": 15},
                    "after": {"accepted_items": 8},
                },
            ],
        }
        (stage / "catalog.json").write_text(
            json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        stage.rename(output)
    return output / "catalog.json"
