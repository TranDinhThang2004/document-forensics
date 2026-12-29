# Chạy Tuần 7 trên Windows

Dùng môi trường Python 3.13 từ các tuần trước. Thực nghiệm đã chạy trên CPython 3.13.11 và scikit-learn 1.8.0. Pipeline risk dùng trực tiếp ChangeEvent và thống kê tài liệu, nên benchmark Tuần 7 dùng được mà không nạp encoder MiniLM.

```powershell
$Python = '.\.venv\Scripts\python.exe'
& $Python -m pip install -r requirements-ai.txt -r requirements-dev.txt
& $Python -m pip check
& $Python -m document_forensics_data.week07 dataset --config configs/week_07_scenarios.json --semantic-dataset artifacts/week_06/dataset --output artifacts/week_07/local-dataset
& $Python -m document_forensics_data.week07 experiment --dataset artifacts/week_07/local-dataset --policy configs/week_07_weights.json --anomaly configs/week_07_anomaly.json --output artifacts/week_07/local-experiment
```

Nếu máy thiếu dataset Tuần 6, tái tạo bằng [hướng dẫn Tuần 6](../week_06/RUN_GUIDE.md). Lệnh dataset xuất 240 thư mục cặp cùng `features.jsonl` và manifest. Lệnh experiment xuất metrics JSON, CSV dự đoán/lỗi và hai file artifact Isolation Forest. Mỗi lượt chạy ghi vào output mới.

## Giao diện và test

```powershell
Set-Location frontend
npm ci
npm test
npm run build
npm run qa:risk
npm run preview
```

Chọn mẫu “Thay thời hạn hiệu chuẩn” và mở “Điểm rà soát”. Chọn “Đối chứng không thay đổi” để kiểm tra điểm 0. Bộ mẫu chứa kết quả chạy trên chính hai file DOCX đã xác minh hash. Nút bằng chứng chuyển đến event trong viewer.

```powershell
Set-Location ..
& $Python -m unittest discover -s tests -v
& $Python -m ruff check --select E4,E7,E9,F,I document_forensics_data tests
& $Python -m ruff format --check document_forensics_data tests
```

Để tái tạo preview React từ thư mục repository, dùng bộ mẫu Tuần 5 và cặp phụ lục theo [hướng dẫn Tuần 5](../week_05/RUN_GUIDE.md), sau đó chạy:

```powershell
& $Python -m document_forensics_data.week07 preview --fixture-root frontend/public/fixtures/week05 --documents data/week_01/fixtures --multipage artifacts/week_05/multipage/pair --policy configs/week_07_weights.json --model data/week_07/isolation_forest.joblib --model-manifest data/week_07/anomaly_manifest.json --output artifacts/week_07/local-risk-preview.json
```

Nếu vừa tái tạo cặp phụ lục, thay `--multipage` bằng thư mục `pair` thực tế. Chỉ dùng Joblib từ bản bàn giao tin cậy và kiểm tra với manifest đi cùng. [Hướng dẫn lưu mô hình sklearn](https://scikit-learn.org/stable/model_persistence.html)
