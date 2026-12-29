# Giải thích code Tuần 8

```mermaid
flowchart LR
    A[DOCX gốc và bản sửa] --> B[Corpus Fingerprint và SHA-256]
    B --> C[Đối chiếu hash thành phần từ engine Người 1]
    D[Phiên bản và ChangeEvent] --> E[Giao dịch SQLite]
    E --> F[ProvenanceHistory JSON]
    F --> G[Timeline React]
```

| File | Vai trò |
|---|---|
| `fingerprint_corpus.py` | Tạo fixture và kiểm tra SHA-256 tệp. Verifier đối chiếu hash thành phần với kỳ vọng |
| `provenance_v1.sql` | Bảng tài liệu, phiên bản, thay đổi, khóa ngoại và kiểm tra chuỗi phiên bản |
| `provenance.py` | Ghi phiên bản và event cùng giao dịch, xử lý gửi lại yêu cầu, kiểm tra phiên bản cha |
| `week08.py` | CLI tạo fixture, kiểm tra Fingerprint và xuất lịch sử thật từ SQLite |
| `frontend/src/provenance.js` | Kiểm tra lịch sử hợp lệ, chuỗi cha và hai SHA-256 trùng cặp đang phân tích |
| `frontend/src/provenance-panel.jsx` | Hiển thị phiên bản mới trước, file, UTC, số thay đổi và hash |

SHA-256 tệp dùng để xác minh đúng byte nguồn. Hash thành phần đại diện cho nội dung, cấu trúc, định dạng và media theo một phiên bản thuật toán. Ví dụ, ZIP đóng gói lại làm đổi SHA-256 toàn tệp dù byte của mọi OPC part giữ nguyên. Engine và hai nhóm phải chốt quy tắc canon trước khi đối chiếu các kết quả thành phần trên ca này.

Mỗi tài liệu logic có chuỗi version đánh số từ 1. Event thuộc phiên bản con, theo thứ tự comparator trả. SQLite kiểm tra cha cùng tài liệu và đứng liền trước version con. Repo dùng `BEGIN IMMEDIATE` để lấy quyền ghi trước khi đọc phiên bản cuối. Nếu danh sách event không ghi được, cả version cùng giao dịch bị rollback. [Giao dịch SQLite](https://www.sqlite.org/lang_transaction.html) · [Khóa ngoại SQLite](https://www.sqlite.org/foreignkeys.html)

Nếu client gửi lại cùng `version_id` và cùng dữ liệu, repo trả số phiên bản đã lưu. Nếu payload khác hoặc phiên bản cha cũ, repo báo xung đột. Hash thành phần có thể để `null` khi mô-đun Fingerprint chưa trả đủ. Raw SHA-256 và lịch sử vẫn có thể xem.

## Câu hỏi khi bảo vệ

- **Đổi tên tệp có làm thay đổi hash không?** SHA-256 chỉ băm byte. Việc đổi tên độc lập giữ nguyên byte và hash.
- **Hai người ghi cùng lúc thì sao?** Mỗi lượt ghi kiểm tra đầu chuỗi trong một giao dịch. Chỉ yêu cầu còn đúng cha ở thời điểm kiểm tra được nối tiếp.
- **Timeline có chứng minh nguồn gốc pháp lý không?** Timeline ghi các phiên bản mà hệ thống nhận và cho biết hash, thông tin cha cùng event đã lưu. Mức xác minh cao hơn còn phụ thuộc quy trình, quyền truy cập và bằng chứng bên ngoài.
