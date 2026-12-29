# Tích hợp parser và schema Tuần 2

Người 1 và Người 2 làm trên hai máy rồi gộp code. Phần Người 2 có 20 DOCX nguồn và bản nháp `NormalizedDocument` phiên bản `0.1.0` từ Tuần 1. Workspace này chưa nhận đầu ra parser của Người 1. Schema v1 đang chờ hai bên phê duyệt.

## Bàn giao giữa hai máy

1. Người 2 bàn giao mã `document_forensics_data/`, `configs/`, `contracts/`, `tests/`, dữ liệu phiên bản hóa trong `data/`, `docs/` và các file requirements. Giữ nguyên thư mục tương đối. Có thể tái tạo các cặp trong `artifacts/` từ cấu hình và seed đã lưu.
2. Người 1 bàn giao mã hoặc lệnh chạy parser, schema đang dùng và đầu ra JSON từ đúng 20 DOCX trong catalog này. Mỗi bên cài môi trường Python riêng từ requirements. Môi trường Tuần 1 và 2 đã xác minh là CPython 3.13.11 trên Windows AMD64.
3. Khi gộp, review trên feature branch, cập nhật contract test theo schema được hai bên duyệt và chạy lại bộ test của cả hai phần. So khớp artifact theo catalog trước khi dùng kết quả kiểm tra để đóng băng schema.

## Đầu vào và đầu ra

Đầu vào parser là từng DOCX trong [catalog corpus](../../data/week_02/templates/catalog.json). Ví dụ, đầu vào `vi-water-report.docx` tương ứng với một JSON object trong file `vi-water-report.json`. Dùng ID catalog để đặt tên file, kể cả khi `document_id` bên trong theo quy ước riêng của Người 1. [Ví dụ NormalizedDocument theo bản nháp hiện tại](../../contracts/examples/normalized_document.json)

Khi có output thật, đặt 20 file JSON trong một thư mục và truyền đường dẫn JSON Schema đã thống nhất. Validator dùng `jsonschema` và `referencing` từ `requirements-dev.txt`, làm việc offline với schema độc lập hỗ trợ tham chiếu nội bộ.

```powershell
& $Python -m document_forensics_data.week02 validate-parser --templates data/week_02/templates --json-dir artifacts/week_02/person1-normalized --schema contracts/normalized_document.schema.json --report artifacts/week_02/person1-validation.json
```

Ví dụ đang trỏ vào bản nháp để thử luồng lệnh. Thay giá trị `--schema` bằng đường dẫn schema đã được hai người duyệt khi nghiệm thu. Mã thoát 0 nghĩa là đủ file và tất cả hợp lệ theo schema đã truyền. Mã 1 nghĩa là có file thiếu hoặc không hợp lệ. Mã 2 dành cho lỗi cấu hình hoặc I/O.

## Ma trận nghiệm thu chung

| Phạm vi | Bằng chứng trên corpus | Việc cần chốt với Người 1 |
|---|---|---|
| Paragraph và run | Cả 20 DOCX, trọng tâm `vi-academic-record` và `en-travel-policy` | Giữ thứ tự, Unicode, ID tham chiếu, quy tắc nối run |
| Bảng | `vi-stock-report` có ô bảng lồng, `en-freight-invoice` có hàng gộp | Chỉ số hàng/cột, cách biểu diễn grid span, vùng lồng và ID |
| Ảnh | 5 nguồn có ảnh, 3 biến thể có hash ảnh khác | Liên kết giữa drawing, relationship và media, đơn vị kích thước |
| Style | Heading, run đậm và bốn ca sửa từng thuộc tính | Phân biệt giá trị trực tiếp và kế thừa, màu, cỡ chữ |
| Metadata và phần tài liệu | 20 nguồn có core properties, header/footer, section | Tên trường, timezone, part inventory, trường dễ thay đổi khi lưu |
| Feature AI | [12 trường đề xuất](../../configs/week_02_change_features.json) | Nguồn trích, đơn vị, missing reason và schema evidence cho feature ngoài text |

Khi có parser, kiểm tra schema trên 20 đầu ra thật rồi chọn các dòng trên để đối chiếu nội dung và vị trí với DOCX. Hai người chốt mẫu đầu vào/đầu ra, ghi phiên bản và quyết định schema vào ADR trước khi merge trên feature branch. Việc đổi interface dùng chung cần thỏa thuận và cập nhật contract test.
