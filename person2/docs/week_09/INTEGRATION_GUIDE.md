# Ghép Tuần 9 với Người 1

## Analyze và báo cáo

Frontend dùng phản hồi Analyze v0 đã có, gồm `analysis_id`, `source`, `documents`, `pages` và `changes`. Khi có, `semantic`, `risk` và `provenance` đọc theo các đề xuất Tuần 6–8. Không có trường báo cáo mới bắt buộc với API. Bản JSON từ nút “Tải JSON” chứa dữ liệu đã hiển thị, hash ảnh nếu có và tọa độ bằng chứng. Khi xuất cùng ảnh snapshot vào kho bằng chứng, backend Người 1 cần lưu ảnh theo hash và ghi mối liên hệ với `analysis_id`. [Analyze schema v0](../../contracts/proposals/analyze_response.v0.schema.json)

Ví dụ phần định danh tài liệu trong phản hồi cho cặp deadline, dùng hai SHA-256 thật của fixture.

```json
{
  "original": {
    "name": "original.docx",
    "sha256": "8242bacaf4a233ba91b5ac350c26e6027f86ec1e20bfe44e8d2e63322bee5d77"
  },
  "modified": {
    "name": "text.docx",
    "sha256": "2b923257e33b075fcffea207f96ef00a8e8a5c79bf633556b51e5d053533bee3"
  }
}
```

## Upload và lưu thực nghiệm

- API nhận multipart `original` và `modified`. Adapter backend có thể truyền tên hiển thị và stream vào `stage_docx_pair`. Giữ toàn bộ phần đọc tài liệu trong context manager. Nếu worker chạy sau khi request kết thúc, worker cần thư mục do job quản lý và thời hạn dọn riêng.
- Đặt giới hạn multipart ở API hoặc proxy, xử lý file quá lớn với HTTP 413, tên hoặc package không hợp lệ với HTTP 400/422. `temp_root` lấy từ cấu hình hệ thống. Giữ log kỹ thuật theo ID job và mã lỗi. File phân tích dùng tên nội bộ. Thông tin nhận diện và quyền đọc evidence áp dụng theo cơ chế session của backend.
- Bản ghi `ExperimentRecord` đọc từ JSON đã xác minh bằng schema. `run_id` là khóa ứng viên khi lưu trong SQLite chung. Giữ nguyên hash tệp metrics, model, config và manifest release. Thống nhất migration, lưu trữ và chính sách ghi đè trước khi nối vào database của nhóm. [Schema ExperimentRecord](../../contracts/proposals/experiment_record.v1.schema.json)

## Kiểm thử sau khi ghép

Tạo `regression.json` bằng CLI Python ở RUN_GUIDE, bảo đảm 70/70 ca cục bộ pass. Sau đó chạy từ `frontend`, với URL thực tế của Analyze API trên máy nhóm.

```powershell
npm.cmd run qa:analyze -- --endpoint http://127.0.0.1:8000/analyze --suite ../artifacts/week_09/local-regression/regression.json --week03 ../artifacts/week_03/dataset --week04 ../artifacts/week_04/structural --output ../artifacts/week_09/analyze-check.json
```

Runner gửi hai DOCX thật của mỗi ca, xác minh SHA-256 phía server và so số lượng theo loại ChangeEvent. Đối chiếu số đếm theo taxonomy đề xuất, ví dụ ca thêm dòng hoá đơn mong đợi bốn `table_cell_added`. Nếu comparator nhóm dùng đơn vị cấp dòng hoặc tên loại khác, thống nhất ánh xạ trước khi dùng kết quả để nghiệm thu. Báo cáo từng ca giữ lỗi hợp đồng và chênh lệch. Bước nghiệm thu cuối gồm đối chiếu nội dung, vị trí và snapshot trên mười golden cases, tải báo cáo, đọc lại job trong SQLite mới và chạy luồng full pipeline trên mã đã ghép.
