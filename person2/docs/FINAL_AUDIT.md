# Rà soát mã nguồn và nghiệm thu

Phần Người 2 đã có bộ sinh và kiểm tra dữ liệu DOCX, mô hình Semantic và Risk, thực nghiệm, SQLite provenance, giao diện, cơ chế xuất báo cáo và gói bàn giao. Workspace hiện chứa phần Người 2. Phần kiểm tra backend, renderer, exact diff và fingerprint của Người 1 thuộc mốc nghiệm thu sau khi ghép.

## Sửa lỗi phát hiện khi rà soát

Frontend từng chấp nhận phản hồi Analyze hợp lệ về cấu trúc dù SHA-256 do server trả về thuộc tệp khác. Runner kiểm thử 70 cặp đã có so hash, nhưng luồng upload của giao diện chưa làm bước này. Ca hồi quy dùng tệp DOCX thật, một phản hồi có đúng hash và một phản hồi có hash không khớp trên bản sửa. Luồng mới tính SHA-256 cho mỗi tệp khi server cung cấp hash. Nếu hash khác, ứng dụng hiển thị lỗi và chặn kết quả, gồm nút xuất báo cáo. Phản hồi cũ thiếu trường hash vẫn dùng được theo contract hiện hành. Để đối chiếu hash, chạy frontend qua HTTPS hoặc localhost để có Web Crypto. [Web Crypto digest](https://developer.mozilla.org/en-US/docs/Web/API/SubtleCrypto/digest)

## Các điểm còn mở theo thứ tự nghiệm thu

| Mức | Hạng mục | Hiện trạng |
|---|---|---|
| Ảnh hưởng luồng chính | API upload, parser, comparator, renderer, job và SQLite chung | Upload đã qua kiểm tra client với phản hồi kiểm soát. Cần chạy 70 cặp qua backend nhóm và mở lại báo cáo/job đã lưu. |
| Ảnh hưởng hợp đồng | Taxonomy và payload giữa comparator, AI và frontend | Đã có schema đề xuất, dữ liệu mẫu và kiểm tra shape. ChangeEvent v1 đề xuất và bộ Evidence cấu trúc có phạm vi loại riêng. Hai bên cần chốt ánh xạ metadata, formatting, structural và ID bằng chứng. |
| Ảnh hưởng số liệu | Exact-diff F1, IoU, fingerprint thành phần và snapshot | Đã xác minh 70 cặp hồi quy cục bộ, 22 cặp robustness và SHA-256 tệp của 16 cặp Fingerprint. Còn 16/16 cặp thiếu đầu ra engine thành phần. IoU cần vùng của renderer thật. Báo cáo JSON hiện lưu tọa độ và hash ảnh nếu có. Gói snapshot từ phiên phân tích cần backend. |
| Giới hạn thực nghiệm | Bộ manual, mức tổng quát hóa và lệch nhãn theo batch | 0 cặp chỉnh thủ công đã qua rà soát. Semantic đạt Macro F1 0,669 trên dữ liệu tổng hợp. Isolation Forest đạt F1 0 ở ngưỡng hiện tại. Một số nhãn Semantic đổi khi đổi batch, nên giữ batch 24. |
| Tái lập trên máy khác | Cài mới Python từ kho gói và chạy full stack ở máy thứ hai | Frontend đã cài từ lockfile và cache. Python đã qua bộ test trong bản portable sao chép phụ thuộc khóa. Kho gói trên máy chưa cung cấp đủ phiên bản để xác minh cài mới trực tiếp. |
| Phạm vi có điều kiện | PDF/OCR đầu vào | Hoãn theo kế hoạch tới khi DOCX core được nghiệm thu. Trình duyệt đã xuất bản in PDF của báo cáo DOCX. |

## Kết quả rà soát lại

Đã chạy 52 test Python, gồm suy luận thực với MiniLM trên CPU, 11 test JavaScript, build production và 5 smoke test Edge. Đọc lại schema JSON, fixture Analyze, hash ảnh, kết quả AI cục bộ, SQLite và hai bộ đánh giá offline. Tệp số liệu thực nghiệm Tuần 10–11 vẫn khớp với các nguồn đã khóa.

Bản sửa thuộc RC 1.0.0-rc.2. Workspace giữ gói bàn giao hiện hành và bản sao lưu đã đối chiếu SHA-256. [Hướng dẫn tích hợp Tuần 11](week_11/INTEGRATION_GUIDE.md)
