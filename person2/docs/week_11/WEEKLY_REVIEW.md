# Review Tuần 11

| Ngày | Nhiệm vụ Người 2 | Kết quả |
|---|---|---|
| 14/12 | Cài đặt sạch và audit tái lập | Giải nén RC mới, khớp 203 tệp, chạy toàn bộ Python và cài frontend từ cache npm vào thư mục riêng |
| 15/12 | Chốt số liệu | Tính lại kết quả bốn phương pháp từ CSV dự đoán và đối chiếu membership test, lưu bảng và JSON khóa nguồn |
| 16/12 | Viết phần Methods và System | Đã xuất bản nội dung tích hợp báo cáo Người 2 ở Word, PDF và Markdown |
| 17/12 | Chuẩn bị phụ lục | Có hợp đồng API, dataset, quy trình prompt và bằng chứng theo mỗi bước |
| 18/12 | Kịch bản và hình ảnh | Có bốn ảnh thật, hai hình thực nghiệm, poster A3 một trang và clip WebM phụ đề |
| 19/12 | Chuẩn bị bảo vệ thử | Có kịch bản 2 phút, đề cương trình bày sáu slide và tám câu hỏi với câu trả lời |
| 20/12 | Backup, archive và smoke test cuối | Đã đóng gói Người 2, có SHA-256 nội bộ và bản sao cục bộ, smoke test trên RC đã giải nén |

## Những gì đã xác minh

- Python đạt 52/52 test từ bản RC giải nén trên Python portable riêng cùng 40 phụ thuộc đã khóa. Kho gói trên máy vẫn báo thiếu bản phân phối khóa khi thử tải wheel, nên lần cài mới từ kho chưa xác minh được.
- Frontend đạt 9/9 test JavaScript, 5 smoke test Edge và production build sau cài từ lockfile và cache npm. Demo thật trên app ở chế độ fixture có ca deadline và đối chứng, tải JSON và lưu bản in. Clip WebM đo được kích thước khung hình 1280×800 khi mở lại trong Chromium.
- Ma trận và số đo đã đọc lại từ 120 dự đoán Semantic và 48 dự đoán Risk/Anomaly. Contextual logistic đạt Macro F1 0,669, weighted rules đạt F1 0,545 và Isolation Forest đạt F1 0 tại ngưỡng đã khóa. [Bảng số liệu](REPORT_TABLES.md)
- Báo cáo DOCX có hai bảng và hai hình. Bản PDF A4 có bốn trang. Poster PDF A3 có một trang. [Báo cáo Word](REPORT_AI_DATA.docx) · [Báo cáo PDF](REPORT_AI_DATA.pdf) · [Poster](presentation/poster-a3.pdf) · [Clip](presentation/demo-fixture.webm)

## Phần còn chờ nghiệm thu nhóm

- Chưa có backend và renderer Người 1 trong gói này, nên luồng upload → Analyze → report → đọc lại SQLite nhóm, metric exact-diff/IoU và kết quả fingerprint engine vẫn mở. Dữ liệu manual có 0 cặp. 
- Các tài liệu phương pháp và hệ thống là phần đóng góp Người 2. Còn cần ghép nội dung Người 1, thông tin trường/nhóm và xác nhận mẫu hồ sơ của khoa. Buổi bảo vệ thử hai người cần lịch riêng. [Bàn giao kỹ thuật](INTEGRATION_GUIDE.md) · [Đề cương bảo vệ](DEFENSE_GUIDE.md)

Gói nộp Người 2 giữ nguyên mã chức năng ở RC Tuần 10. Tuần 11 bổ sung công cụ khóa số liệu và đóng gói, hướng dẫn, bản thảo, hình và clip. `README.md` và `PROGRESS.md` ghi trạng thái cả 11 tuần.
