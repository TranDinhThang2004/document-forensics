"""Build the editable Word manuscript and its print layout from report source."""

import base64
import html
import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

HERE = Path(__file__).resolve().parent
LINKS = re.compile(r"\[([^\]]+)\]\((https?://[^)]+)\)")


def inline(text: str) -> str:
    return LINKS.sub(lambda match: f"{match[1]} ({match[2]})", text)


def inline_html(text: str) -> str:
    return LINKS.sub(
        lambda match: f'<a href="{match[2]}">{match[1]}</a>', html.escape(text)
    )


def figure(doc, fragments, name: str, caption: str) -> None:
    path = HERE / "presentation" / name
    doc.add_picture(str(path), width=Inches(6.0))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph = doc.add_paragraph(caption, "Caption")
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    blob = base64.b64encode(path.read_bytes()).decode("ascii")
    fragments.append(
        f'<figure><img src="data:image/png;base64,{blob}"><figcaption>{html.escape(caption)}</figcaption></figure>'
    )


def main() -> None:
    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Inches(8.2677), Inches(11.6929)
    section.left_margin = section.right_margin = Inches(0.8)
    section.top_margin = section.bottom_margin = Inches(0.75)
    doc.core_properties.title = "Phương pháp, hệ thống và thực nghiệm AI/Data"
    doc.core_properties.subject = (
        "AI-Assisted Document Forensics and Integrity Verification for Office Documents"
    )
    body = doc.styles["Normal"]
    body.font.name = "Calibri"
    body.font.size = Pt(11)
    body.paragraph_format.space_after = Pt(7)
    body.paragraph_format.line_spacing = 1.15
    for name, size in (("Title", 25), ("Heading 1", 17), ("Heading 2", 13)):
        style = doc.styles[name]
        style.font.name = "Calibri"
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor.from_string("145F5A")
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    footer.add_run("Document Forensics  |  Người 2 – AI/Data").font.size = Pt(9)
    fragments = []
    blocks = (
        (HERE / "REPORT_AI_DATA.md").read_text(encoding="utf-8").strip().split("\n\n")
    )
    for raw in blocks:
        block = raw.strip()
        if block.startswith("## 6."):
            figure(
                doc,
                fragments,
                "figure-results.png",
                "Hình 1. F1 trên hai tập test tổng hợp đã khóa.",
            )
            figure(
                doc,
                fragments,
                "figure-confusion.png",
                "Hình 2. Ma trận nhầm lẫn của logistic và weighted rules.",
            )
        if block.startswith("#"):
            prefix, text = block.split(" ", 1)
            level = len(prefix)
            if level == 1:
                doc.add_paragraph(inline(text), "Title")
            else:
                doc.add_heading(inline(text), level=level - 1)
            fragments.append(f"<h{level}>{inline_html(text)}</h{level}>")
        elif block.startswith("|"):
            rows = [
                [cell.strip() for cell in line.strip("|").split("|")]
                for line in block.splitlines()
            ]
            rows = [rows[0], *rows[2:]]
            table = doc.add_table(rows=0, cols=len(rows[0]))
            table.style = "Light Shading Accent 1"
            markup = ["<table>"]
            for number, row in enumerate(rows):
                cells = table.add_row().cells
                tag = "th" if number == 0 else "td"
                for cell, contents in zip(cells, row, strict=True):
                    cell.text = inline(contents)
                markup.append(
                    "<tr>"
                    + "".join(f"<{tag}>{inline_html(cell)}</{tag}>" for cell in row)
                    + "</tr>"
                )
            markup.append("</table>")
            fragments.extend(markup)
        else:
            doc.add_paragraph(inline(block))
            fragments.append(f"<p>{inline_html(block)}</p>")
    doc.save(str(HERE / "REPORT_AI_DATA.docx"))
    css = """
    body{font:11pt/1.48 "Segoe UI",sans-serif;color:#162930;margin:0}
    h1,h2,h3{color:#145f5a;line-height:1.19;break-after:avoid}
    h1{font-size:24pt} h2{font-size:16pt;margin:22pt 0 8pt} h3{font-size:13pt}
    p{margin:0 0 8pt} table{width:100%;border-collapse:collapse;margin:8pt 0 13pt}
    th,td{border:1px solid #d1dfe2;text-align:left;padding:7pt}
    th{background:#e7f3f0} figure,table{break-inside:avoid}
    figure{margin:12pt 0;text-align:center} img{max-width:100%} a{color:#145f5a}
    figcaption{font-size:10pt;color:#445e68}
    @media screen{body{max-width:800px;margin:36px auto;padding:0 24px}}
    """
    layout = '<!doctype html><html lang="vi"><meta charset="utf-8"><title>Phương pháp và thực nghiệm AI/Data</title>'
    (HERE / "REPORT_AI_DATA.html").write_text(
        layout
        + f"<style>{css}</style><body>"
        + "\n".join(fragments)
        + "</body></html>",
        encoding="utf-8",
    )
    print("Editable DOCX and print HTML generated.")


if __name__ == "__main__":
    main()
