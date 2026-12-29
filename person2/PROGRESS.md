# Tiến độ Người 2 — AI/Data

Nguồn kế hoạch của nhóm là `Ke_hoach_DatN_Document_Forensics_2_nguoi_08-10-2026_20-12-2026.docx`, mục 6. Các khoảng ngày dưới đây giữ nguyên theo kế hoạch. Chỉ mở tuần tiếp theo sau khi người dùng xác nhận.

Người 1 và Người 2 phát triển trên hai máy, chạy kiểm thử riêng, rồi gộp code. Các mốc tích hợp bên dưới được xác nhận bằng parser và hợp đồng chung khi hai phần được ghép.

| Tuần | Khoảng ngày | Kết quả cần đạt của Người 2 | Trạng thái |
|---|---|---|---|
| 01 | 08–11/10 | Đề xuất schema và chiến lược test, 5 DOCX fixture, generator text v0, benchmark và manifest | Xong phần độc lập, chờ chốt hợp đồng và kiểm tra parser spike |
| 02 | 12–18/10 | 20 template, text/table/image/formatting, feature manifest, kiểm tra parser trên fixtures, đóng băng schema v1 | Xong phần dataset, chờ parser và schema v1 |
| 03 | 19–25/10 | ChangeEvent v1, baseline đối sánh chuỗi, đa thay đổi, ground truth table/image, 50 cặp, nhãn ca khó | Xong phần Người 2, chờ kiểm tra exact diff chung |
| 04 | 26/10–01/11 | Feature formatting, cosmetic/semantic, metadata, 20 fixture cấu trúc, định vị, Evidence, baseline precision/recall | Xong phần Người 2, chờ nghiệm thu exact diff chung |
| 05 | 02–08/11 | Kiểm tra render 20 cặp, visual fixtures và tọa độ, upload/kết quả, bảng events, chọn trang song song, sửa lỗi E2E | Xong giao diện và QA độc lập, chờ endpoint và renderer thật |
| 06 | 09–15/11 | 500–1.000 thay đổi text, hướng dẫn nhãn impact, ca ngữ cảnh, split theo template, baseline/classifier, phân tích lỗi, semantic UI | Xong thực nghiệm và UI độc lập, chờ gộp Analyze API |
| 07 | 16–22/11 | Feature normal/tampered, trọng số có giải thích, đánh giá anomaly, schema evidence, Risk UI, phương pháp | Xong thực nghiệm và UI độc lập, chờ gộp Analyze API |
| 08 | 23–29/11 | Corpus fingerprint, schema cơ sở dữ liệu, timeline, đánh giá PDF/OCR nếu core DOCX ổn định, review kiến trúc | Xong fixture, SQLite và timeline độc lập. Chờ engine chung, PDF/OCR tạm hoãn |
| 09 | 30/11–06/12 | Manifest train/validation/test, metadata thực nghiệm, report UI, 10 golden cases, hardening, chạy ≥50 cặp và diễn tập | Xong phần độc lập, chờ pipeline Analyze và database nhóm |
| 10 | 07–13/12 | Test set, 100–200 cặp chỉnh thủ công nếu khả thi, benchmark semantic/anomaly, robustness, hiệu năng và release candidate | Có RC phần Người 2, chờ manual và nghiệm thu mã ghép |
| 11 | 14–20/12 | Cài đặt sạch, chốt thực nghiệm, viết báo cáo/phụ lục, kịch bản demo, bảo vệ thử, sao lưu và smoke test | Hồ sơ Người 2 đã đóng gói, chờ nghiệm thu và nộp hồ sơ nhóm |

## Tuần 01

- [x] **08/10 — Schema và test strategy.** Bản nháp JSON Schema qua kiểm thử hợp đồng, bao gồm ví dụ tiếng Việt và payload sai. Việc chốt schema cần Người 1 review.
- [x] **09/10 — Fixture DOCX.** Một bản gốc và bốn biến thể text, bảng, kiểu chữ và ảnh. Đã mở lại mọi package, kiểm tra phần thay đổi và so SHA-256 khi sinh lại.
- [x] **10/10 — Generator v0.** Nhận DOCX, nội dung sửa, phép toán và seed. Xuất cặp tài liệu cùng ground truth vị trí/ký tự trước–sau. Đã kiểm thử ba phép sửa, Unicode, tái lập và đầu vào không hợp lệ.
- [x] **11/10 — Benchmark, manifest, review.** Đã đo 30 lượt sinh cặp, lưu manifest và hoàn thành bốn tài liệu Tuần 1.
- [ ] **Mốc nhóm.** Khi gộp code, chốt schema và API với Người 1. Kiểm tra upload và parser spike bằng năm fixture.

