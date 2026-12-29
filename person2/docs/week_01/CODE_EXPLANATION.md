# Giải thích code Tuần 1

```mermaid
flowchart LR
    A[DOCX gốc và EditSpec] --> B[Kiểm tra ZIP và mở DOCX]
    B --> C[Liệt kê anchor trong run hỗ trợ]
    C --> D[Chọn vị trí bằng seed]
    D --> E[Sửa run và ghi DOCX]
    E --> F[Mở lại và đối chiếu đoạn sửa]
    F --> G[Lưu cặp, ground truth và SHA-256]
    G --> H[Benchmark: gom manifest và runtime]
```

| File | Thành phần cần hiểu |
|---|---|
| `document_forensics_data/__main__.py` | `main` nhận tham số CLI, gọi đúng module, trả mã 2 khi đầu vào hoặc đường dẫn lỗi |
| `docx_io.py` | `inspect_docx` rà tên part, kích thước và CRC. `open_docx` mở Word document. `write_edited_docx` thay XML chính và sao chép byte nội dung các part còn lại |
| `fixtures.py` | `build_fixtures` tạo biên bản nghiệm thu song ngữ, bảng kiểm kê, biểu đồ PNG tự sinh và bốn biến thể. Catalog ghi thay đổi dự kiến |
| `generator.py` | `EditSpec` mô tả phép sửa. `_matches` tìm anchor theo run. `_seeded_match` chọn một vị trí. `generate_pair` xác nhận lại nội dung đã ghi trước khi xuất cặp |
| `benchmark.py` | `run_benchmark` lặp workload theo seed, đo wall time mỗi cặp và gom số lượng theo nhãn và hash |
| `contracts/` và `tests/` | Hình dạng dữ liệu, ví dụ tiếng Việt, kiểm thử schema, DOCX package và ground truth |

DOCX là ZIP chứa các part. Thân tài liệu có đoạn, mỗi đoạn có các run, và mỗi run có thể mang format riêng. Sửa trực tiếp một run giữ thuộc tính định dạng của run đó. Chẳng hạn, thay `5 ngày làm việc` bằng `10 ngày làm việc` tạo hai đoạn trích với cùng điểm bắt đầu nhưng điểm kết thúc khác nhau. Hai đầu khoảng là chỉ số Unicode code point tính trong đoạn, với `end` đứng ngay sau ký tự cuối. Chèn dùng khoảng rỗng ở bản gốc. Xóa dùng khoảng rỗng ở bản sửa.

Khi có nhiều anchor, ở lần thấy vị trí thứ (k), thuật toán thay lựa chọn hiện tại với xác suất (1/k). Sau khi quét (n) vị trí, mỗi vị trí có xác suất (1/n), với bộ nhớ phụ hằng số. Seed giúp lặp lại lựa chọn cho cùng đầu vào và phiên bản môi trường đã kiểm thử. SHA-256 nhận diện chính xác file ở mức byte và phát hiện file kết quả lặp. Benchmark dùng median của các mẫu thời gian để mô tả một lượt điển hình trên máy đã chạy.

Ground truth ghi ý định sửa đã được đối chiếu lại với DOCX. ChangeEvent là đầu ra mà module Forensics sẽ phát hiện từ cặp tài liệu. Semantic Impact, Anomaly và Risk là các hợp đồng cần phát triển ở các tuần sau. Các bài học nên nắm gồm mô hình paragraph/run của OOXML, lát cắt chuỗi Python, SHA-256, JSON Schema và cách chia tập theo template.

## Câu hỏi khi bảo vệ

- **Vì sao chỉ sửa trong một run?** Kiểm soát chính xác nội dung và thuộc tính định dạng ở v0. Sửa xuyên run cần ánh xạ ký tự sang từng run và quy tắc phân phối format.
- **Một thay đổi số liệu có đủ để kết luận giả mạo?** Ground truth chỉ xác định thao tác và nội dung thay đổi. Kết luận về impact hay bất thường đòi hỏi ngữ cảnh và thực nghiệm riêng.
- **Vì sao 30 lượt chỉ có ba DOCX sửa phân biệt?** Workload cố ý lặp ba phép sửa để đo thời gian. Mỗi anchor chỉ xuất hiện ở một vị trí hợp lệ.
- **Đo runtime có bao gồm I/O không?** Có. Đồng hồ bắt đầu trước khi tạo cặp và dừng sau khi ghi DOCX, mở lại, băm và lưu ground truth. Thời gian gom báo cáo nằm ngoài khoảng đo.
