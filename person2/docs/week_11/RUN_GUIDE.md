# Chạy và kiểm tra hồ sơ Tuần 11 trên Windows

Giải nén gói bàn giao vào thư mục mới. Cần CPython 3.13 x64, Node.js 22.12 trở lên và Edge hoặc Chromium. Có thể dùng PowerShell và `npm.cmd` nếu máy chặn script `npm.ps1`.

## Chạy code đã đóng băng

```powershell
py -3.13 -m venv .venv
$Python = '.\.venv\Scripts\python.exe'
& $Python -m pip install -r requirements-win-py313.lock.txt
& $Python -m pip check
& $Python -m document_forensics_data.week10 verify-candidate --root . --manifest data/week_10/release_candidate.json
```

Kỳ vọng “203 release files verified”. Nếu kho không cung cấp phiên bản đã khóa, dùng bộ wheel tương ứng trên máy nhóm với `--no-index --find-links <wheelhouse>`. Lần xác minh Tuần 11 dùng Python portable riêng với 40 thư viện đã khóa từ máy hiện tại. Khi dùng cache encoder đã xác minh, trỏ biến bên dưới vào thư mục chứa ONNX và tokenizer.

```powershell
$env:WEEK06_TEST_MODEL_DIR = (Resolve-Path artifacts/week_06/model).Path
& $Python -m unittest discover -s tests -v
Set-Location frontend
npm.cmd ci
npm.cmd test
npm.cmd run build
npm.cmd run qa:report
npm.cmd run preview
```

Nếu cache encoder chưa có, dùng `fetch-model` trong [hướng dẫn Tuần 6](../week_06/RUN_GUIDE.md). Các số liệu đã phát hành đọc được từ CSV và JSON mà không cần huấn luyện lại.

Trong workspace đã chuẩn bị sẵn công cụ portable, có thể dùng `.tooling/python/python.exe`, đặt `WEEK06_TEST_MODEL_DIR` tới `.tooling/week06-model` và chạy frontend bằng Node.js trong `.tooling/node-v22.22.0-win-x64`. Từ `frontend/`, cài theo lockfile với `npm.cmd ci --offline --cache ../.tooling/npm-cache` sau khi thêm thư mục Node.js portable vào PATH.

## Tái tạo hồ sơ phương pháp và số liệu

Từ thư mục gốc, sau khi cài dependencies của frontend:

```powershell
& $Python -m docs.week_11.lock_results
node docs/week_11/presentation.mjs
& $Python -m docs.week_11.build_report
node docs/week_11/print_report.mjs
```

Kỳ vọng số đo của bốn phương pháp khớp JSON/CSV Tuần 10, một báo cáo DOCX/PDF, poster A3 một trang, bốn ảnh chụp và clip WebM. Clip dùng ảnh giao diện thật trên fixture, có phụ đề. Có thể mở clip trong Edge. [Kịch bản có lời dẫn](DEMO_SCRIPT.md)

Để kiểm tra archive bàn giao, chạy `python docs/week_11/handoff.py verify <đường-dẫn-zip>`. Để đóng lại archive, dùng `python docs/week_11/handoff.py pack <tệp-zip-mới>` từ thư mục gốc. Gói bao gồm model huấn luyện của nhóm và config MiniLM; cache bên thứ ba có thể tải riêng theo revision và hash đã khóa.
