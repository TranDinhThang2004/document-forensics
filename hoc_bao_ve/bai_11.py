"""Buổi 11. Phân biệt chữ trích xuất được và chữ do OCR nhận dạng."""
from pathlib import Path

import pymupdf

from docforensics.formats import read_document

tep = Path("fixtures/office/modified.pdf")
with pymupdf.open(tep) as pdf:
    for so, trang in enumerate(pdf, start=1):
        print("Trang", so, "chữ có sẵn", repr(trang.get_text().strip()))
tai_lieu = read_document(tep)
print(tai_lieu["summary"])
for dau_vet in tai_lieu["findings"]:
    if dau_vet["kind"] in ("ocr", "scan_unread", "signature_part"):
        print(dau_vet["kind"], dau_vet["part"], dau_vet["text"])
print(*tai_lieu["warnings"], sep="\n")
