# Chạy Tuần 9 trên Windows

Cần Python 3.13, Node.js 22.12 trở lên và Edge hoặc Chromium để chạy kiểm thử giao diện. Cài thư viện bằng `python -m pip install -r requirements-dev.txt -r requirements-ai.txt`. Đặt `BROWSER_EXECUTABLE` nếu Edge không nằm ở vị trí cài mặc định. Dùng `npm.cmd` trong PowerShell nếu máy chặn chạy `npm.ps1`.

## Tái tạo release dữ liệu và golden cases

Tạo các bộ nguồn ở đường dẫn bên dưới theo hướng dẫn [Tuần 3](../week_03/RUN_GUIDE.md), [Tuần 4](../week_04/RUN_GUIDE.md), [Tuần 6](../week_06/RUN_GUIDE.md) và [Tuần 7](../week_07/RUN_GUIDE.md).

```powershell
$Python = '.\.venv\Scripts\python.exe'
& $Python -m document_forensics_data.week09 release --semantic artifacts/week_06/dataset --anomaly artifacts/week_07/dataset --output artifacts/week_09/local-release
& $Python -m document_forensics_data.week09 regression --week03 artifacts/week_03/dataset --week04 artifacts/week_04/structural --golden configs/week_09_golden_cases.json --output artifacts/week_09/local-regression
```

Kỳ vọng sáu manifest chia tập, báo cáo `70/70 offline pairs passed` và mười golden cases. Nếu gặp lỗi thư mục đã tồn tại, dùng tên output mới để giữ lần chạy cũ. Nếu lỗi SHA-256, tái tạo bộ nguồn tương ứng từ seed và cấu hình đã ghim. Các lệnh chỉ đọc tệp từ bộ nguồn và tạo thư mục đầu ra mới.

Sau khi đã chạy thực nghiệm ở Tuần 6 và 7, xuất bản ghi môi trường, hash và số liệu tương ứng. Đường dẫn tệp đầu ra phải mới.

```powershell
& $Python -m document_forensics_data.week09 experiment --run-id semantic-w06 --task semantic --release artifacts/week_09/local-release/manifest.json --metrics artifacts/week_06/experiment/metrics.json --model artifacts/week_06/experiment/classifier.json --config configs/week_06_model.json --output artifacts/week_09/local-semantic.json
& $Python -m document_forensics_data.week09 experiment --run-id anomaly-w07 --task anomaly --release artifacts/week_09/local-release/manifest.json --metrics artifacts/week_07/experiment/metrics.json --model artifacts/week_07/experiment/isolation_forest.joblib --config configs/week_07_weights.json --output artifacts/week_09/local-anomaly.json
```

## Chạy giao diện và demo

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd test
npm.cmd run build
$env:REPORT_DEMO_OUTPUT = Join-Path (Resolve-Path ..\artifacts\week_09) 'demo'
npm.cmd run qa:report
npm.cmd run preview
```

Mở cặp “Thay thời hạn hiệu chuẩn”, vào “Báo cáo” rồi mở nội dung. “Xem vùng” đưa người xem về ảnh trang và vùng thay đổi. “Tải JSON” lấy dữ liệu phân tích hiện tại. “In / lưu PDF” mở chức năng in của trình duyệt. Bộ demo tự động lưu ba ảnh, JSON và bản in PDF vào `REPORT_DEMO_OUTPUT`.

```powershell
Set-Location ..
& $Python -m unittest discover -s tests -v
& $Python -m ruff check --select E4,E7,E9,F,I document_forensics_data tests
& $Python -m ruff format --check document_forensics_data tests
```

Nếu đã tải encoder cho Tuần 6, đặt `WEEK06_TEST_MODEL_DIR` trỏ vào thư mục model để chạy ca hồi quy inference. Để chạy kiểm tra qua backend thật, dùng lệnh ở phần [Tích hợp Analyze](INTEGRATION_GUIDE.md).
