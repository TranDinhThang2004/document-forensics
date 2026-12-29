# Dataset card Tuần 4

Bộ kiểm thử gồm **20 cặp khác nhau**, dựa trên 20 template tổng hợp từ Tuần 2. Nội dung tài liệu và ghi chú XML do dự án tự soạn để dùng nội bộ. Giấy phép và nguồn template gốc được ghi trong [dataset card Tuần 2](../week_02/DATASET_CARD.md).

| Nhóm | Cặp | Evidence chính |
|---|---:|---|
| Header | 4 | Part, section, paragraph và text trước/sau |
| Footer | 4 | Part, section, paragraph và text trước/sau |
| Section | 5 | Lề theo twip và chỉ số section |
| Numbering | 3 | List đang dùng, abstract definition, level và thuộc tính |
| Package part | 3 | Hai XML note nội bộ thêm, một thumbnail tùy chọn bỏ |
| Relationship | 1 | Đổi ID nội bộ, giữ cùng đích media và byte ảnh |

Mỗi cặp có cùng text thân tài liệu ở hai phía. Với ba ca numbering, generator kích hoạt một list trên cả hai bản trước khi sửa riêng định nghĩa numbering ở bản Modified. Manifest giữ `source_profile` và ground truth giữ hash template gốc để không nhầm bản Original đã chuẩn bị với DOCX Tuần 2.

`ground_truth.json` chứa định vị, giá trị trước/sau, SHA-256 và danh sách part thêm, xóa, đổi byte đã đối chiếu. Dữ liệu là fixture có kiểm soát. Mọi nhãn mô tả thay đổi kỹ thuật, chưa có nhãn giả mạo hay nhãn Semantic Impact. Khi chia tập sau này, giữ các biến thể từ cùng template trong một tập.

[Manifest 20 cặp](dataset_manifest.json) · [Hướng dẫn chạy](../../docs/week_04/RUN_GUIDE.md)
