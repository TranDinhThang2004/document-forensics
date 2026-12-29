# Nghiệm thu benchmark và RC với Người 1

## Mã đã đóng băng

RC `1.0.0-rc.1` bao gồm code và cấu hình Người 2. Hợp đồng Analyze, ChangeEvent, RiskResult và Provenance giữ nguyên từ các tuần trước. Dùng lockfile Windows cho Python và `frontend/package-lock.json` cho Node. Encoder lấy theo revision/hash trong `configs/week_06_model.json`. Giữ batch Semantic 24 cho checkpoint này. Weighted rules là điểm rà soát chính. Bật Isolation Forest nếu mục đích là đối chiếu thử nghiệm.

## Benchmark trên mã đã ghép

1. Chạy 70 cặp qua Analyze bằng runner Tuần 9 và xuất JSON kết quả. Thống nhất taxonomy và vị trí mỗi ChangeEvent trước khi tính exact-diff. Đối chiếu từng event với ground truth một-một theo loại và vị trí, ưu tiên tiêu chí đơn vị đối sánh đã ghi trước khi thấy kết quả.
2. Đếm TP/FP/FN theo loại sự kiện. Precision = TP/(TP+FP), Recall = TP/(TP+FN) và F1 là trung bình điều hòa. Nếu mẫu số bằng 0, ghi quy ước rõ trong báo cáo. Runner Tuần 9 kiểm SHA-256 và số lượng sự kiện, còn đối chiếu vị trí cần đầu ra comparator chi tiết.
3. Đối với Visual Diff, so các vùng trên cùng trang, cùng phía và cùng hệ tọa độ. IoU bằng diện tích giao chia diện tích hợp. Chỉ tính khi cả ground truth và vùng dự đoán có đối sánh trang. Ghi rõ ca thiếu render hoặc thiếu nhãn.
4. Với corpus robustness, dùng hai manifest để tìm 16 cặp Fingerprint và 6 cặp bổ sung. Kiểm tra đối chứng không sinh thay đổi nội dung. Kiểm tra cặp deadline hoặc ô bảng giữ sự kiện nội dung khi có thêm metadata, định dạng hoặc đóng gói lại. Báo cáo riêng sự kiện noise theo chính sách nhóm đã chốt. [Manifest robustness](../../data/week_10/robustness_manifest.json)
5. Nếu có bộ manual đã qua audit, giữ bảng metric manual riêng với synthetic, gồm độ phủ nhãn, ca thiếu ngữ cảnh và lỗi theo loại. Giữ threshold đã khóa. Dữ liệu từ người gán nhãn có thể được chuẩn bị trên máy riêng mà vẫn kiểm tra được trùng template và hash với bộ synthetic.
6. Chạy demo sạch từ upload hai DOCX đến báo cáo và mở lại job trong SQLite. Lưu version runtime, log, lỗi nghiêm trọng, nguồn hash, runtime từng stage và memory của cả backend. Bộ đo Tuần 10 hiện đo dịch vụ inference cục bộ.

## Tiêu chí dừng

Gắn nhãn release nhóm sau khi hoàn tất benchmark với comparator và renderer thật, demo trên cài đặt sạch của hệ thống đã ghép, và xử lý lỗi nghiêm trọng trên luồng chính. Việc giữ nguyên feature set không thay thế kiểm thử luồng tích hợp. [Review Tuần 10](WEEKLY_REVIEW.md)
