# Tích hợp Semantic Impact

Người 2 bàn giao engine cục bộ, classifier JSON, panel React và [SemanticResult v1 đề xuất](../../contracts/proposals/semantic_result.v1.schema.json). Exact diff và endpoint Analyze thuộc Người 1. Hai người thống nhất cách ghép câu/đoạn trước khi chạy trên backend chung.

### Mã tích hợp

```python
from document_forensics_data.semantic_features import SemanticInput
from document_forensics_data.semantic_service import SemanticImpactService

service = SemanticImpactService.load(config_path, model_dir, classifier_path, device="auto")
context = SemanticInput(
    before=original_clause,
    after=modified_clause,
    before_paragraph=original_paragraph,
    after_paragraph=modified_paragraph,
    context=unchanged_neighbor,
)
predictions = service.score(change_events, {event_id: context})
for event, semantic in zip(response_changes, predictions, strict=True):
    event["semantic"] = semantic
```

Load service một lần khi backend khởi động. Truyền list event cùng thứ tự với list đưa ra API. Mỗi event có `event_id` hoặc `id` ổn định, và `change_type` hoặc `type`. Câu trước/sau chứa thay đổi, đoạn trước/sau đến từ parser, và hàng xóm bất biến là tùy chọn. Lớp semantic nhận các chuỗi do caller cung cấp để tránh tự suy đoán vị trí từ mẩu text ngắn.

Ví dụ trường `semantic` từ preview chạy mô hình thật trên cặp thay thời hạn của bộ mẫu Tuần 5.

```json
{
  "status": "scored",
  "label": "HIGH",
  "method": "context_logistic",
  "model_version": "1.0.0",
  "similarity": 0.6486098766326904,
  "context_similarity": 0.6486098766326904
}
```

Backend có thể trả `unavailable` với lý do thiếu ngữ cảnh, thiếu model hoặc lỗi inference. Thay đổi hình ảnh, bảng và định dạng có `not_applicable`. Panel tiếp tục hiển thị exact diff và ảnh. Trường ngữ nghĩa là tùy chọn nên phía API có thể tích hợp dần.

Khi ghép hai máy, dùng cùng [classifier JSON](../../data/week_06/classifier.json) và [model config](../../configs/week_06_model.json). Đối chiếu ID event, chuỗi trước/sau và phạm vi Unicode, chạy ca đã biết và thử vô hiệu cache để xác nhận fallback. [Hướng dẫn chạy](RUN_GUIDE.md)
