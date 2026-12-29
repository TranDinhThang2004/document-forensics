# Kịch bản demo và lời dẫn

## Bản video ngắn đính kèm

Clip WebM khoảng 16 giây, dùng bốn ảnh ghi từ giao diện thật và phụ đề. Clip dành cho phần giới thiệu, không có thu tiếng. Nếu quay bản thuyết minh, dùng kịch bản 2 phút dưới đây với đúng trạng thái kết nối của buổi demo.

| Thời gian bản có lời | Thao tác trên màn hình | Lời dẫn |
|---|---|---|
| 0:00–0:20 | Mở bộ mẫu “Thay thời hạn hiệu chuẩn”. Chọn sự kiện và nhảy tới vùng trang | “Hai phiên bản khác nhau ở thời hạn thực hiện, từ 5 lên 10 ngày làm việc. Vùng ảnh liên kết với đúng sự kiện trong bảng.” |
| 0:20–0:45 | Mở Semantic và sau đó mở Điểm rà soát | “Thời hạn đổi tác động đến nghĩa vụ nên sự kiện này có mức ngữ nghĩa HIGH. Điểm rà soát lấy tín hiệu đã cấu hình, mỗi đóng góp có lý do và ID sự kiện.” |
| 0:45–1:10 | Mở timeline, kiểm tra SHA-256 của từng phiên bản và mở báo cáo | “Lịch sử mẫu lấy từ SQLite. Hash được tính trên byte DOCX. Báo cáo giữ thay đổi, tọa độ bằng chứng và các kết quả đã có trong phiên phân tích.” |
| 1:10–1:30 | Tải JSON, mở bản xem trước in, rồi chọn ca không đổi | “Xuất JSON để đối chiếu và in báo cáo nếu cần. Ca đối chứng cho thấy trạng thái không có thay đổi.” |
| 1:30–2:00 | Mở hình kết quả, chỉ vào hai nhóm mẫu và các giới hạn | “Macro F1 Semantic có ngữ cảnh là 0,669 trên 120 mẫu tổng hợp. Trên 48 mẫu Risk, Isolation Forest không bắt được ca dương tại ngưỡng đã khóa. Bộ manual và benchmark toàn pipeline vẫn chờ nghiệm thu.” |

Trong demo độc lập, giữ phần nguồn “Bộ mẫu kiểm chứng” hiện rõ trên giao diện. Nếu backend ghép đã qua smoke test, mở bằng upload hai file DOCX thật và đọc lại dữ liệu theo ID job. Cần cất riêng tệp báo cáo mẫu để chuyển về ca fixture khi môi trường tích hợp không sẵn sàng.

## Ảnh đã chụp

- [Đối chiếu vùng bằng chứng](presentation/01-comparison.png)
- [Điểm rà soát](presentation/02-risk.png)
- [Báo cáo deadline](presentation/03-report.png)
- [Đối chứng không đổi](presentation/04-unchanged.png)
- [Clip WebM có phụ đề](presentation/demo-fixture.webm)
