"""Buổi 9. Tạo lịch sử và kiểm tra niêm phong trên bản thực hành tạm."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from docforensics.inspection import file_hash, now, seal, verify
from docforensics.provenance import ProvenanceStore

thu_muc = Path("person2/data/week_01/fixtures")
with TemporaryDirectory() as tam:
    os.environ["DOCFORENSICS_KEY_DIR"] = str(Path(tam) / "keys")
    ma = uuid4()
    thu_muc_thu = Path(tam) / str(ma)
    thu_muc_thu.mkdir()
    kho = ProvenanceStore(thu_muc_thu / "versions.sqlite3")
    tai_lieu = kho.add_document("original.docx", ma)
    dau = kho.add_version(tai_lieu, thu_muc / "original.docx")
    kho.add_version(tai_lieu, thu_muc / "text.docx", parent_id=dau)
    for ban in kho.history(tai_lieu):
        print("Mã phiên bản", ban["id"], "bản cha", ban["parent_id"])

    mau = thu_muc_thu / "ghi_chu.txt"
    mau.write_text("Bản thực hành", encoding="utf8")
    inputs = {"original": file_hash(thu_muc / "original.docx"),
              "modified": file_hash(thu_muc / "text.docx")}
    seal(thu_muc_thu, ma, now(), inputs)
    print("Lúc đầu", verify(thu_muc_thu)["status"])
    mau.write_text("Đã sửa bản thực hành", encoding="utf8")
    kiem_tra = verify(thu_muc_thu)
    print("Lúc sau", kiem_tra["status"], kiem_tra["changed"])
    assert kiem_tra["changed"] == ["ghi_chu.txt"]
