# Phụ lục bàn giao Người 2

## A. API, dịch vụ và một phản hồi kiểm chứng

| Thành phần | Dữ liệu đôi bên cần thống nhất | Tài liệu kiểm chứng |
|---|---|---|
| Upload Analyze | HTTP POST multipart, hai trường `original` và `modified` | [Analyze response v0](../../contracts/proposals/analyze_response.v0.schema.json) |
| Comparator → Semantic | ID sự kiện, loại, câu/đoạn đã căn, vị trí | [ChangeEvent v1 đề xuất](../../contracts/proposals/change_event.v1.schema.json) · [SemanticResult](../../contracts/proposals/semantic_result.v1.schema.json) |
| Comparator → Risk | ChangeEvent, ID đối chiếu và số đoạn body gốc | [RiskResult](../../contracts/proposals/risk_result.v1.schema.json) |
| Fingerprint và phiên bản | SHA-256, hash thành phần, version cha, thời điểm ghi và event count | [Fingerprint observations](../../contracts/proposals/fingerprint_observations.v1.schema.json) · [ProvenanceHistory](../../contracts/proposals/provenance_history.v1.schema.json) |
| Xuất báo cáo | ID analysis, thông tin hai tài liệu, changes, tọa độ, hash ảnh, Risk và Provenance | [Hướng dẫn ghép Tuần 9](../week_09/INTEGRATION_GUIDE.md) |

```powershell
curl.exe -X POST -F "original=@original.docx" -F "modified=@modified.docx" http://127.0.0.1:8000/analyze
```

Ví dụ URL thuộc cấu hình sau khi hai máy ghép API. Fixture có ID `deadline` là dữ liệu so sánh đã đóng gói để diễn tập, với nguồn `fixture`; phản hồi Analyze thật dùng `exact_diff`. [Fixture deadline](../../frontend/public/fixtures/week05/deadline/result.json)

## B. Dataset, file và tái lập

| Nhóm | Mục đích | Nguồn |
|---|---|---|
| Cặp Tuần 3–4 | 50 cặp content/table/image/format và 20 cặp structural | [Tuần 3](../../data/week_03/DATASET_CARD.md) · [Tuần 4](../../data/week_04/DATASET_CARD.md) |
| Semantic và Anomaly | 600 cặp Semantic, 240 cặp feature/scenario, giữ split 12/4/4 template | [Release Tuần 9](../../data/week_09/release/manifest.json) |
| Robustness | 16 cặp Fingerprint và 6 cặp bổ sung | [Manifest Tuần 10](../../data/week_10/robustness_manifest.json) |
| Bộ manual | 0 cặp đã xác nhận; có intake và quy tắc dùng dữ liệu riêng | [Manual intake](../../data/week_10/manual/README.md) |
| Kết quả | Dự đoán, ma trận nhầm lẫn, time/RSS và số đo không có dữ liệu | [Kết quả đã khóa](RESULTS_LOCK.json) |

Artifact model logic là `data/week_06/classifier.json`, `data/week_07/isolation_forest.joblib` và `data/week_07/anomaly_manifest.json`. MiniLM ONNX và tokenizer sử dụng file/config đã ghim theo SHA-256. Dữ liệu tổng hợp sinh lại từ các cấu hình và seed trong repository. [Cấu hình model](../../configs/week_06_model.json)

## C. Prompt làm việc và cách kiểm chứng

Các prompt dưới đây là chỉ dẫn biên tập quy trình cho phụ lục. Số liệu trong báo cáo đến từ dữ liệu và kết quả đo có lưu tệp.

| Bước | Chỉ dẫn làm việc | Bằng chứng nghiệm thu |
|---|---|---|
| Dataset | Dùng DOCX có cấu trúc thật, gán ground truth theo loại và vị trí, giữ split theo template | Kiểm tra template ID, SHA-256, nhãn và synthetic scope |
| Semantic | Chạy cosine và logistic trên cùng test split, chọn tham số bằng validation | Đối chiếu từng ID, CSV dự đoán và confusion matrix |
| UI | Hiển thị bằng chứng đã kiểm chứng, trình bày nguồn fixture và trạng thái thiếu API | Smoke test Edge, ảnh chụp và JSON báo cáo |
| Review | Khóa nguồn số liệu, ghi phần chưa đo, loại bỏ tuyên bố ngoài phạm vi | RESULTS_LOCK, danh sách thiếu và báo cáo Tuần 11 |
