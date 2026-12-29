# Review Tuần 8

| Ngày | Nhiệm vụ Người 2 | Kết quả |
|---|---|---|
| 23/11 | Fingerprint test corpus | 16 cặp DOCX, đã xác minh raw SHA-256. Verifier chờ 16 đầu ra thành phần của engine |
| 24/11 | Schema SQLite | Có tài liệu, phiên bản, ChangeEvent, kiểm tra cha và ghi nguyên tử |
| 25/11 | Version timeline | Hiển thị lịch sử thật từ SQLite trên bộ mẫu, có hash, vai trò phiên bản và UTC |
| 26/11 | Bộ mẫu PDF văn bản | Tạm hoãn do điều kiện DOCX core |
| 27/11 | OCR spike | Tạm hoãn do điều kiện DOCX core |
| 28/11 | Go/no-go | No-go ở checkpoint hiện tại. Accuracy/runtime PDF/OCR chưa được đo |
| 29/11 | Review kiến trúc | Ghi hợp đồng đầu ra Fingerprint, SQLite và các điểm còn phải ghép backend |

## Kết quả kiểm tra và giới hạn

- **Fingerprint.** Đã đối chiếu 16 cặp và byte của OPC part theo kịch bản. Có các invariant chống nhận trùng giả như đổi điều khoản phải làm digest nội dung thay đổi. Số cặp đã kiểm được hash thành phần từ engine là 0/16 vì workspace chưa nhận đầu ra thật. [Báo cáo verifier](fingerprint_check.json)
- **Provenance.** SQLite ghi và đọc hai phiên bản mẫu cùng event của bản sửa. Dữ liệu mẫu lấy SHA-256 từ hai tệp DOCX thật. Trường fingerprint thành phần để trống cho đến khi có kết quả từ engine. Repository kiểm tra retry, khóa ngoại, phiên bản cha, ghi đồng thời và rollback.
- **Giao diện.** Timeline xác nhận thứ tự, digest và quan hệ với file đang so sánh. Mẫu có lịch sử lấy từ export SQLite. Nội dung exact diff vẫn hiển thị khi lịch sử chưa có hoặc không khớp.
- **PDF/OCR.** Kế hoạch và prompt đặt điều kiện DOCX core ổn định, trong khi pipeline upload → parser → exact diff → visual diff trên hai phần ghép vẫn chưa được nghiệm thu. Vì vậy giữ DOCX và hoãn PDF/OCR. Sau khi điều kiện được xác nhận, quyết định mở rộng sẽ cần corpus PDF có nhãn, kết quả trích text/OCR và thời gian theo trang trên môi trường đã ghi nhận.

## Kiểm thử đã chạy

- 42/42 kiểm thử Python, 7/7 kiểm thử JavaScript, Ruff lint và format, Vite production build và bốn lượt smoke test trên trình duyệt.
- Hai lần sinh corpus cho manifest giống nhau và xác minh lại đủ 32 SHA-256 mỗi lần. Ca đóng gói lại dùng timestamp ZIP cố định để có thể tái tạo.
- SQLite trả `ok` khi kiểm tra toàn vẹn, không có lỗi khóa ngoại và đọc lại được ChangeEvent của bản sửa. JSON xuất lần hai giống lần đầu và hợp lệ theo schema ProvenanceHistory.

## Các điểm cần ghép

| Điểm ghép | Trạng thái |
|---|---|
| Đầu ra fingerprint content/structure/style/media | Có fixture và schema. Cần kết quả engine Người 1 |
| Lưu phiên bản và ChangeEvent | Repo SQLite chạy độc lập. Cần nối vào transaction/backend chung |
| Version timeline | Đã xem được dữ liệu SQLite mẫu. Cần nghiệm thu với phản hồi Analyze thật |

File bàn giao gồm `configs/week_08_fingerprint_cases.json`, `fingerprint_corpus.py`, `provenance.py`, `provenance_v1.sql`, CLI `week08.py`, hai schema đề xuất, timeline React, preview và test. Manifest và dataset card ở `data/week_08/`. Bốn tài liệu và báo cáo kiểm tra ở `docs/week_08/`.
