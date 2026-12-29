# Giải thích code Tuần 9

```mermaid
flowchart LR
    W6[Corpus Semantic] --> Release[Kiểm tra và xuất manifest]
    W7[Corpus Anomaly] --> Release
    Metrics[Kết quả thực nghiệm đã chạy] --> Record[Bản ghi thực nghiệm]
    Release --> Record
    Pair[Cặp DOCX và ground truth] --> Regression[Kiểm tra 70 cặp và chốt 10 ca]
    Parsed[Kết quả Analyze hoặc bộ mẫu] --> Report[Báo cáo React]
    Report --> Export[JSON hoặc cửa sổ in]
```

## Corpus và thực nghiệm

- `week09_release.py` dùng loader Semantics và Anomaly sẵn có. Sau đó kiểm tra DOCX, hash trong ground truth và tập sở hữu từng hash. `freeze_splits` đi qua từng mẫu và ghi một manifest cho mỗi tác vụ và tập. Nhãn LOW/MEDIUM/HIGH của Semantic mô tả tác động. Nhãn normal/tampered của Anomaly mô tả kịch bản uỷ quyền tổng hợp.
- `experiment_record` đọc metrics của một lần chạy đã lưu, kiểm tra hash tập, số mẫu, template test và hash cấu hình, rồi ghi bản ghi phù hợp schema. Hash model ghi nhận tệp được bàn giao cùng số liệu. Seed, ngưỡng và tham số gốc vẫn nằm trong bộ nguồn và cấu hình. Chức năng này không chạy lại mô hình.
- `week09_regression.py` xác minh đường dẫn, SHA-256 và khả năng mở hai DOCX cho từng cặp. Với Tuần 3, suite kiểm tra loại và số sự kiện theo ground truth. Với Tuần 4, suite so byte delta theo từng part OPC. `week_09_golden_cases.json` dùng các ca có chủ đích để cố định kỳ vọng.

## Báo cáo và upload

- `report-panel.jsx` lấy kết quả từ `parseAnalysis` và các sidecar fixture đã kiểm tra. Những chỗ chưa có điểm hoặc vùng bằng chứng có trạng thái tương ứng. Nút xem vùng dùng lại điều hướng ChangeEvent đến ảnh trang.
- `report.js` chuyển cùng kết quả sang JSON có tài liệu, changes, regions, hash ảnh, risk và provenance. Hình học vùng dùng toạ độ chuẩn hoá theo mỗi trang. Hai lần xuất từ cùng kết quả cho nội dung JSON giống nhau. URL ảnh dùng trong phiên giao diện được bỏ khỏi JSON.
- `upload_inputs.py` dùng `UploadInput` và `stage_docx_pair` để ghi luồng vào thư mục tạm với hai tên nội bộ cố định. Chữ ký `with` giữ cặp tệp trong lúc xử lý và dọn khi ra khỏi khối, kể cả khi comparator báo lỗi. File nén và mức nở của DOCX được giới hạn ở tầng kiểm tra package hiện có.

## Câu hỏi bảo vệ

- **Vì sao chia tập theo template?** Vì các biến thể có cùng bố cục và ngữ cảnh. Chia ngẫu nhiên theo dòng có thể để biến thể của cùng template lọt vào nhiều tập và làm số đo cao hơn khi gặp tài liệu mới.
- **Golden case có đo chất lượng engine được chưa?** Mỗi ca chốt đối chiếu trên tài liệu có đáp án. Tuần 9 đã xác minh đầu vào và ground truth. Cần so với ChangeEvent thực tế từ backend để đo sai sót engine.
- **Tại sao SHA-256 và Risk Score cùng xuất hiện?** SHA-256 định danh byte của tệp. Risk Score tổng hợp tín hiệu theo chính sách đã cấu hình và giúp chọn ca cần xem.
- **JSON có render lại ảnh không?** JSON lưu hash, kích thước và tọa độ bằng chứng. Muốn mở ảnh ngoài phiên làm việc cần tệp snapshot tương ứng từ backend.
