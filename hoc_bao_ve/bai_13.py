"""Buổi 13. Chạy quy trình thật trong thư mục tạm và đọc hai báo cáo."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from docforensics.api import create_app

thu_muc = Path("person2/data/week_01/fixtures")
gui = {}
for ben, ten in [("original", "original.docx"), ("modified", "text.docx")]:
    gui[ben] = (ten, (thu_muc / ten).read_bytes())

with TemporaryDirectory() as tam:
    os.environ["DOCFORENSICS_KEY_DIR"] = str(Path(tam) / "keys")
    root = Path(tam) / "cases"
    with TestClient(create_app(root)) as client:
        res = client.post("/api/analyze", files=gui)
        res.raise_for_status()
        nhom = res.json()
        ma = nhom["analysis_id"]
        chi_tiet = client.get("/analyze/" + ma).json()
        print("Mã hồ sơ", ma)
        print("Tệp kết quả", sorted(f.name for f in (root / ma).iterdir()))
        print("Báo cáo chi tiết", chi_tiet["exact_diff"]["summary"])
        print("Báo cáo nhóm", len(nhom["changes"]), "mục")
        print("Nhãn câu", nhom["changes"][0]["semantic"])
        print("Điểm cặp", nhom["risk"]["score"])
        print("Niêm phong", client.get("/api/evidence/" + ma).json()["status"])

tp, fp, fn = 78, 19, 4
print("Precision, Recall, F1 của bộ 70 cặp trong báo cáo")
print(f"{tp / (tp + fp):.2%}", f"{tp / (tp + fn):.2%}", f"{2*tp / (2*tp + fp + fn):.2%}")
