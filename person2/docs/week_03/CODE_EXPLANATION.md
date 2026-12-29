# Giải thích code Tuần 3

```mermaid
flowchart LR
    A[20 nguồn DOCX và 30 cặp Tuần 2] --> B[Thêm fixture text, bảng, ảnh và đối chứng]
    B --> C[50 cặp, ground truth và hash]
    D[Hai đoạn text đã căn cặp] --> E[So sánh chuỗi]
    E --> F[ChangeEvent JSON đề xuất]
    C --> G[Đối chiếu với exact diff khi tích hợp]
```

| File | Vai trò |
|---|---|
| `string_baseline.py` | `compare_text` dùng SequenceMatcher để lấy các đoạn chèn, xóa hoặc thay thế giữa hai chuỗi. Ký tự, khoảng trắng và dấu được giữ nguyên |
| `change_events.py` | `baseline_events` tuần tự hóa các thay đổi. `validate_events` kiểm tra schema, trùng ID và các bất biến như độ dài span |
| `multi_text.py` | Tìm tất cả vị trí trên DOCX gốc, phát hiện chồng lấn, áp dụng theo thứ tự ngược trong run |
| `table_rows.py` | Xây thêm hoặc xóa hàng trên bảng phẳng và sinh nhãn cho từng ô |
| `image_fixtures.py` | Cô lập đổi kích thước hiển thị và đổi mã relationship; tái sử dụng kiểm tra PNG từ Tuần 2 |
| `week03_corpus.py` và `week03.py` | Kiểm tra provenance, sinh 50 cặp, lưu manifest và cung cấp CLI |

Text dùng chỉ số Unicode code point và khoảng nửa mở `[start, end)` tính trong đoạn. Khi sửa lần thứ hai trong cùng đoạn, `modified_start = original_start + tổng delta của các phép sửa trước`. Ví dụ thay đoạn 3 ký tự bằng 5 ký tự làm vị trí tương ứng của phép sửa tiếp theo tăng 2. Áp dụng từ cuối về đầu giữ nguyên tọa độ gốc của những phép còn lại. Sau khi ghi, generator mở lại DOCX và so cả đoạn với kết quả dựng độc lập từ các span.

Với bảng, thêm một hàng ba ô tạo ba nhãn `table_cell_added`. Xóa hàng giữa tạo nhãn theo địa chỉ ở bản gốc. Các hàng còn lại có thể đổi số thứ tự khi dịch chuyển, nên comparator cần căn hàng trước khi suy ra sửa ô.

Với ảnh, SHA-256 băm nội dung media, còn EMU đo hình học hiển thị. Relationship liên kết drawing với media. Bộ kiểm thử tách ba loại bằng chứng để một lần đổi mã relationship thuần túy không bị hiểu nhầm thành thay ảnh. `confidence_source` cho biết loại quan sát đã dùng và không chứa điểm tin cậy xác suất.

## Câu hỏi khi bảo vệ

- **Tại sao baseline báo nhiều đoạn khác với số thao tác kịch bản?** Thuật toán căn ký tự có thể giữ phần chung và tách một thao tác biên tập lớn thành vài span nhỏ. Chuỗi ký tự lặp có thể có nhiều cách căn tương đương.
- **Ground truth và ChangeEvent dùng ở đâu?** Ground truth ghi kịch bản sửa đã được xác minh trên file. ChangeEvent mô tả kết quả quan sát do comparator trả về.
- **Đổi “2,4” thành “2,40” có được baseline phát hiện không?** Có. Hai chuỗi có ký tự khác nhau. Đánh giá ý nghĩa của khác biệt đó thuộc pha semantic.
