"""Buổi 10. Tìm công thức, trạng thái ẩn và ghi chú ở đúng vị trí."""
from pathlib import Path

from docforensics.formats import compare_records, read_document

thu_muc = Path("fixtures/office")
for duoi in ["xlsx", "pptx"]:
    a = read_document(thu_muc / ("original." + duoi))
    b = read_document(thu_muc / ("modified." + duoi))
    print(duoi, b["summary"], b["counts"])
    for sk in compare_records(a, b)["changes"]:
        vi_tri = sk["location"]["modified"] or sk["location"]["original"]
        if sk["type"].startswith(("formula.", "visibility.", "slide.")) or "Ghi chú" in vi_tri["field"]:
            truoc = (sk["original"] or {}).get("text", "∅")
            sau = (sk["modified"] or {}).get("text", "∅")
            print(vi_tri["label"], vi_tri["field"], truoc, "→", sau)