[Review và kết quả thực tế](docs/week_01/WEEKLY_REVIEW.md)

## Tuần 02

- [x] **12/10 — 20 template và text.** Đã tạo 20 DOCX nguồn và 20 cặp text có nhãn bằng generator Tuần 1.
- [x] **13/10 — Bảng.** Đã tạo ba ca sửa ô, gồm một ô trong bảng lồng.
- [x] **14/10 — Ảnh.** Đã tạo ba ca thay PNG có SHA-256 và kích thước hiển thị trước/sau.
- [x] **15/10 — Format.** Đã tạo bốn ca đổi định dạng độc lập với chữ.
- [x] **16/10 — Feature manifest.** Có 12 feature ứng viên, nguồn, đơn vị, quy tắc giá trị thiếu và cột loại khỏi features.
- [x] **17/10 — Chuẩn bị kiểm tra parser.** Có 20 fixture, validator và hướng dẫn xác nhận đầu ra. Đã mở lại 20 nguồn bằng python-docx.
- [ ] **17/10 — Kiểm tra parser Người 1.** Báo cáo tích hợp ghi thiếu 20/20 đầu ra JSON. Cần parser hoặc đầu ra thực và JSON Schema chung.
- [x] **18/10 — Review local.** Đã chạy 15 test và hoàn thành tài liệu.
- [ ] **18/10 — Đóng băng schema v1.** Chờ hai bên duyệt schema sau khi kiểm tra parser thật.

[Review và kết quả Tuần 2](docs/week_02/WEEKLY_REVIEW.md)

## Tuần 03

- [x] **19/10 — ChangeEvent và baseline text.** Có đề xuất v1 và đối sánh chuỗi đầu vào đã căn cặp.
- [x] **20/10 — Đa thay đổi.** Bảy cặp có nhiều phép sửa text, có kiểm tra offset trước/sau.
- [x] **21/10 — Ground truth bảng.** Kiểm tra ô sửa, hàng thêm/xóa và địa chỉ ô.
- [x] **22/10 — Fixture ảnh.** Có ca đổi hash, kích thước hiển thị và mã relationship.
- [x] **23/10 — Hợp đồng hợp nhất.** Chuẩn bị bản đề xuất vị trí, nguồn bằng chứng và validator cho JSON ChangeEvent.
- [x] **24/10 — Corpus.** Tạo 50 cặp, lưu manifest và kiểm tra trùng lặp.
- [x] **25/10 — Ca khó và review.** Gắn nhãn 13 ca, chạy regression và hoàn tất tài liệu.
- [ ] **Mốc nhóm.** Chốt ChangeEvent v1 với Người 1. Chạy comparator DOCX và đối chiếu sự kiện text, bảng, ảnh với ground truth khi gộp code.

[Review và kết quả Tuần 3](docs/week_03/WEEKLY_REVIEW.md)

## Tuần 04

- [x] **26/10 — Vector định dạng.** Định nghĩa và kiểm thử sáu thuộc tính định dạng, hai style ID, nguồn quan sát và giá trị thiếu.
- [x] **27/10 — Cosmetic và semantic.** Đối chiếu bốn ca định dạng Tuần 3 với text không đổi và ghi tiêu chí review ngữ cảnh.
- [x] **28/10 — Chuẩn hóa metadata.** Chính sách stable/volatile, timestamp UTC và lưu lại giá trị gốc.
- [x] **29/10 — Fixture OOXML.** Sinh 20 cặp và xác minh package part giữ đúng thay đổi dự kiến.
- [x] **30/10 — Định vị.** Ghi part, story/section, numbering và relationship trong ground truth.
- [x] **31/10 — ChangeEvidence.** Hoàn thành schema đề xuất và kiểm tra bằng artifact thực tế.
- [x] **01/11 — Metrics và review.** Đo hai baseline độc lập, lưu JSON và CSV, chạy regression và hoàn thành tài liệu.
- [ ] **Mốc nhóm.** Kiểm tra comparator Người 1 trên corpus content, format và structure, duyệt ChangeEvidence và xác nhận đóng băng exact-diff core khi gộp code.

[Review và kết quả Tuần 4](docs/week_04/WEEKLY_REVIEW.md)

## Tuần 05

