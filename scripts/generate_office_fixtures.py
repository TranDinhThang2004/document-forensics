"""Create synthetic pairs with visible changes, hidden data and a scanned page."""

from pathlib import Path

import pymupdf
from openpyxl import Workbook
from openpyxl.styles import Font
from pptx import Presentation
from pptx.util import Pt


def generate(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for changed, name in enumerate(("original", "modified")):
        text = "Payment due in " + ("10" if changed else "5") + " days"
        book = Workbook()
        sheet = book.active
        sheet.title = "Budget"
        sheet.append(["Payment", 1000 if changed else 500])
        sheet.append([text, "=B1*2" if changed else "=SUM(B1:B1)"])
        sheet.column_dimensions["A"].width = 30
        sheet.append(["Internal", "Only"])
        notes = book.create_sheet("Details")
        notes["A1"] = "Internal notes"
        if changed:
            sheet["B1"].font = Font(bold=True)
            sheet.row_dimensions[3].hidden = True
            sheet.column_dimensions["C"].hidden = True
            notes.sheet_state = "veryHidden"
        book.save(folder / (name + ".xlsx"))
        deck = Presentation()
        first = deck.slides.add_slide(deck.slide_layouts[0])
        first.shapes.title.text = text
        first.shapes.title.text_frame.paragraphs[0].runs[0].font.size = Pt(
            36 if changed else 30
        )
        first.notes_slide.notes_text_frame.text = (
            "Updated terms" if changed else "Initial terms"
        )
        second = deck.slides.add_slide(deck.slide_layouts[0])
        second.shapes.title.text = "Internal"
        if changed:
            second._element.set("show", "0")
            deck.slides.add_slide(deck.slide_layouts[0]).shapes.title.text = "Summary"
        deck.save(folder / (name + ".pptx"))
        with pymupdf.open() as doc:
            doc.set_metadata({"author": "Editor" if changed else "Author"})
            page = doc.new_page(width=600, height=400)
            page.insert_text((60, 120), text, fontsize=30)
            pix = page.get_pixmap(matrix=pymupdf.Matrix(2, 2))
            if changed:
                page.add_text_annot((80, 200), "Check this payment")
            scan = doc.new_page(width=600, height=400)
            scan.insert_image(scan.rect, stream=pix.tobytes("png"))
            doc.save(folder / (name + ".pdf"), deflate=True)


if __name__ == "__main__":
    generate(Path(__file__).resolve().parents[1] / "fixtures" / "office")
