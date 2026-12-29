# Giải thích code Tuần 10

```mermaid
flowchart LR
  Release[Manifest Tuần 9] --> Eval[Benchmark tổng hợp]
  Release --> Audit[Kiểm tra bộ manual]
  Manual[Cặp DOCX do hai người xác nhận] --> Audit
  Eval --> CSV[CSV và JSON]
  DOCX[Fixture và ground truth] --> Robust[Kiểm tra nhiễu DOCX]
  Release --> Perf[Profiling trên tập test]
  Source[Code, fixture, cấu hình và lockfile] --> RC[Manifest SHA-256 của RC]
```

- `week10_evaluation.py` kiểm tra SHA-256 của corpus trước khi chạy các mô hình Tuần 6–7. Sau đó đối chiếu ID, template, nhãn và số lượng dự đoán với manifest test đã chốt. Semantic gồm cosine threshold và logistic regression có ngữ cảnh. So sánh Anomaly gồm weighted rules và Isolation Forest.
- `manual_intake.py` nhận index thủ công và manifest tổng hợp, kiểm tra nguồn ghi nhận, reviewer, tệp, hash, ID và sự nhất quán của nhãn. Hash trùng hoặc template ID trùng bộ tổng hợp sẽ báo lỗi. Xác minh nguồn gốc chỉnh sửa vẫn là công việc của người rà soát.
- `week10_robustness.py` giữ 16 ca Fingerprint, thêm sáu cặp kết hợp thay đổi nội dung với nhiễu định dạng, metadata hoặc đóng gói lại bằng python-docx. Kiểm tra đoạn thân và nội dung bảng dựa trên DOCX thật, ghi loại thay đổi phải giữ được khi chạy comparator.
- `week10_profile.py` đo wall time sau một lượt làm nóng, ba lần lặp và mỗi batch Semantic dùng một process riêng. Báo cáo gồm thời gian khởi tạo, RSS, peak working set, độ lệch cosine và số nhãn thay đổi so với batch mặc định. Isolation Forest ở chế độ offline cũng được đo bằng gọi `score_samples` theo lô trên vector đã xác minh.
- `release_candidate.py` lập danh sách tệp phát hành, số byte và SHA-256. Thay đổi một tệp thuộc phạm vi sẽ làm kiểm tra RC thất bại. RC này giữ code độc lập của Người 2 cùng lockfile, model nhẹ và fixture của dự án.

## Câu hỏi bảo vệ

- **Macro F1 diễn giải thế nào?** Tính F1 cho từng lớp rồi lấy trung bình đều giữa các lớp. Cách này thể hiện lỗi ở lớp HIGH kể cả khi độ chính xác chung khá tốt.
- **Vì sao Isolation Forest có F1 bằng 0?** Trên tập test, ngưỡng hiệu chỉnh từ validation normal không bắt được ca tampered nào. ROC-AUC gần 0,5 cũng cho thấy khả năng xếp hạng yếu trên bộ này. Kết luận chỉ áp dụng cho pipeline, dữ liệu và ngưỡng đang đo.
- **Vì sao giữ batch 24?** Batch 24 nhanh nhất trong lượt đo chính và dùng cấu hình đã khóa. Batch 1 và 48 làm đổi nhãn một số ca. Batch 8 giữ nhãn trên 120 ca nhưng điểm cosine vẫn dịch chuyển.
- **Tại sao báo cáo chưa có exact-diff F1 và IoU?** Bộ fixture đã có ground truth. Precision/Recall của comparator và IoU vùng ảnh cần đầu ra thật của backend và renderer chạy trên cùng cặp và cùng trang.
