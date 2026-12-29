"""Original Vietnamese scenarios. Links in sources.json identify field families only.

Each row is (source, subject, primary monetary field, timing, operative condition).
No real money, company, contract number or determination of authorization is used.
"""

PROFILES = [
    (
        "bnv",
        "vệ sinh thư viện",
        "phí dịch vụ tháng",
        "hoàn tất vệ sinh",
        "giao chìa khóa cho tổ phụ",
    ),
    (
        "bnv",
        "trực sảnh hội nghị",
        "phí trực sảnh",
        "bố trí nhân sự",
        "thay trưởng ca khi chưa báo trước",
    ),
    (
        "bnv",
        "chăm sóc vườn ươm",
        "tiền chăm sóc cây",
        "thay cây bị hỏng",
        "thuê đội khác thực hiện công việc",
    ),
    (
        "bnv",
        "lái xe phục vụ",
        "lương cơ bản",
        "bàn giao xe",
        "dùng xe ngoài giờ làm việc",
    ),
    (
        "bnv",
        "hỗ trợ lưu trữ",
        "tiền lương tháng",
        "bàn giao hồ sơ",
        "mang hồ sơ ra ngoài trụ sở",
    ),
    (
        "bnv",
        "bảo vệ kho lưu trữ",
        "tiền công tháng",
        "bàn giao thẻ ra vào",
        "đổi ca trực cho người ngoài đơn vị",
    ),
    (
        "public",
        "đặt hàng thu gom rác",
        "đơn giá mỗi tuyến",
        "nghiệm thu tuyến",
        "gộp khối lượng của hai tuyến",
    ),
    (
        "public",
        "đặt hàng duy tu đèn đường",
        "kinh phí thay đèn",
        "khắc phục sự cố",
        "thay thế chủng loại đèn",
    ),
    (
        "public",
        "đặt hàng vận hành trạm bơm",
        "đơn giá theo ca",
        "hoàn thành chạy thử",
        "dừng trạm trong giờ cao điểm",
    ),
    (
        "public",
        "thanh lý dịch vụ tưới cây",
        "giá trị còn phải trả",
        "xác nhận công nợ",
        "khấu trừ tiền vật tư",
    ),
    (
        "public",
        "thanh lý dịch vụ bảo quản sách",
        "khoản hoàn trả",
        "hoàn trả vật tư",
        "giữ lại thiết bị mượn",
    ),
    (
        "public",
        "thanh lý dịch vụ đo đạc",
        "số tiền quyết toán",
        "giao bản đồ",
        "bù trừ công nợ kỳ sau",
    ),
    (
        "build",
        "tư vấn khảo sát địa hình",
        "phí khảo sát",
        "nộp kết quả khảo sát",
        "giao lại toàn bộ việc khảo sát",
    ),
    (
        "build",
        "thi công đường nội bộ",
        "giá trị tạm ứng",
        "hoàn thành mặt đường",
        "đổi vật liệu mặt đường",
    ),
    (
        "works",
        "thiết kế và lắp trạm xử lý",
        "giá gói thiết bị",
        "chạy thử hệ thống",
        "thay thế máy bơm đã duyệt",
    ),
    (
        "power",
        "cấp điện tại nhà vườn",
        "số tiền điện kỳ này",
        "thanh toán tiền điện",
        "cấp điện cho địa điểm thứ hai",
    ),
    (
        "power",
        "sử dụng điện tại căn hộ",
        "tiền điện theo chỉ số chốt",
        "xác nhận chỉ số",
        "tự ý thay công tơ",
    ),
    (
        "power",
        "cấp điện tại nhà liền kề",
        "số tiền điện tháng cuối",
        "quyết toán tiền điện",
        "chuyển điểm cấp điện sang nhà khác",
    ),
    (
        "rent",
        "thuê nhà phố",
        "giá thuê mỗi tháng",
        "nhận nhà",
        "cho thuê lại toàn bộ nhà",
    ),
    (
        "rent",
        "thuê nhà ở biệt lập",
        "tiền đặt cọc thuê nhà",
        "trả nhà",
        "tháo dỡ vách ngăn",
    ),
    (
        "flat",
        "thuê mua căn hộ tầng ba",
        "tiền thuê mua đợt hai",
        "nhận chìa khóa",
        "thay đổi kết cấu ban công",
    ),
    (
        "flat",
        "thuê mua căn hộ thông tầng",
        "kinh phí bảo trì",
        "đóng phí bảo trì",
        "gộp hai căn hộ",
    ),
    (
        "sale",
        "mua nhà ở riêng lẻ",
        "giá bán nhà",
        "bàn giao sổ bảo hành",
        "chuyển quyền nhận nhà cho người khác",
    ),
    (
        "sale",
        "mua nhà ở liền kề",
        "số tiền thanh toán đợt cuối",
        "sửa lỗi khi bàn giao",
        "thay thiết bị bằng loại giá thấp hơn",
    ),
]

