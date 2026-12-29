# Bộ dữ liệu đồ án

Chạy demo trực tiếp với các tệp trong `fixtures`. Bốn tệp ZIP dưới đây dành cho việc xem dữ liệu và chạy lại thí nghiệm. Không cần giải nén chúng để mở ứng dụng.

| Tệp | Dữ liệu | Vị trí giải nén tính từ gốc dự án |
|---|---|---|
| [DATN_600_mau_ngu_nghia.zip](DATN_600_mau_ngu_nghia.zip) | 600 mẫu tiếng Việt và tiếng Anh, 300 tình huống, kèm nhãn | `person2/artifacts/` |
| [DATN_docx_va_rui_ro.zip](DATN_docx_va_rui_ro.zip) | Các tập thử DOCX tuần 3, 4, 5, 7 và 8, gồm đối chiếu cấu trúc, hiển thị, rủi ro và dấu vân tay | `person2/artifacts/` |
| [DATN_1440_cap_mo_phong.zip](DATN_1440_cap_mo_phong.zip) | 1.440 cặp mô phỏng theo biểu mẫu tiếng Việt. Mỗi thay đổi có hai cách trình bày. Đọc nhãn ở `data/ground_truth.jsonl` | `outputs/contracts/` |
| [DATN_16_cap_hop_dong_cong_khai.zip](DATN_16_cap_hop_dong_cong_khai.zip) | 16 cặp phiên bản mẫu Common Paper và phiếu rà soát trống. Ghi công và giấy phép nằm trong `LICENSE.txt` | `outputs/contracts/review-public/` |

Giải nén giữ nguyên các thư mục con. Ví dụ, tệp nhãn của 600 mẫu nằm ở `person2/artifacts/week_06/dataset/changes.jsonl`. Hãy chọn thư mục trống khi đã có kết quả riêng để tránh ghi đè. Có thể xem trực tiếp các bản Word của từng cặp trong thư mục đã giải nén.

Các mẫu công khai là phiên bản biểu mẫu, chưa có xác nhận doanh nghiệp đã ký. Xem [nguồn gốc và cách chấm](../docs/contracts/README.md), [bản ghi nguồn](../contracts_lab/sources.json) và [mã SHA-256 của bốn gói](SHA256SUMS.txt).
