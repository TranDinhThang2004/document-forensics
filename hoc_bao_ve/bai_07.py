"""Buổi 7. Dựng hai bản Word, ghép trang rồi đếm điểm ảnh khác nhau."""
from pathlib import Path
from tempfile import TemporaryDirectory

from docforensics.render import render_docx
from docforensics.visual_diff import align_pages, compare_pages

thu_muc = Path("person2/data/week_01/fixtures")
with TemporaryDirectory() as tam:
    noi_luu = Path(tam)
    a = render_docx(thu_muc / "original.docx", noi_luu, "original")
    b = render_docx(thu_muc / "text.docx", noi_luu, "modified")
    print("Cặp chỉ số trang, bắt đầu từ 0", align_pages(a, b))
    ket_qua = compare_pages(a, b, noi_luu)
    for trang in ket_qua.pages:
        print("Cặp trang", trang.order, trang.status, "pixel khác", trang.changed_pixels)
        print("Hộp bao (trái, trên, phải, dưới)", trang.regions[:4])
    print("Tệp ảnh tạm sẽ được dọn khi ra khỏi khối with.")