# Edits below are low only under the explicit assumptions of this simulation.
# Different wordings for each split keep evaluation phrases out of training.
PHRASES = {
    "train": [
        (
            "Phiếu đối chiếu ghi {field} là @.",
            "đồng",
            ["VNĐ", "VND", "đ", "đồng Việt Nam", "Đồng"],
        ),
        (
            "Đơn vị xác nhận @ cho hạng mục {obj}.",
            "đã tiếp nhận hồ sơ",
            [
                "đã nhận hồ sơ",
                "đã nhận được hồ sơ",
                "đã tiếp nhận bộ hồ sơ",
                "đã nhận bộ hồ sơ",
                "đã nhận được bộ hồ sơ",
            ],
        ),
        (
            "Bộ phận lưu trữ xếp bản sao hồ sơ {obj} @.",
            "theo tên",
            [
                "theo ngày nhận",
                "theo số phiếu",
                "theo ca",
                "theo khu vực",
                "theo mã bộ phận",
            ],
        ),
        (
            "Bản dự phòng của phiếu {obj} chuyển tới @ để tra cứu.",
            "tủ 1",
            ["tủ 2", "kệ B", "kho nội bộ", "thư mục số 9", "phòng lưu trữ"],
        ),
        (
            "Hạn {task} của hồ sơ {obj} là @ kể từ khi có thông báo.",
            "15 ngày",
            ["5 ngày", "30 ngày", "15 giờ", "45 ngày", "2 tháng"],
        ),
        (
            "Theo thỏa thuận về {obj}, bên thực hiện @ {right}.",
            "không được",
            ["được", "có quyền", "được phép", "có thể tự quyết việc", "phải"],
        ),
    ],
    "validation": [
        (
            "Các bên thống nhất ghi {field} bằng @ triệu đồng.",
            "7,5",
            ["7,50", "7,5000", "07,50", "07,5", "07,5000"],
        ),
        (
            "Hồ sơ {obj} @ hai bên.",
            "đã có chữ ký của",
            [
                "đã có đủ chữ ký của",
                "có đủ chữ ký của",
                "có chữ ký của",
                "đã mang chữ ký của",
                "đã có chữ ký của cả",
            ],
        ),
        (
            "Nhật ký phụ về {obj} dùng @ để phân trang.",
            "số thứ tự",
            ["ngày ghi", "mã tổ", "ký hiệu lô", "chữ cái", "tuần làm việc"],
        ),
        (
            "Tổ hồ sơ gửi bản tham khảo của gói {obj} qua @.",
            "mạng nội bộ",
            [
                "email",
                "cổng dự án",
                "đường chuyển phát",
                "kênh lưu trữ số",
                "phòng văn thư",
            ],
        ),
        (
            "Hồ sơ {obj} ấn định thời gian {task} trong @ kể từ ngày khởi công.",
            "30 ngày",
            ["20 ngày", "3 ngày", "30 tuần", "60 ngày", "3 tháng"],
        ),
        (
            "Nhà thầu @ {right} trong gói {obj}.",
            "được quyền",
            [
                "không được quyền",
                "không được",
                "bị cấm",
                "không được phép",
                "không có quyền",
            ],
        ),
    ],
    "test": [
        (
            "Với hồ sơ {obj}, {field} ghi bằng chữ số là @.",
            "đồng",
            ["VND", "đồng Việt Nam", "đ", "VNĐ", "ĐỒNG"],
        ),
        (
            "Hai bên @ nội dung biên bản {obj}.",
            "đã kiểm tra",
            [
                "đã xem xét",
                "đã rà soát",
                "đã kiểm tra lại",
                "đã rà soát lại",
                "đã xem xét lại",
            ],
        ),
        (
            "Bản tham khảo về {obj} được đánh mã @.",
            "theo tuần",
            [
                "theo tên khu",
                "theo quý",
                "theo số tủ",
                "theo cụm dân cư",
                "theo tên người lập",
            ],
        ),
        (
            "Khi lưu bản phụ của hồ sơ {obj}, thư ký đặt phiếu ở @.",
            "ngăn A3",
            ["ngăn A4", "hộp số 21", "tủ tầng trệt", "kệ ngoài", "phòng văn thư"],
        ),
        (
            "Các bên chốt {field} của giao dịch {obj} ở mức @ đồng.",
            "AMOUNT",
            ["UP", "DOWN", "ROUND", "LARGE", "SMALL"],
        ),
        (
            "Trong giao dịch {obj}, người sử dụng @ {right}.",
            "được phép",
            [
                "không được phép",
                "không được",
                "bị cấm",
                "không có quyền",
                "tuyệt đối không được",
            ],
        ),
    ],
}
REASONS = [
    "Đổi ký hiệu đơn vị hoặc cách viết, giữ nguyên giá trị theo quy ước của tình huống.",
    "Hai cách diễn đạt mô tả cùng thao tác đã hoàn tất, giữ nguyên chủ thể.",
    "Đổi quy tắc tổ chức hồ sơ phụ, không đổi bản chính hoặc điều kiện thực hiện.",
    "Đổi nơi lưu hoặc cách chuyển bản tham khảo, không ràng buộc hiệu lực giao dịch.",
    "Đổi số tiền hoặc hạn thực hiện một nghĩa vụ chính.",
    "Đảo hoặc thay đổi quyền thực hiện hành vi trong thỏa thuận mô phỏng.",
]


