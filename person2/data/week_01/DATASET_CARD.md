# Dataset card Tuần 1

| Thuộc tính | Giá trị |
|---|---|
| Template ID | `week01-acceptance-record-vi-en` |
| Nguồn | Kịch bản biên bản nghiệm thu, lượng thiết bị, câu tiếng Anh và biểu đồ do dự án tự xây dựng |
| Ngôn ngữ | Tiếng Việt chính, tiếng Anh trong mã hồ sơ và trạng thái nghiệm thu |
| Phạm vi | 1 bản gốc, 4 bản sửa. Catalog có thêm cặp đối chứng dùng lại chính bản gốc ở cả hai phía |
| Nhãn fixture | `unchanged`, `text_replacement`, `table_cell_edit`, `run_formatting`, `image_replacement` |
| Nhãn benchmark | 10 lượt mỗi loại chèn, xóa và thay thế text. 3 DOCX sửa phân biệt theo SHA-256 trong 30 lượt |
| Mục đích | Test package, thay đổi có kiểm soát và đo runtime generator v0 |
| Giấy phép | Nội dung fixture dùng nội bộ đồ án. Nhóm chưa cấp giấy phép phát hành dataset. Thư viện và template Word mặc định đi kèm thuộc dự án python-docx theo MIT |

Số liệu và mã hồ sơ là hư cấu. Ảnh PNG được sinh từ hai màu và chiều dài thanh tỷ lệ. Các nhãn được tạo theo kịch bản fixture hoặc tham số generator và được kiểm tra bằng cách mở lại file. Nhãn mô tả thao tác sửa. Bộ này chưa có nhãn LOW/MEDIUM/HIGH, đánh giá anomaly hay cặp kiểm chứng thủ công. [Giấy phép python-docx trên PyPI](https://pypi.org/project/python-docx/1.2.0/)

Mọi file thuộc cùng một nhóm template. Khi corpus có đủ template, chia train/validation/test theo nhóm template hoặc nguồn trước khi sinh biến thể, sau đó đối chiếu hash giữa các tập. Giữ bộ Tuần 1 làm fixture tích hợp và workload benchmark.

Xem [catalog của năm DOCX](fixtures/catalog.json), [workload](../../configs/week_01_benchmark.json), [manifest benchmark](../../docs/week_01/benchmark_manifest.json) và [hướng dẫn tái tạo](../../docs/week_01/RUN_GUIDE.md).
