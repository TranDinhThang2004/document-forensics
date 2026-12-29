"""Buổi 8. Gửi yêu cầu thử ngay trong Python, không cần mở cổng mạng."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os

from fastapi.testclient import TestClient

from docforensics.api import create_app

tep = Path("fixtures/docx/inspection_demo.docx")
with TemporaryDirectory() as tam:
    os.environ["DOCFORENSICS_KEY_DIR"] = str(Path(tam) / "keys")
    with TestClient(create_app(Path(tam) / "cases")) as client:
        tep_gui = (tep.name, tep.read_bytes())
        tra_loi = client.post("/api/inspect", files={"original": tep_gui})
        print("HTTP", tra_loi.status_code)
        tra_loi.raise_for_status()
        ho_so = tra_loi.json()
        print(ho_so["analysis_id"], ho_so["counts"])
        khac_loai = client.post(
            "/api/analyze",
            files={"original": tep_gui, "modified": ("b.pdf", b"%PDF-")},
        )
        print("Khác định dạng", khac_loai.status_code, khac_loai.json()["detail"])
        assert khac_loai.status_code == 422
