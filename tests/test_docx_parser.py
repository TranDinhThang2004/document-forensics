from __future__ import annotations

from pathlib import Path

import pytest
from docx import Document

from docforensics.parsers.docx_parser import SCHEMA_VERSION, parse_docx


def test_parse_docx_extracts_vietnamese_paragraph_runs_and_styles(
    tmp_path: Path,
) -> None:
    docx_path = tmp_path / "vietnamese.docx"
    document = Document()
    paragraph = document.add_paragraph()
    paragraph.add_run("Xin chào ")
    bold_run = paragraph.add_run("Đồ án tốt nghiệp")
    bold_run.bold = True
    bold_run.italic = True
    document.save(docx_path)

    normalized = parse_docx(docx_path)

    assert normalized["schema_version"] == SCHEMA_VERSION
    assert normalized["source"]["filename"] == "vietnamese.docx"
    assert len(normalized["source"]["sha256"]) == 64

    first_paragraph = normalized["body"]["paragraphs"][0]
    assert first_paragraph["id"] == "p-0000"
    assert first_paragraph["location"] == {"scope": "body", "paragraph_index": 0}
    assert first_paragraph["text"] == "Xin chào Đồ án tốt nghiệp"
    assert first_paragraph["text_length"] == len("Xin chào Đồ án tốt nghiệp")
    assert first_paragraph["runs"][0]["text"] == "Xin chào "
    assert first_paragraph["runs"][0]["char_start"] == 0
    assert first_paragraph["runs"][0]["char_end"] == len("Xin chào ")
    assert first_paragraph["runs"][1]["text"] == "Đồ án tốt nghiệp"
    assert first_paragraph["runs"][1]["char_start"] == len("Xin chào ")
    assert first_paragraph["runs"][1]["char_end"] == len("Xin chào Đồ án tốt nghiệp")
    assert first_paragraph["runs"][1]["style"]["bold"] is True
    assert first_paragraph["runs"][1]["style"]["italic"] is True


def test_parse_docx_extracts_simple_table(tmp_path: Path) -> None:
    docx_path = tmp_path / "table.docx"
    document = Document()
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Mã"
    table.cell(0, 1).text = "Giá trị"
    table.cell(1, 0).text = "A01"
    table.cell(1, 1).text = "Đã duyệt"
    document.save(docx_path)

    normalized = parse_docx(docx_path)

    table_data = normalized["body"]["tables"][0]
    assert table_data["id"] == "tbl-0000"
    assert table_data["location"] == {"scope": "body", "table_index": 0}
    assert table_data["row_count"] == 2
    assert table_data["column_count"] == 2
    assert table_data["rows"][0]["id"] == "tbl-0000-row-0000"
    assert table_data["rows"][0]["cell_count"] == 2
    assert table_data["rows"][0]["cells"][0]["text"] == "Mã"
    assert table_data["rows"][1]["cells"][1]["text"] == "Đã duyệt"
    assert table_data["rows"][1]["cells"][1]["location"] == {
        "scope": "table_cell",
        "table_index": 0,
        "row_index": 1,
        "column_index": 1,
    }
    assert table_data["rows"][1]["cells"][1]["grid_span"] == 1
    assert table_data["rows"][1]["cells"][1]["vertical_merge"] is None
    assert table_data["rows"][1]["cells"][1]["paragraphs"][0]["location"] == {
        "scope": "table_cell",
        "table_index": 0,
        "row_index": 1,
        "column_index": 1,
        "paragraph_index": 0,
    }


def test_parse_docx_extracts_table_cell_paragraph_runs(tmp_path: Path) -> None:
    docx_path = tmp_path / "table_runs.docx"
    document = Document()
    table = document.add_table(rows=1, cols=1)
    cell = table.cell(0, 0)
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.add_run("Tổng tiền: ")
    amount_run = paragraph.add_run("10.000.000 VND")
    amount_run.bold = True
    document.save(docx_path)

    normalized = parse_docx(docx_path)

    cell_data = normalized["body"]["tables"][0]["rows"][0]["cells"][0]
    cell_paragraph = cell_data["paragraphs"][0]
    text_runs = [run for run in cell_paragraph["runs"] if run["text"]]
    assert cell_data["text"] == "Tổng tiền: 10.000.000 VND"
    assert cell_data["text_length"] == len("Tổng tiền: 10.000.000 VND")
    assert text_runs[0]["char_start"] == 0
    assert text_runs[0]["char_end"] == len("Tổng tiền: ")
    assert text_runs[1]["text"] == "10.000.000 VND"
    assert text_runs[1]["char_start"] == len("Tổng tiền: ")
    assert text_runs[1]["style"]["bold"] is True


def test_parse_docx_rejects_non_docx_extension(tmp_path: Path) -> None:
    text_path = tmp_path / "input.txt"
    text_path.write_text("not a docx", encoding="utf-8")

    with pytest.raises(ValueError):
        parse_docx(text_path)