- [x] **02/11 — Render 20 cặp.** Đã mở và chụp ảnh trang của 40 DOCX bằng renderer QA trên trình duyệt.
- [x] **03/11 — Visual fixtures.** Sáu bộ mẫu với thay đổi và đối chứng đã biết, gồm cặp hai trang.
- [x] **04/11 — Tọa độ và Evidence.** Khung chuẩn hóa theo từng ảnh, schema phản hồi đề xuất và kiểm tra tham chiếu trang.
- [x] **05/11 — Upload và trang kết quả.** Có giao diện nhận hai file, client multipart và các trạng thái thao tác.
- [x] **06/11 — Summary và bảng thay đổi.** Đã nối giao diện với contract có nguồn dữ liệu rõ ràng, có tìm kiếm và lọc.
- [x] **07/11 — Presenter ảnh trang.** Song song, chuyển trang, nhảy đến vùng thay đổi và hiển thị ảnh sai khác nếu API cung cấp.
- [x] **08/11 — UX và smoke.** Đã kiểm tra trên Edge desktop và mobile, cùng ca kiểm thử transport thành công/lỗi.
- [ ] **Mốc nhóm.** Chạy 20 cặp với renderer của Người 1 và xác nhận luồng upload → analyze → visual diff trên cả hai phần code đã ghép.

[Review Tuần 5](docs/week_05/WEEKLY_REVIEW.md)

## Tuần 06

- [x] **09/11 — Dataset.** Tạo 600 cặp DOCX từ 300 kịch bản và Word ground truth.
- [x] **10/11 — Nhãn và baseline.** Có quy tắc LOW/MEDIUM/HIGH và ngưỡng cosine chọn bằng validation.
- [x] **11/11 — Ngữ cảnh.** Có hai cách trình bày và danh sách ca HIGH chỉ đổi vài ký tự.
- [x] **12/11 — Chia tập.** Chia theo template, 360 train, 120 validation và 120 test.
- [x] **13/11 — Thực nghiệm.** So hai mô hình, xuất dự đoán, confusion matrix và phân tích nhầm HIGH/LOW.
- [x] **14/11 — Semantic Impact Panel.** Panel đọc kết quả theo event hoặc hiển thị trạng thái fallback, có bộ mẫu chạy mô hình thật.
- [x] **15/11 — Chốt mô hình cục bộ.** Ghim encoder và tokenizer theo SHA-256, đóng gói classifier JSON và ghi giới hạn.
- [ ] **Mốc tích hợp.** Người 1 ghép ChangeEvent với câu/đoạn đã căn và thử luồng Analyze thật.

[Review Tuần 6](docs/week_06/WEEKLY_REVIEW.md)

## Tuần 07

- [x] **16/11 — Feature dataset.** Sinh 240 cặp theo 12 quy trình tổng hợp và kiểm tra chia tập theo template.
- [x] **17/11 — Risk theo quy tắc.** Đặt trọng số, ngưỡng và lý do trong config.
- [x] **18/11 — Anomaly.** Fit Isolation Forest trên train normal, hiệu chỉnh ngưỡng bằng validation normal.
- [x] **19/11 — Đo và phân tích lỗi.** Có dự đoán, confusion matrix, F1, ROC-AUC và danh sách lỗi.
- [x] **20/11 — Explainability.** Đề xuất RiskResult với điểm từng feature và ID event.
- [x] **21/11 — Dashboard.** Hiển thị điểm, severity, bằng chứng và kết quả anomaly thử nghiệm.
- [x] **22/11 — Chốt v1 cục bộ.** Risk chính là weighted rules. Isolation Forest được lưu để tái lập.
- [ ] **Mốc nhóm.** Ánh xạ ChangeEvent và thống kê tài liệu từ parser thật, gắn RiskResult vào Analyze API và chạy E2E.

[Review Tuần 7](docs/week_07/WEEKLY_REVIEW.md)

## Tuần 08

- [x] **23/11 — Fingerprint corpus.** Dựng 16 cặp và xác minh SHA-256 của các bản gốc/sửa. Có verifier cho hash thành phần.
- [x] **24/11 — SQLite.** Có schema documents, versions, changes, giao dịch append và kiểm tra phiên bản cha.
- [x] **25/11 — Timeline.** Hiển thị lịch sử xuất từ SQLite, SHA-256 tệp và các hash thành phần khi engine cung cấp.
- [ ] **26–27/11 — PDF text và OCR spike.** Hạng mục có điều kiện, hoãn vì DOCX core chưa nghiệm thu trên mã ghép.
- [x] **28/11 — Quyết định PDF/OCR.** No-go tại checkpoint hiện tại. Chưa có số đo accuracy/runtime PDF hoặc OCR.
- [x] **29/11 — Review kiến trúc.** Ghi ranh giới ownership, hợp đồng, test và phần chờ tích hợp.
- [ ] **Mốc nhóm.** Đưa đầu ra fingerprint engine Người 1 vào verifier và nối lịch sử phiên bản vào backend chung.

[Review Tuần 8](docs/week_08/WEEKLY_REVIEW.md)

## Tuần 09

