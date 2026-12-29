"""Buổi 1. Lần đầu đọc một đoạn từ hai bản Word."""
from pathlib import Path

from docforensics.parsers.docx_parser import parse_docx

thu_muc = Path("person2/data/week_01/fixtures")
ban_goc = parse_docx(thu_muc / "original.docx")
ban_sua = parse_docx(thu_muc / "text.docx")

# Python đếm từ 0. Trong cặp mẫu này, câu cần xem ở chỉ số 7.
vi_tri = 7
truoc = ban_goc["body"]["paragraphs"][vi_tri]
sau = ban_sua["body"]["paragraphs"][vi_tri]

print("Mã đoạn", truoc["id"])
print("Bản gốc", truoc["text"])
print("Bản sửa", sau["text"])
print("Hai câu giống nhau?", truoc["text"] == sau["text"])
