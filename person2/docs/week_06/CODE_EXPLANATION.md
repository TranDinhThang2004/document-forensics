# Giải thích code Tuần 6

```mermaid
flowchart LR
    A[Template và kịch bản có nhãn] --> B[600 cặp DOCX và ground truth]
    B --> C[Chia theo template]
    C --> D[MiniLM tạo embedding]
    D --> E[Ngưỡng cosine và logistic regression]
    E --> F[Chấm tập test và xuất báo cáo]
    E --> G[Classifier JSON]
    H[ChangeEvent và ngữ cảnh] --> I[SemanticImpactService]
    G --> I
    I --> J[Panel React]
```

| File | Vai trò |
|---|---|
| `semantic_dataset.py` | Sinh hai cách trình bày cho mỗi kịch bản, tạo DOCX, mở lại để đối chiếu và ghi span Unicode |
| `semantic_embeddings.py` | Xác minh cache theo SHA-256, token hóa, batch, chạy ONNX và mean pooling |
| `semantic_features.py` | Tạo cosine câu/có ngữ cảnh và bốn tín hiệu từ vựng |
| `semantic_experiment.py` | Kiểm tra trùng giữa các tập, hiệu chỉnh ngưỡng, huấn luyện logistic regression và lưu kết quả thật |
| `semantic_service.py` | Chấm theo ChangeEvent với context tương ứng. Có trạng thái khi thiếu mô hình hoặc câu/đoạn |
| `week06.py` | Cung cấp CLI dataset, cache, experiment và preview |
| `frontend/src/analysis.js`, `results.jsx` | Validate SemanticResult tùy chọn và hiển thị tác động của event đang chọn |

MiniLM sinh một vector cho mỗi token. Mean pooling tính trung bình vector của token mà attention mask bằng 1. Sau chuẩn hóa L2, tích vô hướng của hai vector là cosine. MiniLM đa ngôn ngữ được chọn vì có tiếng Việt và tiếng Anh, 384 chiều, bản ONNX lượng tử hóa có thể chạy tại máy. Code tái tạo mean pooling ngoài graph theo hướng dẫn của Sentence Transformers. [Model card](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2) · [Hướng dẫn pooling ONNX](https://sbert.net/docs/sentence_transformer/usage/efficiency.html)

Baseline dùng hai ngưỡng cosine của câu. Điểm thấp vào HIGH, điểm giữa vào MEDIUM và điểm cao vào LOW. Chọn ngưỡng từ các quantile trên validation theo macro F1. Classifier dùng cosine câu, cosine đoạn với ngữ cảnh, khoảng cách Jaccard token, thay đổi độ dài, dấu hiệu số và dấu hiệu phủ định. Feature scaler và hệ số được fit trên train. Chọn regularization bằng validation. Tập test chỉ dùng sau khi chọn tham số.

Mô hình phát hành dưới dạng JSON gồm thứ tự feature, lớp, scaler, hệ số và intercept. Dự đoán lấy lớp có logit lớn nhất sau chuẩn hóa vector đầu vào. Giá trị cosine chỉ mô tả độ gần giữa hai biểu diễn. Trình phân tích exact diff vẫn cung cấp bằng chứng thay đổi kỹ thuật.

## Câu hỏi khi bảo vệ

- **Vì sao chia theo template?** Các phiên bản cùng mẫu có nhiều câu trùng. Gộp template vào một tập làm kết quả phản ánh khả năng chuyển sang mẫu chưa thấy tốt hơn chia từng dòng.
- **Vì sao HIGH có thể gần nghĩa theo cosine?** Thay một chữ số hoặc bỏ một từ phủ định thường giữ phần lớn câu nhưng đổi điều khoản có tác động. Bộ test cho thấy cả hai hướng nhầm.
- **Kết quả nào cần ưu tiên khi báo cáo?** Báo macro F1 cùng recall từng lớp và số nhầm HIGH → LOW. Trong Tuần 6, F1 tổng tăng nhưng lỗi đó cũng tăng.
