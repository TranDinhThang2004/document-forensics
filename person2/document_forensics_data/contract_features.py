"""Optional contract classifier inputs. Never access the label, file ID or source."""

import re
from decimal import Decimal

from .semantic_features import FEATURES, NUMBER

CONTRACT_VERSION = "2.0.0"
CONTRACT_FEATURES = FEATURES + (
    "quantity_changed",
    "number_presentation_only",
    "unit_changed",
    "obligation_changed",
    "party_changed",
    "secondary_record",
    "primary_term",
)
UNITS = re.compile(
    r"\b(?:ngày|giờ|tuần|tháng|năm|days?|hours?|weeks?|months?|years?)\b"
)
DUTIES = re.compile(
    r"\b(?:phải|cấm|được phép|không|có quyền|bắt buộc|shall|may|must|never|not|prohibited)\b"
)
PARTIES = re.compile(
    r"\b(?:bên [ab]|bên mua|bên bán|bên thuê|bên cho thuê|buyer|seller|landlord|tenant)\b"
)
RECORD = re.compile(
    r"\b(?:bản sao|bản phụ|tham khảo|tra cứu|dự phòng|phiếu lưu|nhật ký|nội bộ|archive|copy|filing|backup|reference copy)\b"
)
PRIMARY = re.compile(
    r"\b(?:nghĩa vụ|chi phí|thời hạn|thanh toán|tiền|triệu|đồng|phạt|giới hạn|lãi suất|ngưỡng|hạn mức|tối đa|tối thiểu|deadline|payment|amount|rate|minimum|maximum|fee)\b"
)


def quantity(value):
    """Use only unambiguous normalizations. Preserve ambiguous dates and IDs as strings."""
    if any(ch in value for ch in "/:-") or len(value) > 64:
        return value
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3}){2,}", value):
        value = value.replace(".", "").replace(",", "")
    if value.count(".") + value.count(",") > 1 or re.fullmatch(r"\d+[.,]\d{3}", value):
        return value
    return Decimal(value.replace(",", "."))


def extra(item):
    left, right = item.before.casefold(), item.after.casefold()
    a, b = NUMBER.findall(left), NUMBER.findall(right)
    changed = list(map(quantity, a)) != list(map(quantity, b))
    # Do not count a punctuation-only number rewrite as a value change.
    equivalent = (
        a != b and not changed and NUMBER.sub("#", left) == NUMBER.sub("#", right)
    )
    flags = [changed, equivalent]
    flags.extend(
        pattern.findall(left) != pattern.findall(right)
        for pattern in (UNITS, DUTIES, PARTIES)
    )
    both = left + " " + right
    flags.extend(bool(pattern.search(both)) for pattern in (RECORD, PRIMARY))
    return [float(flag) for flag in flags]
