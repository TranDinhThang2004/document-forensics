# Chạy Tuần 10 trên Windows

Dùng CPython 3.13 x64, Node.js ≥22.12 và Edge hoặc Chromium. Model dùng CPU với các tệp đã xác minh SHA-256. Tạo bộ nguồn và cache theo [Tuần 6](../week_06/RUN_GUIDE.md), [Tuần 7](../week_07/RUN_GUIDE.md) và [Tuần 8](../week_08/RUN_GUIDE.md). Giữ nguyên seed và các manifest Tuần 9. Các lệnh dùng thư mục đầu ra mới cho mỗi lượt.

## Cài đặt và xác minh RC

```powershell
py -3.13 -m venv .venv
$Python = '.\.venv\Scripts\python.exe'
& $Python -m pip install -r requirements-win-py313.lock.txt
& $Python -m pip check
& $Python -m document_forensics_data.week10 verify-candidate --root . --manifest data/week_10/release_candidate.json
```

Nếu máy không có bản phân phối trong kho đang dùng, lấy wheel đúng phiên bản từ kho nội bộ của nhóm hoặc máy đã chuẩn bị wheelhouse. Cài offline bằng `--no-index --find-links <wheelhouse>`. Node frontend dùng lockfile sẵn có.

## Chạy lại benchmark và kiểm tra bộ manual

```powershell
$Release = 'data/week_09/release/manifest.json'
$Semantic = 'artifacts/week_06/dataset'
$Anomaly = 'artifacts/week_07/dataset'
$Cache = 'artifacts/week_06/model'
& $Python -m document_forensics_data.week10 manual-audit --index data/week_10/manual/intake.json --release $Release --output artifacts/week_10/local-manual
& $Python -m document_forensics_data.week10 evaluate --release $Release --semantic $Semantic --anomaly $Anomaly --semantic-config configs/week_06_model.json --model-dir $Cache --policy configs/week_07_weights.json --anomaly-config configs/week_07_anomaly.json --output artifacts/week_10/local-evaluation
```

Kỳ vọng 120 dự đoán Semantic và 48 dự đoán Anomaly, có metrics JSON, CSV tổng hợp, dự đoán và bảng lỗi. Index manual đi kèm đang trống. Kết quả đúng là 0 cặp và metrics rỗng. Nếu báo lỗi hash corpus, tái tạo bộ nguồn từ cấu hình đã khóa và đối chiếu lại manifest Tuần 9. [Quy trình chuẩn bị cặp manual](../../data/week_10/manual/README.md)

## Robustness và profiling

```powershell
& $Python -m document_forensics_data.week10 robustness --fixtures data/week_01/fixtures --fingerprint artifacts/week_08/local-fingerprint --config configs/week_10_robustness.json --output artifacts/week_10/local-robustness
& $Python -m document_forensics_data.week10 profile --release $Release --semantic $Semantic --config configs/week_06_model.json --model-dir $Cache --classifier data/week_06/classifier.json --anomaly $Anomaly --policy configs/week_07_weights.json --model data/week_07/isolation_forest.joblib --model-manifest data/week_07/anomaly_manifest.json --output artifacts/week_10/local-profile
```

Robustness có 22 cặp, gồm 16 cặp truy xuất từ manifest Fingerprint và 6 cặp sinh dưới `pairs/` của output Tuần 10. Profile ghi wall time, RSS và peak working set trên Windows. Đóng các tác vụ nặng trước khi đo lại để số liệu giữa các lượt dễ so sánh.

## Chạy test và diễn tập

```powershell
$env:WEEK06_TEST_MODEL_DIR = (Resolve-Path $Cache).Path
& $Python -m unittest discover -s tests -v
& $Python -m ruff check --select E4,E7,E9,F,I document_forensics_data tests
& $Python -m ruff format --check document_forensics_data tests
Set-Location frontend
npm.cmd ci
npm.cmd test
npm.cmd run build
npm.cmd run qa:report
npm.cmd run preview
```

Mở ca deadline trong bộ mẫu để kiểm tra vùng bằng chứng, Semantic, Risk, lịch sử và tải báo cáo. Mở ca đối chứng để kiểm tra báo cáo không có thay đổi. Sau khi ghép backend, chạy thêm suite Analyze 70 cặp và bộ robustness theo [hướng dẫn tích hợp](INTEGRATION_GUIDE.md).
