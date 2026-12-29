# Nghiệm thu bản tích hợp

## Mở rộng Office và PDF ngày 20/12/2026

Đã chạy 89 kiểm thử Python và 14 kiểm thử giao diện bằng Node.js. Đã kiểm tra trên Chrome cả giám định một tệp và so sánh theo cặp XLSX, PPTX, PDF, kiểm tra niêm phong và in báo cáo. Các cặp mẫu do nhóm tự tạo. Phép thử chữ ký PDF dùng chứng thư tạm, kiểm tra bản ký và bản có dữ liệu đã ký bị sửa. Không xác minh độ tin cậy của chứng thư.

| Định dạng | Kết quả quan sát trên mẫu |
|---|---|
| Excel | Phát hiện sửa giá trị, công thức và định dạng ô, ẩn hàng, cột và trang tính |
| PowerPoint | Phát hiện thay tiêu đề và ghi chú, ẩn slide 2 và thêm slide 3 |
| PDF | Phát hiện thay chữ trên trang 1, OCR trang ảnh số 2 và thay đổi ảnh, thuộc tính, chú thích |

[Hướng dẫn chạy lại và giới hạn](OFFICE_VA_PDF.md). Đây là kiểm tra chức năng. Chưa có bộ đánh giá độc lập cho ba định dạng bổ sung. Chưa đo độ chính xác OCR trên bộ tài liệu thật.

## Kết quả DOCX ngày 19/12/2026

### Phạm vi kết quả

Bộ dữ liệu tự sinh dùng để kiểm tra mã và tìm lỗi. Đã dùng kết quả để điều chỉnh cách gộp sự kiện nên đây là số đo hồi quy trên bộ phát triển. Chưa có đánh giá độc lập trên tài liệu do người khác sửa và rà soát.

| Phép đo | Kết quả | Diễn giải |
|---|---:|---|
| Loại và số lượng sự kiện | 58/70 cặp khớp hoàn toàn | Chạy lại parser, comparator và lớp chuyển đổi trên cùng tệp sau khi gộp các mảnh thay đổi đầu/chân trang và liên kết gói |
| Precision, Recall, F1 micro | 80,41% · 95,12% · 87,15% | 78 đúng, 19 dư và 4 thiếu khi ghép theo loại trong từng cặp. Chưa chấm đúng vị trí hay nội dung từng bằng chứng |
| Thời gian trung vị | 4,18 giây/cặp | Lần chạy 70 cặp qua FastAPI TestClient, có dựng trang, trước thay đổi cuối về gộp sự kiện và niêm phong. Không tính truyền qua mạng |
| Quan sát có thay đổi hình ảnh | 5 cặp thay đổi, 1 cặp không đổi | Phù hợp với 6 trường hợp được chọn. Cỡ mẫu nhỏ |
| IoU trung bình khi dựng lại DOCX | 0,0018 | Tọa độ tham chiếu do trình dựng khác tạo. Phép đo cho thấy vùng gần như không trùng, chưa đủ cơ sở công bố định vị chính xác |
| IoU khi dùng trực tiếp ảnh tham chiếu | 0,3106 | Chỉ đo thuật toán so điểm ảnh trong cùng hệ tọa độ. Vùng chữ tham chiếu và hộp pixel thay đổi có thể khác kích thước |
| SHA-256 thô | 16/16 | Quan hệ giống hoặc khác byte |
| Fingerprint theo chính sách tuần 8 | 16/16 | Kiểm tra các ràng buộc same, changed, any_changed của từng cặp theo profile normalized-components-3 |

[Chi tiết theo từng cặp](benchmark-team.json) · [Kết quả Word Compare](word-comparison.json)

### Cách tính và các lỗi còn lại

