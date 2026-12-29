# Thu thập bộ test DOCX chỉnh sửa thủ công

Mục tiêu là 100–200 cặp thực sự do người dùng chỉnh trong Word hoặc LibreOffice. Index bàn giao đang trống. Dùng thư mục riêng cho dữ liệu có quyền sử dụng và chỉ công bố bản đã được phép. Thư mục đó có `intake.json` và các đường dẫn tương đối tới DOCX cùng ground truth.

1. Chọn template hoặc họ nguồn chưa dùng trong các tập tổng hợp. Phân bổ tiếng Việt và tiếng Anh theo nguồn thực tế. Giữ lại cặp không đổi, chỉnh sửa đúng thẩm quyền và chỉnh sửa ngoài quy trình trong kịch bản kiểm chứng.
2. Một người chỉnh sửa và ghi trước/sau cùng vị trí. Người còn lại kiểm tra DOCX, ground truth và mức tác động trước khi xem dự đoán của hệ thống. Ghi mã người chỉnh và người rà soát.
3. Ghi mỗi mục trong `cases` với `pair_id`, `template_id`, `language` là `vi` hoặc `en`, `source`, `permission`, `editor_id`, `reviewer_id`, `original`, `modified` và `ground_truth`.
4. Ground truth có cùng `pair_id`, `annotation_method` đặt thành `human_edited_and_reviewed` sau khi hai người kiểm tra, `workflow` là `unchanged`, `authorized_edit` hoặc `unauthorized_edit`, và hai object `original.sha256`, `modified.sha256` cùng mảng `changes`. Tính hash bằng `Get-FileHash -Algorithm SHA256` và lưu chuỗi chữ thường.
5. Mỗi thay đổi ghi `type`, `location`, `before`, `after`. Dùng `semantic_impact` là LOW/MEDIUM/HIGH khi nguồn đủ ngữ cảnh, cùng `label_reason`. Ca đối chứng ghi `changes: []`. Có thể ghi toạ độ vùng nếu đã kết xuất ảnh và đo theo cùng kích thước trang.
6. Chạy `manual-audit` với index mới. Script đối chiếu hash, ID template, tính nhất quán của ground truth và sàng lọc trùng lặp với bộ tổng hợp. Người rà soát chịu trách nhiệm nhận diện các họ tài liệu trùng nhau nhưng khác tên hoặc khác byte.

Sau khi có dự đoán, tính metric riêng trên danh sách manual đã chốt. Luồng kiểm định manual cần xác nhận ngữ cảnh và người gán nhãn. Kết quả synthetic được lưu ở [benchmark Tuần 10](../../../docs/week_10/WEEKLY_REVIEW.md).
