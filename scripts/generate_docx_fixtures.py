from __future__ import annotations

from pathlib import Path

from docx import Document

FIXTURE_DIR = Path(__file__).resolve().parents[1] / "fixtures" / "docx"


def main() -> None:
    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
    _clean_doc(FIXTURE_DIR / "clean_vietnamese.docx")
    _style_doc(FIXTURE_DIR / "style_changed.docx")
    _table_doc(FIXTURE_DIR / "simple_table.docx")


def _clean_doc(path: Path) -> None:
    document = Document()
    document.core_properties.title = "Tai lieu mau tieng Viet"
    document.add_heading("Biên bản kiểm tra tài liệu", level=1)
    document.add_paragraph("Đây là tài liệu mẫu dùng để kiểm tra parser DOCX.")
    document.add_paragraph("Nội dung có dấu tiếng Việt để xác nhận Unicode.")
    document.save(path)


def _style_doc(path: Path) -> None:
    document = Document()
    paragraph = document.add_paragraph()
    paragraph.add_run("Điều khoản thanh toán: ")
    amount = paragraph.add_run("50.000.000 VND")
    amount.bold = True
    amount.italic = True
    document.save(path)


def _table_doc(path: Path) -> None:
    document = Document()
    document.add_paragraph("Bảng phê duyệt")
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Mã"
    table.cell(0, 1).text = "Trạng thái"
    table.cell(1, 0).text = "A01"
    table.cell(1, 1).text = "Đã duyệt"
    document.save(path)


if __name__ == "__main__":
    main()
