# Tích hợp Fingerprint và Provenance

Người 1 cung cấp engine Fingerprint và parser/exact diff. Người 2 cung cấp 16 fixture, verifier, SQLite repository và timeline. Trước khi gộp, hai bên duyệt quy tắc thành phần, ID version/parent và trường trả về của API.

## Đo Fingerprint

Chạy từng cặp DOCX từ [manifest](../../data/week_08/fingerprint_manifest.json). Trả file theo [schema đầu ra Fingerprint đề xuất](../../contracts/proposals/fingerprint_observations.v1.schema.json). Mỗi `case_id` có `original` và `modified`. Mỗi phía có `raw_sha256`, `fingerprint.algorithm_version` và bốn digest `content`, `structure`, `style`, `media`. Verifier đối chiếu SHA-256 với tệp đã bàn giao, kiểm tra digest đúng dạng và chỉ so thành phần giữa hai phía dùng cùng thuật toán. [Lệnh verify](RUN_GUIDE.md)

Các ca mở để thống nhất gồm header được tính vào nội dung, metadata bị bỏ qua, đổi mã relationship nhưng cùng đích và việc bố trí margin/numbering trong style hoặc structure. Chính sách dự thảo có điều kiện “ít nhất một” cho các trường hợp phân loại chưa chốt. Hai bên ghi phiên bản policy và chạy lại 16 cặp sau khi thống nhất.

## Lưu và đọc version

```python
from pathlib import Path
from document_forensics_data.provenance import ProvenanceRepository

repo = ProvenanceRepository(Path("artifacts/provenance.sqlite"))
repo.initialize()
repo.create_document(document_id, title)
repo.append_version(
    document_id=document_id,
    version_id=original_version_id,
    parent_version_id=None,
    file_name=original_file_name,
    raw_sha256=original_sha256,
    fingerprint=original_fingerprint,
    events=[],
)
repo.append_version(
    document_id=document_id,
    version_id=modified_version_id,
    parent_version_id=original_version_id,
    file_name=modified_file_name,
    raw_sha256=modified_sha256,
    fingerprint=modified_fingerprint,
    events=change_events,
)
history = repo.history(document_id)
history["comparison"] = {
    "original_version_id": original_version_id,
    "modified_version_id": modified_version_id,
}
response["provenance"] = history
```

Ví dụ là lượt đăng ký tài liệu mới. Nếu đã có tài liệu, backend nạp đúng document ID và truyền ID phiên bản cuối từ lượt xem trước. Có thể dùng `repo.history(document_id)` cho endpoint `GET /documents/{document_id}/versions` ở backend chung. `repo.changes(version_id)` trả danh sách event gốc đã lưu. Xung đột phiên bản cần phản hồi rõ để caller nạp lại lịch sử trước khi thử lại.

Miền lưu này theo [schema ProvenanceHistory](../../contracts/proposals/provenance_history.v1.schema.json). Nếu gửi `comparison`, trường `documents.original.sha256` và `documents.modified.sha256` của Analyze phải khớp hai version tham chiếu. Gửi `fingerprint: null` khi chưa có toàn bộ digest thành phần. SQLite Tuần 8 là bản triển khai cho code Người 2. Khi ghép, dùng migration chung với backend thay vì tự khởi tạo trên một database đang phục vụ các bảng khác.
