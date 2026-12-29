# Review Tuần 9

| Ngày | Nhiệm vụ Người 2 | Kết quả |
|---|---|---|
| 30/11 | Chốt manifest dữ liệu | 600 mẫu Semantic và 240 mẫu Anomaly, giữ nguyên 12/4/4 template theo tập. Xác minh byte DOCX, ground truth và trùng hash giữa các tập |
| 01/12 | Metadata thực nghiệm | Có JSON Schema và hai bản ghi từ thực nghiệm Tuần 6–7, kèm số liệu gốc, môi trường, SHA-256 của release, model, cấu hình và metrics |
| 02/12 | Giao diện báo cáo | Có xem nội dung, điểm và bằng chứng, tải JSON, in PDF và điều hướng đến vùng thay đổi |
| 03/12 | Golden cases | Mười ca đã chốt cùng ground truth và hash tài liệu |
| 04/12 | Kiểm tra đầu vào | Giới hạn tệp, kiểm tra tên DOCX và part trong package, lưu tạm bằng tên nội bộ, dọn khi lỗi |
| 05/12 | Chạy từ 50 cặp | 70/70 ca qua kiểm tra cục bộ. Runner Analyze sẵn sàng, 0/70 ca đã chạy qua backend nhóm |
| 06/12 | Diễn tập và ảnh | Đã diễn tập ca thay thời hạn và ca đối chứng không đổi, có ảnh báo cáo và bằng chứng |

## Kiểm thử đã chạy

- 47/47 kiểm thử Python, 9/9 kiểm thử JavaScript, Ruff lint và format, `pip check`, Vite production build và 5 lượt smoke test Edge.
- Đã cài lại frontend từ lockfile bằng cache npm trong thư mục sạch, chạy build và smoke test báo cáo. Checkpoint cài sạch toàn hệ thống cần thêm backend và database của Người 1.
- Đã chạy lại release và regression. Bảy tệp chỉ mục release, manifest mười golden cases và báo cáo 70 cặp có hash giống lần đầu. [Báo cáo 70 cặp](regression.json)
- Thử trên Edge với cặp deadline, tải JSON có RiskResult và Provenance, nhảy đến vùng bằng chứng, tạo bản in PDF và mở báo cáo ca không đổi. [Ảnh báo cáo](demo/01-report.png) · [Ảnh bằng chứng](demo/02-visual-evidence.png) · [Ảnh đối chứng](demo/03-unchanged.png)

## Phạm vi và phần còn mở

- Chưa có phản hồi Analyze từ backend nhóm cho 70 cặp. Cần thống nhất đơn vị và taxonomy ChangeEvent, xác nhận nội dung và tọa độ trên golden cases, rồi đọc lại job và phiên bản từ SQLite chung. Bộ kiểm thử cục bộ chỉ xác minh bộ đầu vào và ground truth.
- Báo cáo JSON lưu tọa độ cùng hash của ảnh, còn snapshot xuất từ backend thuộc phần Người 1. PDF ở Tuần 9 được tạo bằng chế độ in báo cáo của trình duyệt. Phân tích đầu vào PDF/OCR vẫn theo quyết định hoãn ở Tuần 8.
- Hàm staging đã chạy thử độc lập. Giới hạn multipart trước khi ghi tệp, job lifecycle và quyền truy cập evidence cần được kiểm tra cùng API khi ghép. [Hướng dẫn tích hợp](INTEGRATION_GUIDE.md)

Mã mới nằm ở CLI `week09.py`, `week09_release.py`, `week09_regression.py`, `upload_inputs.py` và `contracts/proposals/experiment_record.v1.schema.json`. Giao diện bổ sung `report-panel.jsx`, `report.js`, các điểm gắn vào workspace, kiểm thử và runner Analyze. `data/week_09/` chứa manifest và kết quả nghiệm thu dữ liệu. [Dataset card](../../data/week_09/DATASET_CARD.md)
