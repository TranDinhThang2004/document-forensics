"""Bounded extraction in a separate process. Never calculate workbook formulas."""

import json
import logging
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

from defusedxml.ElementTree import fromstring

from .formats import FormatError

TESSDATA = Path(__file__).resolve().parents[1] / "outputs/models/tessdata"


class Evidence:
    def __init__(self, path):
        self.path = path
        self.data = {
            "format": path.suffix[1:].upper(),
            "records": {},
            "counts": Counter(),
            "findings": [],
            "metadata": {},
            "warnings": [],
            "summary": {},
            "parts": {},
        }
        self.size = 0

    def add(self, key, label, field, value, category="text", finding=None):
        if not isinstance(value, str):
            value = json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
        records = self.data["records"]
        self.size += len(value) + len(label)
        if len(records) >= 100000 or self.size > 12_000_000:
            raise FormatError("Nội dung quá lớn. Vui lòng chia nhỏ tài liệu.")
        name = json.dumps([*key, field], ensure_ascii=False)
        records[name] = {
            "category": category,
            "label": label,
            "field": field,
            "value": value,
        }
        if finding:
            self.note(finding, label, value)

    def note(self, kind, label, text):
        self.data["counts"][kind] += 1
        if kind == "ocr" and len(self.data["findings"]) >= 500:
            self.data["findings"].pop(
                next(
                    i for i, f in enumerate(self.data["findings"]) if f["kind"] != "ocr"
                )
            )
        if len(self.data["findings"]) < 500:
            self.data["findings"].append(
                {"kind": kind, "part": label, "text": str(text)[:400]}
            )

    def metadata(self, items):
        for key, value in items.items():
            if value is not None and value != "":
                self.data["metadata"][key] = str(value)
                self.add(
                    ["metadata", key],
                    "Thuộc tính · " + key,
                    "Thuộc tính",
                    str(value),
                    "metadata",
                )

    def office(self):
        with ZipFile(self.path) as z:
            for part in z.namelist():
                if part.endswith("/"):
                    continue
                data = z.read(part)
                digest = sha256(data).hexdigest()
                self.data["parts"][part] = digest
                if part == "docProps/core.xml":
                    self.metadata(
                        {e.tag.split("}")[-1]: e.text for e in fromstring(data)}
                    )
                if part.endswith(".rels"):
                    for rel in fromstring(data):
                        if rel.get("TargetMode") == "External":
                            self.add(
                                [part, rel.get("Id")],
                                part,
                                "Liên kết ngoài",
                                rel.get("Target"),
                                "structure",
                                "external",
                            )
                if "/media/" in part or "/embeddings/" in part:
                    kind = "media" if "/media/" in part else "structure"
                    self.add(
                        [part],
                        part,
                        "Dữ liệu ảnh hoặc đa phương tiện"
                        if kind == "media"
                        else "Tệp nhúng",
                        digest,
                        kind,
                        "media" if kind == "media" else "embedded",
                    )
                if (
                    part.startswith("_xmlsignatures/") and part.endswith(".xml")
                ) or part.endswith(".psdsxs"):
                    self.add(
                        [part], part, "Chữ ký", digest, "structure", "signature_part"
                    )
                if part.lower().endswith("vbaproject.bin"):
                    raise FormatError("Bản này không hỗ trợ gói Office chứa macro VBA.")
                if part.startswith("xl/worksheets/") and part.endswith(".xml"):
                    # Guard against large merged ranges before creating Cell objects.
                    from openpyxl.utils.cell import range_boundaries

                    tree = fromstring(data)
                    area = 0
                    for node in tree.findall(".//{*}mergeCell"):
                        a, b, c, d = range_boundaries(node.get("ref"))
                        area += (d - b + 1) * (c - a + 1)
                    if area > 50000 or len(tree.findall(".//{*}c")) > 50000:
                        raise FormatError(
                            "Trang tính vượt giới hạn 50.000 ô hoặc vùng gộp."
                        )
        if self.path.suffix == ".xlsx":
            self.excel()
        else:
            self.powerpoint()

    def excel(self):
        from openpyxl import load_workbook
        from openpyxl.utils import get_column_letter
        from openpyxl.xml.functions import tostring

        book = load_workbook(self.path, data_only=False, keep_links=False)
        stats = self.data["summary"]
        stats.update(
            {"Trang tính": len(book.worksheets), "Ô có dữ liệu": 0, "Công thức": 0}
        )
        styles = {}
        for idx, sheet in enumerate(book.worksheets, 1):
            base = [sheet.title]
            title = "Trang tính " + sheet.title
            self.add(base, title, "Thứ tự trang tính", idx, "sheet")
            self.add(
                base,
                title,
                "Hiển thị trang tính",
                sheet.sheet_state,
                "visibility",
                "hidden_sheet" if sheet.sheet_state != "visible" else None,
            )
            for k, dim in sheet.row_dimensions.items():
                if dim.hidden:
                    self.add(
                        [*base, "row", k],
                        f"{title} · Hàng {k}",
                        "Ẩn hàng",
                        "Ẩn",
                        "visibility",
                        "hidden_row",
                    )
            for k, dim in sheet.column_dimensions.items():
                if dim.hidden:
                    columns = (
                        k if dim.min == dim.max else f"{k}–{get_column_letter(dim.max)}"
                    )
                    self.add(
                        [*base, "column", k],
                        f"{title} · Cột {columns}",
                        "Ẩn cột",
                        columns,
                        "visibility",
                        "hidden_column",
                    )
            for rg in sheet.merged_cells.ranges:
                self.add([*base, str(rg)], title, "Ô gộp", str(rg), "structure")
            # Sparse iteration avoids materialising the rectangle between distant cells.
            for cell in sheet._cells.values():
                key = [*base, cell.coordinate]
                label = f"{sheet.title} · Ô {cell.coordinate}"
                if cell.value is not None:
                    stats["Ô có dữ liệu"] += 1
                    formula = cell.data_type == "f"
                    value = getattr(cell.value, "text", cell.value)
                    if formula and not isinstance(value, str):
                        value = json.dumps(
                            dict(cell.value), sort_keys=True, default=str
                        )
                    if formula:
                        stats["Công thức"] += 1
                    self.add(
                        key,
                        label,
                        "Giá trị ô",
                        str(value),
                        "formula" if formula else "text",
                        "formula" if formula else None,
                    )
                    # Include the data type even if its printed value stays the same.
                    self.data["records"][
                        json.dumps([*key, "Giá trị ô"], ensure_ascii=False)
                    ]["cell_type"] = cell.data_type
                if cell.has_style:
                    if cell.style_id not in styles:
                        styles[cell.style_id] = {
                            k: tostring(getattr(cell, k).to_tree()).decode()
                            for k in (
                                "font",
                                "fill",
                                "border",
                                "alignment",
                                "protection",
                            )
                        }
                        styles[cell.style_id]["number_format"] = cell.number_format
                    self.add(key, label, "Định dạng ô", styles[cell.style_id], "format")
                if cell.comment:
                    self.add(
                        key, label, "Ghi chú ô", cell.comment.text, "text", "comment"
                    )
                if cell.hyperlink:
                    self.add(
                        key,
                        label,
                        "Liên kết ô",
                        cell.hyperlink.target or cell.hyperlink.location,
                        "structure",
                    )
        book.close()
        self.data["warnings"].append(
            "Đọc biểu thức đã lưu, không tính lại công thức hoặc xác nhận giá trị từ nguồn ngoài."
        )

    def powerpoint(self):
        from lxml import etree
        from pptx import Presentation
        from pptx.enum.shapes import MSO_SHAPE_TYPE

        deck = Presentation(self.path)
        stats = self.data["summary"]
        stats.update({"Slide": len(deck.slides), "Slide ẩn": 0, "Slide có ghi chú": 0})
        if not deck.slides:
            raise FormatError("Không có slide để phân tích.")

        def shapes(items, base, title):
            for shape in items:
                key = [*base, shape.shape_id]
                label = title + " · " + shape.name
                self.add(
                    key,
                    label,
                    "Vị trí và kích thước (EMU)",
                    [shape.left, shape.top, shape.width, shape.height],
                    "layout",
                )
                if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
                    shapes(shape.shapes, key, label)
                if shape.has_text_frame and shape.text:
                    self.add(key, label, "Nội dung", shape.text)
                if shape.has_table:
                    for ri, row in enumerate(shape.table.rows, 1):
                        for ci, cell in enumerate(row.cells, 1):
                            self.add(
                                [*key, ri, ci],
                                f"{label} · Hàng {ri}, cột {ci}",
                                "Ô bảng",
                                cell.text,
                            )
                if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                    self.add(
                        key,
                        label,
                        "Ảnh trên slide",
                        sha256(shape.image.blob).hexdigest(),
                        "media",
                    )
                attrs = [
                    etree.tostring(n, method="c14n").decode()
                    for n in shape._element.iter()
                    if etree.QName(n).localname in ("rPr", "defRPr", "solidFill", "pPr")
                ]
                if attrs:
                    self.add(
                        key,
                        label,
                        "Định dạng đối tượng",
                        sha256("".join(attrs).encode()).hexdigest(),
                        "format",
                    )

        for index, slide in enumerate(deck.slides, 1):
            base = [slide.slide_id]
            title = f"Slide {index}"
            hidden = slide._element.get("show", "1").lower() in ("0", "false", "off")
            if hidden:
                stats["Slide ẩn"] += 1
            self.add(base, title, "Vị trí slide", index, "slide")
            self.add(
                base,
                title,
                "Hiển thị slide",
                "Ẩn" if hidden else "Hiện",
                "visibility",
                "hidden_slide" if hidden else None,
            )
            shapes(slide.shapes, base, title)
            if slide.has_notes_slide:
                frame = slide.notes_slide.notes_text_frame
                if frame and frame.text.strip():
                    stats["Slide có ghi chú"] += 1
                    self.add(
                        base,
                        title + " · Ghi chú",
                        "Ghi chú thuyết trình",
                        frame.text,
                        "text",
                        "speaker_notes",
                    )
        self.data["warnings"].append(
            "Đối chiếu theo ID slide và đối tượng. Slide ẩn hoặc ghi chú có thể không xuất hiện trên ảnh trình chiếu."
        )

    def pdf(self):
        import pymupdf

        with pymupdf.open(self.path) as doc:
            if not doc.is_pdf or doc.needs_pass:
                raise FormatError("PDF không hợp lệ hoặc cần mật khẩu.")
            if not 0 < len(doc) <= 80:
                raise FormatError("Chỉ hỗ trợ PDF từ 1 đến 80 trang.")
            self.metadata(doc.metadata or {})
            self.data["summary"] = {
                "Trang": len(doc),
                "Trang nhận dạng OCR": 0,
                "Số phiên bản PDF": doc.version_count,
            }
            if doc.is_repaired:
                self.note(
                    "pdf_repaired", "PDF", "Bộ đọc phải khôi phục cấu trúc khi mở tệp."
                )
            self.add(["pdf"], "PDF", "Số phiên bản lưu", doc.version_count, "structure")
            if doc.version_count > 1:
                self.note(
                    "pdf_revision", "PDF", f"{doc.version_count} phiên bản lưu tăng dần"
                )
            for name in doc.embfile_names():
                info = doc.embfile_info(name)
                if info["size"] > 20 * 1024 * 1024:
                    raise FormatError("Tệp nhúng PDF quá lớn.")
                self.add(
                    ["attachment", name],
                    "PDF · " + name,
                    "Tệp đính kèm",
                    sha256(doc.embfile_get(name)).hexdigest(),
                    "structure",
                    "embedded",
                )
            signed = False
            attempts = 0
            for index, page in enumerate(doc, 1):
                title = f"Trang {index}"
                key = [index]
                if page.rect.width * page.rect.height * (120 / 72) ** 2 > 12_000_000:
                    raise FormatError("Kích thước trang PDF quá lớn.")
                self.add(key, title, "Trang PDF", index, "page")
                self.add(
                    key,
                    title,
                    "Kích thước và xoay",
                    [page.rect.width, page.rect.height, page.rotation],
                    "layout",
                )
                text = page.get_text("text", sort=True).strip()
                if (
                    sum(img[2] * img[3] for img in page.get_images(full=True))
                    > 50_000_000
                ):
                    raise FormatError("Tổng kích thước ảnh trên trang PDF quá lớn.")
                images = page.get_image_info(xrefs=True)
                if not text and (images or page.get_drawings()):
                    langs = [
                        x
                        for x in ("vie", "eng")
                        if (TESSDATA / (x + ".traineddata")).is_file()
                    ]
                    if langs and attempts < 12:
                        attempts += 1
                        try:
                            tp = page.get_textpage_ocr(
                                full=True,
                                tessdata=str(TESSDATA),
                                language="+".join(langs),
                                dpi=180,
                            )
                            text = page.get_text("text", textpage=tp, sort=True).strip()
                        except (RuntimeError, ValueError):
                            text = ""
                        if text:
                            self.data["summary"]["Trang nhận dạng OCR"] += 1
                            self.note("ocr", title, text)
                    if not text:
                        self.note(
                            "scan_unread",
                            title,
                            "Không trích được chữ. Cần kiểm tra ảnh trang.",
                        )
                        self.data["warnings"].append(
                            title
                            + " chưa đọc được bằng OCR. Kiểm tra dữ liệu ngôn ngữ và giới hạn OCR."
                        )
                if text:
                    self.add(key, title, "Văn bản trang", text)
                attrs = sorted(
                    {
                        (s["font"], round(s["size"], 2), s["color"], s["flags"])
                        for block in page.get_text(
                            "dict",
                            flags=pymupdf.TEXTFLAGS_DICT
                            & ~pymupdf.TEXT_PRESERVE_IMAGES,
                        )["blocks"]
                        for line in block.get("lines", [])
                        for s in line["spans"]
                    }
                )
                if attrs:
                    self.add(key, title, "Phông, cỡ chữ, màu và kiểu", attrs, "format")
                for j, image in enumerate(images, 1):
                    # Prefer the embedded stream over the library's visual lookup digest.
                    digest = (
                        "sha256:"
                        + sha256(doc.xref_stream_raw(image["xref"])).hexdigest()
                        if image.get("xref")
                        else "inline-preview:" + image["digest"].hex()
                    )
                    self.add(
                        [index, j],
                        title + f" · Ảnh {j}",
                        "Ảnh",
                        digest,
                        "media",
                        "media",
                    )
                    self.add(
                        [index, j],
                        title + f" · Ảnh {j}",
                        "Vị trí ảnh",
                        image["bbox"],
                        "layout",
                    )
                for j, annot in enumerate(page.annots() or []):
                    self.add(
                        [index, j],
                        title,
                        "Chú thích",
                        [
                            annot.type[1],
                            annot.info.get("content"),
                            annot.info.get("title"),
                            list(annot.rect),
                        ],
                        "structure",
                        "comment",
                    )
                for j, link in enumerate(page.get_links()):
                    if link.get("uri"):
                        self.add(
                            [index, j],
                            title,
                            "Liên kết ngoài",
                            link["uri"],
                            "structure",
                            "external",
                        )
                for widget in page.widgets() or []:
                    if widget.field_type == pymupdf.PDF_WIDGET_TYPE_SIGNATURE:
                        if not widget.is_signed:
                            self.note("empty_signature", title, widget.field_name)
                            continue
                        signed = True
                        self.note("signature_part", title, widget.field_name)
                    else:
                        self.add(
                            [index, widget.field_name],
                            title,
                            "Trường biểu mẫu",
                            widget.field_value or "",
                        )
            if signed or doc.get_sigflags() > 0:
                self.pdf_signatures()
            if self.data["summary"]["Trang nhận dạng OCR"]:
                self.data["warnings"].append(
                    "Có nội dung OCR tự động. Đối chiếu ảnh trước khi kết luận về chữ, dấu hoặc số."
                )
            self.data["warnings"].append(
                "So sánh theo số trang. Thêm hoặc bớt trang có thể gây nhiều khác biệt văn bản. Các lần lưu tăng dần không tự chứng minh giả mạo."
            )

    def pdf_signatures(self):
        try:
            from pyhanko.pdf_utils.reader import PdfFileReader
            from pyhanko.sign.validation import validate_pdf_signature
            from pyhanko_certvalidator import ValidationContext

            results = []
            with self.path.open("rb") as stream:
                reader = PdfFileReader(stream, strict=True)
                for sig in reader.embedded_signatures:
                    ctx = ValidationContext(allow_fetching=False, trust_roots=[])
                    status = validate_pdf_signature(
                        sig, signer_validation_context=ctx, ts_validation_context=ctx
                    )
                    valid = status.intact and status.valid
                    scope = status.coverage.name if status.coverage else "UNKNOWN"
                    results.append(
                        {
                            "signature": sig.field_name,
                            "subject": sig.signer_cert.subject.human_friendly,
                            "verification": "Success" if valid else "InvalidSignature",
                            "signedParts": [scope],
                            "trusted": False,
                        }
                    )
                    self.add(
                        ["sign", sig.field_name],
                        "PDF",
                        "Chữ ký số",
                        results[-1],
                        "structure",
                    )
            if results and not self.data["counts"].get("signature_part"):
                for result in results:
                    self.note("signature_part", "PDF", result["signature"])
            if results:
                self.data["signature_check"] = {
                    "signatures": results,
                    "certificateTrust": "not_checked",
                }
        except Exception:
            logging.getLogger(__name__).exception("Unsupported PDF signature")
            self.data["warnings"].append(
                "Không xác minh được chữ ký PDF. Có thể cấu trúc ký chưa được hỗ trợ."
            )


def main():
    path, target = map(Path, sys.argv[1:])
    evidence = Evidence(path)
    try:
        if path.suffix == ".pdf":
            evidence.pdf()
        else:
            evidence.office()
        data = evidence.data
    except FormatError as error:
        data = {"error": str(error)}
    except Exception:
        logging.getLogger(__name__).exception("Document parser failure")
        data = {
            "error": "Không đọc được cấu trúc "
            + path.suffix.upper()
            + ". Kiểm tra định dạng hoặc mật khẩu."
        }
    target.write_text(
        json.dumps(data, ensure_ascii=False, allow_nan=False), encoding="utf8"
    )


if __name__ == "__main__":
    main()