- [x] **30/11** Phát hành sáu manifest train/validation/test cho 600 mẫu Semantic và 240 mẫu Anomaly.
- [x] **01/12** Có schema ExperimentRecord và hai bản ghi từ kết quả thực nghiệm đã chạy.
- [x] **02/12** Có báo cáo trên giao diện, tải JSON, in và điều hướng đến vùng bằng chứng.
- [x] **03/12** Chốt 10 golden cases DOCX có ground truth.
- [x] **04/12** Thêm kiểm tra tên tệp, part trong package, kích thước và dọn thư mục tạm.
- [x] **05/12** Chạy 70 cặp cục bộ. Chuẩn bị runner gửi cùng các cặp sang Analyze API khi ghép.
- [x] **06/12** Diễn tập bộ mẫu trên Edge và xuất ảnh trình bày.
- [ ] **Mốc nhóm.** Kiểm thử 70 cặp qua Analyze, ghép lưu job và thực nghiệm, nghiệm thu pipeline đến báo cáo và database chung trong môi trường sạch.

[Review Tuần 9](docs/week_09/WEEKLY_REVIEW.md)

## Tuần 10

- [x] **07/12** Giữ nguyên test split và chuẩn bị quy trình tiếp nhận cặp manual. Hiện có 0 cặp qua audit.
- [x] **08/12** Chạy lại cosine threshold và logistic classifier trên 120 mẫu Semantic held-out.
- [x] **09/12** Đo weighted rules và Isolation Forest trên 48 mẫu Anomaly tổng hợp. Manual được ghi riêng là chưa có kết quả.
- [x] **10/12** Chuẩn bị 22 cặp robustness, xác minh SHA-256 và nội dung/ground truth theo từng nhóm.
- [x] **11/12** Đo thời gian, bộ nhớ và batch size cho Semantic, Rule Risk và Isolation Forest. Giữ batch 24 và weighted rules làm luồng chính.
- [x] **12/12** Tạo RC `1.0.0-rc.1` độc lập, khóa bộ phụ thuộc Windows và hash file bàn giao.
- [x] **13/12** Diễn tập độc lập, kiểm tra fixture, báo cáo, test và cài frontend trong môi trường sạch.
- [ ] **Mốc nhóm.** Chạy comparator/renderer với backend thật, hoàn tất job và SQLite chung, sau đó xác nhận clean demo và freeze toàn hệ thống.

[Review Tuần 10](docs/week_10/WEEKLY_REVIEW.md)

## Tuần 11

- [x] **14/12** Kiểm tra bản RC giải nén, xác minh hash nguồn và chạy test với Python portable cùng frontend cài mới từ cache npm.
- [x] **15/12** Khóa số liệu từ CSV dự đoán và manifest test, tạo bảng và hình báo cáo.
- [x] **16/12** Bàn giao nội dung Methods/System/Experiments cho Người 2 bằng DOCX, PDF và Markdown.
- [x] **17/12** Hoàn thành phụ lục API, dataset và prompt quy trình.
- [x] **18/12** Có poster, bốn ảnh, lời dẫn và clip demo có phụ đề trên fixture.
- [x] **19/12** Có đề cương bảo vệ sáu slide và bộ câu hỏi, đã diễn tập luồng demo độc lập.
- [x] **20/12** Đóng archive Người 2, xác minh SHA-256 và tạo bản sao cục bộ.
- [ ] **Mốc nhóm.** Nghiệm thu backend đã ghép, bổ sung phần Người 1, diễn tập hai người và nộp hồ sơ nhóm.

[Review Tuần 11](docs/week_11/WEEKLY_REVIEW.md)

## Rà soát sau Tuần 11

- [x] Đối chiếu SHA-256 của phản hồi Analyze với tệp đã upload. Có kiểm thử hồi quy cho ca khớp, ca không khớp và phản hồi thiếu hash theo schema hiện tại.
- [ ] Còn chờ nghiệm thu nhóm trên backend, renderer và fingerprint thật.

[Kết quả rà soát](docs/FINAL_AUDIT.md)

## Chuẩn bị demo và gộp mã

- [x] Demo nhận hai DOCX và chỉ mở kết quả khi SHA-256 khớp cặp mẫu theo đúng thứ tự.
- [x] Có hàm nối Semantic, Risk và lịch sử SQLite vào payload Analyze mà không sửa schema đã đề xuất.
- [x] Có công cụ thu phản hồi của comparator/renderer và tính Precision, Recall, F1, IoU khi có đủ bằng chứng.
- [ ] Kết quả trên backend Người 1, hash thành phần và dữ liệu manual cần cung cấp sau khi ghép.

[Hướng dẫn demo và nghiệm thu](docs/PREMERGE_DEMO.md)
