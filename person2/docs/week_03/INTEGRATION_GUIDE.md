# Tích hợp Tuần 3

Người 2 bàn giao [đề xuất ChangeEvent v1](../../contracts/proposals/change_event.v1.schema.json), generator, test, [manifest](../../data/week_03/dataset_manifest.json) và bộ 50 cặp DOCX có thể tái tạo. Người 1 cung cấp parser và comparator DOCX trên máy của mình. Hai bên duyệt đề xuất trước khi áp dụng vào giao diện dùng chung.

## Dữ liệu trao đổi

| Thành phần | Đề xuất |
|---|---|
| Đầu vào comparator | Hai file từ các trường `original` và `modified` trong manifest. Đường dẫn tương đối tính từ thư mục dataset đã sinh |
| Đầu ra kiểm tra | Mảng JSON ChangeEvent theo schema đã duyệt. ID event duy nhất trong một kết quả so sánh |
| Text | ID đoạn trên từng phiên bản và tùy chọn danh sách run ID. Khoảng `[start, end)` tính theo Unicode code point trong đoạn |
| Bảng | `table_path` đánh chỉ số từ 0 qua các cấp bảng. Ô thêm có `original: null`, ô xóa có `modified: null` |
| Ảnh | ID ảnh, part media, SHA-256 và kích thước hiển thị EMU. Ghi thêm relationship ID cho case thay đổi liên kết |
| Nguồn quan sát | `string_alignment`, `table_alignment` hoặc `media_comparison`. Bộ baseline có `source: string_baseline`, comparator của Người 1 có `source: exact_diff` |

Ví dụ gửi hai đoạn đã căn từ hai phiên bản đến baseline cục bộ. Với “Term: 15 days.” và “Term: 30 days.”, JSON phản hồi có một phần tử như sau. ID được minh họa để dễ đọc.

```json
{
  "schema_version": "1.0.0",
  "event_id": "example-0001",
  "source": "string_baseline",
  "confidence_source": "string_alignment",
  "change_type": "text_replacement",
  "original": {"document_id": "orig", "paragraph_id": "p-1", "start": 6, "end": 8, "text": "15"},
  "modified": {"document_id": "mod", "paragraph_id": "p-1", "start": 6, "end": 8, "text": "30"}
}
```

Chạy `week03 validate-events` trên mảng JSON. Validator CLI cần `jsonschema` và `referencing` trong requirements phát triển, kiểm tra schema độc lập có tham chiếu nội bộ, ID trùng và bằng chứng đủ cho kiểu thay đổi. [Lệnh chạy Windows](RUN_GUIDE.md)

## Nghiệm thu sau khi gộp

1. Mang corpus và config sang máy Người 1, tái tạo bằng seed 27 của nguồn Tuần 2. Dùng cùng catalog và manifest để đối chiếu file.
2. Chạy parser/comparator trên từng cặp và lưu JSON thật. Kiểm tra schema đã thống nhất, rồi đối chiếu với `ground_truth.json` theo vị trí và loại quan sát.
3. Chốt cách ghép và gộp span text, xử lý hàng dịch index, quy tắc map ID ảnh cùng chính sách với relationship tương đương. Kiểm tra bốn cặp byte-identical trả rỗng và các ca format hoặc đổi mã relationship không bị báo nhầm thành thay đổi nội dung.

Các test cục bộ mở DOCX để xác nhận fixture và kiểm tra hợp đồng qua dữ liệu mẫu. Checkpoint DOCX → parser → exact diff → ChangeEvent cần kết quả tích hợp thật của Người 1.
