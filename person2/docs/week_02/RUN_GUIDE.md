# Chạy Tuần 2 trên Windows

Mở PowerShell tại thư mục chứa README. Dùng CPython 3.13. Nếu đã cài môi trường Tuần 1 trong `.venv`, dùng lại đường dẫn Python bên dưới.

```powershell
py -3.13 -m venv .venv
$Python = '.\.venv\Scripts\python.exe'
& $Python -m pip install -r requirements-dev.txt
& $Python -m pip check
```

## Tạo corpus và cặp DOCX

```powershell
& $Python -m document_forensics_data.week02 templates --config configs/week_02_templates.json --output artifacts/week_02/local-templates
& $Python -m document_forensics_data.week02 dataset --config configs/week_02_templates.json --edits configs/week_02_edits.json --templates artifacts/week_02/local-templates --output artifacts/week_02/local-dataset --seed 27
```

Lệnh đầu cho ra 20 DOCX và `catalog.json`. Lệnh thứ hai sinh 30 thư mục cặp, mỗi thư mục chứa `original.docx`, `modified.docx` và `ground_truth.json`. `manifest.json` điều hướng đến các file đó bằng đường dẫn tương đối với thư mục dataset. Có thể dùng ngay `data/week_02/templates` làm đầu vào cho lệnh thứ hai.

Để chạy riêng một nhóm, dùng `text-pairs` với `--config` và `--seed` hoặc `table-pairs`, `image-pairs`, `format-pairs` với `--edits`. Mọi nhóm nhận thêm `--templates` và `--output`. Xem `--help` sau tên lệnh để kiểm tra tham số.

## Kiểm thử và tích hợp

```powershell
& $Python -m unittest discover -s tests -v
& $Python -m ruff check --select E4,E7,E9,F,I document_forensics_data tests
& $Python -m ruff format --check document_forensics_data tests
```

Tuần 2 có 15 test. Lệnh xác thực đầu ra parser và quy tắc đặt tên JSON nằm trong [hướng dẫn tích hợp](INTEGRATION_GUIDE.md).

| Hiện tượng | Cách xử lý |
|---|---|
| `FileExistsError` ở output | Chọn tên thư mục mới. Các lệnh tạo tập dữ liệu giữ lại lượt chạy trước |
| Catalog khác cấu hình hoặc SHA-256 | Tái tạo toàn bộ thư mục template từ cấu hình bạn định dùng |
| Sửa bảng báo sai nội dung cũ | Kiểm tra đường dẫn bảng, hàng, cột tính từ 0 và khớp nội dung `before` |
| Parser báo `incomplete` | Kiểm tra các file `<template_id>.json` trong thư mục đầu ra của Người 1 |
