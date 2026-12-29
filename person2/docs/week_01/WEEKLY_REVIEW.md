# Review Tuần 1

| Ngày | Đầu ra của Người 2 | Kết quả |
|---|---|---|
| 08/10 | Schema và chiến lược kiểm thử | Bản nháp `0.1.0` cho NormalizedDocument và ChangeEvent. Có ví dụ hợp lệ, ca sai hợp đồng và kiểm thử offset tiếng Việt |
| 09/10 | 5 DOCX fixture và inspector | Đã sinh một bản sạch và bốn biến thể. Inspector đọc được danh sách part. Kiểm thử xác nhận sự khác biệt dự kiến |
| 10/10 | Generator text v0 | Chèn, xóa, thay thế theo anchor. Cặp DOCX có text trước/sau, vị trí, seed, ID nguồn và SHA-256 |
| 11/10 | Benchmark, manifest, review | 30 lượt sinh cặp trên Windows AMD64, CPython 3.13.11 và python-docx 1.2.0. Báo cáo và manifest được lưu |

## Kết quả thực tế

- `python -m unittest discover -s tests -v` chạy 10 test và tất cả đều pass. Các test bao phủ schema, Unicode, package lỗi, cô lập loại thay đổi, tái lập theo seed và bảo toàn output đã có.
- `ruff check`, `ruff format --check` và `pip check` đều pass.
- Đã chạy `fixtures`, `inspect`, `generate` và `benchmark` bằng CLI. Tái tạo fixture ở thư mục khác và đối chiếu SHA-256. Cả năm DOCX và catalog đều khớp.
- Runtime generator có median **110,08 ms/cặp**, min 95,64 ms, max 176,56 ms và tổng thời gian đo 3,46 giây. Mỗi loại thay đổi có 10 lượt. Có ba bản Modified phân biệt và 27 lượt lặp lại theo SHA-256. [Số đo từng lượt](benchmark_results.json) · [Manifest và hash](benchmark_manifest.json)

## Phạm vi đã review và mốc chung

- **Code.** CLI, fixture, I/O package, generator và benchmark có ranh giới riêng. Generator giữ nguyên nội dung mọi part ngoài `word/document.xml`. Đã chạy với tiếng Việt, emoji, đoạn có nhiều run và nhiều vị trí anchor. V0 sửa một vị trí trong run text trực tiếp ở thân tài liệu. Các tình huống sửa xuyên run, trong bảng, header/footer hoặc trường Word cần hợp đồng ở các tuần tương ứng.
- **Dữ liệu.** Fixture có nội dung song ngữ, bảng và ảnh trong một template tự xây dựng. Benchmark đo tốc độ tạo cặp. Mọi mẫu cùng một template nên bộ này dành cho kiểm thử tích hợp và tái lập workload.
- **UI và tích hợp.** Có CLI inspect và JSON Schema để cung cấp fixture cho Người 1. Mốc chung upload DOCX, parser spike và API contract còn chờ repository và mã của Người 1. Bản nháp schema đang chờ review. Chưa có môi trường để chạy endpoint hoặc xem giao diện.
- **Xử lý file.** CLI kiểm tra giới hạn kích thước, tên part trùng, mã hóa và CRC. Các lỗi đầu vào được thử với ZIP hỏng, anchor ngoài phạm vi và thư mục đích đã tồn tại. Việc review hardening cho upload HTTP thuộc mốc tích hợp.

## File bàn giao

| Nhóm | File |
|---|---|
| Hợp đồng | Hai file `contracts/*.schema.json` và hai ví dụ trong `contracts/examples/` |
| Code | `document_forensics_data/{__init__,__main__,docx_io,fixtures,generator,benchmark}.py` |
| Test | `tests/{test_contracts,test_fixtures,test_generator}.py` |
| Dữ liệu và benchmark | `data/week_01/fixtures/` chứa năm DOCX và catalog, `DATASET_CARD.md`, `configs/week_01_benchmark.json`, `benchmark_results.json`, `benchmark_manifest.json` |
| Môi trường và tài liệu | `requirements.txt`, `requirements-dev.txt`, `.env.example`, `.gitignore`, `README.md`, `PROGRESS.md` và bốn tài liệu trong `docs/week_01/` |

Các output đã chạy gồm `artifacts/week_01/benchmark/`, cặp smoke và bộ fixture tái tạo. Manifest trong thư mục tài liệu là bản lưu của lượt benchmark thực tế. Đường dẫn `pairs/…` trong manifest tính từ thư mục output benchmark.
