# Học mã nguồn để bảo vệ đồ án · Người 1

**Trần Đình Thắng · 22AD046 · Pháp chứng tài liệu**  
Từ 23/12/2026 đến hết 05/01/2027 có 14 buổi. Ngày 06–09/01 dành cho diễn tập trước mốc bảo vệ dự kiến 10/01. Đây là lịch tự học gợi ý. Nếu bạn có khoảng hai giờ mỗi ngày, dành 15 phút nhắc lại bài cũ, 30 phút đọc mã, 45 phút chạy và sửa bài tập, 20 phút giải thích thành tiếng và 10 phút ghi lại điểm chưa hiểu.

## Vào học ngay

Mở đúng thư mục dự án trong VS Code. Nhấn **Ctrl + dấu huyền** để mở Terminal PowerShell. Khi thấy đường dẫn kết thúc bằng `DOANTOTNGHIEP>`, gõ dòng cuối dưới đây. Dòng đầu dùng khi đang ở thư mục khác.

```powershell
Set-Location 'D:\oD\Xampp\htdocs\DOANTOTNGHIEP'
.\hoc_bao_ve\hoc.cmd 01
```

Mỗi ngày thay `01` bằng số buổi có hai chữ số. Lệnh trên gọi trình Python riêng của dự án. Cách viết đầy đủ cho ngày 1 là `.\.venv\Scripts\python.exe -m hoc_bao_ve.bai_01`. Các bài thực hành chạy độc lập với máy chủ. Bài 7 và 13 cần bộ dựng trang Office. Bài 11 cần dữ liệu OCR để đọc trang quét. Bài 12 và 13 cần mô hình để có dự đoán ngữ nghĩa. [Hướng dẫn cài máy mới](../README.md#cài-trên-máy-mới) có các lệnh thiết lập.

**Tự đánh giá từng buổi.** Đóng tài liệu, giải thích đầu vào, tên hàm, đầu ra và một tình huống thuật toán có thể sai. Mở lại mã nguồn để kiểm tra. Ghi một trong ba mức vào sổ cá nhân, “chưa chạy được”, “chạy được khi nhìn bài”, “tự làm và giải thích được”. Nếu chưa đạt mức cuối, làm lại bài đổi dữ liệu vào hôm sau. Chỉ sửa các bản thực hành trong thư mục này, giữ nguyên mẫu và mã chính để có đối chứng.

## Câu chuyện xuyên suốt

Một đơn vị gửi lại biên bản nghiệm thu. Bản đã duyệt yêu cầu hoàn thành hiệu chuẩn trong **5 ngày làm việc**. Bản mới ghi **10 ngày làm việc**. Thời hạn tăng gấp đôi dù chỉ vài ký tự đổi. Người kiểm soát cần biết tệp nào khác, sửa ở đâu, ảnh hưởng thế nào, và sau khi lưu báo cáo có ai sửa kết quả nữa hay không.

- Có một tệp thì đọc những dấu vết còn lưu. Một người có thể đã chấp nhận hết sửa đổi, khi đó tệp không nhất thiết còn dấu vết cũ.
- Có hai bản thì xác định phần khác nhau theo thứ tự bản gốc → bản sửa do người dùng chọn. Việc người dùng đặt tên “gốc” không tự chứng minh bản đó ra đời trước.
- Có hồ sơ đã lưu thì kiểm tra danh mục tệp và niêm phong. Hồ sơ khớp xác nhận kết quả đang lưu khớp lúc niêm phong trong điều kiện khóa được bảo vệ. Việc sửa tài liệu có được phê duyệt hay không còn cần nhật ký nghiệp vụ.

**Cách giới thiệu phần việc.** “Em phụ trách phần pháp chứng. Em đọc cấu trúc tài liệu, xác định thay đổi và vị trí, đối chiếu ảnh trang, lưu phiên bản và bảo vệ kết quả. Khi tích hợp, phần này cung cấp dữ liệu trước và sau cùng mã sự kiện để nhóm đánh giá tác động và hiển thị bằng chứng.” Đối chiếu với phân công thực tế ở phụ lục A, phân biệt phần trực tiếp thực hiện, phần phối hợp, thư viện sử dụng và phần được công cụ hỗ trợ. Không nhận đã tự huấn luyện MiniLM.

## Bản đồ để tìm đúng file khi bị hỏi

| Câu hỏi | Mở file và tìm tên hàm bằng Ctrl + F |
|---|---|
| Bấm nút gửi đi đâu? | [workspace.jsx](../person2/frontend/src/workspace.jsx) → `submit`, [analysis.js](../person2/frontend/src/analysis.js) → `analyzePair` |
| Dịch vụ nhận tệp nào? | [api.py](../docforensics/api.py) → `inspect_file` hoặc `workspace_analyze` → `analyze` |
| Tệp Word trở thành dữ liệu Python thế nào? | [docx_parser.py](../docforensics/parsers/docx_parser.py) → `parse_docx`, `_extract_blocks`. [ooxml.py](../docforensics/parsers/ooxml.py) có các hàm hỗ trợ đọc gói |
| Dấu vết ẩn, chữ ký, niêm phong ở đâu? | [inspection.py](../docforensics/inspection.py) → `inspect`, `signature_report`, `seal`, `verify` |
| So sánh Word thế nào? | [exact_diff.py](../docforensics/exact_diff.py) → `compare_documents`, `_align`, `compare_text` |
| Excel, PowerPoint, PDF đi đường nào? | [formats.py](../docforensics/formats.py) gọi [format_worker.py](../docforensics/format_worker.py) → `excel`, `powerpoint`, `pdf`, rồi `compare_records` ở formats.py |
| Ảnh được dựng và tô ở đâu? | [render.py](../docforensics/render.py) → [raster.py](../docforensics/raster.py) → [visual_diff.py](../docforensics/visual_diff.py) → `compare_pages` |
| Dấu vân tay và lịch sử ở đâu? | [fingerprint.py](../docforensics/fingerprint.py) → `fingerprint_document`, [provenance.py](../docforensics/provenance.py) → `record` và `history` |
| Hai phần của nhóm gặp nhau ở đâu? | [analysis.py](../docforensics/analysis.py) → `enrich` cho báo cáo chi tiết. [team.py](../docforensics/team.py) → `build_workspace` cho báo cáo nhóm, gọi [enrich_analysis](../person2/document_forensics_data/analyze_integration.py) |
| Căn cứ số liệu nằm ở đâu? | [Nghiệm thu](../docs/NGHIEM_THU.md), [phạm vi Office và PDF](../docs/OFFICE_VA_PDF.md), [báo cáo 52 trang](../docs/Bao_cao_DATN_22AD046_22AD024_da_chinh_sua_Office_PDF.pdf) |

## Buổi 01 · 23/12 · Đọc được 10 dòng Python đầu tiên

**Trước khi chạy**, mở [bai_01.py](bai_01.py). Đọc từng dòng và thử đoán kết quả. Tệp .py là tập lệnh Python. Dòng bắt đầu bằng dấu # là lời chú thích. Dòng thụt vào dưới `if` hoặc `for` thuộc khối đó. Máy chạy các câu lệnh ở cấp ngoài lần lượt từ trên xuống.

```python
from pathlib import Path
from docforensics.parsers.docx_parser import parse_docx

thu_muc = Path("person2/data/week_01/fixtures")
ban_goc = parse_docx(thu_muc / "original.docx")
doan = ban_goc["body"]["paragraphs"][7]
print(doan["text"])
```

1. `from ... import ...` lấy thứ cần dùng từ một mô-đun. `Path` giúp làm việc với đường dẫn. `parse_docx` là hàm do dự án định nghĩa trong file docx_parser.py.
2. `thu_muc` là tên biến. Dấu `=` gán kết quả bên phải cho tên bên trái. Chuỗi giữa dấu nháy là chữ. Dấu `/` bên cạnh đối tượng Path ở đây dùng để nối thư mục và tên tệp.
3. Dấu ngoặc tròn gọi một hàm. Đầu vào của `parse_docx(...)` là đường dẫn. Kết quả trả về là một từ điển Python, còn gọi là `dict`. Hãy hình dung một phiếu có nhiều ô được đặt tên.
4. `["body"]` mở ô thân bài. `["paragraphs"]` lấy một danh sách, còn gọi là `list`. `[7]` lấy phần tử thứ tám vì Python bắt đầu từ 0. `["text"]` lấy nội dung chữ trong đoạn đó.
5. `print` in giá trị ra Terminal. Dấu `==` đặt câu hỏi hai giá trị có bằng nhau hay không, trả về `True` hoặc `False`.

**Làm trên máy.** Chạy `.\hoc_bao_ve\hoc.cmd 01`. Bạn sẽ thấy `p-0007`, câu gốc 5 ngày, câu sửa 10 ngày và `False`. Đổi `vi_tri = 7` thành `vi_tri = 0` rồi lưu Ctrl + S. Trước khi chạy lại, hãy dự đoán điều gì sẽ xảy ra.

<details><summary>Đối chiếu sau khi tự thử</summary>

Cả hai tiêu đề đều là “Biên bản nghiệm thu thiết bị” nên kết quả tại chỉ số 0 là True. Hai tiêu đề giống nhau vẫn có thể đi kèm hai nội dung khác nhau. Đặt lại `vi_tri = 7`. Thử in `len(ban_goc["body"]["paragraphs"])`, kết quả là 9. Chỉ số hợp lệ từ 0 tới 8. Chỉ số 6 là đoạn có chuỗi rỗng, đừng kết luận đoạn này không có ảnh hoặc đối tượng.

</details>

**Tự viết lại.** Gấp hướng dẫn, tạo `nhap.py` trong thư mục hoc_bao_ve. Tự viết đoạn mã in tiêu đề và câu chứa thời hạn, chạy `.\.venv\Scripts\python.exe -m hoc_bao_ve.nhap`. Nếu gặp `KeyError`, in `ban_goc.keys()` để xem các khóa. Nếu gặp `IndexError`, kiểm tra độ dài danh sách. Đọc dòng cuối thông báo lỗi và dòng trong file của mình trước.

**Khi thầy hỏi vì sao biết đoạn thứ tám**, trả lời rằng đây là vị trí đã biết trước trong bài tập đọc dữ liệu. Thuật toán thật tự căn chỉnh các đoạn ở buổi 5. Đoạn số 8 không phải trang 8. Đọc thêm Chương 1 và mục 1.3 của báo cáo.

## Buổi 02 · 24/12 · Mở bên trong Word

Chạy `.\hoc_bao_ve\hoc.cmd 02` rồi đọc [bai_02.py](bai_02.py). DOCX là một gói ZIP gồm các phần XML, ảnh và quan hệ. `word/document.xml` thường chứa thân tài liệu. Tệp mẫu có 18 mục trong gói. Đó không phải số trang.

`with ZipFile(...) as goi` mở gói và bảo đảm đóng khi rời khối. `for` lặp qua các phần tử. `enumerate` đưa cả chỉ số và giá trị. `w:p` là đoạn, `w:r` là một lượt nội dung có thuộc tính trình bày, `w:t` là chữ. XML có thể lưu “5” và “ ngày” ở hai lượt khác nhau. `"".join(...)` ghép các mảnh lại.

Mở [parse_docx](../docforensics/parsers/docx_parser.py#L28). `def` khai báo hàm, `return` trả giá trị cho nơi gọi. Lần theo `_read_docx` → `Document(BytesIO(content))` → `_extract_blocks` → `_extract_paragraph` → `_extract_runs`. Dấu gạch dưới đầu tên hàm thường chỉ hàm hỗ trợ nội bộ. Ghi lại bốn khóa `source`, `body`, `metadata`, `package` và nêu dữ liệu mỗi khóa chứa.

**Tự làm.** In tên các mục trong gói bằng `print(goi.namelist())` ngay bên trong `with`. Tìm một đường dẫn chứa ảnh. Bài 2 chỉ duyệt các đoạn trực tiếp của thân bài. Thử giải thích vì sao cách này có thể bỏ sót ô bảng, đầu trang và chữ đã xóa. Đọc báo cáo 2.4.1.

## Buổi 03 · 25/12 · Giám định một tệp

Chạy `.\hoc_bao_ve\hoc.cmd 03`. [Bài 3](bai_03.py) gọi [inspect](../docforensics/inspection.py#L74). Chú ý hai tên gần giống nhau. `inspect_docx` ở parser chỉ xem thông tin gói, còn `inspect` ở inspection.py tạo hồ sơ giám định Word. Hàm `add` tăng bộ đếm và lưu tối đa 500 kết quả hiển thị.

Trong `fixtures/docx/inspection_demo.docx` có một đoạn chữ ẩn, dấu xóa “15 ngày” và dấu chèn “30 ngày”. Mở mã, tìm `vanish`, `delText`, `TAGS` và `external`. Dịch `if` thành điều kiện “nếu phần tử này là vết xóa thì đọc trường nào?”. Vị trí XML cho phép quay lại đúng dấu vết. Các tên tác giả và mốc thời gian là dữ liệu khai báo, cần kiểm chứng độc lập.

**Tự làm.** Đổi sang `signed_demo.docx` rồi xem trạng thái chữ ký và phạm vi ký trên giao diện. [verify_signature.ps1](../scripts/verify_signature.ps1) dùng WindowsBase để kiểm tra các phần đã ký. Mẫu ký phần `/word/document.xml`. Một ảnh chữ ký dán vào trang không cung cấp xác minh mật mã. Mở lại mẫu ban đầu sau khi thử.

**Phản biện.** Nếu người soạn đã chấp nhận mọi Track Changes thì còn khôi phục được hết bản cũ không? Không có bảo đảm. Phân biệt mẫu đơn 15 → 30 với cặp 5 → 10. Đọc mục 3.3.1 và 4.1.2.

## Buổi 04 · 26/12 · Từ byte đến dấu vân tay

Chạy `.\hoc_bao_ve\hoc.cmd 04` và mở [bài 4](bai_04.py). Byte là đơn vị dữ liệu mà máy đọc từ tệp. [file_hash](../docforensics/inspection.py#L187) mở chế độ nhị phân `rb`, đọc từng khối tối đa 1 MiB, cập nhật SHA-256 rồi trả chuỗi 64 ký tự thập lục phân. Đọc theo khối tránh phải nạp cả tệp chỉ để tính mã.

[fingerprint_document](../docforensics/fingerprint.py#L48) dùng biểu diễn đã chuẩn hóa để tính riêng sáu nhóm. Tự dự đoán kết quả rồi chạy.

| Bản đem so với original.docx | Nhóm khác trong bộ mẫu |
|---|---|
| original.docx | Không có |
| text.docx | content, package |
| style.docx | styles, package |
| image.docx | media, package |

Hai nhóm còn lại là structure và metadata. Một số trường thời gian của DOCX được bỏ qua khi chuẩn hóa. Các bộ đọc mới có cấu hình khác. Chỉ so trực tiếp dấu vân tay khi cùng cấu hình. Nếu mã thô khác mà phần nội dung giống, có thể do đổi kiểu, thay thuộc tính hoặc nén lại. Hãy kiểm tra các nhóm còn lại.

**Tự làm.** Thay `ten` bằng `table.docx` hoặc thêm tên này vào danh sách. Giải thích vì sao “mã khác” và “sửa trái phép” là hai nhận định cần căn cứ khác nhau. Đọc mục 3.2.2 và Bảng 3.13.

## Buổi 05 · 27/12 · Thuật toán so sánh chính của Người 1

Chạy `.\hoc_bao_ve\hoc.cmd 05`. [Bài 5](bai_05.py) truyền hai từ điển vào [compare_documents](../docforensics/exact_diff.py#L37). Hàm kiểm tra cấu trúc đầu vào rồi so thân tài liệu, phần trang, kiểu, đánh số, thuộc tính và gói. Kết quả gồm `summary` và `changes`, lần lượt là tổng hợp và danh sách bằng chứng.

1. [_align](../docforensics/exact_diff.py#L73) dùng SequenceMatcher, tắt autojunk để tránh tự loại các phần tử lặp phổ biến. Các đoạn trùng là mốc để ghép phần còn lại theo thứ tự. `zip_longest` cho phép một bên thiếu đối tượng.
2. [_text_edits](../docforensics/exact_diff.py#L170) bỏ tiền tố và hậu tố chung, tìm thao tác chèn, xóa hoặc thay ở phần giữa, rồi cộng lại độ lệch vị trí. `yield` phát từng kết quả cho vòng lặp.
3. [compare_text](../docforensics/exact_diff.py#L357) chuyển thao tác thành sự kiện. `emit` gắn mã, vị trí và bằng chứng. `p-0007` chỉ đoạn trong tài liệu đã phân tích. `chg-000000` chỉ sự kiện trong lần so sánh. Mã này có thể xuất hiện lại trong hồ sơ khác.

**Tự kiểm.** Mẫu cho `text.replacement` tại đoạn chỉ số 7. Bản gốc lấy `[44:45]` ra “5”, bản sửa lấy `[44:46]` ra “10”. Chỉ số cuối bị loại trừ nên độ dài lần lượt là 1 và 2. Có cả `package.part.modified` vì XML chứa câu cũng thay đổi. Dòng `assert` sẽ báo lỗi nếu tự so với bản thân mà vẫn tạo sự kiện.

**Tự làm.** Đổi thứ tự `compare_documents(a, b)` thành `compare_documents(b, a)`, dự đoán hai giá trị đảo chiều. Vẽ ví dụ A B C → A X B C để giải thích tại sao so theo đúng số thứ tự từng đoạn dễ sai. Với đoạn trùng nhau hoặc đảo vị trí, ghép mốc vẫn có thể sai.

## Buổi 06 · 28/12 · Bảng, ảnh, định dạng và giao diện

Chạy `.\hoc_bao_ve\hoc.cmd 06`. [Bài 6](bai_06.py) dùng cùng một bản gốc nhưng đổi từng loại bản sửa. Tìm `compare_cell`, `compare_run_formats`, `image_value` và `compare_package` trong exact_diff.py. Phân biệt dữ liệu ảnh đổi với kích thước đặt ảnh đổi.

Mở [project_changes](../docforensics/team.py#L117). Với cặp text, có 2 sự kiện thô và 1 mục hiển thị. Khi đã có sự kiện cụ thể, lớp tích hợp lọc `package.part.modified` để giảm đếm trùng. Nó cũng tìm cả câu chứa phần chữ sửa và ghép mã sự kiện. Mẫu image có 7 sự kiện thô, còn 3 mục hiển thị. Đừng lấy số sự kiện làm số lần người dùng bấm sửa.

**Bài kiểm tra giữa chặng.** Tự vẽ đường đi từ ZIP tới “5” và “10”, rồi tới hai câu hoàn chỉnh. Mở [evidence.js](../person2/frontend/src/evidence.js) để tìm nơi đổi chỉ số bắt đầu bằng 0 thành số thứ tự dễ đọc. Trong ba phút, chỉ đúng chỗ tìm giá trị trước, sau và vị trí. Nếu cần nhìn đáp án, ôn lại buổi 2 và 5.

## Buổi 07 · 29/12 · So sánh ảnh trang

Chạy `.\hoc_bao_ve\hoc.cmd 07`. [Bài 7](bai_07.py) dựng ảnh trong thư mục tạm. [render.py](../docforensics/render.py) gọi ONLYOFFICE hoặc LibreOffice cho Office. Với đầu vào PDF, hệ thống dùng trực tiếp PDF. [raster.py](../docforensics/raster.py) tạo ảnh PNG 120 DPI và thu tọa độ chữ. Quy trình so sánh giới hạn 80 trang và 12 triệu điểm ảnh mỗi trang.

1. [align_pages](../docforensics/visual_diff.py#L76) tìm thứ tự ghép trang có tổng chi phí nhỏ. Hãy hình dung điền bảng chi phí cho các tiền tố của hai danh sách trang. Mỗi ô chọn phương án tốt nhất trong ba cách là ghép hai trang, bỏ trang trái hoặc thêm trang phải. Bỏ hoặc thêm có chi phí 0,65, ghép có chi phí `1,10 × (1 − S)`. S đo mức giống trang. Hai ảnh trùng mã có S bằng 1. Nếu có chữ và ảnh khác, chữ đóng góp hệ số 0,85 và ảnh 0,14. Khi cả hai trang không có chữ, ảnh dùng hệ số 0,99.
2. [compare_pages](../docforensics/visual_diff.py#L187) đặt hai ảnh lên khung cùng kích thước rồi so từng điểm ảnh. Tìm `_pixel_mask` và `_regions`. Các ô lưới 32 pixel có thay đổi được gom theo bốn hướng thành vùng bao.
3. [link_regions](../docforensics/team.py#L224) thử nối sự kiện với hộp từ. Chuỗi sau chuẩn hóa phải duy nhất trên phía tài liệu đó và hộp phải giao vùng pixel đổi. Chữ ẩn, đoạn lặp hoặc ảnh quét có thể không có liên kết. Số pixel phụ thuộc phông và bộ dựng.

**Tự làm.** Dự đoán ghép trang A B C → A X B C. Chạy lệnh dưới đây và đọc phần kiểm tra kết quả trong file test. Giải thích tại sao lề trang thay đổi gây nhiều pixel khác dù không đổi chữ. Xem báo cáo 3.3.2 và 3.7.2.

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_week5_visual_diff.py -k aligned_pages
```

## Buổi 08 · 30/12 · Theo dấu một lần bấm nút

Chạy `.\hoc_bao_ve\hoc.cmd 08`. [Bài 8](bai_08.py) dùng TestClient gửi yêu cầu tới ứng dụng ngay trong Python. `POST` gửi dữ liệu để tạo kết quả. `GET` lấy lại dữ liệu. JSON là cách biểu diễn dữ liệu trao đổi giữa Python và trình duyệt. `UUID` giúp đặt tên riêng cho lần phân tích.

Đọc [run-team.cmd](../run-team.cmd). Script chuyển về thư mục dự án, kiểm tra Python và giao diện đã biên dịch, sau đó mở Uvicorn. `docforensics.api:app` nghĩa là biến `app` trong [api.py](../docforensics/api.py). FastAPI ghép đường dẫn với hàm Python. Ứng dụng chính dùng địa chỉ nội bộ 127.0.0.1. Thư mục htdocs chỉ là vị trí lưu mã.

| Luồng | Hàm vào và dữ liệu |
|---|---|
| Giám định | `POST /api/inspect` → `inspect_file` nhận trường original, tạo inspection.json |
| So sánh | `POST /api/analyze` → `workspace_analyze` gọi `analyze` với original và modified, trả workspace.json |
| Đọc lại | `GET /api/analyze/{id}` cho bản nhóm, `GET /analyze/{id}` cho báo cáo chi tiết |
| Lịch sử và toàn vẹn | `GET /api/cases` liệt kê hồ sơ. `GET /api/evidence/{id}` xác minh danh mục |

Mở [_save_upload](../docforensics/api.py#L93). Giới hạn mỗi tệp là 20 MiB. Gói Office tối đa 3.000 mục, tổng kích thước sau giải nén theo khai báo tối đa 150 MiB. Hệ thống kiểm tra cấu trúc và sự đồng nhất phần mở rộng. Lỗi 413 liên quan giới hạn dung lượng, 422 có thể do tệp không hợp lệ hay cặp sai định dạng, 503 có thể do thiếu bộ dựng. Bài 8 nhận 200 với mẫu giám định rồi 422 vì hai đuôi khác nhau.

**Tự làm.** Trên giao diện đang chạy, nhấn F12 → Network, chọn Fetch/XHR, gửi cặp Word mẫu rồi mở yêu cầu analyze. Tìm `analysis_id`, `documents`, `changes` và `risk` trong Response. Dùng mã hồ sơ để mở thư mục `outputs/visual-diff/<id>`. Đừng chỉnh hồ sơ gốc. Đọc báo cáo 3.4.

## Buổi 09 · 31/12 · SQLite, chữ ký và niêm phong

Chạy `.\hoc_bao_ve\hoc.cmd 09`. [Bài 9](bai_09.py) dùng khóa, cơ sở dữ liệu và tệp thực hành tạm. [ProvenanceStore](../docforensics/provenance.py#L17) quản lý bảng documents và versions. Một document có nhiều version. `document_id` xác định tài liệu, `parent_id` chỉ phiên bản được chọn làm cha. Trong mẫu, bản đầu không có cha. Bản thứ hai trỏ tới mã bản đầu. Thứ tự do người đối chiếu cung cấp.

[seal](../docforensics/inspection.py#L233) lập danh mục tên và mã băm tệp kết quả, ghi mã hồ sơ, mã băm đầu vào và thời gian. `mac` xác thực dữ liệu đó bằng HMAC-SHA256 với khóa bí mật cục bộ. [verify](../docforensics/inspection.py#L250) kiểm tra mã xác thực và mã thư mục trước, rồi tính lại danh mục. Đổi ghi_chu.txt trong thư mục tạm làm trạng thái từ verified thành changed. Nếu danh mục bị sửa làm HMAC sai, kết quả là invalid_seal. Thiếu seal.json là unsealed, không đủ điều kiện đọc hoặc xác minh có thể trả unverifiable.

| Cơ chế | Trả lời được | Còn phải đối chứng |
|---|---|---|
| SHA-256 | Tệp có khớp mã tham chiếu không? | Mã tham chiếu do ai lưu và có đáng tin không? |
| Dấu vân tay thành phần | Nhóm dữ liệu nào đổi theo quy tắc đang dùng? | Bộ đọc có bỏ sót đối tượng nào không? |
| Chữ ký Office/PDF | Dữ liệu thuộc phạm vi ký còn khớp chữ ký không? | Phạm vi, độ tin cậy chứng thư, thẩm quyền của người ký |
| HMAC hồ sơ | Kết quả lưu có khớp danh mục đã xác thực không? | Ai giữ khóa? Có biên nhận độc lập không? |

**Tự làm.** Nói lý do người nắm cả khóa và quyền ghi thư mục là một giới hạn. Bản PDF in từ trình duyệt không tự thuộc danh mục trên máy chủ. Không đưa khóa vào slide hoặc gói nộp. Đọc 3.2, 3.8 và 4.2.3.

## Buổi 10 · 01/01 · Excel và PowerPoint

Chạy `.\hoc_bao_ve\hoc.cmd 10` rồi đọc [bài 10](bai_10.py). [read_document](../docforensics/formats.py#L19) gọi bộ đọc ở tiến trình riêng. Bản ghi chứa vị trí, tên trường, loại và giá trị. [compare_records](../docforensics/formats.py#L91) duyệt hợp khóa của hai phía. Thiếu ở bản cũ là thêm, thiếu ở bản mới là xóa, cùng khóa nhưng giá trị hoặc kiểu khác là sửa. Dấu `∅` trong bài tập biểu thị thiếu bản ghi ở một phía.

- [Excel](../docforensics/format_worker.py#L136) dùng openpyxl. Xem Budget!B1 từ 500 thành 1000 và Budget!B2 từ `=SUM(B1:B1)` sang `=B1*2`. Tự tính kết quả theo biểu thức là 500 và 2000. Nếu chỉ đổi B1 mà giữ công thức, B2 dự kiến là 1000. Bộ đọc trích công thức đã lưu, không có bước xác nhận kết quả tính lại. Hàng 3, cột C và trang Details bị ẩn. Cột C trống, nên ẩn chưa đủ kết luận có gian lận.
- [PowerPoint](../docforensics/format_worker.py#L241) dùng python-pptx. Khóa nhận diện dựa trên ID slide và đối tượng. Ghi chú slide 1 đổi từ Initial terms thành Updated terms, slide 2 bị ẩn, slide 3 được thêm. Slide ẩn vẫn có dữ liệu. Xóa slide làm mất bản ghi.

**Tự làm.** Bỏ bộ lọc `if` trong bản nháp bài 10 bằng cách tạm đổi điều kiện thành `if True:`. Đọc một dòng thuộc tính và một dòng định dạng. Dự đoán hiện tượng khi đổi tên trang tính hoặc tạo lại đối tượng với ID mới. Đọc 3.3.6, 4.2.4 và 4.2.5.

## Buổi 11 · 02/01 · PDF, nhận dạng chữ và chữ ký

Chạy `.\hoc_bao_ve\hoc.cmd 11` và xem [bài 11](bai_11.py). Trước OCR, trang 1 có chữ “Payment due in 10 days”, trang 2 cho chuỗi rỗng. Sau [bộ đọc PDF](../docforensics/format_worker.py#L330), trang 2 có cùng câu và được ghi nguồn OCR.

PyMuPDF lấy chữ có sẵn trước. Nếu không có chữ nhưng có hình ảnh hoặc nét vẽ, chương trình thử OCR cả trang ở 180 DPI với dữ liệu ngôn ngữ đã cài, tối đa 12 trang mỗi tệp. So sánh văn bản PDF dùng số trang. Phép ghép ảnh ở buổi 7 có thể chọn cặp trang khác khi chèn trang. Với bản quét, cần đọc lại con số trên ảnh vì OCR có thể sai. Một tiêu đề chứa chữ thật có thể khiến thân trang dạng ảnh bị bỏ qua.

[pdf_signatures](../docforensics/format_worker.py#L505) dùng pyHanko. Phân biệt ô ký trống, chữ ký chưa xác minh và chữ ký đã được kiểm tra. ENTIRE_FILE chỉ toàn tệp. ENTIRE_REVISION có thể còn phiên bản lưu sau lần ký. Chưa kiểm tra đầy đủ chuỗi tin cậy và thu hồi chứng thư. [Bài kiểm thử](../tests/test_pdf_signature.py) dùng chứng thư tạm rồi sửa một trường thuộc dữ liệu đã ký trên bản thử.

**Tự làm.** Đổi modified.pdf sang original.pdf, dự đoán sẽ đọc 5 hay 10 ngày. Nếu máy thiếu dữ liệu OCR, xem cảnh báo rồi chạy `.\.venv\Scripts\python.exe scripts\setup_ocr.py` khi có mạng. Đọc 3.3.7 và 4.2.6.

## Buổi 12 · 03/01 · AI của nhóm và điểm rủi ro

Chạy `.\hoc_bao_ve\hoc.cmd 12`. [Bài 12](bai_12.py) dùng lại dữ liệu thật từ buổi 5 và 6. Lần theo [build_workspace](../docforensics/team.py#L285), [enrich_analysis](../person2/document_forensics_data/analyze_integration.py), [semantic_features](../person2/document_forensics_data/semantic_features.py) và [cấu hình điểm](../person2/configs/week_07_weights.json).

**Ba câu hỏi tách biệt.** Thay đổi cụ thể nào được phát hiện? Thuật toán so sánh trả “5” → “10”. Tác động của việc thay câu này ra sao? MiniLM tạo biểu diễn số của văn bản. Hồi quy logistic khai thác hai độ tương đồng cosine, khoảng cách theo tập từ, chênh lệch độ dài, thay số và thay phủ định. Mẫu này nhận HIGH. Trên luồng tích hợp, câu và ngữ cảnh có thể cùng là một đoạn, nên hai cosine cùng xấp xỉ 0,649. Con số đó không phải xác suất giả mạo.

**Cả cặp cần ưu tiên đến đâu?** Điểm theo luật của giao diện nhóm cộng các đóng góp `trọng số × min(giá trị / ngưỡng bão hòa, 1)`. Một thay đổi có thể làm tăng nhiều đặc trưng.

| Thành phần | Phép tính ở cặp Word mẫu | Điểm |
|---|---|---:|
| Thay số hoặc phủ định | 18 × 1/2 | 9,00 |
| Thay văn bản | 14 × 1/3 | 4,67 |
| Mật độ | 8 × (1/9) / 0,4 | 2,22 |
| Tổng sau làm tròn | Dưới 25 là LOW, từ 25 đến dưới 50 là MEDIUM, từ 50 là HIGH | 15,89 |

Isolation Forest quan sát bất thường độc lập, không cộng thẳng vào tổng điểm. Trên ca Word mẫu, điểm khoảng 0,608 dưới ngưỡng 0,681. XLSX, PPTX và PDF tắt nhánh này. Ngữ nghĩa và điểm rủi ro trên ba định dạng mới còn thử nghiệm. Các thay đổi công thức, ảnh và định dạng không dùng bộ phân loại văn bản.

**Tự làm.** Che bảng và tính lại 15,89. Giải thích trong 45 giây tại sao người kiểm tra vẫn nên đọc câu HIGH dù điểm hồ sơ LOW. Đọc 3.3.3–3.3.5 và 4.2.1.

## Buổi 13 · 04/01 · Chạy toàn tuyến và đọc số liệu

Chạy `.\hoc_bao_ve\hoc.cmd 13`. [Bài 13](bai_13.py) thực hiện yêu cầu so sánh thật trong thư mục tạm. Tự chỉ từng đoạn ở [analyze](../docforensics/api.py#L283). Sau kiểm tra tệp, ứng dụng đọc dữ liệu, so cấu trúc, dựng hai bản, ghép trang, chạy `enrich`, dựng báo cáo nhóm, ghi báo cáo chi tiết, niêm phong và đưa thư mục vào lịch sử. Bản gốc tạm được dọn. Các báo cáo, ảnh trang trên ứng dụng vẫn có thể chứa nội dung nhạy cảm.

- `report.json` chứa sự kiện chi tiết, ảnh và kết quả nhánh Người 1. `workspace.json` là dữ liệu nhóm sau khi gộp sự kiện và chấm điểm. `versions.sqlite3` lưu quan hệ phiên bản. `seal.json` xác thực danh mục. Điểm của hai báo cáo có thể khác do quy tắc và tập sự kiện khác nhau.
- Ba dòng cuối bài 13 dùng số đếm từ [biên bản nghiệm thu](../docs/NGHIEM_THU.md) để tính lại chỉ số. Bài này chạy một cặp, không chạy lại toàn bộ 70 cặp. 78 sự kiện đúng, 19 dư, 4 thiếu. Precision = 78/97 = 80,41%. Recall = 78/82 = 95,12%. F1 vi mô = 156/179 = 87,15%. Có 58/70 cặp khớp trọn vẹn theo loại và số lượng. Phép đo đó chưa xét đúng vị trí hoặc chính xác nội dung từng sự kiện.
- Macro-F1 ngữ nghĩa 0,669 trên 120 mẫu là trung bình F1 theo ba lớp. Thí nghiệm rủi ro trên 48 mẫu có F1 luật 0,545 và F1 Isolation Forest 0,000 tại ngưỡng thử, ROC-AUC 0,503. Trình bày hạn chế này thẳng thắn. Bộ thử tổng hợp có liên quan đến quá trình hiệu chỉnh nên cần dữ liệu độc lập.
- IoU là diện tích giao chia diện tích hợp giữa vùng dự đoán và vùng tham chiếu. Mức 0,0018 khi dựng lại DOCX và 0,3106 khi dùng ảnh tham chiếu cho thấy định vị còn yếu. Cần kiểm soát phông, bộ dựng và gán nhãn trên đúng ảnh. 89 kiểm thử Python và 14 kiểm thử Node.js đạt trong đợt nghiệm thu là số kiểm thử chức năng. Ba cặp mở rộng chưa đủ đo chất lượng trên tài liệu thực tế.

**Tự làm.** Dùng bút viết lại số đếm 78, 19, 4 và tính F1. Mở [test_week5_visual_diff.py](../tests/test_week5_visual_diff.py), tìm một ca dùng bộ dựng giả và một ca dùng bộ dựng thật. Giải thích phần nào đã được kiểm tra. Xem mục 3.7, 3.8 và Chương 5.

## Buổi 14 · 05/01 · Bảo vệ thử không đọc tài liệu

Chạy `.\hoc_bao_ve\hoc.cmd 14`. Mỗi lượt lấy ngẫu nhiên 6 trong [30 câu hỏi](bai_14.py). Nói thành tiếng trước khi xem gợi ý. Đây là phần tự đánh giá. Nếu quên một câu, quay lại đúng số bài hiện cuối lượt. Sau đó nhờ bạn cùng nhóm chọn bất kỳ tệp mẫu nào và hỏi thêm “Dòng nào trong code chứng minh điều đó?”.

### Kịch bản diễn tập 7 phút

| Thời gian | Nói và thao tác |
|---|---|
| 0:00–0:45 | Kể ca 5 → 10 ngày. Nêu câu hỏi nghiệp vụ, phần việc Người 1 và giới hạn kết luận. |
| 0:45–1:45 | Mở Giám định, chọn fixtures/docx/inspection_demo.docx. Chỉ dấu ẩn, dấu xóa 15 và chèn 30. |
| 1:45–3:15 | Mở So sánh, chọn original.docx và text.docx ở person2/data/week_01/fixtures. Chỉ hai câu, đoạn thứ tám và ảnh nếu định vị được. |
| 3:15–4:15 | Mở mã compare_documents, _text_edits và project_changes. Giải thích vì sao hai sự kiện thành một mục. |
| 4:15–5:15 | Giải thích nhãn HIGH và điểm 15,89. Chỉ một mã sự kiện đóng góp vào nhiều tiêu chí. |
| 5:15–6:15 | Mở sẵn kết quả Excel hoặc PDF. Chỉ công thức B2 hay nguồn OCR trang 2. Kiểm tra lại niêm phong. |
| 6:15–7:00 | Nêu kết quả DOCX, điểm yếu định vị và hướng đánh giá độc lập. Kết thúc bằng phạm vi ứng dụng. |

**Tiêu chí tự kiểm trước tối 05/01.** Bạn tự chạy được cả hai chế độ, vẽ được luồng dữ liệu từ trí nhớ, tự tìm các hàm chính, giải thích được ví dụ 5 → 10, chỉ ra điều AI không quyết định, tính lại một chỉ số, nêu được hai tình huống hệ thống có thể sai và tự sửa một bài tập nhỏ. Nếu còn phụ thuộc vào lời thoại, tập lại bằng ví dụ bảng tính.

## Khởi động ứng dụng và xử lý sự cố

- Nếu máy chủ đã chạy, mở đúng địa chỉ được in trong Terminal, đường dẫn `/app/`. Trong đợt tích hợp có hai phiên bản cùng mở. Cổng 8019 chạy bản mở rộng lúc kiểm tra. Sau khi khởi động lại máy, lệnh `.\run-team.cmd` mặc định mở [cổng 8018](http://127.0.0.1:8018/app/). Giữ cửa sổ này mở, dùng một Terminal khác để học.
- Nếu 8018 bận và cần chạy đúng mã hiện tại, dùng `.\.venv\Scripts\python.exe -m uvicorn docforensics.api:app --host 127.0.0.1 --port 8020` nếu cổng đó trống, rồi vào `http://127.0.0.1:8020/app/`. Dừng tiến trình do mình mở bằng Ctrl+C.
- Nếu dựng ảnh lỗi, thử giám định một tệp, kiểm tra ONLYOFFICE hoặc LibreOffice và phông. Nếu thiếu mô hình, đặt lại bằng setup_model.py khi có mạng. Luôn chuẩn bị hồ sơ mẫu đã chạy và bản PDF dự phòng, nói rõ đó là kết quả ghi trước khi sử dụng.
- Để gỡ lỗi trong VS Code, mở **cả thư mục dự án**, chọn Python ở .venv, đặt điểm dừng tại `return` trong parse_docx. Dùng lệnh chạy mô-đun dưới trình gỡ lỗi nếu có Python extension. Cách không cần tiện ích là dùng `.\.venv\Scripts\python.exe -m pdb -m hoc_bao_ve.bai_01`, gõ `b docforensics/parsers/docx_parser.py:32`, `c` để chạy tới điểm dừng, `p body.keys()` để xem dữ liệu, `q` để thoát.

## Bốn ngày cuối trước ngày dự kiến bảo vệ

**06/01** · Đổi vai với Khang. Bạn trình bày luồng AI, Khang hỏi về XML, vị trí và niêm phong.  
**07/01** · Bốc thăm Word, Excel, PowerPoint hoặc PDF để demo và giải thích một giới hạn.  
**08/01** · Diễn tập toàn bài, quay lại, canh thời gian theo quy định của khoa và sửa ba chỗ vấp nhiều nhất.  
**09/01** · Khởi động lại máy, chạy thử khi không có mạng, kiểm tra bộ dựng, mô hình, tệp mẫu, cổng và bản trình bày dự phòng.  
**10/01** · Nếu bảo vệ theo lịch dự kiến, đến sớm, mở sẵn mẫu, tránh thay đổi môi trường ngay trước giờ trình bày.
