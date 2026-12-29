# Demo và nghiệm thu trước khi gộp mã

## Demo trên máy Người 2

Mở giao diện ở localhost. Nút **Mở kết quả mẫu** dùng SHA-256 của hai tệp được chọn để khớp cặp đã kiểm chứng. Các tệp chỉ được đọc để tính hash trong trình duyệt. Kết quả giữ nguồn fixture và đọc Semantic, Risk, lịch sử SQLite đã xuất từ các bước dựng mẫu.

| Thử trên giao diện | Bản gốc | Bản sửa | Kết quả mong đợi |
|---|---|---|---|
| Thay thời hạn | [original.docx](../data/week_01/fixtures/original.docx) | [text.docx](../data/week_01/fixtures/text.docx) | Một ChangeEvent, vùng bằng chứng, Semantic HIGH, Risk, lịch sử và nút tải báo cáo |
| Đối chứng | [original.docx](../data/week_01/fixtures/original.docx) | [original.docx](../data/week_01/fixtures/original.docx) | Không ghi nhận thay đổi |
| Cặp chưa có trong bộ mẫu | text.docx | original.docx | Thông báo chưa có trong bộ mẫu |

Khi tự mở lại trên Windows, dùng Node 22 theo [hướng dẫn cài](week_11/RUN_GUIDE.md), vào thư mục frontend, cài dependencies từ lockfile và chạy `npm.cmd run dev`. Khi cấu hình `VITE_ANALYZE_URL` và khởi động lại Vite, nút **Phân tích DOCX** gửi hai tệp tới backend của nhóm. 

## Nối dịch vụ vào Analyze của Người 1

Sau khi parser, comparator và renderer trả các sự kiện cùng payload Analyze v0, gọi lớp nối sau. Tạo các service khi backend khởi động theo [Semantic](week_06/INTEGRATION_GUIDE.md) và [Risk](week_07/INTEGRATION_GUIDE.md).

```python
from document_forensics_data.analyze_integration import attach_history, enrich_analysis

response = enrich_analysis(
    analyze_payload,
    comparator_events=raw_events,
    contexts=aligned_contexts,
    original_body_paragraph_count=original_body_paragraph_count,
    semantic=semantic_service,
    risk=risk_service,
)
response = attach_history(
    response,
    provenance_repository,
    document_id=document_id,
    original_version_id=original_version_id,
    modified_version_id=modified_version_id,
)
```

`aligned_contexts` ánh xạ ID sự kiện sang `SemanticInput`. Lớp nối kiểm tra ID và loại sự kiện, giữ thứ tự `changes` của Analyze và dùng sự kiện comparator gốc để tính Risk. Thiếu ngữ cảnh hoặc thống kê vẫn dùng trạng thái fallback hiện hành. `attach_history` dùng sau khi backend ghi phiên bản, kiểm tra cả thứ tự hai version và hash tệp rồi đính kèm lịch sử. Backend nhóm chịu trách nhiệm về session, ID job, renderer, fingerprint, lưu trữ ảnh và transaction chung.

## Kiểm thử sau khi ghép

Từ thư mục gốc. Đổi URL dưới đây theo cấu hình của Người 1. Lệnh có đối số visual sẽ thêm 6 cặp ngoài 70 cặp hồi quy. Khi chuẩn bị hai máy, thêm `--preflight` và bỏ `--endpoint` để kiểm tra 76 đường dẫn cùng hash mà chưa gửi HTTP. Dùng một đường dẫn output mới cho mỗi lần chạy.

```powershell
New-Item -ItemType Directory -Force artifacts/premerge | Out-Null
node frontend/tools/check-analyze.mjs --endpoint http://127.0.0.1:8000/analyze `
  --suite docs/week_09/regression.json --week03 artifacts/week_03/dataset --week04 artifacts/week_04/structural `
  --visual-fixtures frontend/public/fixtures/week05 --visual-documents data/week_01/fixtures `
  --visual-multipage artifacts/week_05/multipage/pair --output artifacts/premerge/analyze-capture.json
python -m document_forensics_data.acceptance_metrics --capture artifacts/premerge/analyze-capture.json `
  --week03 artifacts/week_03/dataset --week04 artifacts/week_04/structural `
  --visual frontend/public/fixtures/week05 --output artifacts/premerge/metrics
```

Runner giữ phản hồi đã khớp hash ngay cả khi sai số lượng ChangeEvent. Bảng kiểm trước gộp chỉ chứng minh dữ liệu đầu vào. Thời gian thu được là thời gian quan sát ở client, gồm mạng và xác minh hash.

- **Exact diff:** công cụ so một-một theo loại, vị trí và nội dung có kiểu. Khi xuất benchmark, phía comparator đính kèm `changes[].evaluation` với `location`, `before` và `after` theo đơn vị ground truth của corpus. Dùng `null` nếu loại đó ghi vị trí bên trong giá trị trước/sau. Ví dụ cho chỉnh chữ: `{"location":{"body_paragraph_index":4,"run_index":0,"offset_unit":"unicode_code_point"},"before":{"start":33,"end":40,"text":"15 ngày"},"after":{"start":33,"end":40,"text":"45 ngày"}}`. Nếu không có metadata này, bảng ghi ca chưa chấm. Kiểu dữ liệu và đơn vị định vị cần được duyệt trước khi báo cáo F1. Precision, recall hoặc F1 có mẫu số bằng 0 được lưu là `null`.
- **Visual IoU:** sáu cặp tham chiếu đối chiếu theo trang, phía, loại và tỷ lệ trang. Phối ghép vùng một-một và chấm vùng kỳ vọng bị bỏ sót bằng 0. Vùng dư báo riêng. Chỉ dùng kết quả nếu ảnh tham chiếu và renderer đã thống nhất hệ tọa độ, bao gồm crop và pagination. Với bộ đối chứng không có vùng, mean IoU là `null` và vẫn báo vùng dư nếu có.
- **Fingerprint:** đưa JSON kết quả thực từ engine vào lệnh xác minh ở [Tuần 8](week_08/RUN_GUIDE.md), dùng corpus hiện có tại `artifacts/week_08/fingerprint`. Dùng [hướng dẫn Tuần 10](week_10/INTEGRATION_GUIDE.md) cho bộ robustness.
- **Manual:** giữ benchmark thủ công tách riêng. [Quy trình nhập bộ test](../data/week_10/manual/README.md)

## Tiêu chí xác nhận

Xác nhận demo cục bộ bằng ca thay thời hạn, ca đối chứng, một cặp ngoài bộ mẫu và xuất JSON. Sau khi gộp, kiểm thử thật trên 70 cặp exact và 6 cặp visual, mở lại lịch sử và job của ít nhất một ca, đối chiếu 16 cặp fingerprint, kiểm tra kết quả export và chấm các phép đo có đủ dữ liệu. Kế hoạch PDF/OCR áp dụng sau khi luồng DOCX nhóm đã nghiệm thu.

### Kết quả trước khi gộp

RC 1.0.0-rc.3 đạt 57 test Python, 11 test JavaScript, build Vite và 5 lượt smoke test Edge. Bộ kiểm tra đầu vào đã đọc, đối chiếu hash đủ 76/76 cặp. Đây là số cặp đã chuẩn bị để chạy qua Analyze, chưa có điểm exact-diff F1 hoặc IoU từ hệ thống nhóm. Demo dùng dữ liệu fixture với trạng thái nguồn hiển thị ngay trên báo cáo.
