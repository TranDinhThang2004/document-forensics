# Chạy Tuần 1 trên Windows

Mở PowerShell tại thư mục chứa README. Cài CPython 3.13 bản 64 bit. Tuần 1 đã được chạy bằng CPython 3.13.11 trên Windows AMD64. Các phiên bản thư viện nằm trong `requirements.txt` và `requirements-dev.txt`. Tuần 1 chạy trên CPU và dùng cấu hình CLI. Có thể đặt `$env:PYTHONUTF8 = '1'` theo `.env.example` để bật UTF-8 cho tiến trình Python.

```powershell
py -3.13 -m venv .venv
$Python = '.\.venv\Scripts\python.exe'
& $Python -m pip install -r requirements-dev.txt
& $Python -m pip check
```

## Tạo và kiểm tra DOCX

```powershell
& $Python -m document_forensics_data fixtures --output artifacts/week_01/fixtures
& $Python -m document_forensics_data inspect artifacts/week_01/fixtures/original.docx
& $Python -m document_forensics_data generate artifacts/week_01/fixtures/original.docx --output artifacts/week_01/pair --operation text_replacement --anchor '5 ngày làm việc' --text '10 ngày làm việc' --template-id week01-acceptance-record-vi-en --source-id original_synthetic --seed 17
```

Lệnh đầu tạo năm file DOCX và `catalog.json`. Lệnh `inspect` in danh sách ZIP part và kích thước chưa nén. Lệnh `generate` tạo `original.docx`, `modified.docx` và `ground_truth.json` trong thư mục cặp. Với `text_insertion`, `--text` được đặt ngay sau anchor. Với `text_deletion`, truyền anchor và bỏ `--text`.

## Benchmark và kiểm thử

```powershell
& $Python -m document_forensics_data benchmark data/week_01/fixtures/original.docx --workload configs/week_01_benchmark.json --output artifacts/week_01/local-benchmark --repeat 10 --seed 17
& $Python -m unittest discover -s tests -v
& $Python -m ruff check document_forensics_data tests
& $Python -m ruff format --check document_forensics_data tests
```

Benchmark xuất `benchmark.json`, `manifest.json` và thư mục `pairs` chứa 30 cặp đã mở lại và kiểm tra. Với workload mặc định, mỗi loại thay đổi xuất hiện 10 lần. Runtime phụ thuộc máy và trạng thái I/O. Kết quả kiểm thử kỳ vọng là 10 test pass.

| Lỗi thường gặp | Cách xử lý |
|---|---|
| PowerShell thiếu `py` | Dùng `python -m venv .venv` nếu `python --version` xác nhận CPython 3.13 đã cài |
| Output đã tồn tại | Chọn đường dẫn `--output` mới để giữ kết quả trước |
| Anchor ngoài run hỗ trợ | Kiểm tra ký tự và dấu cách. Chọn một đoạn chữ liền trong một run ở thân tài liệu |
| DOCX lỗi hoặc vượt giới hạn | Kiểm tra bằng lệnh `inspect` và sử dụng DOCX có phần `word/document.xml`, tối đa 20 MiB nén, 100 MiB sau giải nén và 2.048 part |
