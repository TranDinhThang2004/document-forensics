# Phương pháp, hệ thống và thực nghiệm AI/Data

AI-Assisted Document Forensics and Integrity Verification for Office Documents

Bản nội dung Người 2 để ghép vào báo cáo tốt nghiệp

## 1. Bài toán và phạm vi

Hệ thống hỗ trợ so sánh hai phiên bản DOCX, đọc sự kiện thay đổi kèm bằng chứng và ưu tiên ca cần rà soát. Một thay đổi có ý nghĩa nghiệp vụ có thể đã được phê duyệt. Ngược lại, khác biệt SHA-256 chỉ xác nhận byte của hai tệp khác nhau. Đồ án lưu ba lớp thông tin riêng gồm thay đổi quan sát được, tác động ngữ nghĩa LOW/MEDIUM/HIGH và điểm rà soát theo chính sách.

Phần Người 2 xây dựng bộ dữ liệu, Semantic Impact, Risk, đánh giá anomaly, giao diện và kiểm thử hợp đồng tích hợp. Phần Người 1 cung cấp parser, comparator, bộ tạo visual diff, engine fingerprint và điều phối backend. Đánh giá đầu vào giới hạn ở DOCX. Chức năng in PDF là đầu ra của báo cáo trên trình duyệt.

## 2. Dữ liệu và thiết kế thí nghiệm

Nhóm xây dựng 20 template DOCX tiếng Việt và tiếng Anh theo ngữ cảnh hợp đồng, hóa đơn, báo cáo, thông báo, hồ sơ học tập và biểu mẫu. Mỗi cặp kiểm thử có Original, Modified và ground truth lưu loại sự kiện, vị trí, nội dung hoặc thuộc tính trước/sau, nguồn và SHA-256. Dữ liệu dùng trong các lần chạy hiện tại là tài liệu tạo có chủ đích cho đồ án.

| Tác vụ | Train | Validation | Test | Tổng |
|---|---:|---:|---:|---:|
| Semantic Impact | 360 | 120 | 120 | 600 |
| Anomaly/Risk | 144 | 48 | 48 | 240 |

Hai tác vụ giữ chung cách chia template 12/4/4. Bộ Semantic có 300 ý định, mỗi ý định có cách trình bày độc lập và cách trình bày trong đoạn. Hai biến thể cùng ở một split. Tập Semantic test có 40 mẫu mỗi lớp. Bộ Anomaly có 12 quy trình tổng hợp, trong đó nhãn normal và tampered biểu thị bối cảnh ủy quyền. Tập Anomaly test có 24 mẫu mỗi lớp. SHA-256 và template ID được so với manifest Tuần 9 trước khi chạy đánh giá cuối.

LOW dùng cho chỉnh sửa giữ nguyên nghĩa nghiệp vụ. MEDIUM dùng khi thay đổi tác động có giới hạn hoặc tùy quy trình. HIGH dành cho thay đổi nghĩa có ảnh hưởng lớn như thời hạn, nghĩa vụ, số tiền hoặc điều kiện phủ định. Quy tắc nhãn xét cả ngữ cảnh của tài liệu và lý do gán nhãn. Bộ đối chứng, các ca chỉnh nhẹ, ca phối hợp nhiều thay đổi và nhiễu DOCX được dùng cho kiểm thử hồi quy. Bộ manual được chuẩn bị quy trình tiếp nhận, hiện có 0 cặp được người dùng chỉnh và thẩm định.

## 3. Phương pháp

### 3.1. Semantic Impact

