import json
import sys
from datetime import datetime, timezone
from subprocess import run
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from docforensics.exact_diff import compare_documents, compare_docx
from docforensics.parsers.docx_parser import parse_docx


def _save_pair(tmp_path, original, modified):
    paths = tmp_path / "original.docx", tmp_path / "modified.docx"
    original.save(paths[0])
    modified.save(paths[1])
    return paths


def _events(report, event_type):
    return [event for event in report["changes"] if event["type"] == event_type]


def test_run_style_and_paragraph_style_changes_use_text_coordinates(tmp_path):
    original, modified = Document(), Document()
    first = original.add_paragraph("Mức ")
    first.add_run("phí")
    second = modified.add_paragraph("Mức ", style="Heading 1")
    second.alignment = WD_ALIGN_PARAGRAPH.CENTER
    changed = second.add_run("phí")
    changed.bold = changed.italic = True
    changed.font.name = "Calibri"
    changed.font.size = Pt(14)
    changed.font.color.rgb = RGBColor.from_string("AA1122")

    report = compare_docx(*_save_pair(tmp_path, original, modified))
    assert not _events(report, "text.replacement")
    (paragraph,) = _events(report, "format.paragraph.modified")
    assert paragraph["modified"]["style_id"] == "Heading1"
    assert paragraph["modified"]["alignment"] == "CENTER (1)"
    (event,) = _events(report, "format.run.modified")
    assert event["modified"]["font_name"] == "Calibri"
    assert event["modified"]["font_size_pt"] == 14
    assert event["modified"]["color_rgb"] == "AA1122"
    assert event["modified"]["bold"] and event["modified"]["italic"]
    assert event["location"]["modified"]["char_start"] == 4
    assert event["location"]["modified"]["char_end"] == 7


def test_run_resegmentation_and_shift_do_not_change_unchanged_format(tmp_path):
    original, modified = Document(), Document()
    original.add_paragraph("same text").runs[0].bold = True
    paragraph = modified.add_paragraph("prefix ")
    paragraph.add_run("same ").bold = True
    paragraph.add_run("text").bold = True
    report = compare_docx(*_save_pair(tmp_path, original, modified))
    assert not _events(report, "format.run.modified")
    assert len(_events(report, "text.insertion")) == 1


def test_style_definition_and_table_assignment(tmp_path):
    original, modified = Document(), Document()
    for document, size in ((original, 11), (modified, 15)):
        style = document.styles.add_style("Local Style", WD_STYLE_TYPE.PARAGRAPH)
        style.font.size = Pt(size)
        document.add_paragraph("Mẫu", style=style)
        document.add_table(rows=1, cols=1).cell(0, 0).text = "Ô"
    modified.tables[0].style = "Table Grid"

    report = compare_docx(*_save_pair(tmp_path, original, modified))
    (definition,) = _events(report, "style.definition.modified")
    assert definition["location"]["original"]["id"] == "LocalStyle"
    assert definition["original"] != definition["modified"]
    (table,) = _events(report, "format.table.modified")
    assert table["modified"]["style_id"] == "TableGrid"


def test_metadata_ignore_list_and_cli(tmp_path):
    original, modified = Document(), Document()
    original.core_properties.title = "Cũ"
    modified.core_properties.title = "Mới"
    modified.core_properties.last_modified_by = "Người sửa"
    modified.core_properties.modified = datetime(2026, 1, 2, tzinfo=timezone.utc)
    paths = _save_pair(tmp_path, original, modified)
    report = compare_docx(*paths)
    assert {
        event["evidence"]["field"] for event in _events(report, "metadata.modified")
    } == {
        "title",
        "last_modified_by",
        "modified",
    }
    command = [
        sys.executable,
        "-m",
        "docforensics",
        "compare-docx",
        *map(str, paths),
        "--format",
        "json",
        "--ignore-metadata",
        "modified",
        "--ignore-metadata",
        "last_modified_by",
    ]
    result = run(command, capture_output=True, check=True)
    report = json.loads(result.stdout)
    (title,) = _events(report, "metadata.modified")
    assert title["modified"] == {"value": "Mới"}
    assert report["options"]["ignore_metadata"] == ["last_modified_by", "modified"]
    assert any(
        event["location"]["modified"]["id"] == "docProps/core.xml"
        for event in _events(report, "package.part.modified")
    )


def test_section_story_changes_have_context_and_inherited_text_is_reported_once(
    tmp_path,
):
    original, modified = Document(), Document()
    for document, header in ((original, "111"), (modified, "222")):
        document.add_paragraph("Thân tài liệu")
        document.sections[0].header.paragraphs[0].text = header
        document.add_section()
        document.add_paragraph("Phần hai")
    modified.sections[0].left_margin = Inches(1.5)
    modified.sections[0].first_page_footer.paragraphs[0].text = "Trang đầu"
    modified.sections[0].different_first_page_header_footer = True
    report = compare_docx(*_save_pair(tmp_path, original, modified))
    (header,) = _events(report, "text.replacement")
    assert header["location"]["modified"]["story"] == "header"
    assert header["location"]["modified"]["section_id"] == "sec-0000"
    assert header["modified"]["text"] == "222"
    assert any(
        event["modified"].get("left_margin_pt") == 108
        for event in _events(report, "section.modified")
    )
    assert any(
        event["location"]["modified"]["variant"] == "first"
        for event in _events(report, "footer.added")
    )


