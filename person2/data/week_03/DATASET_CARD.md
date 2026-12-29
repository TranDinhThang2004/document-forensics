# Dataset card Tuần 3

Corpus dùng để kiểm thử hồi quy exact diff DOCX. Nguồn `original_synthetic_week02` gồm 20 template đã tự soạn, 10 tiếng Việt và 10 tiếng Anh. Tài liệu gốc, mã hồ sơ, số liệu và PNG đều là dữ liệu tổng hợp dùng nội bộ đồ án. Quyền sử dụng và nguồn template gốc ghi trong [dataset card Tuần 2](../week_02/DATASET_CARD.md).

| Phạm vi | Quy mô |
|---|---|
| Cặp kiểu Original/Modified | 50 cặp duy nhất theo hai SHA-256, gồm 30 cặp giữ từ Tuần 2 và 20 cặp mới |
| Cặp mới | 7 đa sửa text, 4 thêm/xóa hàng, 5 ca ảnh và 4 byte-identical |
| Nhãn thay đổi text | 34 quan sát gồm 19 thay thế, 6 xóa và 9 chèn theo ý định biên tập |
| Nhãn bảng | 3 ô sửa, 7 ô thêm và 6 ô xóa |
| Nhãn ảnh | 5 thay ảnh, 2 đổi kích thước hiển thị và 1 đổi mã relationship |
| Đối chứng | 9 cặp kỳ vọng không có thay đổi nội dung gồm 4 cặp giống byte, 4 cặp đổi format, 1 cặp đổi mã relationship |
| Ca khó | 13 cặp được gắn tag và lý do rà soát |

Mỗi `ground_truth.json` ghi nguồn, template, hai file, hai hash và danh sách `changes`. Text ghi span trước và sau. Ô mới hoặc xóa ghi địa chỉ ở phía có ô và giá trị `null` ở phía còn lại. Định dạng và relationship thuần túy vẫn có nhãn quan sát, còn `content_event_count` dành cho nhóm thay đổi nội dung được kỳ vọng trong bài kiểm tra Tuần 3.

Các cặp kế thừa giữ nguyên byte từ Tuần 2. Khi dùng corpus để đánh giá AI, gom toàn bộ biến thể theo `template_id` hoặc nhóm nguồn trước khi chia tập và rà trùng với corpus cũ. Nhãn ca khó là ghi chú kịch bản tổng hợp, chưa có nhãn Semantic Impact, nhãn bất thường hay kiểm chứng thủ công độc lập.

[Manifest](dataset_manifest.json) · [Nhãn ca khó](difficult_cases.json) · [Hướng dẫn tái tạo](../../docs/week_03/RUN_GUIDE.md)
