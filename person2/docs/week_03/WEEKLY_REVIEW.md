# Review Tuần 3

| Ngày | Nhiệm vụ Người 2 | Kết quả |
|---|---|---|
| 19/10 | ChangeEvent và baseline string diff | Bản đề xuất v1 và lệnh so sánh hai chuỗi đã căn |
| 20/10 | Sinh nhiều thay đổi | Bảy cặp mới với nhiều phép text, kiểm tra offset và anchor lặp |
| 21/10 | Ground truth bảng | Kiểm tra ba ca sửa ô kế thừa và bốn ca thêm/xóa hàng mới. Ghi nhãn từng ô |
| 22/10 | Fixture ảnh | Thêm năm cặp với các ca đổi PNG, kích thước và relationship |
| 23/10 | Hợp nhất event | JSON Schema đề xuất, serialization và kiểm tra nguồn quan sát |
| 24/10 | Chuẩn bị 50 cặp | 30 cặp tái sử dụng, 20 cặp mới, 50 cặp phân biệt theo hai SHA-256 |
| 25/10 | Nhãn ca khó và regression | 13 ghi chú ca khó, chín đối chứng nội dung và kiểm thử hồi quy |

## Kết quả thực tế

- **22/22 test pass**, gồm 15 test hồi quy Tuần 1–2 và 7 test Tuần 3. Đã kiểm tra hash của cả 50 cặp, phát lại span text, địa chỉ ô, hình học và relationship ảnh, nhãn ca khó và payload không hợp lệ.
- Ruff lint, kiểm tra format và `pip check` đều pass. CLI đã sinh corpus và tạo một ChangeEvent từ hai đoạn mẫu. Lệnh xác thực đã chấp nhận event mẫu đó.
- Baseline không sinh thay đổi text trên chín cặp đối chứng đã ghép đoạn. Checkpoint của comparator DOCX vẫn chờ code hoặc kết quả từ Người 1. Chưa có số đo precision/recall của comparator. [Hướng dẫn tích hợp](INTEGRATION_GUIDE.md)

## Review phạm vi và giới hạn

- **Code**. Tái sử dụng khâu kiểm tra package, DOCX I/O và source catalog từ các tuần trước. Multi-edit chỉ sửa các anchor trong run text hỗ trợ. Row-edit dùng bảng phẳng và nhãn cho từng ô. Đối sánh chuỗi là baseline cho đoạn đã căn.
- **Dữ liệu**. Ground truth dựa trên thay đổi được thực hiện và mở lại kiểm tra. 30 cặp dùng lại đã được đối chiếu hash với manifest Tuần 2. Bộ ca khó có ghi chú riêng. Ground truth tổng hợp và không dùng để công bố số liệu kiểm chứng thủ công.
- **Xử lý file**. Trình dựng corpus kiểm tra đường dẫn nằm trong thư mục nguồn, đối chiếu hash và chỉ công bố thư mục output sau khi tạo xong. Lệnh validator không tải schema tham chiếu từ mạng.
- **UI và tích hợp**. Tuần 3 chưa đến mốc giao diện. Đề xuất v1 chờ duyệt và đối chiếu thực tế với parser/comparator trên máy Người 1.

## File bàn giao

| Nhóm | Vị trí |
|---|---|
| Hợp đồng | `contracts/proposals/change_event.v1.schema.json` |
| Code mới | `document_forensics_data/{string_baseline,change_events,multi_text,table_rows,image_fixtures,week03_corpus,week03}.py` |
| Code tái sử dụng | Điều chỉnh nhỏ ở `docx_io.py`, `generator.py` và `structured_edits.py` |
| Config và test | `configs/week_03_cases.json`, `tests/test_week03.py` |
| Corpus và báo cáo | `artifacts/week_03/dataset/`, manifest, nhãn ca khó và dataset card trong `data/week_03/` |
| Tài liệu | Bốn tài liệu trong `docs/week_03/`, `README.md` và `PROGRESS.md` |
