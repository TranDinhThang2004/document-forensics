# Chạy Tuần 4 trên Windows

Chạy từ thư mục chứa README bằng CPython 3.13. Môi trường đã kiểm thử là CPython 3.13.11 trên Windows AMD64. Có thể dùng lại môi trường các tuần trước.

```powershell
py -3.13 -m venv .venv
$Python = '.\.venv\Scripts\python.exe'
& $Python -m pip install -r requirements-dev.txt
```

## Fixture, Evidence và baseline

```powershell
& $Python -m document_forensics_data.week04 fixtures --config configs/week_04_cases.json --templates data/week_02/templates --output artifacts/week_04/local-structural
& $Python -m document_forensics_data.week04 validate-evidence --input artifacts/week_04/local-structural/pairs/exam-add-context-note/ground_truth.json --schema contracts/proposals/change_evidence.schema.json
& $Python -m document_forensics_data.week04 baseline --week03 artifacts/week_03/dataset --structural artifacts/week_04/local-structural --output artifacts/week_04/local-baseline
```

Fixture xuất 20 thư mục cặp, mỗi thư mục có `original.docx`, `modified.docx` và `ground_truth.json`. Baseline xuất `metrics.json` và hai CSV dự đoán từng mẫu. Nếu máy chưa có folder Tuần 3, dùng [hướng dẫn tái tạo Tuần 3](../week_03/RUN_GUIDE.md) rồi truyền đường dẫn dataset thực tế.

## Thử định dạng và metadata

```powershell
$FormatExample = 'artifacts/week_04/format-input.json'
$MetadataExample = 'artifacts/week_04/metadata-input.json'
'{"original":{"bold":{"value":true,"origin":"inherited"}},"modified":{"bold":{"value":true,"origin":"direct"}}}' | Set-Content -LiteralPath $FormatExample -Encoding Ascii
'{"title":" Inspection report ","modified":"2026-10-28T08:00:00+07:00"}' | Set-Content -LiteralPath $MetadataExample -Encoding Ascii
& $Python -m document_forensics_data.week04 format-features --input $FormatExample
& $Python -m document_forensics_data.week04 metadata --input $MetadataExample --policy configs/week_04_metadata.json
```

Cả hai lệnh in JSON. Ví dụ định dạng có `bold_changed=false`, `bold_origin_changed=true`, còn các field thiếu hai phía có giá trị `null`. Ví dụ metadata giữ `title` ở nhóm stable và đưa `modified` về `2026-10-28T01:00:00Z` trong nhóm volatile.

```powershell
& $Python -m pip check
& $Python -m ruff check --select E4,E7,E9,F,I document_forensics_data tests
& $Python -m ruff format --check document_forensics_data tests
& $Python -m unittest discover -s tests -v
```

Chọn thư mục output mới khi chạy lại. Nếu lệnh baseline báo sai SHA-256, kiểm tra xem đường dẫn có trỏ đúng corpus đã sinh kèm manifest hay không. Nếu Evidence báo thiếu trường, chạy validator trên ground truth Tuần 4 hoặc trên object Evidence đã trích.
