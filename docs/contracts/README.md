# Đánh giá hợp đồng ngày 29/12/2026

## Chạy thử trong Windows

Từ thư mục có README.md của dự án, cài môi trường theo hướng dẫn chính. Chạy `run-contracts.cmd` rồi mở [trang phân tích hợp đồng](http://127.0.0.1:8020/app/). Lệnh này dùng bộ phân loại 2.0.0. Lệnh `run-team.cmd` tiếp tục dùng 1.0.0 ở cổng 8018. Kết quả hiển thị phiên bản của bộ phân loại khi mô hình sẵn sàng.

Mở chức năng so sánh và chọn `original.docx` cùng `modified.docx` trong một thư mục dưới [fixtures/contracts](../../fixtures/contracts). Chọn đúng thứ tự và kiểm tra lại câu trước và sau khi sửa.

| Thư mục | Ý nghĩa mong đợi của kịch bản |
|---|---|
| LOW | Đổi cách viết đơn vị tiền, số tiền không đổi |
| MEDIUM | Đổi cách đánh mã bản tham khảo |
| HIGH | Đổi số tiền thuê nhà |
| REVIEW | Tiền điện từ 5.355.000 lên 5.405.000 đồng. Phép chấm theo đoạn của bản 2 dự đoán LOW cho ca HIGH này |

Nhãn do kịch bản quy định. Điểm tác động của câu, điểm rủi ro của tệp và xác nhận quyền sửa là ba thông tin riêng. Việc phát hiện thay đổi không xác định người sửa hoặc ý định.

## Hai loại bằng chứng

1. **Phiên bản công khai.** Đối chiếu 25 tệp DOCX do [Common Paper](https://commonpaper.com/standards/) phát hành theo [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), thuộc chín nhóm. Có 16 cặp liền kề, một số cặp dùng chung phiên bản. Xem [nhật ký của nhà phát hành](https://commonpaper.com/standards/cloud-service-agreement/versions/) và [danh sách kết quả](public_pairs.json). Tệp tải giữ nguyên byte, tên trong bộ rà soát đổi thành A và B cho thuận tiện. Không dùng các tệp này để học mô hình. Trong 13 điểm đối chiếu chọn từ nhật ký, 11 điểm khớp điều kiện tìm cụm từ trong nội dung và cả 11 xuất hiện trong kết quả so sánh. Hai điểm chưa xác nhận được trên cặp tải về là Data Processing Agreement 1.0–1.1 và Design Partner Agreement 1.2–1.3. Ba cặp còn lại chỉ chạy so sánh. Kiểm tra này không có nhãn đầy đủ để tính F1. Tệp Word là hợp đồng mẫu có lịch sử phiên bản, chưa có xác nhận của doanh nghiệp về việc ký hay sửa.
2. **Cặp tiếng Việt do chương trình tạo.** [Tám tệp nguồn Việt Nam và 25 bản Common Paper](../../contracts_lab/sources.json) có địa chỉ tải, nơi xuất bản, ngày lấy, SHA-256 và mục đích sử dụng. Các biểu mẫu Việt Nam cung cấp trường tham khảo. Kịch bản thử và nhãn do nhóm xây dựng, không suy diễn giá trị pháp lý hoặc hiệu lực văn bản.

| Nguồn tham khảo | Dùng cho | Phạm vi |
|---|---|---|
| [05/2023/TT-BNV](https://congbaocdn.chinhphu.vn/CongBaoCP/VanBan/2023/5/39332/44737-1-2023719-7205-2023-tt-bnv.pdf) và [32/2019/NĐ-CP, mẫu 03–04](https://congbaocdn.chinhphu.vn/CongBaoCP/VanBan/2019/4/28852/26560-1-2019397-39832-2019-nd-cp.pdf#page=39) | Huấn luyện | Dịch vụ, lao động, đặt hàng, thanh lý |
| [02/2023/TT-BXD, phần 1](https://congbaocdn.chinhphu.vn/CongBaoCP/VanBan/2023/3/39086/44250-1-2023615-61602-2023-tt-bxd.pdf#page=13) và [phần 2](https://congbaocdn.chinhphu.vn/CongBaoCP/VanBan/2023/3/39086/44253-1-2023617-61802-2023-tt-bxd.pdf#page=8) | Hiệu chỉnh | Tư vấn, thi công, EPC |
| [16/2023/TT-BCT](https://datafiles.chinhphu.vn/cpp/files/vbpq/2023/9/16-bct.signed.pdf) và các mẫu [thuê nhà](https://xaydungchinhsach.chinhphu.vn/mau-hop-dong-thue-nha-o-119240827172441217.htm), [thuê mua căn hộ](https://xaydungchinhsach.chinhphu.vn/mau-hop-dong-cho-thue-mua-can-ho-chung-cu-119240827165126998.htm), [mua bán nhà](https://xaydungchinhsach.chinhphu.vn/mau-hop-dong-mua-ban-thue-mua-nha-o-119240827171655617.htm) | Kiểm thử | Tiền điện, quyền sử dụng, thời hạn và số tiền liên quan đến nhà ở |

Mỗi bối cảnh có 6 quy tắc, mỗi quy tắc có 5 lựa chọn và 2 cách trình bày. [24 bối cảnh](../../contracts_lab/scenarios.py) tạo 720 biến thể, tức 1.440 cặp. Hai cách trình bày cùng kịch bản luôn cùng tập. Các câu có thể dùng chung cấu trúc hoặc từ vựng giữa các bối cảnh. Vì vậy, số cặp lớn hơn số tình huống độc lập. Có 180 cặp sử dụng bố cục Word công khai kèm phiếu mô phỏng. Các cặp còn lại sử dụng phiếu do nhóm tạo.

[Đối chiếu Forensics](forensics.json) trên 540 cặp kiểm thử có một đoạn bị sửa tìm đúng đoạn và tái hiện đúng nội dung bằng các thao tác ký tự ở 540 cặp. So chính tệp gốc với nó ở 108 tệp không phát sinh sự kiện. Phép đo chạy bộ đọc, bộ so sánh và bước chuyển đổi sự kiện. Không đo tọa độ ảnh, nhiều thay đổi đồng thời hay tốc độ xử lý qua mạng. Các kết quả 58/70 và 87,15% trong [đợt cũ](../NGHIEM_THU.md) có tiêu chí khác.

## Đánh giá AI

| Dữ liệu | Học | Chọn tham số | Kiểm thử |
|---|---:|---:|---:|
| Mẫu cũ | 360 | 120 | 120 |
| Hợp đồng mô phỏng | 720 | 180 | 540 |
| Tổng | 1.080 | 300 | 660 |

Giữ nguyên MiniLM. Hai phép huấn luyện lại sử dụng hồi quy logistic với 6 hoặc 13 đặc trưng, chuẩn hóa trên tập học. Chọn C trong 0,1, 1 và 10 theo macro-F1 tập hiệu chỉnh. Bản 2 có C bằng 0,1, bổ sung giá trị số, cách ghi số, đơn vị thời gian, nghĩa vụ, chủ thể, dấu hiệu hồ sơ phụ và điều khoản chính. Xem [đặc trưng](../../person2/document_forensics_data/contract_features.py) và [trọng số](../../person2/data/contracts/classifier.json).

| Macro-F1 theo đoạn | Bản 1 | Bản 2 |
|---|---:|---:|
| 540 mẫu hợp đồng | 0,564 | 0,955 |
| 120 mẫu cũ | 0,550 | 0,670 |
| 60 mẫu tiếng Việt thuộc bộ cũ | 0,467 | 0,414 |
| 60 mẫu tiếng Anh thuộc bộ cũ | 0,638 | 0,898 |

[Chấm theo đoạn](runtime.json) gọi bộ phân loại riêng từng cặp đoạn như khi ứng dụng nhận một thay đổi, không chạy toàn bộ API cho 660 mẫu. Bản 2 gán LOW cho 23/180 mẫu HIGH của tập hợp đồng. Hãy đối chiếu [từng dự đoán](runtime.csv). Do kết quả tiếng Việt trên tập cũ giảm, bản 2 được cung cấp dưới dạng thử nghiệm riêng.

[Chấm theo lô](metrics.json) sử dụng câu tách sẵn và ngữ cảnh, so bốn cấu hình trên cùng đầu vào. Ở 540 mẫu hợp đồng, macro-F1 của ngưỡng cosine, bản 1, bản huấn luyện lại với 6 đặc trưng và bản 2 lần lượt là 0,294, 0,551, 0,659 và 0,967. [Dự đoán theo lô](predictions.csv) được ghi riêng. Dữ liệu từng tập được mã hóa riêng. MiniLM INT8 có thể cho điểm hơi khác khi đổi thành phần lô. Giữ nguyên [số liệu công bố ban đầu](../../person2/docs/week_11/REPORT_TABLES.md).

## Tái lập

Cần Python 3.12, các gói trong requirements-ai.txt và MiniLM theo scripts/setup_model.py. Từ gốc dự án, chạy trong PowerShell trên bản sao dùng để thực nghiệm. Lệnh train ghi lại trọng số bản 2 và kết quả đo. Nếu nguồn công khai thay đổi, dừng và kiểm tra SHA-256 trước khi dùng.

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\contracts_lab\fetch.ps1
$py = '.\.venv\Scripts\python.exe'
& $py -m contracts_lab.external
& $py -m contracts_lab.corpus
& $py -m contracts_lab.forensics
& $py -m contracts_lab.train
& $py -m contracts_lab.runtime
& $py -m contracts_lab.review outputs\contracts\review-new
& $py -m pytest -q tests/test_contracts.py
```

Tệp nguồn nằm trong `outputs/contracts/sources`. Tra từng nhãn, đường dẫn cặp, vị trí và lý do tại `outputs/contracts/data/ground_truth.jsonl`. Tệp chi tiết từng cặp Common Paper nằm trong `outputs/contracts/comparisons`. Lệnh review tạo thư mục mới và không ghi đè phiếu đã điền.

Mở Phieu_ra_soat.xlsx sau khi giải nén toàn bộ thư mục. Hai người đọc riêng A và B, ghi vị trí, trước/sau, nhãn và lý do trước khi xem dự đoán. Không đưa cặp công khai hoặc cặp máy tạo vào chỉ số do người sửa độc lập. Chưa có kết quả đã được hai người xác nhận. [Quy trình tiếp nhận tài liệu do người dùng sửa](../../person2/data/week_10/manual/README.md) vẫn tách riêng.

