"""Buổi 12. Tách nhãn của một câu khỏi điểm của cả cặp."""
from pathlib import Path

from docforensics.exact_diff import compare_documents
from docforensics.parsers.docx_parser import parse_docx
from docforensics.team import project_changes, services

thu_muc = Path("person2/data/week_01/fixtures")
a = parse_docx(thu_muc / "original.docx")
b = parse_docx(thu_muc / "text.docx")
su_kien, ngu_canh = project_changes([a, b], compare_documents(a, b)["changes"])
mo_hinh, bo_tinh_diem = services()
du_doan = mo_hinh.score(su_kien, ngu_canh)
print("Ngữ nghĩa", du_doan)
rui_ro = bo_tinh_diem.assess(su_kien, len(a["body"]["paragraphs"]))
for dong in rui_ro["contributions"]:
    print(dong["label"], round(dong["points"], 4), dong["event_ids"])
print("Điểm cặp", round(rui_ro["score"], 2), rui_ro["severity"])
print("Bất thường", rui_ro.get("anomaly"))
