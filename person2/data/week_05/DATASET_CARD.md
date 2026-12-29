# Dataset card Tuần 5

Hai nhóm dữ liệu của Tuần 5 đều xuất phát từ DOCX tổng hợp của dự án.

- **Bộ kiểm thử render** gồm 20 cặp text đã có trong corpus Tuần 3, mỗi cặp từ một template, tổng cộng 40 DOCX. Báo cáo lưu số trang, kích thước, hash PNG và thời gian đo từng phía. [Báo cáo render](../../docs/week_05/render_report.json)
- **Bộ mẫu giao diện** gồm sáu cặp, tương ứng các ca đổi thời hạn, sửa ô bảng, thay ảnh, in đậm, giữ nguyên và sửa mã kiểm tra ở trang 2. Năm cặp đầu tái sử dụng bộ acceptance record Tuần 1. Cặp cuối bổ sung phụ lục ở hai phía và dùng generator Tuần 1 sửa mã đúng một vị trí. [Chỉ mục bộ mẫu](../../frontend/public/fixtures/week05/index.json)

Ảnh PNG được chụp từ DOCX đã render trên Edge. Khung do công cụ QA đo từ đoạn, ô hoặc ảnh đã xác định trong ground truth. Năm cặp thay đổi có khung ở cả hai phía, ca đối chứng không có khung. Bộ mẫu chứa ảnh Original/Modified và tọa độ. Ảnh sai khác của engine được cung cấp qua API khi ghép code.

Nội dung do dự án soạn và dùng nội bộ, cùng điều kiện với [dataset card Tuần 1](../week_01/DATASET_CARD.md) và [dataset card Tuần 3](../week_03/DATASET_CARD.md). Thời gian render phụ thuộc máy, trình duyệt và font. Báo cáo đo khả năng dựng ảnh của renderer QA.
