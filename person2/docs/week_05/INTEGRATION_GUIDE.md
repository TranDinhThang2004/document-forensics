# Tích hợp Analyze API và Visual Diff

Người 2 bàn giao frontend React và client multipart. React là một lựa chọn trong kế hoạch và được dùng trong workspace hiện nay vì chưa có mã frontend chung. Người 1 sở hữu renderer, exact diff, visual diff và endpoint Analyze. Hai bên cần duyệt [schema phản hồi v0 đề xuất](../../contracts/proposals/analyze_response.v0.schema.json) khi gộp code.

| Thành phần | Đề xuất hiện tại |
|---|---|
| Request | `POST /analyze` dạng `multipart/form-data`. Hai trường file là `original` và `modified` |
| Response | `schema_version: "0.1.0"`, `source: "exact_diff"`, `analysis_id`, thông tin hai file, `pages` và `changes` |
| Ảnh trang | `url`, `width`, `height`, SHA-256 nếu có. Mỗi trang có `original`, `modified` và `difference`, giá trị `null` khi phía đó thiếu ảnh |
| Vùng Evidence | `page_id`, `side`, `x`, `y`, `width`, `height`. Tất cả chuẩn hóa trên ảnh tương ứng, gốc trên trái |
| Change event trên UI | ID ổn định trong lần phân tích, loại, tiêu đề, hai đoạn trích có thể rỗng và danh sách vùng. Backend ánh xạ event nội bộ sang contract trình bày |

Ví dụ đường dẫn tuyệt đối tính từ origin API. Trường `difference` chỉ có dữ liệu khi engine đã sinh ảnh sai khác.

```json
{
  "schema_version": "0.1.0",
  "source": "exact_diff",
  "analysis_id": "comparison-42",
  "documents": {
    "original": {"name": "original.docx"},
    "modified": {"name": "modified.docx"}
  },
  "pages": [
    {
      "id": "page-001",
      "original": {"url": "/results/comparison-42/original-001.png", "width": 816, "height": 1056},
      "modified": {"url": "/results/comparison-42/modified-001.png", "width": 816, "height": 1056},
      "difference": null
    }
  ],
  "changes": [
    {
      "id": "change-1",
      "type": "text_replacement",
      "title": "Thay thời hạn",
      "before": "5 ngày",
      "after": "10 ngày",
      "regions": [
        {"side": "modified", "page_id": "page-001", "x": 0.32, "y": 0.28, "width": 0.14, "height": 0.03}
      ]
    }
  ]
}
```

Backend cần trả URL ảnh cùng origin với URL phản hồi. Có thể đặt UI và API sau cùng reverse proxy hoặc cho phép chính xác origin UI bằng CORS. UI cũng kiểm tra trùng ID và ngăn vùng vượt khung ảnh. Backend vẫn chịu trách nhiệm kiểm tra nội dung DOCX, giới hạn upload, lưu trữ và thời gian tồn tại của ảnh.

Khi gộp, đặt `VITE_ANALYZE_URL`, chạy upload thật từ frontend, so JSON và URL tài sản với contract được duyệt. Sau đó chạy các ca kiểm chứng có thay đổi text, bảng, ảnh, hai trang và đối chứng giống nhau. Báo cáo render Tuần 5 sử dụng trình render QA. Chạy thêm 20 cặp trên renderer của Người 1 để nghiệm thu pipeline nhóm.