Adapter nhận sự kiện chữ và cung cấp câu hoặc mệnh đề trước/sau, đoạn đã căn và ngữ cảnh liền kề nếu có. Bộ mã hóa paraphrase-multilingual-MiniLM-L12-v2 chạy bằng ONNX trên CPU, dùng mean pooling có attention mask và chuẩn hóa L2. Các vector chuẩn hóa được đối chiếu bằng tích vô hướng để tính cosine similarity. Model revision, tokenizer, artifact ONNX và max token được khóa theo cấu hình. [Sentence-BERT](https://aclanthology.org/D19-1410/) · [Model card MiniLM đa ngôn ngữ](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2)

Baseline chọn hai ngưỡng cosine bằng tập validation. Phương án có ngữ cảnh sử dụng logistic regression đa lớp trên sáu đặc trưng gồm cosine câu, cosine ngữ cảnh, khoảng cách tập token, chênh lệch độ dài, cờ đổi số và cờ đổi phủ định. Chuẩn hóa đặc trưng được fit trên train. Hệ số regularization chọn theo Macro F1 trên validation, sau đó đánh giá một lần trên membership test đã khóa. Khi backend thiếu ngữ cảnh hoặc model không sẵn sàng, dịch vụ trả trạng thái tương ứng để giao diện vẫn hiển thị sự kiện chính xác.

### 3.2. Risk và Anomaly

Risk Service dùng nhóm sự kiện chữ, số hoặc phủ định, bảng, format, cấu trúc, media, layout và mật độ thay đổi. Cấu hình xác định trọng số và mức bão hòa từng đặc trưng. Điểm tổng được giới hạn theo thang 0–100 và đi kèm lý do, giá trị quan sát, điểm đóng góp và ID của sự kiện liên quan. Các mức điểm giúp ưu tiên thao tác rà soát.

Nhánh thử nghiệm Isolation Forest học từ các mẫu normal của train. Ngưỡng được chọn dựa trên validation normal. Điểm bất thường đo độ khác biệt theo vector đặc trưng so với nhóm tham chiếu, vì vậy cần kiểm tra riêng trên dữ liệu ngoài tập tổng hợp trước khi dùng để cảnh báo thực tế. [Bài báo Isolation Forest](https://doi.org/10.1109/ICDM.2008.17)

## 4. Kiến trúc và giao diện

Luồng thiết kế là hai DOCX → kiểm tra đầu vào → parser và comparator → ChangeEvent và vùng bằng chứng → Semantic/Risk → Analyze response → giao diện và báo cáo. Phần frontend React/Vite dùng cùng sự kiện để hiển thị bảng, nhảy đến vùng được xác định, đọc kết quả Semantic/Risk và mở timeline. Điểm, đặc trưng và mô hình được xử lý ở dịch vụ Python. Các mẫu giao diện kết hợp vùng bằng chứng đã kết xuất, dự đoán model đã chạy và lịch sử mẫu xuất từ SQLite.

Mỗi phiên bản có thể lưu SHA-256 của tệp, hash thành phần nếu engine cung cấp và liên kết tới bản cha. SQLite cục bộ lưu phiên bản và ChangeEvent trong cùng giao dịch. JSON báo cáo lưu ID phiên phân tích, tệp, sự kiện, tọa độ bằng chứng, SHA-256 ảnh nếu có, Risk và Provenance. Ảnh snapshot và lần chạy upload → Analyze → báo cáo lưu trong SQLite nhóm thuộc mốc tích hợp.

## 5. Kết quả trên tập tổng hợp đã khóa

| Phương pháp | Mẫu test | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Cosine threshold (macro) | 120 | 0.523 | 0.483 | 0.495 | — |
| Contextual logistic (macro) | 120 | 0.670 | 0.675 | 0.669 | — |
| Weighted risk rules | 48 | 0.600 | 0.500 | 0.545 | 0.717 |
| Isolation Forest | 48 | 0.000 | 0.000 | 0.000 | 0.503 |

Macro F1 tính trung bình đều giữa các lớp. Precision, Recall và F1 của Anomaly/Risk dùng lớp dương tampered theo ground truth kịch bản. Ma trận nhầm lẫn và chỉ số trong bảng đã được tính lại từ CSV dự đoán theo ID của các mẫu test. Contextual logistic đo được Macro F1 tăng khoảng 0.175 điểm tuyệt đối so với baseline. Mô hình nhận đúng 20/40 ca HIGH và gán 9 ca HIGH thành LOW. Cỡ mẫu còn hạn chế cho suy luận ngoài phân bố tổng hợp.

Weighted risk rules phát hiện 12/24 ca tampered, đồng thời cảnh báo 8/24 ca normal. Isolation Forest bỏ sót 24/24 ca tampered tại ngưỡng đã khóa và cảnh báo 4/24 ca normal. Điểm theo quy tắc được giữ làm điểm rà soát chính. Anomaly được báo là kết quả thử nghiệm.

## 6. Hiệu năng và các phép thử còn mở

Trên Windows x64 và CPU, batch 24 xử lý 120 sự kiện Semantic trong trung vị 1.119 giây sau warm-up, peak working set khoảng 529.6 MiB. Ở cấu hình batch 1 và 48, lần lượt 2 và 1 nhãn đổi so với batch 24. Trên 48 ca Risk, rules-only mất khoảng 0.0013 giây, rules kèm Isolation Forest theo từng ca mất khoảng 0.574 giây. Số liệu là profiling dịch vụ cục bộ, dùng trung vị ba lượt.

Đã kiểm tra cục bộ 70 cặp từ corpus exact/structural và 22 cặp robustness. Các phép đo Precision/Recall/F1 của exact diff, IoU vùng thay đổi và latency toàn pipeline cần đầu ra thật của comparator, renderer và backend đã ghép. Để đánh giá dữ liệu manual, cần người chỉnh, người soát ground truth độc lập và đối chiếu trên tập riêng. Dữ liệu và trọng số của tập tổng hợp được giữ nguyên trong khi chờ các lần chạy này.
