# Giám định tài liệu Office và PDF

**Đề tài**  
Xây dựng hệ thống pháp chứng và xác minh tính toàn vẹn tài liệu Office có hỗ trợ trí tuệ nhân tạo

Phạm vi Office trong đồ án gồm Word DOCX, Excel XLSX và PowerPoint PPTX. PDF là định dạng trao đổi tài liệu được hỗ trợ bổ sung. Chưa hỗ trợ trực tiếp DOC, XLS, PPT, các định dạng có macro hoặc tệp yêu cầu mật khẩu. Khi chuyển đổi định dạng để khảo sát, cần giữ riêng bản gốc và ghi lại cách chuyển đổi vì dấu vết có thể thay đổi.

## Chạy và trình diễn

Từ thư mục gốc trên máy Windows đã cài môi trường, chạy `.\run-team.cmd` rồi mở [giao diện nhóm](http://127.0.0.1:8018/app/). Xem [hướng dẫn cài trên máy mới](../README.md#cài-trên-máy-mới). Dùng tệp tin cậy trên máy cục bộ. Hai tệp phải cùng định dạng, tối đa 20 MiB mỗi tệp. Bộ dựng trang yêu cầu LibreOffice hoặc ONLYOFFICE cho tài liệu Office.

1. Chọn **Giám định** và tải bản sửa. Đọc SHA-256, thuộc tính, dấu vết, trạng thái chữ ký và kết quả kiểm tra niêm phong.
2. Chọn **So sánh** và tải cặp gốc, sửa. Bấm **Phân tích tài liệu**. Đối chiếu thay đổi trước và sau với ảnh trang. Ô, đối tượng và ghi chú có vị trí riêng. Nội dung ẩn có thể không xuất hiện trên trang in.
3. Mở **Báo cáo pháp chứng**, tải JSON hoặc chọn **In / lưu PDF**. Chọn **Lịch sử** để mở lại hồ sơ và kiểm tra niêm phong. Thử tải cùng một tệp vào hai bên làm đối chứng.

| Mẫu trong kho mã | Điều cần kiểm tra |
|---|---|
| Word, thư mục `person2/data/week_01/fixtures` | So sánh original.docx và text.docx. Giám định riêng fixtures/docx/inspection_demo.docx để tìm nội dung ẩn và dấu vết biên tập. |
| [Excel gốc](../fixtures/office/original.xlsx) và [bản sửa](../fixtures/office/modified.xlsx) | B1 từ 500 thành 1000, B2 từ =SUM(B1:B1) thành =B1*2, ẩn hàng 3, cột C và trang Details. |
| [PowerPoint gốc](../fixtures/office/original.pptx) và [bản sửa](../fixtures/office/modified.pptx) | Tiêu đề và ghi chú slide 1 thay đổi, slide 2 bị ẩn và có thêm slide 3. |
| [PDF gốc](../fixtures/office/original.pdf) và [bản sửa](../fixtures/office/modified.pdf) | Thời hạn từ 5 thành 10 ngày. Trang 1 có lớp chữ và bản sửa có chú thích. Trang 2 chỉ có ảnh, kiểm tra chữ OCR với ảnh gốc. |

## Cách diễn giải bằng chứng

- SHA-256 đo sự trùng khớp của toàn bộ byte. Dấu vân tay theo nội dung, cấu trúc, định dạng, đa phương tiện, thuộc tính và gói dùng từng quy tắc riêng cho mỗi định dạng. Chỉ đối chiếu cùng phiên bản quy tắc. Hai tệp khác SHA-256 có thể cho cùng nội dung trên màn hình. Với PDF, thành phần gói dùng SHA-256 toàn tệp làm đầu vào.
- Chế độ giám định đọc gói Office, liên kết ngoài và tệp nhúng. XLSX đối chiếu tên trang và tọa độ ô, kiểu dữ liệu, công thức đã lưu, ghi chú, định dạng, gộp ô và trạng thái ẩn. Hệ thống không tính lại công thức để xác nhận kết quả. Chèn hàng hoặc đổi tên trang có thể sinh nhiều sự kiện. PPTX ghép ID slide và đối tượng, lấy nội dung, bảng, vị trí, định dạng trực tiếp, ảnh và ghi chú. Tạo lại đối tượng có thể làm đổi ID.
- PDF so theo thứ tự trang, đọc chữ, ảnh, tập thuộc tính phông chữ, liên kết, biểu mẫu, chú thích, tệp đính kèm và số phiên bản lưu tăng dần. Mỗi lần lưu có thể hợp lệ. Các trang ảnh hoặc đồ họa không có chữ được thử OCR bằng PyMuPDF với dữ liệu Tesseract tiếng Việt và Anh, tối đa 12 trang mỗi tệp. Trang đã có một phần chữ không được tự OCR toàn trang. Khi thiếu dữ liệu OCR hoặc đọc thất bại, hồ sơ ghi nhận trang cần xem thủ công.
- Kiểm tra chữ ký trong **Giám định**. Trên Windows, Office dùng WindowsBase kiểm tra các phần ký OPC. PDF dùng pyHanko để đối chiếu dữ liệu đã ký và hiển thị phạm vi bao phủ. ENTIRE_FILE là toàn tệp, ENTIRE_REVISION là một phiên bản đã ký và có thể còn dữ liệu sau đó. Chưa xác thực danh tính, chuỗi tin cậy hoặc thu hồi chứng thư. HMAC niêm phong kết quả lưu cục bộ độc lập với chữ ký tác giả.
- Mô hình ngữ nghĩa chỉ chấm thay đổi văn bản có đủ ngữ cảnh. Công thức, định dạng và cấu trúc dùng quy tắc. Mô hình và điểm rủi ro trên ba định dạng mới còn thử nghiệm. Isolation Forest chỉ áp dụng cho DOCX. Điểm dùng để xếp thứ tự rà soát, không xác nhận giả mạo. Các số liệu F1, IoU và thời gian trong đợt đánh giá DOCX không đại diện cho định dạng mới.
- Giới hạn dựng ảnh là 80 trang, 12 triệu điểm ảnh mỗi trang ở 120 DPI. Với XLSX, bộ đọc giới hạn 50.000 ô XML và tổng diện tích vùng gộp 50.000 ô mỗi trang tính. Ba bộ đọc mới giới hạn 100.000 bản ghi, 12 triệu ký tự tính theo nhãn và giá trị, 3.000 sự kiện mỗi cặp. Bộ đọc chạy trong tiến trình riêng với thời hạn 90 giây. Các cấu trúc như biểu đồ, hiệu ứng trình chiếu, mẫu nền hoặc đối tượng nhúng chưa được phân tích đầy đủ.

## Kiểm tra lại

Từ thư mục gốc, sau khi cài môi trường theo README, chạy trong PowerShell.

```powershell
.\.venv\Scripts\python.exe scripts\setup_ocr.py
.\.venv\Scripts\python.exe -m pytest -q tests\test_office_formats.py tests\test_pdf_signature.py
```

Kiểm tra giao diện tùy chọn cần Chrome và gói Python Playwright. Khi ứng dụng đang chạy, dùng `.\.venv\Scripts\python.exe scripts\check_office_workspace.py 8018`. Lệnh tạo hồ sơ mẫu cục bộ và ba báo cáo PDF trong outputs. Có thể tạo lại dữ liệu minh họa bằng scripts/generate_office_fixtures.py, thao tác này ghi lại sáu tệp trong fixtures/office và có thể thay đổi SHA-256 do thời điểm tạo.
