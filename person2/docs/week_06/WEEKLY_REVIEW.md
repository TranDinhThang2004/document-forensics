# Review Tuần 6

| Ngày | Hạng mục | Kết quả |
|---|---|---|
| 09/11 | Corpus synthetic | 600 cặp DOCX, 300 kịch bản, 20 template Việt/Anh |
| 10/11 | Hướng dẫn nhãn và ngưỡng | Ba nhãn theo vai trò của điều khoản. Ngưỡng được chọn trên validation |
| 11/11 | Context fixture | Biến thể câu đơn và có ngữ cảnh. Manifest ghi 42 ca HIGH có span tối đa bốn code point |
| 12/11 | Split và classifier | 360 train, 120 validation, 120 test, chia theo template |
| 13/11 | Đo và phân tích lỗi | Hai baseline chạy MiniLM thật, lưu dự đoán, lỗi và confusion matrix |
| 14/11 | Semantic UI | Panel hiển thị kết quả mẫu thật, đọc hoặc bỏ qua SemanticResult tùy chọn từ Analyze |
| 15/11 | Freeze cục bộ | Model và tokenizer ghim revision/hash, classifier JSON có version |

## Kết quả CPU trên 120 mẫu test

| Phương pháp | Accuracy | Macro F1 | Recall HIGH | HIGH → LOW | LOW → HIGH |
|---|---:|---:|---:|---:|---:|
| Ngưỡng cosine câu | 48,33% | 0,495 | 50% | 4 | 4 |
| Logistic có ngữ cảnh | 67,50% | 0,669 | 50% | 9 | 12 |

Mỗi lớp có 40 mẫu test từ bốn template. 1.074 chuỗi duy nhất được encode trong 4,89 giây. Toàn bộ thực nghiệm mất 10,59 giây, với peak working set khoảng 584 MiB trên lần chạy Windows CPU. [Metrics và confusion matrix](metrics.json) · [Dự đoán từng mẫu](test_predictions.csv) · [Mẫu dự đoán sai](test_errors.csv)

**Phân tích lỗi.** Macro F1 tăng chủ yếu nhờ phân loại MEDIUM tốt hơn. Hai phương pháp đều nhận ra 20/40 mẫu HIGH. Classifier tăng lỗi HIGH → LOW và LOW → HIGH, nên chưa có cơ sở ưu tiên nó khi chi phí bỏ sót HIGH lớn. Các ca đổi cách hiển thị áp suất, ví dụ `2,4 bar` thành `240 kPa`, có thể bị đánh HIGH dù giá trị vật lý được giữ. Feature số hiện so token theo dạng ghi. Đo chỉ số trên 600 hàng có hai cách trình bày cho mỗi kịch bản, nên cần thêm dữ liệu giữ riêng theo nguồn và tài liệu kiểm chứng thủ công trước khi suy rộng.

## Review triển khai

- **Kiểm thử.** 31/31 test Python pass, có một test ONNX CPU với model thật. 5/5 test JavaScript, build Vite và hai browser smoke đều pass. Đã đối chiếu 600 ground truth và 1.200 hash DOCX. Lần chạy lại bằng CLI tái lập cả 120 dự đoán test, các chỉ số và tham số classifier.
- **Dữ liệu.** DOCX đã được mở lại và xác minh đoạn sửa. Hai biến thể của cùng kịch bản ở chung một tập. Kiểm tra leakage bằng nhóm template, intent, hash và cặp câu/đoạn.
- **Mô hình.** ONNX cục bộ lượng tử hóa, batch 24 và giới hạn 128 token. Các đoạn dài có thể mất phần cuối khi truncation. Mô hình phát hành ở JSON số học, tránh tải đối tượng Python tuần tự hóa. Yêu cầu GPU được thử trên máy này và đã chuyển sang CPU vì thiếu CUDA provider.
- **UI.** Panel có trạng thái có điểm và thiếu model. Mẫu đi kèm là dự đoán đã chạy trên DOCX đúng hash. Browser test dùng intercept riêng để kiểm tra fallback qua Analyze.
- **Tích hợp.** Chưa chạy SemanticResult trên Analyze API thực tế vì mã Người 1 ở máy khác. Hợp đồng và hướng dẫn ghép đã sẵn sàng.

| Nhóm | Vị trí bàn giao |
|---|---|
| Mã Python | `semantic_{dataset,embeddings,features,experiment,service}.py`, `week06.py` |
| Cấu hình và dữ liệu | `configs/week_06_impact_cards.json`, `configs/week_06_model.json`, manifest, classifier và dataset card trong `data/week_06/` |
| Frontend và schema | `frontend/src/analysis.js`, `results.jsx`, `workspace.css`, preview ngữ nghĩa và đề xuất SemanticResult |
| Test và tài liệu | `tests/test_week06.py`, hai test frontend, bốn tài liệu Tuần 6, số liệu JSON và CSV |
