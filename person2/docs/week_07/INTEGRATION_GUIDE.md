# Tích hợp RiskResult

Người 2 bàn giao bộ quy tắc, pipeline feature, artifact anomaly tham chiếu và panel React. Người 1 cung cấp danh sách ChangeEvent thật và số đoạn thân tài liệu gốc. [Schema RiskResult v1](../../contracts/proposals/risk_result.v1.schema.json)

```python
from document_forensics_data.dataset_io import read_json
from document_forensics_data.risk_scoring import RuleRiskScorer
from document_forensics_data.risk_service import RiskService

service = RiskService(RuleRiskScorer(read_json(policy_path)))
analyze_response["risk"] = service.assess(change_events, original_body_paragraph_count)
```

Event cần `event_id` hoặc `id`, loại `change_type` hoặc `type` và text trước/sau khi hỗ trợ. ID trong `contributions[].event_ids` phải trùng ID được trả ở `changes[]` để panel điều hướng. Điểm lấy từ backend. Khi thiếu thống kê hoặc toàn bộ event ngoài phạm vi, trả trạng thái unavailable. Với thông tin một phần, điểm quy tắc ghi số sự kiện thiếu hỗ trợ và tắt novelty scoring cho cặp đó.

Ví dụ kết quả cho ChangeEvent trống trên một cặp đã so sánh:

```json
{
  "status": "scored",
  "score": 0,
  "severity": "LOW",
  "policy_version": "1.0.0",
  "method": "weighted_rules",
  "unsupported_event_count": 0,
  "contributions": [],
  "anomaly": {"status": "unavailable", "reason": "not_enabled"}
}
```

Isolation Forest chỉ được bật khi muốn xem kết quả thử nghiệm. Tài liệu tích hợp dùng RiskService mặc định với weighted rules. Khi bật artifact, phần anomaly có marker `experimental` và giữ ngưỡng riêng.

Khi gộp code, dùng bài thử không đổi, sửa số/ảnh và event ngoài phạm vi. Xác nhận thống kê đoạn đúng, kiểm tra lại ID, điểm và fallback, rồi chạy Analyze thật từ giao diện. [Chạy thử trên Windows](RUN_GUIDE.md)
