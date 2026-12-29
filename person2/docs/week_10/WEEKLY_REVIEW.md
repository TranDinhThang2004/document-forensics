# Review Tuần 10

| Ngày | Nhiệm vụ Người 2 | Kết quả |
|---|---|---|
| 07/12 | Chốt tập test, chuẩn bị dữ liệu chỉnh thủ công | Giữ nguyên test split theo template. Index manual qua audit có 0 cặp |
| 08/12 | Semantic benchmark | Tái chạy cosine threshold và logistic classifier, 120 ca test |
| 09/12 | Anomaly/Risk benchmark | Tái chạy weighted rules và Isolation Forest, 48 ca test. Dữ liệu manual báo riêng |
| 10/12 | Robustness | Xác minh và tái tạo 22 cặp DOCX, gồm đối chứng và ca kết hợp nội dung với nhiễu |
| 11/12 | Runtime, memory, batch | Đo Semantic batch 1/8/24/48 và hai chế độ Risk. Giữ batch 24, dùng chấm theo lô cho đánh giá Isolation Forest ngoại tuyến |
| 12/12 | Release candidate | RC `1.0.0-rc.1` phần Người 2, khóa 40 phân phối Python cho Windows cùng frontend lockfile |
| 13/12 | Demo và nghiệm thu | Diễn tập các fixture với frontend cài sạch. Full pipeline còn cần backend và database Người 1 |

## Kết quả tổng hợp

| Mô hình | Mẫu test | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Semantic cosine threshold, macro | 120 | 0,523 | 0,483 | 0,495 | — |
| Semantic context logistic, macro | 120 | 0,670 | 0,675 | 0,669 | — |
| Weighted risk rules | 48 | 0,600 | 0,500 | 0,545 | 0,717 |
| Isolation Forest | 48 | 0,000 | 0,000 | 0,000 | 0,503 |

Semantic classifier dự đoán đúng 20/40 ca HIGH và gán 9 ca HIGH thành LOW. Weighted rules phát hiện 12/24 ca tampered trong bộ tổng hợp. Isolation Forest bỏ sót 24/24 ca tampered và báo 4/24 ca normal tại ngưỡng đã khóa. Giữ weighted rules làm điểm rà soát chính. [CSV tổng hợp](summary.csv) · [Semantic JSON](semantic/metrics.json) · [Anomaly JSON](anomaly/metrics.json)

Benchmark kiểm tra đủ ID dự đoán, hash corpus và template test theo manifest Tuần 9. Số đo dùng ground truth tổng hợp. Bộ manual có 0 ca, vì vậy chưa tính metric manual. Precision/Recall/F1 exact diff và IoU chưa đo vì còn thiếu đầu ra từ backend nhóm. [Audit manual](manual-audit.json)

## Hiệu năng và ổn định

| Batch Semantic | Trung vị cho 120 ca | Peak working set | Số nhãn đổi so với batch 24 |
|---:|---:|---:|---:|
| 1 | 1,299 s | 529,3 MiB | 2 |
| 8 | 1,121 s | 529,3 MiB | 0 |
| 24 | 1,119 s | 529,6 MiB | 0 |
| 48 | 1,204 s | 588,9 MiB | 1 |

Đo trên CPU, sau warm-up, trung vị ba lượt, process riêng theo batch. Batch 8 có độ lệch cosine tối đa 0,0334 so với batch 24. Giữ cấu hình đã khóa. Chênh lệch nhãn theo cách nhóm input là giới hạn cần so lại với workload thực tế. Thời gian của 48 ca Risk là khoảng 0,0013 s với weighted rules và 0,574 s với rules kèm Isolation Forest từng ca. Bước chấm Isolation Forest riêng trên vector đã có mất 0,0137 s khi chạy theo lô và khớp điểm từng ca. Đây là chi phí inference cục bộ. [Profile JSON](profile.json)

## Kiểm thử, bản bàn giao và mốc chung

- Workspace đạt 52/52 test Python, Ruff lint và format, cùng `pip check`. Frontend cài mới từ lockfile và cache npm trong thư mục riêng, đạt 9/9 test JavaScript, 5 smoke test Edge và production build. Đã kiểm tra tải JSON, điều hướng vùng bằng chứng và in báo cáo trên fixture.
- Kho gói cấu hình trên máy không trả bản phân phối Python đã khóa. Đã dựng một Python portable riêng từ bản nhúng và 40 thư viện đã cài cục bộ, đối chiếu version và hash trong RECORD khi có. Toàn bộ 52/52 test Python đạt trong bản sao này. Kết quả từ lần cài mới trực tiếp qua kho gói còn chờ.
- Cả 203 tệp của release candidate khớp SHA-256 trong bản sao kiểm thử, gồm hai tệp kết quả Tuần 7 mà test hồi quy cần đọc. Hai lượt dựng robustness cho manifest trùng byte. Mốc nhóm còn cần ghép pipeline upload → Analyze → report, benchmark exact/visual và kiểm tra dữ liệu lưu SQLite trên cài đặt sạch. [Manifest RC](../../data/week_10/release_candidate.json) · [Tích hợp](INTEGRATION_GUIDE.md)

Mã Tuần 10 nằm ở `week10.py`, `week10_evaluation.py`, `week10_robustness.py`, `week10_profile.py`, `manual_intake.py`, `release_candidate.py` cùng cấu hình, lockfile và test. Dataset card, manifest và index tiếp nhận manual ở `data/week_10/`. [Dataset card](../../data/week_10/DATASET_CARD.md)
