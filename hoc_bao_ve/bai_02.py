"""Buổi 2. Xem gói ZIP của DOCX và ghép các lượt chữ trong một đoạn."""
from pathlib import Path
from zipfile import ZipFile

from defusedxml.ElementTree import fromstring

tep = Path("person2/data/week_01/fixtures/original.docx")
with ZipFile(tep) as goi:
    print("Số phần trong gói", len(goi.namelist()))
    xml = goi.read("word/document.xml")

goc = fromstring(xml)
ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
for so, doan in enumerate(goc.findall("w:body/w:p", ns)):
    chu = "".join(nut.text or "" for nut in doan.findall(".//w:t", ns))
    print(so, chu)

# Chỉ đọc các w:p trực tiếp trong thân. Chưa đọc bảng, đầu trang hoặc w:delText.
