# Dataset card Tuần 8

Bộ kiểm tra Fingerprint có 16 cặp DOCX tổng hợp, dùng nội bộ đồ án. Nguồn kế thừa là [Tuần 1](../week_01/DATASET_CARD.md), [Tuần 3](../week_03/DATASET_CARD.md) và [Tuần 4](../week_04/DATASET_CARD.md). Mỗi cặp có SHA-256 của hai tệp, khác biệt byte theo part và quy tắc đối chiếu hash thành phần.

| Nhóm | Số cặp | Kiểm tra |
|---|---:|---|
| Đối chứng | 6 | Bản sao, đổi tên, đóng gói ZIP lại, ba trường metadata được xem là biến động |
| Nội dung | 3 | Text trong body, ô bảng và header |
| Định dạng hoặc cấu trúc trình bày | 4 | Format, kích thước ảnh, lề section, numbering |
| Media hoặc package | 3 | Thay media, đổi mã relationship, thêm package part |

SHA-256 tệp đo toàn bộ byte nên đổi khi đóng ZIP lại. Test thành phần đề xuất giữ hash khi đổi cách đóng gói, bỏ qua ba trường metadata theo chính sách v1 và phân biệt sửa media với sửa kích thước hiển thị. Những ca phân loại được cả vào style và structure dùng điều kiện ít nhất một thành phần thay đổi; cách ánh xạ cuối cùng cần đồng thuận với Người 1.

Kết quả chuẩn bị trong workspace xác minh 16/16 cặp ở mức byte. Hai lần tái tạo từ cùng nguồn cho cùng manifest và SHA-256. Ca đóng gói lại đảo thứ tự các part và dùng timestamp ZIP cố định. Hash thành phần còn thiếu 16/16 đầu ra engine. Fixture hỗ trợ nghiệm thu theo kịch bản cụ thể. Tập này chưa được dùng để đo độ chính xác Fingerprint hoặc hiệu năng PDF/OCR.

[Manifest](fingerprint_manifest.json) · [Kết quả kiểm tra](../../docs/week_08/fingerprint_check.json)
