# Dataset card Tuần 2

| Thuộc tính | Giá trị |
|---|---|
| Nguồn | `original_synthetic_week02`. Nội dung, điều khoản, tên biểu mẫu và số liệu hư cấu do dự án tự soạn |
| Quy mô | 20 template, 10 tiếng Việt và 10 tiếng Anh, thuộc 6 nhóm tài liệu |
| Bố cục | Heading và đoạn có nhiều run, bảng, header/footer và metadata. Có một bảng lồng, một hàng tiêu đề gộp và năm ảnh PNG inline |
| Nhãn | 11 thay thế, 5 chèn, 4 xóa text, 3 sửa ô bảng, 3 thay ảnh, 4 sửa định dạng |
| Tái tạo | JSON cấu hình, seed text 27 mặc định trong lần chạy bàn giao, SHA-256 trong catalog và manifest |
| Quyền sử dụng | Nội dung và biểu đồ dùng nội bộ đồ án. Nhóm chưa cấp giấy phép phát hành bộ dữ liệu. Thông tin về template Word mặc định của thư viện ghi trong dataset card Tuần 1 |

Các cặp được tạo bằng kịch bản chỉnh sửa xác định. Mỗi cặp ghi tài liệu gốc, tài liệu sửa, vị trí, giá trị trước/sau và nhãn thao tác. Nhãn do generator ghi và kiểm tra lại từ DOCX. Tuần 2 chưa thu thập bản sửa kiểm chứng thủ công, nhãn Semantic Impact hoặc nhãn giả mạo.

Khi tách tập ở giai đoạn đánh giá, đưa nguyên nhóm `template_id` vào một tập và kiểm tra trùng SHA-256 giữa các tập. Với tài liệu bổ sung từ bên ngoài, giữ thêm ID nguồn và điều khoản sử dụng. Tuần 2 tập trung corpus phát triển nên chưa gán train/validation/test.

[Catalog DOCX nguồn](templates/catalog.json) · [Manifest 30 cặp](dataset_manifest.json) · [Dataset card Tuần 1](../week_01/DATASET_CARD.md) · [Cách tái tạo](../../docs/week_02/RUN_GUIDE.md)
