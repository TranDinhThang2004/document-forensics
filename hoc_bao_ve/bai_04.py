"""Buổi 4. So sánh mã toàn tệp và mã của từng nhóm thành phần."""
from pathlib import Path

from docforensics.fingerprint import fingerprint_document
from docforensics.inspection import file_hash
from docforensics.parsers.docx_parser import parse_docx

thu_muc = Path("person2/data/week_01/fixtures")
goc = thu_muc / "original.docx"


def thanh_phan(tep):
    tai_lieu = parse_docx(tep)
    return fingerprint_document(tai_lieu)["components"]


a = thanh_phan(goc)
for ten in ["original.docx", "text.docx", "style.docx", "image.docx"]:
    tep = thu_muc / ten
    b = thanh_phan(tep)
    print(ten, "trùng SHA-256?", file_hash(goc) == file_hash(tep))
    print("Nhóm khác nhau", [k for k in a if a[k] != b[k]])
