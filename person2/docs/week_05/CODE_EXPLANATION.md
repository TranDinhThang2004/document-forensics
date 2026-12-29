# Giải thích code Tuần 5

```mermaid
flowchart LR
    A[Hai tệp DOCX] --> B[Client multipart]
    B --> C[Analyze API của Người 1]
    C --> D[Xác thực dữ liệu trả về]
    E[DOCX tổng hợp đã biết thay đổi] --> F[Render ảnh và đo vùng cho fixture]
    F --> G[PNG và JSON fixture]
    G --> D
    D --> H[Tóm tắt, bảng thay đổi và viewer]
```

| File | Vai trò |
|---|---|
| `frontend/src/workspace.jsx` | Chọn file, điều phối trạng thái loading/success/error, chọn fixture và gọi client |
| `frontend/src/analysis.js` | Kiểm tra phía trình duyệt, gọi API multipart, đọc JSON và kiểm tra tham chiếu trang/ảnh/vùng |
| `frontend/src/results.jsx` | Hiển thị dữ liệu đã nhận, thống kê, lọc, đổi trang và tô vùng |
| `frontend/tools/renderer.js` | Dựng trang từ DOCX trong Edge cho fixture và đo bounding box của DOM |
| `frontend/tools/render-fixtures.mjs` | Chạy QA trên 20 cặp và xuất sáu bộ ảnh/JSON |
| `document_forensics_data/week05.py` | Tạo phụ lục có một thay đổi ở trang sau với generator text Tuần 1 |

Tọa độ lấy góc trên bên trái của ảnh làm gốc. Lấy vị trí tương đối của vùng trên trang chia cho chiều rộng và chiều cao ảnh để ra số trong khoảng từ 0 đến 1. Viewer nhân các giá trị với 100% để phủ vùng đúng vị trí khi ảnh co giãn. Một event có thể có vùng ở một phía, hai phía hoặc không có tọa độ.

Thư viện docx-preview dựng DOCX dưới dạng HTML trong bài kiểm thử. Playwright chụp từng trang. Bài QA đo vùng mong đợi bằng locator được chọn theo kịch bản trước khi chạy, ví dụ ô cùng hàng và cột với nhãn ground truth. Các font và layout có thể khác với đầu ra từ engine của Người 1. [Tài liệu docx-preview](https://github.com/VolodymyrBaydalka/docxjs)

Khi chạy Analyze, backend gửi vùng phát hiện và ảnh thực tế. Frontend giữ hai luồng nguồn rõ ràng qua `source`, dùng chung phần trình bày. Nút ảnh sai khác hỗ trợ trường `difference` theo từng trang. Frontend chỉ tổng hợp các mục đang hiển thị và điều hướng.

## Câu hỏi khi bảo vệ

- **Vì sao lưu tọa độ chuẩn hóa?** Ảnh có thể hiển thị ở độ rộng khác nhau trên desktop hoặc điện thoại. Tỷ lệ giữ nguyên vị trí tương đối của hộp.
- **Làm sao biết các khung bộ mẫu đúng vị trí?** Mỗi kịch bản chỉ ra mục đã biết, chẳng hạn cụm thời hạn hoặc ô số lượng. Trình render xác định bounding box của mục đó và test kiểm tra khung trỏ tới trang đã xuất.
- **Luồng fixture đánh giá được những gì?** Có thể kiểm tra render QA, hiển thị, điều hướng và hợp đồng dữ liệu. Độ đúng của visual diff cần đối chiếu với vùng do engine Người 1 tính trên ảnh thực tế.
