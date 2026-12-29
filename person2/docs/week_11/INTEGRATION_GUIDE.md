# Bàn giao Tuần 11 cho Người 1

Gói Người 2 gồm RC khóa SHA-256, cấu hình, model, app React, fixture, số liệu thực nghiệm, báo cáo phương pháp, poster và video ngắn. Có thể giải nén trên máy còn lại và dùng lệnh verify trước khi ghép. [Hướng dẫn chạy](RUN_GUIDE.md)

[Lớp nối dịch vụ, demo bằng DOCX và lệnh thu kết quả exact/visual](../PREMERGE_DEMO.md)

## Các mốc cần đóng khi ghép

1. Chốt mapping ChangeEvent và gọi Semantic/Risk ngoài frontend bằng contract Tuần 6–7. Giữ thứ tự sự kiện và ID bằng chứng.
2. Chạy upload hai DOCX, Analyze thật, visual diff và đọc lại job/phiên bản trong SQLite chung. Dùng 10 golden cases và suite 70 cặp. Sau đó kiểm tra fingerprint engine trên 16 cặp, báo riêng hash byte và hash thành phần. [Checklist nghiệm thu kỹ thuật](../week_10/INTEGRATION_GUIDE.md)
3. Cập nhật phần System của báo cáo với kiến trúc và transaction thực tế của Người 1. Chỉ điền exact-diff F1, IoU, latency toàn pipeline và manual metrics khi có kết quả đo cùng ground truth. [Phụ lục contracts và dataset](APPENDIX.md)
4. Ghép logo/tên nhóm, poster và thuyết minh theo mẫu khoa. Clip bàn giao là bản Người 2 chạy với fixture. Nếu quay video nhóm từ API thật, dùng kịch bản và hiện rõ nguồn dữ liệu trong phiên. 
5. Đóng ZIP nhóm và xác minh trên máy thứ hai. Archive Người 2 và bản sao cục bộ đã được kiểm tra checksum. Việc nộp hồ sơ thuộc nhóm sinh viên.

## Dữ liệu gửi khi review

Kèm phản hồi Analyze và job ID của một ca deadline, một ca không đổi, output 70 cặp, JSON Fingerprint, thông tin runtime và trạng thái In/Export. Đính kèm bảng thay đổi contract nếu hai máy đang dùng khác tên type, loại evidence hoặc quy ước pagination. Các thay đổi tích hợp cần review trước khi đóng gói bản nhóm.
