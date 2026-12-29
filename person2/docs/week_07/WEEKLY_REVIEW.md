# Review Tuần 7

| Ngày | Hạng mục | Kết quả |
|---|---|---|
| 16/11 | Feature dataset | 240 cặp DOCX từ 20 template, 120 normal và 120 tampered theo kịch bản tổng hợp |
| 17/11 | Điểm theo quy tắc | Chín đặc trưng, trọng số, cap, severity và lý do trong config |
| 18/11 | Isolation Forest | Fit 72 train normal, hiệu chỉnh trên 24 validation normal |
| 19/11 | Benchmark và phân tích lỗi | Chấm tập test 48 cặp, xuất ROC-AUC, F1, confusion matrix và dự đoán |
| 20/11 | Evidence | Xếp theo điểm góp, tham chiếu ID ChangeEvent và giải thích |
| 21/11 | Risk dashboard | Hiển thị điểm, severity, evidence và trạng thái anomaly thử nghiệm |
| 22/11 | Freeze v1 cục bộ | Model và config có hash, phương pháp có thể chạy lại |

## Kết quả trên 48 cặp test

| Phương pháp | Precision | Recall | F1 | ROC-AUC | TN / FP / FN / TP |
|---|---:|---:|---:|---:|---:|
| Quy tắc | 0,600 | 0,500 | 0,545 | 0,717 | 16 / 8 / 12 / 12 |
| Isolation Forest | 0,000 | 0,000 | 0,000 | 0,503 | 20 / 4 / 24 / 0 |

Quy tắc dùng ngưỡng 25 trước khi chạy test. Isolation Forest dùng ngưỡng 0,6812 từ validation normal, với tỉ lệ cảnh báo validation 2/24. Hai phương pháp có ngưỡng theo mục đích khác nhau. Lần chạy lưu toàn bộ raw score để so khả năng xếp hạng. [Metrics](metrics.json) · [Dự đoán](test_predictions.csv) · [Phân tích từng lỗi](test_errors.csv)

Mười hai ca bộ quy tắc bỏ sót gồm bốn ca sửa câu, bốn ca sửa điều khoản và bốn ca sửa đầu trang ngoài quy trình. Tám cảnh báo nhầm là các ca được duyệt có chỉnh bố cục kèm ô bảng hoặc thay ảnh. Isolation Forest chỉ cảnh báo bốn trường hợp normal và bỏ sót tập tampered tại ngưỡng đã đặt. Vì vậy chọn weighted rules cho điểm rà soát v1 và giữ Isolation Forest để tái lập. Corpus tổng hợp có các kịch bản lặp qua template, cần đối chiếu dữ liệu thật trước khi suy rộng.

## Review và giới hạn

- **Kiểm thử.** 36/36 test Python, 6/6 test JavaScript, build Vite và ba browser smoke đều pass. Đã kiểm tra 240 ground truth, 480 SHA-256 DOCX và sáu kết quả mẫu của panel. Lần chạy lại bằng CLI tái lập 240 bản ghi và cả 48 dự đoán test.
- **Code và dữ liệu.** Feature vector chỉ nhận số liệu quan sát và ID bằng chứng. Nhãn quyền chỉnh sửa chỉ dùng trong corpus. Đã kiểm tra hash, tính khác biệt của cặp và tách tập.
- **Khả năng giải thích.** Mỗi khoản điểm có trọng số, giá trị quan sát, mức trần và ID event. UI đọc điểm do backend hoặc fixture xuất sẵn.
- **Bảo mật và tích hợp.** Model Joblib là artifact cục bộ tin cậy. Giao diện giữ được kết quả exact diff khi RiskResult thiếu hoặc lỗi contract. Analyze API của Người 1 vẫn chờ gộp và nghiệm thu.

| Nhóm | File |
|---|---|
| Code Python | `risk_{dataset,features,scoring,experiment,service}.py`, `anomaly_model.py`, `week07.py` |
| Frontend | `risk.js`, `risk-panel.jsx`, adapter Analyze, style, test và preview RiskResult |
| Config và dữ liệu | Ba config `week_07_*.json`, manifest và model trong `data/week_07/`, đề xuất schema |
| Test và báo cáo | `tests/test_week07.py`, test frontend, bốn tài liệu, metrics và CSV |