def amount(n):
    return f"{n:,}".replace(",", ".")


def rules(profile, split):
    source, obj, field, task, right = PROFILES[profile]
    price = (
        (profile + 2) * 315000
        if source not in ("flat", "sale")
        else (profile + 1) * 90000000
    )
    for i, (frame, initial, options) in enumerate(PHRASES[split]):
        frame = frame.format(obj=obj, field=field, task=task, right=right)
        if i == 0 and split != "validation":
            frame = frame.replace("@", f"{amount(price)} @")
        if initial == "AMOUNT":
            initial = amount(price)
            options = [
                amount(v)
                for v in (
                    price + 50000,
                    price - 1000,
                    price + 10,
                    price * 10,
                    price // 10,
                )
            ]
        if i == 4 and split == "train" and profile % 2 == 0:
            frame = f"Giá trị ghi nhận cho {obj} là @ đồng."
            initial = amount(price)
            options = [
                amount(v)
                for v in (
                    price + 100000,
                    price - 5000,
                    price + 1,
                    price * 2,
                    price // 2,
                )
            ]
        if i == 4 and split == "test" and profile % 3 == 1:
            frame = f"Thời gian {task} đối với {obj} được hai bên giới hạn ở @."
            initial = "10 ngày"
            options = ["1 ngày", "12 ngày", "một tháng", "10 giờ", "hai tuần"]
        if i == 0 and profile % 3 == 2:
            frame = f"Khoản {field} của hồ sơ {obj} là @ triệu đồng."
            initial = "8,5"
            options = ["08,5", "8,50", "08,50", "8,5000", "08,5000"]
        if i == 3 and profile % 3 == 0:
            frame = f"Số bản tra cứu nội bộ cho {obj} là @ bản, không tính bản ký."
            initial = "2"
            options = ["1", "3", "4", "5", "6"]
        if i == 5 and profile % 4 == 0:
            frame = f"Theo phụ lục {obj}, @ chịu chi phí phát sinh."
            initial = "bên A"
            options = [
                "bên B",
                "hai bên cùng",
                "bên A và bên B cùng",
                "bên gây chậm trễ",
                "bên yêu cầu thay đổi",
            ]
        yield i, frame, initial, options
