"""Buổi 3. Giám định một tài liệu khi chưa biết bản gốc."""
from pathlib import Path
from uuid import uuid4

from docforensics.inspection import inspect

tep = Path("fixtures/docx/inspection_demo.docx")
ho_so = inspect(tep, tep.name, uuid4())
print("SHA-256", ho_so["sha256"])
print("Số dấu vết theo loại", ho_so["counts"])
for dau_vet in ho_so["findings"]:
    print(dau_vet["kind"], dau_vet.get("text"), dau_vet.get("part"))
    print("Vị trí", dau_vet.get("location"))
print("Trạng thái chữ ký", ho_so["signature_status"])
