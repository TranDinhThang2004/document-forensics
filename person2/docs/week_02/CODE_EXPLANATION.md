# Giải thích code Tuần 2

```mermaid
flowchart LR
    A[Cấu hình tài liệu] --> B[20 DOCX và catalog]
    B --> C[Sửa text, bảng, ảnh hoặc format]
    C --> D[Mở lại DOCX và đối chiếu nội dung]
    D --> E[Ground truth và manifest]
    B --> F[Parser của Người 1]
    F --> G[Xác thực JSON với schema nhóm]
```

| File | Vai trò |
|---|---|
| `templates.py` | `build_templates` dựng DOCX từ nội dung có cấu trúc và sinh catalog. `write_text_pairs` dùng generator Tuần 1 |
| `structured_edits.py` | `TableEdit`, `ImageEdit` và `FormatEdit` thực hiện từng phép sửa và kiểm tra file đầu ra. `generate_structured_pair` ghi nhãn và hash |
| `docx_io.py` và `graphics.py` | Ghi lại DOCX theo thứ tự part ổn định. Ảnh tổng hợp là thanh tiến độ có độ dài tỷ lệ với giá trị trong cấu hình |
| `corpus.py` | `build_pairs` điều phối và lập manifest, đối chiếu nguồn và phát hiện file sửa trùng |
| `parser_validation.py` | `validate_parser_outputs` phân biệt JSON hợp lệ, sai và thiếu. Hợp đồng được cung cấp qua đường dẫn schema |
| `configs/week_02_change_features.json` | Bản đề xuất feature cấp ChangeEvent cho các tuần AI |

Địa chỉ `[[0, 3, 0], [0, 0, 0]]` trỏ từ bảng ngoài, hàng 3, cột 0 đến bảng con đầu tiên, hàng 0, cột 0. Phép sửa thay text trong một run đơn giản, giữ định dạng của run. Code từ chối ô gộp để tránh việc nhiều cột hiển thị cùng trỏ đến một ô vật lý.

Ảnh nhúng được tham chiếu qua relationship. Thay nội dung media part giữ nguyên kích thước và vị trí hiển thị. Ví dụ biểu đồ 88% đổi sang 63%, caption và dữ liệu bảng giữ nguyên để tạo ca kiểm thử sai lệch phần ảnh. Nếu một part được dùng ở nhiều nơi, thay part sẽ đổi tất cả hình tham chiếu tới part đó.

Với định dạng, `null` trong giá trị direct formatting biểu thị không có thuộc tính đặt trực tiếp cho run. Kiểu thực tế có thể đến từ style. Kiểm thử xác minh cả thuộc tính sau khi mở lại và toàn bộ text đoạn.

Các feature đang ở trạng thái đề xuất. Ví dụ `char_count_delta = modified_char_count - original_char_count`, theo Unicode code point. Feature chỉ được tính khi quan sát đủ dữ liệu. Cột nhãn và thông tin dẫn xuất từ annotation không được dùng làm feature. Chưa huấn luyện mô hình trong Tuần 2.

## Câu hỏi khi bảo vệ

- **Vì sao băm cả DOCX và ảnh?** Hash DOCX xác nhận file đã bàn giao. Hash media giúp truy nguyên ảnh nào thay đổi ngay cả khi hình giữ nguyên kích thước.
- **Làm sao chứng minh bộ sinh cô lập từng thay đổi?** Test mở cả hai DOCX, kiểm tra giá trị ở vị trí ghi trong ground truth và liệt kê part có byte khác.
- **JSON hợp lệ có đủ để kết luận parser đúng?** Kiểm tra schema xác nhận hình dạng dữ liệu. Tính đúng của nội dung và vị trí cần đối chiếu với tài liệu nguồn theo ma trận tích hợp.
