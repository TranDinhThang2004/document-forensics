"""Prepare a fresh review folder and workbook. Never overwrite a completed review."""

import sys
from pathlib import Path
from shutil import copyfile

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from . import INDEX, LAB, OUT, save, verified
from .corpus import DATA, load
from .external import pairs


def sheet(book, title, columns, widths, data, height=37):
    s = book.create_sheet(title)
    s.append(columns)
    for row in data:
        s.append(row)
    s.freeze_panes = "B2"
    s.sheet_view.showGridLines = False
    s.row_dimensions[1].height = 34
    for i, w in enumerate(widths, 1):
        s.column_dimensions[get_column_letter(i)].width = w
    for row in s.iter_rows():
        if row[0].row > 1:
            s.row_dimensions[row[0].row].height = height
        for cell in row:
            header = cell.row == 1
            cell.alignment = Alignment(wrap_text=True, vertical="center")
            if header:
                cell.fill = PatternFill("solid", fgColor="123D56")
            elif cell.row % 2 == 0:
                cell.fill = PatternFill("solid", fgColor="E6F2F4")
            cell.font = Font(
                name="Calibri",
                size=11,
                bold=header,
                color="FFFFFF" if header else "16384B",
            )
            if isinstance(cell.value, str) and cell.value.startswith(
                ("https://", "pairs/")
            ):
                cell.hyperlink = cell.value
                cell.font = Font(
                    name="Calibri", size=11, underline="single", color="00776F"
                )
    s.auto_filter.ref = s.dimensions
    return s


def link_pair(root, code, a, b):
    parts = []
    for name, src in [("A", a), ("B", b)]:
        rel = f"pairs/{code}/{name}.docx"
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        copyfile(src, root / rel)
        parts.append(rel)
    return parts


def make(folder):
    folder.mkdir(parents=True, exist_ok=False)
    book = Workbook()
    book.remove(book.active)
    sheet(
        book,
        "Hướng dẫn",
        ["Bước", "Hướng dẫn"],
        [25, 100],
        [
            [
                "1. Chọn hồ sơ",
                "16 cặp tiếng Anh của Common Paper dưới giấy phép CC BY 4.0. Giữ nguyên tệp. Không có xác nhận phê duyệt của doanh nghiệp.",
            ],
            [
                "2. Đọc độc lập",
                "Mở A và B. Mỗi người ghi riêng thay đổi, vị trí, tác động và lý do trước khi xem kết quả của phần mềm. Chèn thêm dòng nếu một cặp có nhiều thay đổi.",
            ],
            [
                "3. Gán nhãn",
                "LOW giữ nguyên nghĩa chính. MEDIUM đổi quy trình phụ. HIGH thay đổi quyền, số tiền, thời hạn hay điều kiện chính. Thiếu ngữ cảnh thì ghi CHƯA RÕ.",
            ],
            [
                "4. Đối chiếu",
                "So kết quả của hai người, ghi lý do khi có bất đồng rồi mới xem dự đoán. Hai người cần dùng mã riêng. Chưa có người xác nhận thì giữ trống.",
            ],
            [
                "5. Giới hạn",
                "Đây là bản mẫu công khai có phiên bản. Tách biệt với hợp đồng đã ký và cặp do sinh viên tự chỉnh sửa. Biểu mẫu Việt Nam chỉ dùng làm tài liệu tham khảo.",
            ],
            ["Nguồn và quyền", "https://creativecommons.org/licenses/by/4.0/"],
            ["Bên phát hành", "https://commonpaper.com/standards/"],
        ],
        55,
    )
    entries = []
    for i, (a, b) in enumerate(pairs(), 1):
        k = f"CP{i:02}"
        pa, pb = link_pair(folder, k, verified(a), verified(b))
        entries.append(
            [k, INDEX[a]["group"], INDEX[a]["version"], INDEX[b]["version"], pa, pb]
        )
    sheet(
        book,
        "Cặp công khai",
        ["Mã", "Nhóm", "Bản A", "Bản B", "Tệp A", "Tệp B"],
        [12, 40, 12, 12, 25, 25],
        entries,
    )
    for k in [1, 2]:
        s = sheet(
            book,
            f"Người đọc {k}",
            [
                "Cặp",
                "Mã người đọc",
                "Vị trí",
                "Trước",
                "Sau",
                "Tác động",
                "Lý do",
                "Ngày",
            ],
            [10, 17, 22, 32, 32, 16, 38, 17],
            [[x[0]] + [None] * 7 for x in entries],
            54,
        )
        validation = DataValidation(
            type="list", formula1='"LOW,MEDIUM,HIGH,CHƯA RÕ"', allow_blank=True
        )
        validation.showErrorMessage = True
        s.add_data_validation(validation)
        validation.add("F2:F500")
    sheet(
        book,
        "Đối chiếu",
        ["Mã", "Vị trí", "Mức thống nhất", "Lý do", "Người rà soát", "Ngày"],
        [12, 23, 23, 65, 20, 17],
        [[x[0]] + [None] * 5 for x in entries],
    )
    sheet(
        book,
        "Tra cứu nguồn",
        ["Mã", "Nguồn", "Tài liệu", "Trang gốc", "Tệp tải", "SHA-256", "Ngày lấy"],
        [40, 23, 44, 50, 50, 45, 17],
        [
            [
                k,
                e["publisher"],
                e["title"],
                e["page"],
                e["url"],
                e["sha256"],
                e["accessed"],
            ]
            for k, e in INDEX.items()
        ],
        72,
    )
    book.save(folder / "Phieu_ra_soat.xlsx")
    save(folder / "sources.json", INDEX)
    (folder / "LICENSE.txt").write_text(
        "Common Paper • https://commonpaper.com/standards/ • CC BY 4.0\n"
        "https://creativecommons.org/licenses/by/4.0/\n"
        "Files A.docx and B.docx are unchanged Common Paper releases. "
        "See sources.json and workbook for original URLs, authorship and hashes.\n",
        encoding="utf8",
    )


def demos(path):
    path.mkdir(parents=True, exist_ok=True)
    for row in load():
        if row["row_id"] in {
            "vn-rent-19-5-1-short",
            "vn-rent-19-1-2-short",
            "vn-rent-19-3-1-short",
            "vn-power-16-5-1-short",
        }:
            dest = path / ("REVIEW" if row["source_id"] == "power" else row["label"])
            dest.mkdir(exist_ok=True)
            for side in ["original", "modified"]:
                copyfile(DATA / row[side], dest / (side + ".docx"))
            save(
                dest / "expected.json",
                dict(row, original="original.docx", modified="modified.docx"),
            )


if __name__ == "__main__":
    make(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "review")
    demos(LAB.parent.parent / "fixtures/contracts")
