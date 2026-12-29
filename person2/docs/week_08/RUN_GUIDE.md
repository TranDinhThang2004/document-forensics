# Chạy Tuần 8 trên Windows

Dùng môi trường Python 3.13 từ các tuần trước. Lần chạy kiểm thử dùng Python 3.13.11 và SQLite 3.50.4. Chuẩn bị corpus Tuần 3 và Tuần 4 theo [hướng dẫn Tuần 3](../week_03/RUN_GUIDE.md) và [hướng dẫn Tuần 4](../week_04/RUN_GUIDE.md).

## Corpus và đối chiếu Fingerprint

```powershell
$Python = '.\.venv\Scripts\python.exe'
& $Python -m document_forensics_data.week08 fingerprint-corpus --config configs/week_08_fingerprint_cases.json --source data/week_01/fixtures/original.docx --week03 artifacts/week_03/dataset --week04 artifacts/week_04/structural --output artifacts/week_08/local-fingerprint
& $Python -m document_forensics_data.week08 verify-fingerprint --dataset artifacts/week_08/local-fingerprint --report artifacts/week_08/local-fingerprint-check.json
```

Lệnh đầu tạo 16 thư mục cặp. Lệnh sau đo lại SHA-256 tệp và ghi trạng thái thiếu hash thành phần nếu chưa truyền đầu ra engine. Mã thoát 0 nghĩa là mọi ca thành phần pass, 1 nghĩa là có ca thiếu hoặc sai, 2 là lỗi cấu hình/I/O. Khi có dữ liệu từ engine thật, thêm `--observations <file.json>` và dùng tên báo cáo mới.

## Tạo SQLite demo và xem lịch sử

```powershell
& $Python -m document_forensics_data.week08 history-preview --fixture frontend/public/fixtures/week05/deadline/result.json --original data/week_01/fixtures/original.docx --modified data/week_01/fixtures/text.docx --database artifacts/week_08/local-history.sqlite --output artifacts/week_08/local-history-preview.json
Set-Location frontend
npm ci
npm run build
npm run preview
```

Mở địa chỉ Vite in ra, chọn “Thay thời hạn hiệu chuẩn”, rồi mở “Lịch sử phiên bản”. JSON đi kèm được đọc từ SQLite, chứa lịch sử mẫu có hai phiên bản và SHA-256 DOCX thật. Nhấn “Dấu vân tay và SHA-256” để xem chi tiết.

## Kiểm thử

```powershell
npm test
npm run qa:provenance
Set-Location ..
& $Python -m unittest discover -s tests -v
& $Python -m ruff check --select E4,E7,E9,F,I document_forensics_data tests
& $Python -m ruff format --check document_forensics_data tests
```

Nếu database đã tồn tại thì chọn tên demo mới để giữ bản trước. Nếu báo cáo Fingerprint thiếu component thì kiểm tra file quan sát của Người 1 và quy ước `case_id`. [Hướng dẫn ghép dữ liệu](INTEGRATION_GUIDE.md)
