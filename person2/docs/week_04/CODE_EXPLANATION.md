# Giải thích code Tuần 4

```mermaid
flowchart LR
    A[DOCX và kịch bản cấu trúc] --> B[Tạo cặp rồi mở lại để xác minh]
    B --> C[Ground truth, Evidence và SHA-256]
    C --> D[Baseline kiểm kê part]
    E[Corpus Tuần 3] --> F[Baseline exact string theo đoạn]
    D --> G[CSV từng mẫu và chỉ số JSON]
    F --> G
```

| File | Vai trò |
|---|---|
| `format_features.py` | `FormatValue` giữ giá trị cùng nguồn direct/inherited. `formatting_features` so sáu thuộc tính font, cỡ chữ, bold, italic, màu, căn lề và hai style ID |
| `metadata_policy.py` | `normalize_metadata` trả stable, volatile và unclassified. Mỗi trường giữ raw, giá trị chuẩn hóa, trạng thái |
| `structure_edits.py` | Dùng fixture Word để chỉnh header, footer, lề section và thuộc tính list đã kích hoạt |
| `structure_packages.py` | Sửa part và relationship nội bộ. Kiểm tra XML note mở được và removal thumbnail không còn relationship |
| `structural_corpus.py` | So danh sách part thêm, xóa, đổi byte với kịch bản rồi lưu ground truth |
| `exact_baselines.py` | Đếm TP, FP, FN, TN từ các quan sát có nhãn và dự đoán thực tế. Xuất CSV và JSON |

Vector định dạng có cờ đổi giá trị và cờ đổi nguồn cho từng thuộc tính. Ví dụ nếu in đậm kế thừa chuyển sang in đậm đặt trực tiếp thì giá trị giữ nguyên, còn nguồn đã đổi. Với cỡ chữ, delta tính bằng cỡ sau trừ cỡ trước, đơn vị point. Khi chỉ thấy một phía, để `null` cho feature so sánh. Parser chịu trách nhiệm cung cấp các giá trị đã chuẩn hóa theo cùng cách, kể cả mã màu và tên alignment.

### Khảo sát định dạng và ý nghĩa

Bốn ca run formatting của Tuần 3 làm đổi bold, italic, RGB hoặc cỡ chữ. Các ca này giữ nguyên text và nằm trong đối chứng của baseline chuỗi. Việc sửa format được ghi nhận ở lớp trình bày. Khi một thuộc tính ảnh hưởng khả năng đọc hoặc độ nổi bật của một điều khoản, ví dụ màu chữ gần màu nền, cần rà ngữ cảnh thị giác trước khi kết luận về ảnh hưởng. Tuần 4 chỉ ghi nhận tính chất thay đổi và chưa chạy AI.

Metadata có thể đổi khi lưu tài liệu. Chính sách mặc định giữ thời điểm tạo/sửa, người sửa cuối và revision trong volatile để vẫn truy được khi review. Chỉ thời điểm có múi giờ được quy về UTC. Thời điểm thiếu múi giờ vẫn giữ nguyên giá trị và có trạng thái riêng. Core field chưa được phân loại được giữ trong `unclassified`.

Precision là TP chia cho TP cộng FP. Recall là TP chia cho TP cộng FN. Baseline text đo cờ thay đổi khi hai đoạn đã được ghép cặp; phạm vi đó dễ hơn xác định vị trí và phân loại từng event trong toàn DOCX. Baseline kiểm kê tên part không thấy thay đổi byte bên trong một part nếu danh sách tên không đổi, ví dụ sửa header hoặc đổi lề.

## Câu hỏi khi bảo vệ

- **Tại sao cần riêng vị trí story và section?** Cùng một số thứ tự paragraph có thể xuất hiện ở nhiều part. Part kèm story và section giúp tìm đúng nơi đã sửa.
- **Vì sao thêm list vào Original và Modified của ba ca numbering?** Nếu không có đoạn nào dùng định nghĩa list đã sửa, thay đổi XML chưa chứng minh đường dẫn numbering có tác dụng trên tài liệu.
- **Precision cao có chứng minh baseline cấu trúc đủ tốt?** Ở lần đo này, baseline nhận ra đúng ba ca thêm/xóa part và bỏ sót 17 ca khác. Recall của nó là 15%.
