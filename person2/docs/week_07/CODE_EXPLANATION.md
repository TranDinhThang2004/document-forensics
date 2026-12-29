# Giải thích code Tuần 7

```mermaid
flowchart LR
    A[ChangeEvent và số đoạn gốc] --> B[Đặc trưng và ID bằng chứng]
    B --> C[Điểm rà soát theo quy tắc]
    B --> D[Isolation Forest thử nghiệm]
    C --> E[RiskResult và panel]
    D --> E
```

| File | Vai trò |
|---|---|
| `risk_dataset.py` | Dựng và xác minh 240 cặp từ các quy trình được phê duyệt và ngoài quy trình trong mô phỏng |
| `risk_features.py` | Chuyển ChangeEvent thành 9 giá trị và danh sách ID đóng góp |
| `risk_scoring.py` | Kiểm tra policy, tính điểm, xếp severity và sắp bằng chứng |
| `anomaly_model.py` | Huấn luyện trên train normal, lấy ngưỡng từ validation normal, serialize và xác minh model |
| `risk_experiment.py` | Chấm held-out templates và xuất chỉ số cùng dự đoán |
| `risk_service.py` | Adapter độc lập để backend gắn RiskResult |
| `frontend/src/risk-panel.jsx` | Hiển thị kết quả server và điều hướng theo ID sự kiện |

### Phương pháp chấm điểm

Với mỗi đặc trưng, số điểm bằng trọng số nhân với giá trị đã chuẩn hóa `min(observed / cap, 1)`. Tổng trọng số là 100. Severity mức trung bình bắt đầu từ 25, mức cao từ 50. Mật độ chia số sự kiện được hỗ trợ cho số đoạn body gốc, với mẫu số tối thiểu 1. Mỗi dòng giải thích giữ ID event để chuyển từ điểm tổng về bằng chứng. Giá trị `sensitive_text_events` dùng so token số và phủ định, ở mức quan sát từ vựng.

| Đặc trưng | Trọng số | Lý do |
|---|---:|---|
| Văn bản | 14 | Đo phạm vi thay chữ |
| Số hoặc phủ định | 18 | Đưa điều khoản cần đọc ngữ cảnh lên trước |
| Ô bảng | 10 | Rà số liệu và trạng thái |
| Định dạng | 6 | Ghi nhận thay đổi trình bày |
| Cấu trúc | 18 | Ghi nhận sửa story, section hoặc part |
| Nội dung ảnh | 15 | Ghi nhận media mới |
| Kích thước ảnh | 3 | Ghi nhận thay đổi dàn trang |
| Nhiều nhóm | 8 | Ghi nhận độ lan rộng |
| Mật độ | 8 | Xét số sự kiện theo độ dài tài liệu |

### Phương pháp anomaly và đánh giá

Isolation Forest xây các cây chia ngẫu nhiên để cô lập điểm dữ liệu. Code đảo dấu `score_samples` để điểm lớn hơn đi cùng độ bất thường cao hơn. Fit 160 cây trên 72 mẫu normal. Chọn quantile phía trên từ 24 mẫu validation normal với mục tiêu tỉ lệ cảnh báo 10%. Dùng ngưỡng đã cố định trên test và đo ROC-AUC từ các raw score. [Tài liệu IsolationForest của scikit-learn 1.8](https://scikit-learn.org/1.8/modules/generated/sklearn.ensemble.IsolationForest.html)

### Câu hỏi khi bảo vệ

- **Một sửa đổi được duyệt có thể có điểm cao không?** Có. Nhiều thay đổi kỹ thuật tạo thêm bằng chứng cần rà soát. Thông tin phê duyệt trong bộ mô phỏng nằm ngoài vector.
- **Tại sao chưa dùng Isolation Forest cho quyết định?** Trên test, mô hình bỏ sót toàn bộ 24 ca ngoài quy trình tại ngưỡng đã chọn. Điểm thử nghiệm vẫn được lưu để tái lập.
- **Bằng chứng có giải thích từng cây không?** Các dòng góp điểm giải thích weighted rules. Isolation Forest có raw score và ngưỡng riêng.
