# Review Tuần 2

| Ngày | Đầu ra | Kết quả |
|---|---|---|
| 12/10 | 20 template và generator text | 20 nguồn thuộc 6 nhóm tài liệu, 20 cặp text |
| 13/10 | Sửa bảng và nhãn | 3 ca sửa ô, một ca đi qua bảng lồng |
| 14/10 | Thay ảnh và hash | 3 ca thay PNG, ghi hash media và kích thước hiển thị trước/sau |
| 15/10 | Sửa định dạng | 4 ca độc lập cho bold, italic, RGB và cỡ chữ |
| 16/10 | Feature manifest | 12 feature đề xuất, có quy tắc dữ liệu thiếu và cột loại khỏi features |
| 17/10 | Kiểm tra parser trên 20 fixture | Đã kiểm tra DOCX nguồn và chạy validator. Thiếu 20/20 đầu ra parser Người 1 |
| 18/10 | Review, hardening và đóng băng schema | Hoàn thành regression và tài liệu. Schema v1 chờ phê duyệt chung |

## Kết quả kiểm tra

- `unittest` chạy **15 test pass**, gồm 10 regression Tuần 1 và 5 test Tuần 2. Test mới kiểm tra 20 DOCX tái tạo theo hash, 30 cặp cùng ground truth, part thực sự thay đổi, việc từ chối sửa ô gộp và cách validator báo file thiếu hoặc lỗi.
- Ruff lint, kiểm tra format và `pip check` đều pass. Đã tái tạo năm DOCX Tuần 1 và catalog để xác nhận phần PNG dùng chung vẫn cho cùng byte.
- Đã chạy bốn nhóm sinh cặp qua CLI rồi chạy lệnh `dataset` tạo lại cùng cấu hình. Manifest ghi **30 bản Modified phân biệt theo SHA-256**, với 11 ca thay thế, 5 chèn, 4 xóa text, 3 bảng, 3 ảnh, 4 định dạng.
- Validator được kiểm thử với JSON mẫu để xác minh hành vi. Lượt kiểm tra thư mục đầu ra tích hợp ghi **0 hợp lệ, 0 sai, 20 thiếu**. Kết quả này không đo chất lượng parser. [Báo cáo trạng thái tích hợp](parser_validation_status.json)

## Review phạm vi

- **Code và chức năng**. Tiếp tục dùng generator text Tuần 1. Bộ sửa bảng và format thay một XML part. Bộ sửa ảnh thay một part PNG và giữ nguyên XML vẽ. Mỗi lần sinh cặp có kiểm tra lại bằng cách mở DOCX.
- **Dữ liệu**. Nội dung hư cấu theo ngữ cảnh, hai ngôn ngữ, có file nguồn và provenance. Tác vụ Tuần 2 chủ đích cô lập từng thay đổi. Đánh giá đa thay đổi và ca khó thuộc Tuần 3.
- **Xử lý file**. Áp dụng kiểm tra DOCX hiện có và đối chiếu hash catalog. Output được ghi vào thư mục tạm rồi chuyển sang đích sau khi xác thực. Chưa có chức năng upload HTTP ở phần Người 2.
- **UI và tích hợp**. Tuần 2 tập trung dataset, parser core của Người 1 và hợp đồng tích hợp. Chưa có giao diện để kiểm thử. Checkpoint normalized JSON cho paragraph, table, image, style và metadata còn mở.

## File bàn giao

| Nhóm | Vị trí |
|---|---|
| Config | `configs/week_02_templates.json`, `week_02_edits.json`, `week_02_change_features.json` |
| Code mới | `document_forensics_data/{dataset_io,graphics,templates,structured_edits,corpus,parser_validation,week02}.py` |
| Code dùng lại | Điều chỉnh có kiểm thử tại `docx_io.py`, `generator.py` và `fixtures.py` |
| Kiểm thử | `tests/test_week02.py` và bộ regression Tuần 1 hiện có |
| Dữ liệu | 20 file DOCX và catalog trong `data/week_02/templates/`, `dataset_manifest.json` và `DATASET_CARD.md`. Cặp thực tế ở `artifacts/week_02/dataset/` |
| Tài liệu | 4 tài liệu Tuần 2, báo cáo validation, `README.md` và `PROGRESS.md` |

Các giới hạn của generator hiện tại gồm phép text trong một run, sửa bảng qua một run và thay PNG tổng hợp theo asset. Manifest ghi nhãn thao tác. Semantic Impact và anomaly chưa được gán ở giai đoạn này.
