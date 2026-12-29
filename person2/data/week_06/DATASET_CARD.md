# Dataset card Tuần 6

Corpus gồm 20 template tổng hợp từ Tuần 2, chia đều tiếng Việt và tiếng Anh. Sáu nhóm tài liệu gồm hợp đồng, hóa đơn, báo cáo, hành chính, học vụ và biểu mẫu. Mỗi template có 15 kịch bản biên tập. Mỗi kịch bản có hai cách trình bày, câu đứng riêng và câu nằm trong đoạn có thêm ngữ cảnh từ nguồn. Tổng cộng có **300 kịch bản, 600 cặp DOCX**. Quyền sử dụng và nguồn tài liệu được ghi trong [dataset card Tuần 2](../week_02/DATASET_CARD.md).

| Nhãn | Quy tắc | Ví dụ |
|---|---|---|
| LOW | Giữ sự kiện, quyền hoặc nghĩa vụ chính | `6.5%` thành `6.50%` |
| MEDIUM | Đổi quy trình phụ mà giữ điều kiện ra quyết định | Chuyển bản sao chứng từ qua một kênh lưu trữ khác |
| HIGH | Đổi quyền, điều kiện, giá trị, tiến độ hoặc quyết định chính | Bỏ phủ định trong quy định ra vào |

Mỗi lớp có 200 mẫu. Có 522 span thay thế, 62 span chèn và 16 span xóa, tính theo vùng Unicode tối thiểu sau khi bỏ tiền tố và hậu tố trùng. Nhãn do kịch bản tổng hợp gán kèm lý do. Thuật ngữ HIGH mô tả tác động nội dung. Việc xác định nguyên nhân, tính hợp lệ hoặc giả mạo cần bằng chứng riêng. Bộ dữ liệu hiện dùng nhãn tổng hợp có kiểm soát và chưa có đánh giá độc lập trên tài liệu thật.

Seed 63 chia riêng theo template và cân bằng hai ngôn ngữ. Train có 12 template, validation 4, test 4. Hai cách trình bày của cùng kịch bản ở chung một tập. Khi chấm, thực nghiệm kiểm tra hash tài liệu, nhóm kịch bản và cặp câu/đoạn trùng giữa các tập. Các hàng test cùng kịch bản vẫn có tương quan.

Mỗi cặp có Original, Modified và ground truth với span, lý do nhãn, template và SHA-256. Chỉ mục chứa ID các ca HIGH có span tối đa bốn code point để rà tình huống thay đổi nhỏ. [Manifest](dataset_manifest.json) · [Hướng dẫn tái tạo](../../docs/week_06/RUN_GUIDE.md)
