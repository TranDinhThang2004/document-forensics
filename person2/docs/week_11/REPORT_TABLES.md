# Bảng số liệu thực nghiệm đã đối chiếu

| Phương pháp | Mẫu test | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Cosine threshold (macro) | 120 | 0.523 | 0.483 | 0.495 | — |
| Contextual logistic (macro) | 120 | 0.670 | 0.675 | 0.669 | — |
| Weighted risk rules | 48 | 0.600 | 0.500 | 0.545 | 0.717 |
| Isolation Forest | 48 | 0.000 | 0.000 | 0.000 | 0.503 |

Các tập kiểm thử là dữ liệu tổng hợp theo template. Bộ manual có 0 cặp và chưa có chỉ số đánh giá.

[Nguồn CSV Tuần 10](../week_10/summary.csv) · [Khóa kết quả JSON](RESULTS_LOCK.json)