- Với mỗi loại trong một cặp, số đúng là giá trị nhỏ hơn giữa số kỳ vọng và số quan sát. Phần dư tính là dương tính giả, phần thiếu tính là âm tính giả. Không dùng số cặp trùng làm độ chính xác của mô hình AI.
- Ban đầu có 50/70 cặp khớp. Bản cập nhật gộp các đoạn con của cùng chỉnh sửa đầu hoặc chân trang, nối quan hệ với phần gói thêm/xóa, nhận diện lề gáy. Bằng chứng chi tiết vẫn trong report.json. Các lỗi còn lại gồm chia nhỏ thay thế thành nhiều thao tác, đổi mã quan hệ nhưng giữ đích, thay đổi đánh số gây thêm sự kiện cấp đoạn.
- IoU dùng hợp các hình chữ nhật trên lưới 1000 × 1000 cho từng phía từng trang, rồi lấy trung bình những phía có hợp khác rỗng. Cặp không đổi không được cộng điểm 1. Phép đo này không phải IoU ghép một-một theo sự kiện. Khi cặp có bố cục khác, cần gán nhãn thủ công trên ảnh của chính trình dựng trước khi kết luận về độ chính xác vị trí.
- Microsoft Word 16.0 qua CompareDocuments ghi nhận lần lượt 2, 2, 2, 1, 0, 2 revisions cho deadline, inventory, progress-image, bold-status, unchanged và appendix-page. Cả hai công cụ đều tách được trường hợp không đổi trong bộ này. Một revision của Word và một sự kiện OOXML có thể có phạm vi khác nhau. Chưa có căn cứ tuyên bố công cụ nào chính xác hơn.
- Theo [bảng thực nghiệm riêng của Người 2](../person2/docs/week_11/REPORT_TABLES.md), bộ phân loại ngữ nghĩa đạt macro-F1 0,669 trên 120 mẫu. Trên 48 mẫu rủi ro, luật có F1 0,545 và Isolation Forest có F1 0,000, ROC-AUC 0,503. Giữ phát hiện bất thường ở mức thử nghiệm. Không dùng kết quả này để kết luận giả mạo.

## Bảo quản bằng chứng và chữ ký

1. Khi tiếp nhận, hệ thống ghi giờ UTC và SHA-256 của DOCX. Sau xử lý, chương trình lập danh mục các tệp kết quả, ghi giờ niêm phong và xác thực danh mục bằng HMAC-SHA256. DOCX tải lên bị dọn. Muốn tái giám định cần giữ bản gốc riêng. Nên lưu biên nhận ở nơi độc lập.
2. Chọn **Kiểm tra lại** để đọc lại các tệp trên máy chủ. Thêm, sửa hoặc mất tệp kết quả sẽ làm kiểm tra thất bại. Nếu seal.json bị xóa, trạng thái là chưa có niêm phong. PDF hoặc bản JSON rút gọn do trình duyệt xuất không nằm trong danh mục lưu trên máy chủ.
3. Khóa nằm tại `%USERPROFILE%\.docforensics\evidence.key` hoặc thư mục do `DOCFORENSICS_KEY_DIR` chỉ định. Bảo vệ và sao lưu khóa riêng. Mất khóa sẽ không xác thực được hồ sơ cũ. Người có quyền thay cả khóa và hồ sơ có thể tạo niêm phong mới. Hai mốc tiếp nhận và niêm phong chưa phải nhật ký bàn giao giữa nhiều người hay dấu thời gian độc lập.
4. Trên Windows, phần kiểm tra chữ ký OPC dùng WindowsBase trong PowerShell với chính sách RemoteSigned riêng cho tiến trình con. Mẫu signed_demo.docx dùng chứng thư tự ký thử nghiệm, chỉ ký /word/document.xml. Kiểm thử đối chứng đã đổi bản sao và nhận InvalidSignature. Không kiểm tra chuỗi tin cậy, thu hồi, dấu thời gian hay chữ ký viết tay. Nếu thiếu trình xác minh, hệ thống chỉ báo phát hiện thành phần chữ ký.
5. Chức năng giám định đọc thuộc tính, theo dõi chỉnh sửa, bình luận, cờ ẩn trực tiếp trên run, tham chiếu ngoài và thành phần nhúng. Báo cáo giới hạn 500 mục đầu, mỗi đoạn trích tối đa 400 ký tự. Không suy diễn lịch sử đã bị xóa hoặc nhận diện mọi kiểu che giấu qua style, màu và bố cục.

## Tái lập

Tại thư mục gốc sau khi cài theo README, dùng PowerShell. Lệnh so Word cần Microsoft Word cho Windows. Bộ đo tạo dữ liệu trong person2/artifacts và kết quả tạm trong outputs/benchmark-team. Chỉ dùng --resume khi tiếp tục cùng phiên bản mã. Lệnh chấm sẽ cập nhật docs/benchmark-team.json.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m pytest -q
& $py -m scripts.prepare_benchmark
& $py -m scripts.benchmark_team
& $py -m scripts.score_team
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File scripts\word_compare.ps1
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File scripts\verify_signature.ps1 -Path fixtures\docx\signed_demo.docx
```

Để chạy thử trên Chrome, cài thêm Playwright trong môi trường Python và chạy `python -m scripts.check_workspace` khi ứng dụng đang mở ở cổng 8018. Thao tác này tạo hồ sơ mẫu trong lịch sử. Quy trình thu thập [dữ liệu thủ công](../person2/data/week_10/manual/README.md) cần người chỉnh và người kiểm tra độc lập, có quyền sử dụng tài liệu. Hiện chưa có cặp nào đủ điều kiện trong bộ bàn giao.
