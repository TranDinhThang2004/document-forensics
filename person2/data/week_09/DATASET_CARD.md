# Dataset card Tuần 9

Bộ phát hành cố định các split địa phương đã dùng cho thực nghiệm Tuần 6 và Tuần 7. Tài liệu do nhóm tạo có chủ đích, bằng tiếng Việt và tiếng Anh. Nguồn, quy tắc gán nhãn, seed và giới hạn kế thừa từ [Semantic](../week_06/DATASET_CARD.md) và [Anomaly](../week_07/DATASET_CARD.md). Các mẫu này thuộc dữ liệu tổng hợp của đồ án.

| Tác vụ | Train | Validation | Test | Tổng |
|---|---:|---:|---:|---:|
| Semantic Impact | 360 | 120 | 120 | 600 |
| Anomaly Detection | 144 | 48 | 48 | 240 |

Hai tác vụ dùng chung nhóm template 12/4/4. Mỗi manifest split có ID mẫu, template, ngôn ngữ, nhãn, đường dẫn và SHA-256 của hai DOCX, cùng đường dẫn ground truth. Đường dẫn tương đối với thư mục sinh của từng tác vụ. [Manifest phát hành](release/manifest.json)

Chạy kiểm tra cục bộ trên 50 cặp text/table/image/format/đối chứng từ Tuần 3 và 20 cặp structural từ Tuần 4. Mười golden cases là các ca tổng hợp có đáp án cố định, dùng cho hồi quy, tách khỏi công việc thu thập dữ liệu chỉnh sửa thủ công. Chúng bao phủ đối chứng không đổi, thay một hoặc nhiều đoạn, bảng, định dạng, media, kích thước ảnh, header, lề và relationship. [Golden cases](golden.json) · [Báo cáo 70 cặp](../../docs/week_09/regression.json)

Hai bản ghi thực nghiệm đính kèm giữ nguyên số đo gốc trên template test tổng hợp của Tuần 6–7. [Semantic](semantic-experiment.json) · [Anomaly](anomaly-experiment.json)
