# Chạy Tuần 3 trên Windows

Dùng CPython 3.13. Môi trường đã kiểm thử là CPython 3.13.11 trên Windows AMD64. Chạy từ thư mục chứa README. Dùng lại môi trường Tuần 2 nếu đã cài.

```powershell
py -3.13 -m venv .venv
$Python = '.\.venv\Scripts\python.exe'
& $Python -m pip install -r requirements-dev.txt
```

## Tái tạo 50 cặp

```powershell
& $Python -m document_forensics_data.week02 dataset --config configs/week_02_templates.json --edits configs/week_02_edits.json --templates data/week_02/templates --output artifacts/week_03/week02-source --seed 27
& $Python -m document_forensics_data.week03 dataset --config configs/week_03_cases.json --templates data/week_02/templates --week02 artifacts/week_03/week02-source --output artifacts/week_03/local-dataset
```

Lệnh đầu tái tạo 30 cặp nguồn. Lệnh thứ hai xuất 50 thư mục cặp cùng `manifest.json` và `difficult_cases.json`. Mỗi thư mục cặp có `original.docx`, `modified.docx` và `ground_truth.json`. Đường dẫn trong manifest tính từ thư mục dataset. Có thể truyền `--week02 artifacts/week_02/dataset` nếu folder đã có từ Tuần 2.

## Chạy baseline chuỗi

```powershell
New-Item -ItemType Directory -Force artifacts/week_03/example | Out-Null
Set-Content -LiteralPath artifacts/week_03/example/original.txt -Value 'Term: 15 days.' -Encoding Ascii -NoNewline
Set-Content -LiteralPath artifacts/week_03/example/modified.txt -Value 'Term: 30 days.' -Encoding Ascii -NoNewline
& $Python -m document_forensics_data.week03 baseline artifacts/week_03/example/original.txt artifacts/week_03/example/modified.txt --original-document-id orig --modified-document-id mod --original-paragraph-id p-1 --modified-paragraph-id p-1 --output artifacts/week_03/example/events.json
& $Python -m document_forensics_data.week03 validate-events artifacts/week_03/example/events.json --schema contracts/proposals/change_event.v1.schema.json
```

Ví dụ xuất một ChangeEvent `text_replacement`. Với văn bản tự tạo có dấu, lưu đầu vào bằng UTF-8. Baseline dùng các đoạn đã được ghép cặp sẵn.

## Kiểm thử

```powershell
& $Python -m pip check
& $Python -m unittest discover -s tests -v
& $Python -m ruff check --select E4,E7,E9,F,I document_forensics_data tests
& $Python -m ruff format --check document_forensics_data tests
```

| Lỗi | Cách xử lý |
|---|---|
| Output đã tồn tại | Chọn đường dẫn mới để giữ kết quả lần chạy trước |
| Cặp Tuần 2 sai hash hoặc provenance | Tái tạo đầu vào từ corpus và seed ở trên |
| Anchor trùng | Chỉ định `occurrence` tính từ 0 trong thứ tự tài liệu |
| JSON event không hợp lệ | Xem index, đường dẫn và quy tắc lỗi mà validator in ra |
