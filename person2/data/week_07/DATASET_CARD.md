# Dataset card Tuần 7

Corpus gồm 240 cặp DOCX từ 20 template có sẵn, chia đều tiếng Việt và tiếng Anh. Các nguồn Tuần 6 được mở lại để tạo biến thể thay chữ, ô bảng, định dạng, đầu trang, lề và ảnh. Bộ có cả đối chứng giống byte. Mỗi cặp có Original, Modified, SHA-256 và ground truth từ kịch bản. [Nguồn và giấy phép Tuần 6](../week_06/DATASET_CARD.md)

Nhãn `normal` chỉ đối chứng hoặc thao tác được duyệt trong kịch bản tổng hợp. Nhãn `tampered` chỉ thao tác ngoài quy trình của kịch bản. Ví dụ, thay điều khoản có thể được duyệt, còn sửa câu giữ nguyên ý vẫn có thể xảy ra ngoài luồng. Nhãn và lý do được lưu ở ground truth để đánh giá, ngoài vector đầu vào. Hệ thống chỉ thấy thay đổi giữa hai file. Tình trạng phê duyệt cần xác minh qua nguồn riêng.

| Tập | Template | Normal | Tampered |
|---|---:|---:|---:|
| Train | 12 | 72 | 72 |
| Validation | 4 | 24 | 24 |
| Test | 4 | 24 | 24 |

Tập Tuần 7 kế thừa nhóm template của Tuần 6. Kiểm tra SHA-256 xác nhận file nằm trong đúng nhóm và không lặp qua các tập. Một template có 12 quy trình, vì vậy 240 mẫu có tương quan. Số liệu đo trên bộ tổng hợp này. Các số đo trên quy trình nghiệp vụ thật và tài liệu do người dùng chỉnh thủ công cần một corpus bổ sung.

[Manifest](dataset_manifest.json) · [Kịch bản và nhãn](../../configs/week_07_scenarios.json) · [Hướng dẫn tái tạo](../../docs/week_07/RUN_GUIDE.md)