def test_section_boundary_movement_is_localized_to_shared_block(tmp_path):
    original, modified = Document(), Document()
    for document in (original, modified):
        document.add_paragraph("Mốc đầu")
        if document is modified:
            document.add_section(WD_SECTION.NEW_PAGE)
        document.add_paragraph("Đoạn chuyển sang section khác")
        if document is original:
            document.add_section(WD_SECTION.NEW_PAGE)
        document.add_paragraph("Mốc cuối")
    report = compare_docx(*_save_pair(tmp_path, original, modified))
    assert any(
        event["location"]["original"]["id"] == "p-0001"
        and event["location"]["modified"]["id"] == "p-0002"
        and event["original"] == {"section_id": "sec-0000"}
        and event["modified"] == {"section_id": "sec-0001"}
        for event in _events(report, "section.membership.modified")
    )


def test_numbering_reference_and_definition_changes(tmp_path):
    original, modified = Document(), Document()
    for document in (original, modified):
        document.add_paragraph("Giữ kiểu danh sách", style="List Number")
        document.add_paragraph("Đổi thành danh sách")
    modified.paragraphs[1].style = "List Number"
    part = modified.part.part_related_by(RELATIONSHIP_TYPE.NUMBERING)
    ref = (
        modified.paragraphs[0]
        .style.element.xpath("./w:pPr/w:numPr/w:numId")[0]
        .get(qn("w:val"))
    )
    instance = next(
        node
        for node in part.element.findall(qn("w:num"))
        if node.get(qn("w:numId")) == ref
    )
    base_id = instance.find(qn("w:abstractNumId")).get(qn("w:val"))
    base = next(
        node
        for node in part.element.findall(qn("w:abstractNum"))
        if node.get(qn("w:abstractNumId")) == base_id
    )
    base.find(qn("w:lvl")).find(qn("w:start")).set(qn("w:val"), "5")
    report = compare_docx(*_save_pair(tmp_path, original, modified))

    definition = _events(report, "numbering.definition.modified")
    assert any(event["location"]["modified"]["id"] == ref for event in definition)
    kept, added = _events(report, "numbering.paragraph.modified")
    assert kept["original"]["num_id"] == kept["modified"]["num_id"] == ref
    assert added["original"] is None
    assert added["location"]["modified"]["id"] == "p-0001"


def _rewrite_package(path, new_path, compression, entries=None):
    with (
        ZipFile(path) as source,
        ZipFile(new_path, "w", compression=compression) as target,
    ):
        for name in reversed(source.namelist()):
            target.writestr(name, source.read(name))
        for name, content in (entries or {}).items():
            target.writestr(name, content)


def test_package_part_inventory_and_repacking_noise(tmp_path):
    base = tmp_path / "base.docx"
    Document().save(base)
    before = tmp_path / "before.docx"
    after = tmp_path / "after.docx"
    repacked = tmp_path / "repacked.docx"
    _rewrite_package(base, before, ZIP_STORED, {"old.bin": b"old", "proof.bin": b"123"})
    _rewrite_package(
        base, after, ZIP_DEFLATED, {"new.bin": b"new", "proof.bin": b"456"}
    )
    _rewrite_package(before, repacked, ZIP_DEFLATED)

    report = compare_docx(before, after)
    assert {
        event["type"]: (event["location"]["modified"] or event["location"]["original"])[
            "part"
        ]
        for event in report["changes"]
    } == {
        "package.part.added": "new.bin",
        "package.part.removed": "old.bin",
        "package.part.modified": "proof.bin",
    }
    (part,) = _events(report, "package.part.modified")
    assert part["original"]["sha256"] != part["modified"]["sha256"]
    assert compare_docx(before, repacked)["changes"] == []


def test_relationship_retargeting_and_renumbering(tmp_path):
    original, modified = Document(), Document()
    for document, address in ((original, "old"), (modified, "new")):
        paragraph = document.add_paragraph()
        link = OxmlElement("w:hyperlink")
        link.set(
            qn("r:id"),
            document.part.relate_to(
                f"https://example.invalid/{address}",
                RELATIONSHIP_TYPE.HYPERLINK,
                is_external=True,
            ),
        )
        link.append(paragraph.add_run("Liên kết")._r)
        paragraph._p.append(link)
    first, second = _save_pair(tmp_path, original, modified)
    (relation,) = _events(compare_docx(first, second), "package.relationship.modified")
    assert relation["location"]["modified"]["part"] == "word/document.xml"
    assert relation["modified"]["external"] is True
    assert relation["original"]["target"].endswith("/old")
    assert relation["modified"]["target"].endswith("/new")

    parsed, renumbered = parse_docx(first), parse_docx(first)
    for item in renumbered["package"]["relationships"]:
        if item["target"] and item["target"].endswith("/old"):
            item["id"] = "rId100"
    assert compare_documents(parsed, renumbered)["changes"] == []
