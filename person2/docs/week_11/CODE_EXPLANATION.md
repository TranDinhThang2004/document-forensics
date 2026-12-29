# Giải thích công việc đóng gói Tuần 11

- `lock_results.py` đối chiếu miền nhãn, ID/template và số mẫu với hai manifest test đã khóa. Script tính lại confusion matrix, Precision, Recall, F1 và ROC-AUC khi áp dụng từ CSV rồi so với JSON thực nghiệm. File `RESULTS_LOCK.json` ghi hash nguồn và trạng thái của phép đo còn thiếu.
- `presentation.mjs` xây app Vite bằng tiện ích trình duyệt có sẵn, mở ca deadline và ca không đổi trên Edge. Script chụp bốn trạng thái thật, tạo hình từ dữ liệu đã khóa, dựng poster A3 và tạo clip từ chuỗi ảnh bằng MediaRecorder. Clip được mở lại trong trình duyệt để kiểm tra khung hình 1280×800.
- `build_report.py` dùng Markdown báo cáo làm nguồn cho cả Word và HTML in. Hình kết quả lấy trực tiếp từ `presentation/`. `print_report.mjs` dùng trình duyệt lưu bản PDF từ HTML với cùng nội dung.
- `handoff.py` chọn tệp từ danh sách RC và tài liệu bàn giao, kiểm tra SHA-256 tệp trước khi đóng gói, ghi bảng SHA-256 nội bộ và mở lại ZIP để đối chiếu từng mục. Các thư mục phụ thuộc, .env cá nhân, bộ model cache bên thứ ba và file tạm được giữ ngoài gói nộp.

Giữ thông tin thực nghiệm gốc ở Tuần 10. Khi cần học cách tự tái lập nội dung, bắt đầu từ `test_predictions.csv`, kiểm tra một hàng trong ground truth và tính các đại lượng TP/FP/FN. Sau đó đối chiếu hình và báo cáo với phép tính đã lưu. Nội dung chuẩn bị trả lời phản biện ở [Đề cương bảo vệ](DEFENSE_GUIDE.md).
