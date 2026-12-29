"""Buổi 6. Từ sự kiện thô đến nội dung hiển thị cho người duyệt."""
from pathlib import Path

from docforensics.exact_diff import compare_documents
from docforensics.parsers.docx_parser import parse_docx
from docforensics.team import project_changes

thu_muc = Path("person2/data/week_01/fixtures")
goc = parse_docx(thu_muc / "original.docx")
for ten in ["text.docx", "style.docx", "table.docx", "image.docx"]:
    sua = parse_docx(thu_muc / ten)
    tho = compare_documents(goc, sua)["changes"]
    hien_thi, ngu_canh = project_changes([goc, sua], tho)
    print(ten, "số sự kiện thô", len(tho), "số mục đã gộp", len(hien_thi))
    print("Các loại ban đầu", [x["type"] for x in tho])
    for muc in hien_thi:
        print(muc["id"], muc["type"], "có ngữ cảnh?", muc["id"] in ngu_canh)
        if muc["type"] == "text_replacement":
            print(muc["before"], "→", muc["after"])
