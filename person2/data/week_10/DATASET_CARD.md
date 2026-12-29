# Dataset card đánh giá Tuần 10

Giữ nguyên 600 mẫu Semantic và 240 mẫu Anomaly tổng hợp đã khóa ở Tuần 9. Tập test có 120 mẫu Semantic, chia đều ba mức tác động, và 48 mẫu Anomaly, chia đều hai loại kịch bản uỷ quyền. Bốn template test không xuất hiện trong train và validation. Cấu hình, seed, quyền sử dụng và quy tắc nhãn xem ở [Dataset card Tuần 9](../week_09/DATASET_CARD.md).

Bộ robustness dùng 16 cặp Fingerprint tổng hợp của Tuần 8 và 6 cặp mở rộng từ các fixture Tuần 1. Bốn ca có chỉnh nội dung giữ nguyên expected change khi bổ sung nhiễu. Hai ca còn lại kiểm tra lưu lại tệp và thay định dạng nhẹ với nội dung giữ nguyên. Ca lưu lại được sinh bằng python-docx trên máy này. Các ca này dành cho kiểm thử đối chứng, không dùng để train hoặc đo độ chính xác trên tài liệu thủ công. [Manifest robustness](robustness_manifest.json)

Bộ manual đặt mục tiêu 100–200 cặp nếu có dữ liệu được phép và người rà soát. Hiện có 0 cặp. [Quy trình tiếp nhận](manual/README.md) · [Kết quả audit](../../docs/week_10/manual-audit.json)
