# Review Tuần 4

| Ngày | Nhiệm vụ Người 2 | Kết quả |
|---|---|---|
| 26/10 | Vector định dạng | Sáu thuộc tính định dạng, hai style ID, nguồn quan sát và giá trị thiếu |
| 27/10 | Thẩm định cosmetic và semantic | Đối chiếu bốn ca định dạng Tuần 3, ghi tiêu chí rà ngữ cảnh |
| 28/10 | Metadata normalization | Bộ quy tắc stable/volatile, UTC cho timestamp có timezone, giữ raw |
| 29/10 | Structural fixtures | 20 cặp OOXML đã mở lại và xác minh package delta |
| 30/10 | Định vị | Story, section, numbering, part và relationship trong ground truth |
| 31/10 | Change Evidence | Đề xuất schema, kiểm tra bằng 20 Evidence thực tế |
| 01/11 | Metrics và regression | Hai baseline chạy trên corpus, lưu JSON và CSV theo quan sát |

## Số đo thực tế

**27/27 test pass**, gồm 22 regression và 5 test mới. Ruff lint, kiểm tra format và `pip check` đều pass. Đã chạy thực tế CLI tạo fixture, validator, baseline, vector định dạng và chính sách metadata.

| Baseline | Đơn vị đo | TP / FP / FN / TN | Precision | Recall | F1 |
|---|---|---:|---:|---:|---:|
| Exact string | 288 đoạn body đã ghép cặp, từ 50 cặp Tuần 3 | 30 / 0 / 0 / 258 | 100% | 100% | 100% |
| Khác tập tên part | 20 cặp cấu trúc và 4 đối chứng giống byte | 3 / 0 / 17 / 4 | 100% | 15% | 26,09% |

Bộ đo cấu trúc phát hiện hai ca thêm part và một ca xóa part. Mười bảy ca còn lại giữ nguyên danh sách tên part. Baseline text có đoạn đã ghép cặp và chỉ đo cờ thay đổi chữ. Cả hai phép đo dùng fixture tổng hợp. Chỉ số của comparator Người 1 vẫn cần lần chạy tích hợp. [Số liệu JSON](baseline_metrics.json) · [CSV text](body_paragraph_text.csv) · [CSV structure](structural_pair_membership.csv)

## Review phạm vi

- **Code và dữ liệu.** 20 cặp đều có SHA-256, Evidence và vị trí. Các regression test kiểm tra text thân tài liệu giữ nguyên, delta package khớp và ba ca numbering có list hoạt động trên cả hai phía.
- **Bảo mật và định dạng file.** Fixture dùng nguồn nội bộ có hash, XML relationship nội bộ, giữ nguyên part ngoài phạm vi kiểm thử và xuất dữ liệu theo thư mục mới. Các thao tác chỉ dùng cho corpus kiểm thử.
- **Tích hợp và UI.** Schema Evidence là đề xuất chờ Người 1 duyệt. Kiểm tra end-to-end content, formatting và structure rồi đóng băng exact-diff core là mốc chung. Các hạng mục UI thuộc Tuần 5.

## File bàn giao

| Nhóm | Vị trí |
|---|---|
| Cấu hình và schema | `configs/week_04_cases.json`, `configs/week_04_metadata.json`, `contracts/proposals/change_evidence.schema.json` |
| Code | `document_forensics_data/{format_features,metadata_policy,structure_edits,structure_packages,structural_corpus,exact_baselines,week04}.py` và bổ sung writer package trong `docx_io.py` |
| Test | `tests/test_week04.py` và bộ regression các tuần trước |
| Dữ liệu và báo cáo | `artifacts/week_04/structural/`, manifest và dataset card trong `data/week_04/`, số đo JSON và CSV trong `docs/week_04/` |
| Tài liệu | Bốn tài liệu Tuần 4, `README.md` và `PROGRESS.md` |
