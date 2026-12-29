# Đề cương trình bày và bảo vệ thử của Người 2

## Sáu slide

| Slide | Nội dung cần nói | Hình hoặc số liệu |
|---|---|---|
| 1 | Bài toán, DOCX, ranh giới giữa sự kiện và tín hiệu rà soát | Luồng trên poster |
| 2 | 20 template, ground truth, 12/4/4 template, manual 0 cặp | Bảng phân chia |
| 3 | MiniLM, sáu đặc trưng, cosine và logistic | Mô tả pipeline Semantic |
| 4 | Điểm theo quy tắc, Evidence, Isolation Forest | Ảnh điểm rà soát |
| 5 | Metric, ma trận nhầm lẫn, ca HIGH bị bỏ sót, profiling | Hai hình thực nghiệm |
| 6 | Demo deadline, đối chứng và phần tích hợp cần xác minh | Ảnh side-by-side và báo cáo |

## Câu hỏi và trả lời tham khảo

**Tại sao cần exact diff trước Semantic?** Exact diff cho biết chỗ nào và byte/đoạn nào đổi. Semantic lấy ngữ cảnh đã căn để ước lượng tác động của sự kiện chữ. Kết quả rủi ro vẫn liên kết lại ID sự kiện và vùng bằng chứng.

**Hạn chế rò rỉ dữ liệu giữa các tập như thế nào?** Toàn bộ mẫu của mỗi template ở cùng một tập. Hai biến thể của một ý định đi cùng nhau. Script đối chiếu template và SHA-256 giữa các tập. Khi có manual, intake cũng so template và hash với release tổng hợp, còn người rà soát kiểm tra các họ tài liệu tương đương.

**Vì sao dùng Macro F1?** Đo F1 của mỗi lớp rồi lấy trung bình đều. Bộ Semantic test có 40 ca LOW, 40 MEDIUM và 40 HIGH. Ma trận nhầm lẫn giúp phát hiện 9 ca HIGH bị gán LOW.

**Isolation Forest có giúp điểm rà soát hiện tại không?** Trên 48 mẫu synthetic held-out, tại ngưỡng đã khóa, Isolation Forest phát hiện 0/24 ca tampered. Weighted rules phát hiện 12/24. Vì vậy nhánh anomaly được giữ để đối chiếu thử nghiệm và điểm theo quy tắc là tín hiệu chính.

**Vì sao tác động ngữ nghĩa HIGH có thể đi cùng điểm Risk LOW?** Semantic mô tả tác động của một sự kiện trong ngữ cảnh. Risk tổng hợp tín hiệu cấp cặp theo trọng số và ngưỡng của quy trình rà soát. Hai thang có đơn vị đánh giá và mục đích khác nhau.

**SHA-256 xác nhận điều gì?** SHA-256 tính trên byte tệp. Hai DOCX có thể đổi hash khi đóng gói lại, dù text hiển thị giữ nguyên. Bộ Fingerprint phân biệt ca này và đặt kỳ vọng cho từng hash thành phần, chờ engine Người 1.

**Vì sao chưa có IoU hay kết quả manual?** IoU cần vùng dự đoán từ renderer thật trên cùng trang với ground truth. Bộ manual cần người chỉnh và người xác minh. Workspace đang có fixture, dữ liệu tổng hợp và quy trình tiếp nhận manual.

**Mô hình xử lý sự cố thế nào?** Khi thiếu ngữ cảnh, cache hoặc bộ suy luận, Semantic trả trạng thái có lý do. Người dùng vẫn xem được sự kiện và bằng chứng do pipeline cung cấp. Kết quả trên fixture hiện tại đã qua kiểm tra tải JSON và in.

## Diễn tập

Một người trình bày 5 phút rồi người kia hỏi ba câu về phương pháp và hai câu về kết quả. Buổi tự kiểm trong workspace đã luyện luồng trên fixture. Lịch bảo vệ thử có cả hai sinh viên cần thực hiện riêng với phần Người 1.
