# AI-Assisted Document Forensics and Integrity Verification for Office Documents

## Mở trên máy mới (Windows)

1. Tải **Code → Download ZIP** trên GitHub rồi giải nén vào đường dẫn ngắn, ví dụ `D:\DATN`. Mở thư mục có tệp `run-team.cmd`.
2. Cài **Python 3.12 x64** có Python Launcher hoặc dùng `uv`. Cài LibreOffice hoặc ONLYOFFICE Desktop Editors và mở ứng dụng văn phòng một lần.
3. Nhấp đúp **`setup-windows.cmd`** khi có Internet. Script tạo môi trường Python, cài thư viện, tải và kiểm tra MiniLM cùng dữ liệu OCR Việt và Anh. Giao diện đã biên dịch sẵn.
4. Nhấp đúp **`run-contracts.cmd`** rồi mở [thử nghiệm hợp đồng V2](http://127.0.0.1:8020/app/). Chọn `fixtures\contracts\HIGH\original.docx` và `modified.docx` trong cùng thư mục. Nhấn **Phân tích tài liệu** để kiểm tra thay đổi tiền thuê.
5. Muốn thử bản V1, chạy **`run-team.cmd`** và mở [ứng dụng mặc định](http://127.0.0.1:8018/app/). Giữ cửa sổ lệnh mở khi dùng. Nhấn Ctrl+C để dừng.

Các lần sau chỉ cần bước 4 hoặc 5. Không cần XAMPP hay Node.js để chạy bản đã đóng gói. Xem [bộ dữ liệu và cách giải nén](datasets/README.md), [báo cáo tiếng Việt](docs/Bao_cao_DATN_22AD046_22AD024_Hop_dong.pdf) và [báo cáo tiếng Anh](docs/Document_Forensics_Report_EN_Contracts.pdf). Bản Word tương ứng nằm trong `docs`.

Kho có báo cáo và thông tin sinh viên. Chỉ chia sẻ cho thành viên nhóm và người được phép xem.

**Thử nghiệm hợp đồng ngày 29/12/2026.** Xem [nguồn, cách chạy và kết quả](docs/contracts/README.md). Sau khi cài môi trường, dùng `run-contracts.cmd` cho bộ phân loại 2.0.0 ở cổng 8020, chọn một cặp trong `fixtures/contracts`. Bản mặc định vẫn chạy qua `run-team.cmd`.

**Xây dựng hệ thống pháp chứng và xác minh tính toàn vẹn tài liệu Office có hỗ trợ trí tuệ nhân tạo**

Giao diện nhóm hỗ trợ giám định một tệp hoặc so sánh hai phiên bản cùng định dạng của **Word DOCX, Excel XLSX, PowerPoint PPTX** và **PDF**. PDF là phần mở rộng ngoài nhóm Office. Các đuôi cũ DOC, XLS và PPT chưa được hỗ trợ.

**Thử nhanh** — Vào [So sánh](http://127.0.0.1:8018/app/), chọn `original.xlsx` và `modified.xlsx` trong [fixtures/office](fixtures/office/) rồi nhấn **Phân tích tài liệu**. Kiểm tra công thức tại Budget B2 và trang tính Details bị ẩn. Đổi sang cặp PPTX hoặc PDF cùng thư mục để thử ghi chú slide và OCR.

[Xem hướng dẫn demo, phạm vi bằng chứng, chữ ký và giới hạn](docs/OFFICE_VA_PDF.md). Kết quả AI và chấm điểm rủi ro trên XLSX, PPTX, PDF còn thử nghiệm. Số liệu đánh giá trước đây chỉ áp dụng cho DOCX.

## Demo giám định số

Chạy `.\run-team.cmd` trong PowerShell từ thư mục dự án. Khi máy chủ đã chạy, mở một trong ba chế độ sau.

| Chế độ | Cách thử |
|---|---|
| [Giám định một tệp](http://127.0.0.1:8018/app/?mode=inspect) | Chọn `fixtures/docx/inspection_demo.docx`. Xem đoạn ẩn và dấu vết sửa từ 15 ngày sang 30 ngày, tác giả khai báo, vị trí XML và SHA-256. Thử tiếp `fixtures/docx/signed_demo.docx` để xem phạm vi ký. |
| [So sánh](http://127.0.0.1:8018/app/) | Chọn `original.docx` và `text.docx` trong `person2/data/week_01/fixtures/`. Bấm liên kết trang trong danh sách thay đổi, kiểm tra vùng đánh dấu và tải báo cáo. |
| [Lịch sử](http://127.0.0.1:8018/app/?mode=cases) | Tìm theo tên hoặc mã, lọc theo chế độ, xem biểu đồ rủi ro. Chọn 2–5 hồ sơ một tệp để so dấu vân tay với bản chọn đầu tiên. |

Xem [kết quả nghiệm thu, cách chạy lại và giới hạn](docs/NGHIEM_THU.md). Gói nộp kèm mã nguồn, giao diện đã build và dữ liệu minh họa. Các thư mục kết quả cá nhân, khóa niêm phong và model tải riêng không nằm trong gói.

## Bản tích hợp Người 1 và Người 2

Trong PowerShell ở thư mục dự án, chạy `.\run-team.cmd` và mở [giao diện nhóm](http://127.0.0.1:8018/app/). Nếu máy chủ đã chạy, chỉ cần mở liên kết. Dừng máy chủ trong Terminal bằng Ctrl+C. Không cần Apache, MySQL hoặc chạy Vite riêng.

1. Chọn bản gốc `person2\data\week_01\fixtures\original.docx` và bản sửa `text.docx` trong cùng thư mục. Nhấn **Phân tích tài liệu**. Lần đầu cần thêm thời gian nạp model.
2. Xem hai trang cạnh nhau, bật/tắt **Vùng thay đổi** hoặc chọn **Ảnh sai khác**. Sau đó đọc văn bản trước/sau và tác động ngữ nghĩa. Mẫu thay thời hạn có nhãn HIGH. Chọn cùng một tệp ở hai bên để thử đối chứng, hoặc dùng `table.docx`, `style.docx`, `image.docx`.
3. Kiểm tra điểm rủi ro, các sự kiện đóng góp và hai phiên bản. Chọn **Tải JSON** hoặc **In / lưu PDF**. **Tải JSON tích hợp** giữ thêm đường dẫn ảnh và tọa độ pixel. [Lịch sử](http://127.0.0.1:8018/#history) mở lại kết quả theo mã phân tích.

### Cài trên máy mới

Cần Python 3.12 x64, uv, ONLYOFFICE Desktop Editors hoặc LibreOffice. Với ONLYOFFICE, mở một lần để chuẩn bị font. Bản ZIP kèm giao diện đã build. Khi thiếu bản build, script sẽ dùng npm để cài theo lockfile và build. Có thể dùng Node.js 22.12 trở lên hoặc cài gói Node trong môi trường Python như dưới đây.

```powershell
uv venv --python 3.12
uv pip install --python .venv\Scripts\python.exe -r requirements-ai.txt nodejs-wheel==22.14.0
.\.venv\Scripts\python.exe scripts\setup_model.py
.\.venv\Scripts\python.exe scripts\setup_ocr.py
.\run-team.cmd
```

Để build lại sau khi sửa React, chạy từ thư mục gốc rồi khởi động lại máy chủ.

```powershell
$env:Path = "$PWD\.venv\Scripts;$env:Path"
Push-Location person2\frontend
npm ci --ignore-scripts --no-audit --no-fund
npm test
npm run build
Pop-Location
.\.venv\Scripts\python.exe -m pytest -q
```

### Luồng phân tích và giới hạn

- [Mã Người 2](https://github.com/khang42448/document-forensics-ai-data/tree/5922638) được lưu trong `person2/`. Tài liệu tuần trong đó mô tả bản bàn giao riêng. Ứng dụng chung dùng các dependency ở thư mục gốc. Không cài chồng hai bộ requirements.
- React gửi hai tệp thật tới `POST /api/analyze`. FastAPI kiểm tra định dạng, phân tích gói Office hoặc PDF, so sánh và dựng ảnh bằng cùng pipeline với `POST /analyze`. Mỗi lần phân tích lưu hai phiên bản vào SQLite, ảnh và hai báo cáo trong `outputs/visual-diff/<id>/`. Tệp tải lên tạm được dọn sau yêu cầu. Ảnh và báo cáo còn chứa nội dung tài liệu, cần giữ thư mục này riêng tư.
- `docforensics/team.py` giữ ID bằng chứng và chuyển kết quả sang Analyze v0. `workspace.json` dùng MiniLM và hồi quy logistic của Người 2 trên đoạn văn đã ghép, quy tắc rủi ro tuần 7 và Isolation Forest thử nghiệm. Mô hình bất thường được dựng lại một lần mỗi tiến trình từ các dòng normal thuộc train và validation trong `features.jsonl` đã đối chiếu SHA-256. Không dùng dữ liệu test để huấn luyện. Thiếu model hoặc thiếu ngữ cảnh thì không gán nhãn ngữ nghĩa. Thay đổi bảng, ảnh và định dạng không dùng bộ phân loại văn bản.
- `GET /api/analyze/<id>` trả báo cáo nhóm. `GET /analyze/<id>` trả `report.json` đầy đủ của Người 1 với quy tắc riêng. Khi có chỉnh sửa cấp nội dung, bản nhóm bỏ sự kiện checksum `package.part.modified` để hạn chế đếm trùng. Điểm rủi ro và số sự kiện giữa hai chế độ có thể khác nhau. Dùng bản nhóm khi demo. HIGH của một thay đổi không đồng nghĩa điểm rủi ro toàn tài liệu cao. Không dùng điểm số để kết luận giả mạo.
- Vùng tô sáng thể hiện khác biệt điểm ảnh. Với văn bản hoặc ô bảng, hệ thống thử ghép đoạn duy nhất sau chuẩn hóa dấu và khoảng trắng với tọa độ từ PDF, chỉ gắn vùng khi giao với điểm ảnh thay đổi. Đoạn lặp, ảnh và định dạng có thể hiển thị “Chưa định vị”. Nhãn này không phủ nhận sự kiện XML. Nhiều chỉnh sửa trong một đoạn có thể cùng chỉ tới một vùng.
- API mới gồm `POST /api/inspect` (multipart, trường `original`), `GET /api/inspect/{id}`, `GET /api/cases` và `GET /api/evidence/{id}`. Hồ sơ cũ chưa có niêm phong vẫn xem được. Máy chủ chỉ dùng cục bộ, chưa có phân quyền người dùng.

## Giao diện và CLI riêng của Người 1

Mở Terminal PowerShell trong thư mục dự án. Máy đã có môi trường `.venv` có thể chạy ngay bằng lệnh sau.

```powershell
.\.venv\Scripts\python.exe -m uvicorn docforensics.api:app --host 127.0.0.1 --port 8000
```

Mở [trang chính](http://127.0.0.1:8000/), chọn bản gốc và bản cần kiểm tra rồi bấm **Phân tích tài liệu**.
Dùng thử hai tệp `fixtures\docx\clean_vietnamese.docx` và `fixtures\docx\style_changed.docx`.
Hai mẫu này khác cả nội dung và định dạng. Để thử riêng một thay đổi, sao chép bản gốc rồi sửa một con số trong bản sao.
Giữ Terminal mở khi dùng ứng dụng. Nhấn Ctrl+C để dừng. Nếu cổng 8000 đang bận, mở trang chính trước khi chạy thêm một tiến trình.

### Cài đặt trên máy mới

Dùng Python 3.12 x64 và LibreOffice hoặc ONLYOFFICE Desktop Editors. Với ONLYOFFICE, mở ứng dụng một lần để tạo bộ nhớ đệm font.
Nếu máy đã cài uv, chạy các lệnh sau từ thư mục gốc.

```powershell
uv venv --python 3.12
uv pip install --python .venv\Scripts\python.exe -r requirements-ai.txt
.\.venv\Scripts\python.exe scripts\setup_model.py
```

Nếu dùng Python Launcher thay cho uv, chạy `py -3.12 -m venv .venv` rồi `.\.venv\Scripts\python.exe -m pip install -r requirements-ai.txt` và chạy script tải model ở trên.
Script tải tokenizer và MiniLM đa ngôn ngữ đã lượng tử hóa từ Hugging Face, kiểm tra SHA-256 và lưu trong `outputs/models/minilm`. Máy cần kết nối mạng khi cài đặt. Sau đó việc phân tích dùng dữ liệu và model cục bộ.
Chế độ cơ bản với `requirements.txt` và không có model dùng độ giống ký tự n-gram. Xem tên backend trong từng sự kiện có thay đổi văn bản.

### Cách đọc kết quả

1. API nhận hai tệp cùng định dạng và kiểm tra gói Office hoặc cấu trúc PDF. Exact Diff so sánh văn bản, bảng, ảnh, định dạng, thuộc tính và cấu trúc OOXML. Cùng một chỉnh sửa có thể tạo nhiều sự kiện.
2. Bộ chuyển đổi dựng PDF tạm cho Office hoặc dùng trực tiếp PDF đầu vào. PyMuPDF tạo PNG ở 120 DPI. Hệ thống ghép các trang theo thứ tự, văn bản và ảnh thu nhỏ rồi tô vùng khác biệt. Các vùng ảnh và vị trí XML là hai nguồn bằng chứng riêng.
3. MiniLM so sánh đoạn hoặc ô chứa chỉnh sửa. Bộ quy tắc đánh dấu thay đổi số, một số từ phủ định và nghĩa vụ ở mức HIGH. Mô hình đọc tối đa 128 token mỗi phía. Khi thêm hoặc xóa toàn bộ đoạn, điểm tương đồng để trống.
4. Điểm ưu tiên 0–100 cộng các đóng góp có trọng số. Mỗi nhóm đếm sự kiện đến ngưỡng 5, riêng semantic lấy mức cao nhất. LOW đến 29, MEDIUM đến 59, HIGH trên 59. Đây là quy tắc thử nghiệm để chọn nội dung cần đọc lại. Kết luận về tính xác thực cần thêm chứng cứ.
5. Mở từng sự kiện để xem vị trí, nội dung trước/sau và bằng chứng. Chọn cặp trang để so ảnh. Dùng **Tải JSON** hoặc **In / Lưu PDF** để xuất báo cáo kèm ảnh khi in. Trang chủ liệt kê các lần phân tích đã lưu.

Mỗi lần phân tích lưu trong `outputs/visual-diff/<UUID>/` gồm report.json, ảnh PNG và versions.sqlite3. Hai phiên bản được liên kết theo thứ tự người dùng chọn. Lịch sử này phản ánh lần đối chiếu, không xác minh ai đã chỉnh sửa. Tệp tải lên và PDF trung gian được dọn sau khi xử lý. Báo cáo chứa nội dung tài liệu và được lưu trên máy. Dùng máy chủ cục bộ với tệp tin cậy.

### Kiểm thử và đánh giá

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m scripts.evaluate
.\.venv\Scripts\python.exe -m docforensics fingerprint-docx fixtures\docx\clean_vietnamese.docx
.\.venv\Scripts\python.exe -m docforensics parse-pdf document.pdf -o outputs\pdf.json
```

Lệnh đánh giá lưu `outputs/evaluation.json`. Bộ thử gồm 10 tiêu đề × 6 trường hợp cùng cấu trúc, đối chiếu nhãn sự kiện ngoài lớp package. Chín cặp câu tiếng Việt có nhãn minh họa dùng để kiểm tra quy tắc tác động. Kết quả chỉ mô tả các mẫu này. Chưa có tập tài liệu chỉnh sửa thủ công độc lập để ước lượng độ chính xác thực tế hoặc hiệu chỉnh điểm rủi ro. PDF có lớp chữ được đọc bằng CLI. Trang web nhận DOCX. OCR bản scan chưa triển khai.

The Document Forensics track normalizes DOCX files and compares their content,
formatting, metadata, sections, and OOXML package structure.
See the [normalized document schema](docs/schemas/normalized-document-v1.md)
and the [change report schema](docs/schemas/change-event-v1.md).

## Setup

Use Python 3.10 or later.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Parse a DOCX

```powershell
python -m docforensics.cli parse-docx path\to\document.docx --output normalized.json
python -m docforensics inspect-docx path\to\document.docx --output inspection.json
```

Both commands emit UTF-8 JSON to stdout by default. `inspect-docx` returns the
source SHA-256, core metadata, and ZIP package inventory.

## Compare two DOCX files

```powershell
python -m docforensics compare-docx original.docx modified.docx
python -m docforensics compare-docx original.docx modified.docx --output changes.json
python -m docforensics compare-docx original.docx modified.docx --ignore-metadata modified --ignore-metadata last_modified_by
```

The first command prints a readable report. Use `--format json` for JSON on
stdout or `--format text --output changes.txt` for a text file. A successful
comparison exits with code 0 whether or not changes were found.
`--ignore-metadata` suppresses the named field in metadata events. Package
evidence can still record byte changes in `docProps/core.xml`.

## Run Analyze and Visual Diff

Install [LibreOffice](https://www.libreoffice.org/download/download-libreoffice/)
on the API host, or use an existing ONLYOFFICE Desktop Editors installation on
Windows. The API detects standard installations. Set `DOCFORENSICS_SOFFICE`
to the LibreOffice executable or `DOCFORENSICS_X2T` to the ONLYOFFICE converter
to select an explicit path. For ONLYOFFICE, the converter uses the local
`AllFonts.js` cache. Set `DOCFORENSICS_X2T_FONTS` when it lives outside the
default user-profile path.

```powershell
python -m uvicorn docforensics.api:app --host 127.0.0.1 --port 8000
```

Use `POST /analyze` at `http://127.0.0.1:8000/docs` to upload the `original`
and `modified` files of the same type (DOCX, XLSX, PPTX or PDF). The response includes `exact_diff`, `visual_diff`,
and a `viewer_url` for viewing the original, modified, and highlighted pages.
The viewer uses the same JSON and image endpoints available to other frontends.

```powershell
curl.exe -F "original=@original.docx" -F "modified=@modified.docx" http://127.0.0.1:8000/analyze
```

See the [Analyze v1 contract](docs/schemas/analysis-v1.md) for the response,
pixel coordinates, asset storage, and render limits.

## Run Tests

```powershell
pytest
```

## Current Scope

- DOCX paragraph and run extraction
- Basic run/paragraph style data
- Nested tables, merged cells, and interleaved paragraph/table order
- Inline and floating DrawingML image references, with SHA-256 for embedded media
- Sections, header/footer variants and inheritance, and stored page-break hints
- Core document metadata
- DOCX package-part inventory
- Stable IDs based on document order
- Exact diff for text fragments, body tables and nested cells, and image references
- Exact diff for direct formatting, style definitions, metadata, numbering,
  sections, header/footer stories, and package parts and relationships
- Visual Diff for aligned DOCX pages, with PNG highlights and an Analyze API viewer
- Configurable semantic similarity features with context, batching, and offline fallback
- Transparent anomaly features and evidence-backed risk scoring
- Deterministic component fingerprints, SQLite provenance history and PDF text adapter

Semantic features are available through docforensics.semantic. The optional
SentenceTransformer backend can be selected with the
DOCFORENSICS_SEMANTIC_BACKEND environment variable. Without that package or
model, the deterministic hash n-gram backend remains available. These features
describe semantic similarity and do not claim tampering probability.

Generate a risk report from an exact-diff JSON report with the risk-report CLI
command. The score is a configurable review-priority signal with named feature
contributions. It does not establish tampering.

Fingerprint and provenance utilities are available through
docforensics.fingerprint and docforensics.provenance. PDF selectable text can
be normalized with docforensics.pdf_adapter.parse_pdf. OCR availability is
reported explicitly and no OCR confidence is invented for ordinary PDF text.

Parser regression tests cover four repository DOCX fixtures and sixteen generated
combinations of paragraphs, styles, tables, images, and headers. Additional
tests exercise nested/merged tables, section inheritance, hyperlinks, and the CLI.
