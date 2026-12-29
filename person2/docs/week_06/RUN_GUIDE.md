# Chạy Tuần 6 trên Windows

Tuần 6 được đo bằng CPython 3.13.11 và ONNX Runtime 1.23.2 trên CPU. Cài môi trường riêng hoặc dùng lại môi trường Python của repository.

```powershell
py -3.13 -m venv .venv
$Python = '.\.venv\Scripts\python.exe'
& $Python -m pip install -r requirements-dev.txt -r requirements-ai.txt
& $Python -m pip check
```

## Sinh cặp, tải model và chạy thực nghiệm

```powershell
$Cache = 'artifacts/week_06/model'
$Dataset = 'artifacts/week_06/local-dataset'
$Experiment = 'artifacts/week_06/local-experiment'
& $Python -m document_forensics_data.week06 dataset --cards configs/week_06_impact_cards.json --template-config configs/week_02_templates.json --templates data/week_02/templates --output $Dataset
& $Python -m document_forensics_data.week06 fetch-model --config configs/week_06_model.json --model-dir $Cache
& $Python -m document_forensics_data.week06 experiment --dataset $Dataset --config configs/week_06_model.json --model-dir $Cache --output $Experiment --device cpu
```

Dataset chứa 600 thư mục cặp, `changes.jsonl` và `manifest.json`. Lệnh tải model cần mạng ở lần đầu và xác minh hai SHA-256. Có thể chép cache đã xác minh từ máy còn lại. Lệnh experiment chạy cục bộ, xuất `classifier.json`, `metrics.json`, `test_predictions.csv` và `test_errors.csv`. Chọn output mới cho lần chạy sau.

CPU là cấu hình đã đo. `--device auto` ưu tiên CUDA nếu ONNX Runtime báo có provider, nếu thiếu thì dùng CPU. `--device gpu` ghi cảnh báo khi phải về CPU. Máy có CUDA có thể dùng bản `onnxruntime-gpu` tương ứng thay gói CPU trong một môi trường riêng. Kết quả Tuần 6 dùng CPU.

## Mở panel với dự đoán trên bộ mẫu

```powershell
& $Python -m document_forensics_data.week06 preview --fixture frontend/public/fixtures/week05/deadline/result.json --original data/week_01/fixtures/original.docx --modified data/week_01/fixtures/text.docx --config configs/week_06_model.json --model-dir $Cache --classifier data/week_06/classifier.json --output artifacts/week_06/local-semantic-preview.json
Set-Location frontend
npm ci
npm run build
npm run preview
```

Chọn “Thay thời hạn hiệu chuẩn” và mở mục “Tác động ngữ nghĩa”. Bản build đã có preview chạy mô hình thật cho cặp này. Asset khớp cả hai hash DOCX trước khi hiển thị.

## Kiểm thử

```powershell
npm test
npm run qa:semantic
npm run qa:browser
Set-Location ..
$env:WEEK06_TEST_MODEL_DIR = (Resolve-Path 'artifacts/week_06/model').Path
& $Python -m unittest discover -s tests -v
& $Python -m ruff check --select E4,E7,E9,F,I document_forensics_data tests
& $Python -m ruff format --check document_forensics_data tests
```

Nếu cache báo thiếu hoặc sai hash, chạy lại `fetch-model` cùng config. Nếu panel báo thiếu ngữ cảnh, kiểm tra việc ánh xạ câu và đoạn trong Analyze. Xem [hướng dẫn tích hợp](INTEGRATION_GUIDE.md).
