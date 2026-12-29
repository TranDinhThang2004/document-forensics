# Tích hợp Tuần 1

Schema `0.1.0` trong [contracts](../../contracts/) là đề xuất để Người 1 review. Checkpoint nhóm của Tuần 1 yêu cầu schema v1 cùng parser spike. Kế hoạch đặt mốc đóng băng schema v1 vào cuối Tuần 2. Hai file trong [examples](../../contracts/examples/) minh họa payload JSON ở ranh giới parser → exact diff → AI. Tuần 1 dùng fixture ở mức file và JSON.

| Thành phần | Đề xuất Tuần 1 | Nội dung cần thống nhất |
|---|---|---|
| NormalizedDocument | `blocks` theo thứ tự thân tài liệu, paragraph chứa runs, bảng lưu danh sách hàng/cell | Quy tắc ID duy nhất trong mỗi phiên bản, bảng gộp/lồng, ảnh, styles, phần header/footer |
| ChangeEvent | `source=exact_diff`, vị trí trước/sau có ID đoạn và offsets | Quy tắc match ID xuyên phiên bản, biểu diễn block mới/xóa, đơn vị offset, loại event khác text |
| Evidence | Artifact thử nghiệm đứng cạnh ground truth | ID tham chiếu, loại nguồn, tọa độ trang, sự khác nhau giữa đo trực tiếp và suy luận |
| SemanticResult / RiskResult | AI nhận ChangeEvent sau khi hợp đồng được duyệt | Cấu trúc output, ngữ cảnh đoạn, thiếu model/chứng cứ, versioning và provenance |
| API / UI | Hợp đồng HTTP sẽ dựa trên repo chung khi có | Framework frontend, định dạng upload, version API, mã lỗi và quyền sở hữu thay đổi |

Đề xuất cho offset là khoảng nửa mở `[start, end)` theo Unicode code point. Nội dung đoạn được ghép từ runs theo thứ tự. JSON Schema kiểm tra hình dạng payload. Kiểm thử hợp đồng kiểm tra thêm cách cắt text. Adapter tích hợp sẽ cần kiểm tra bounds, ID tham chiếu và khoảng trống khi thêm/xóa.

Ví dụ ở ranh giới module là [NormalizedDocument làm đầu vào](../../contracts/examples/normalized_document.json) và [ChangeEvent do exact diff trả về](../../contracts/examples/change_event.json) cho phép sửa “15” thành “30”. Khi tích hợp, exact diff nhận hai NormalizedDocument và Semantic AI nhận ChangeEvent cùng ngữ cảnh đoạn được ánh xạ bằng ID. Lệnh kiểm thử hợp đồng nằm trong [hướng dẫn chạy](RUN_GUIDE.md). Python, python-docx và các dependency kiểm thử được ghim trong hai file requirements.

Hai người phát triển và kiểm thử trên hai máy rồi đưa mã lên feature branch để review khi gộp. Với checkpoint Tuần 1, Người 1 gửi một NormalizedDocument từ parser spike và hai bên đối chiếu trên bộ năm DOCX. Hai bên chốt schema, quy ước ID, offset Unicode và phạm vi API. Mẫu ChangeEvent thực tế được đối chiếu khi có đầu ra exact diff ở Tuần 3.

Artifact bàn giao gồm `contracts/`, `document_forensics_data/`, `configs/`, `tests/`, `data/week_01/` và `docs/week_01/`. Giữ đường dẫn tương đối để code và test tìm được fixture. [Bàn giao và xác nhận trên hai máy](../week_02/INTEGRATION_GUIDE.md#bàn-giao-giữa-hai-máy)
