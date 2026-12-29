"""Buổi 5. Tìm thay đổi mà không cho trước số đoạn."""
from pathlib import Path

from docforensics.exact_diff import compare_documents
from docforensics.parsers.docx_parser import parse_docx

thu_muc = Path("person2/data/week_01/fixtures")
a = parse_docx(thu_muc / "original.docx")
b = parse_docx(thu_muc / "text.docx")
ket_qua = compare_documents(a, b)
print(ket_qua["summary"])
for su_kien in ket_qua["changes"]:
    print(su_kien["id"], su_kien["type"])
    if su_kien["type"] == "text.replacement":
        print(su_kien["location"])
        for ben in ["original", "modified"]:
            muc = su_kien[ben]
            print(ben, muc["text"], muc["char_start"], muc["char_end"])

assert compare_documents(a, a)["summary"]["total"] == 0
