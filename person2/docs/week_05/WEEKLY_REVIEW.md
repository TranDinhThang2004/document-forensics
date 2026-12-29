# Review Tuần 5

| Ngày | Nhiệm vụ Người 2 | Kết quả |
|---|---|---|
| 02/11 | Kiểm tra render 20 cặp | 20/20 cặp, tổng 40 DOCX được dựng qua docx-preview trên Edge |
| 03/11 | Visual fixture có thay đổi đã biết | Sáu cặp, gồm một đối chứng và một thay đổi ở trang 2 |
| 04/11 | Tọa độ và Evidence | Tọa độ chuẩn hóa theo trang và phía, schema đề xuất cùng kiểm tra bounds |
| 05/11 | Upload và màn hình kết quả | React, kiểm tra input, client multipart, loading/error/empty |
| 06/11 | Summary và bảng thay đổi | Tổng hợp dữ liệu trả về, tìm kiếm, lọc và điều hướng |
| 07/11 | Side-by-side và chọn trang | Hiển thị PNG theo trang, vùng có thể bật/tắt, thêm tab ảnh sai khác khi API cung cấp |
| 08/11 | UX và smoke | Kiểm tra desktop, 390 px, chuyển trang/bộ lọc, request đúng và thông báo lỗi HTTP |

## Kết quả thực tế

- Báo cáo render liệt kê từng Original/Modified, kích thước và SHA-256 ảnh trang. Bộ mẫu đi kèm dùng ảnh render từ DOCX và khung dựa trên ground truth. [Báo cáo render](render_report.json)
- **4/4 test JavaScript**, build Vite và browser smoke pass. Đã sửa lỗi table làm tràn chiều ngang ở viewport 390 px và kiểm tra lại. Test multipart dùng browser interception để xác nhận hai trường file, kết quả thành công và lỗi HTTP 503. [Báo cáo browser smoke](browser_smoke.json)
- **27/27 test Python** của các tuần trước pass. Ruff lint và định dạng pass.

## Review phạm vi

- **UI.** Có upload hai DOCX, bộ mẫu, summary, bảng thay đổi, vùng trực quan và hai ảnh trang. Bảng di động đổi sang bố cục dọc để giữ thao tác điều hướng trong khung nhìn.
- **Dữ liệu và code.** Giao diện lấy ảnh và tọa độ từ payload. QA render nằm ngoài mã chạy của trang giao diện. Bộ mẫu ghi rõ nguồn `fixture`.
- **Xử lý input.** Kiểm tra đuôi/giới hạn 20 MiB tại client, URL ảnh cùng origin, ID và tọa độ trong bounds. Validate tập tin thật và retention thuộc Analyze API.
- **Checkpoint nhóm.** Máy Người 2 chưa có renderer, Analyze API hoặc Visual Diff của Người 1 để nghiệm thu upload → analyze → visual diff trên mã ghép. Nút upload cần API đã cấu hình. [Hợp đồng tích hợp](INTEGRATION_GUIDE.md)

## File bàn giao

| Nhóm | Vị trí |
|---|---|
| Frontend | `frontend/src/`, `index.html`, `.env.example`, `package.json`, `package-lock.json` |
| QA và test | `frontend/tools/`, `frontend/test/`, `document_forensics_data/week05.py` |
| Bộ mẫu và schema | `frontend/public/fixtures/week05/`, `configs/week_05_visual_cases.json`, `contracts/proposals/analyze_response.v0.schema.json` |
| Báo cáo và tài liệu | `data/week_05/DATASET_CARD.md`, bốn tài liệu Tuần 5, báo cáo render/smoke và ảnh chụp trong `artifacts/week_05/browser/` |
