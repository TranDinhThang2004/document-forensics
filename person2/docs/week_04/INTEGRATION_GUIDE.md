# Tích hợp Tuần 4

Người 2 bàn giao 20 fixture, chính sách định dạng/metadata, công cụ đo và [ChangeEvidence đề xuất](../../contracts/proposals/change_evidence.schema.json). Người 1 bàn giao exact diff chạy trên DOCX và JSON thực tế từ máy của mình. Khi ghép, hai bên dùng cùng manifest để định danh file và đối chiếu kết quả.

| Thành phần | Đầu vào và đầu ra |
|---|---|
| Formatting | Hai bộ quan sát cùng thuộc tính, có giá trị và nguồn direct/inherited. Kết quả là vector thay đổi và delta point |
| Metadata | Dictionary core properties theo tên key camel-case đã được ánh xạ sang tên trong policy, kèm giá trị raw. Đầu ra giữ stable/volatile/unclassified |
| ChangeEvidence | Một ChangeEvent phát hiện cùng vị trí và bằng chứng. Object Evidence ghi ID event, hai hash file, nguồn, vị trí, giá trị trước/sau |
| Corpus | Cặp DOCX và ground truth theo [manifest cấu trúc](../../data/week_04/dataset_manifest.json). Chỉ số story/section/paragraph và level bắt đầu từ 0 |

Ví dụ bên exact diff xác nhận lề trên của section đầu tiên thay đổi. Từ ChangeEvent đã có, xuất Evidence với `source: exact_diff`, `change_event_id` trỏ tới event, `observation_type: section_margin_edit`, `location: {kind: section, part: word/document.xml, section_index: 0, field: top_margin}`, `unit: twip` và hai giá trị đo được. Hai SHA-256 lấy từ Original và Modified. Bản ghi fixture tương ứng dùng `source: fixture_verification`. [Lệnh xác thực Evidence](RUN_GUIDE.md)

Vị trí package part và relationship nằm ở namespace riêng với story. Với relationship đổi ID, giá trị before/after lưu riêng ID và part đích để hai bên có thể thống nhất trường hợp chỉ đổi mã. Evidence ghi điều quan sát được. Nếu bản ghi cần diễn giải nội dung hay đánh giá risk, lưu kết luận đó ở lớp phân tích và tham chiếu `evidence_id`.

Sau khi ghép code, chạy comparator trên fixture text/table/image Tuần 3 và 20 fixture cấu trúc Tuần 4, đối chiếu với ground truth về loại, vị trí và giá trị. Kiểm tra riêng bốn ca format và chính sách metadata trước khi chốt convention. Lưu báo cáo comparator riêng với kết quả baseline hiện có, rồi review schema/parser trên feature branch trước khi đóng băng core.
