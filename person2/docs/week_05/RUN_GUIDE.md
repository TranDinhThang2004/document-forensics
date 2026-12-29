# Chạy Tuần 5 trên Windows

Môi trường đã dùng gồm Node.js 22.22.0, CPython 3.13.11 và Edge. Giao diện dùng React và Vite. Vite hỗ trợ dòng Node 22 từ 22.12. [Yêu cầu Node.js của Vite](https://vite.dev/guide/)

Từ thư mục repository, chạy:

```powershell
Set-Location frontend
npm ci
npm run build
npm run preview
```

Mở địa chỉ Vite in ra, thường là `http://127.0.0.1:4173/`. Có thể dùng `npm run dev` khi đang sửa code. Bộ mẫu PNG và JSON đi kèm code nên có thể xem ngay sau build. Nếu đã thống nhất địa chỉ backend, sao chép `.env.example` thành `.env.local`, đặt `VITE_ANALYZE_URL` rồi chạy lại build.

## Tái tạo 20 lượt render và sáu bộ mẫu

Từ thư mục repository, dùng Python đã cài requirements. Nếu thiếu `artifacts/week_03/dataset`, tạo lại bằng [hướng dẫn Tuần 3](../week_03/RUN_GUIDE.md).

```powershell
py -3.13 -m document_forensics_data.week05 --source data/week_01/fixtures/original.docx --output artifacts/week_05/local-multipage
Set-Location frontend
npm run qa:render -- --week03 ../artifacts/week_03/dataset --multipage ../artifacts/week_05/local-multipage/pair --output ../artifacts/week_05/local-visual-fixtures --report ../artifacts/week_05/local-render-report.json
```

Đặt `BROWSER_EXECUTABLE` nếu Chromium/Edge không nằm ở đường dẫn cài Edge mặc định trên Windows. Lần chạy tạo báo cáo thử nghiệm và một bộ JSON/PNG mới trong output. Khi cần cập nhật phiên bản fixture trong frontend, dùng output đã review thay cho bộ trong `frontend/public/fixtures/week05`. Giữ nguyên thư mục tương đối.

## Kiểm thử

```powershell
npm test
npm run qa:browser
npm run build
Set-Location ..
py -3.13 -m unittest discover -s tests -v
```

Browser smoke dùng Edge headless. Kịch bản kiểm tra API chặn request trong tiến trình test để xác nhận multipart và trạng thái phản hồi. Bản build giao diện gọi URL backend đã cấu hình khi bấm phân tích.

| Hiện tượng | Cách xử lý |
|---|---|
| Nút phân tích bị vô hiệu | Cấu hình Analyze API và chọn hai DOCX hợp lệ, tối đa 20 MiB mỗi file |
| Analyze báo kết nối thất bại | Kiểm tra URL, trạng thái backend và origin UI được backend cho phép |
| Ảnh sai khác chưa khả dụng | Kiểm tra trường `difference` của trang trong phản hồi API |
| Lệnh render từ chối output | Chọn thư mục output và file report mới |
| Vite dev không tối ưu dependency trong sandbox | Dùng `npm run build` rồi `npm run preview` như lượt kiểm tra bàn giao |
