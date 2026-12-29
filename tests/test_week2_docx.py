import hashlib
import json
import struct
import sys
import zlib
from io import BytesIO
from pathlib import Path
from subprocess import run
from zipfile import ZipFile

import pytest
from docx import Document
from docx.enum.text import WD_BREAK
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches

from docforensics.parsers.docx_parser import parse_docx

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "docx"
PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010802000000907753de"
) + b"".join(
    struct.pack(">I", len(data))
    + kind
    + data
    + struct.pack(">I", zlib.crc32(kind + data))
    for kind, data in ((b"IDAT", zlib.compress(b"\x00\xff\x00\x00")), (b"IEND", b""))
)


def test_nested_and_merged_table_preserves_grid_and_order(tmp_path):
    document = Document()
    document.add_paragraph("Trước")
    table = document.add_table(rows=3, cols=3)
    merged = table.cell(0, 0).merge(table.cell(1, 1))
    merged.text = "Ô gộp"
    inner = merged.add_table(rows=1, cols=1)
    inner.cell(0, 0).text = "Ô lồng"
    document.add_paragraph("Sau")
    path = tmp_path / "nested.docx"
    document.save(path)

    body = parse_docx(path)["body"]
    assert [block["id"] for block in body["blocks"]] == ["p-0000", "tbl-0000", "p-0001"]
    parsed_table = body["tables"][0]
    assert parsed_table["column_count"] == 3
    first, second, _ = parsed_table["rows"]
    assert [cell["column"] for cell in first["cells"]] == [0, 2]
    cell = first["cells"][0]
    assert cell["grid_span"] == 2
    assert cell["vertical_merge"] == "restart"
    assert second["cells"][0]["vertical_merge"] == "continue"
    assert [block["type"] for block in cell["blocks"]] == [
        "paragraph",
        "table",
        "paragraph",
    ]
    assert cell["tables"][0]["rows"][0]["cells"][0]["text"] == "Ô lồng"


def test_images_sections_and_inherited_stories(tmp_path):
    document = Document()
    document.settings.odd_and_even_pages_header_footer = True
    document.sections[0].different_first_page_header_footer = True
    document.sections[0].header.paragraphs[0].add_run().add_picture(BytesIO(PNG))
    document.sections[0].first_page_header.paragraphs[0].text = "Trang đầu"
    document.sections[0].even_page_footer.paragraphs[0].text = "Trang chẵn"
    picture = document.add_picture(BytesIO(PNG), width=Inches(1))
    picture._inline.docPr.set("descr", "Ảnh mẫu")
    document.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
    document.add_section()
    document.add_paragraph("Phần hai")
    path = tmp_path / "sections.docx"
    document.save(path)

    parsed = parse_docx(path)
    body = parsed["body"]
    first, second = parsed["sections"]
    assert first["body_block_ids"] + second["body_block_ids"] == [
        block["id"] for block in body["blocks"]
    ]
    assert second["body_block_ids"] == [body["paragraphs"][-1]["id"]]
    assert first["headers"]["default"]["inherited"] is False
    assert second["headers"]["default"]["inherited"] is True
    assert first["headers"]["first"]["paragraphs"][0]["text"] == "Trang đầu"
    assert first["footers"]["even"]["paragraphs"][0]["text"] == "Trang chẵn"
    assert first["footers"]["default"] is None
    assert first["page_width_pt"] > 0
    image = body["paragraphs"][0]["images"][0]
    assert image["width_emu"] == int(Inches(1))
    assert image["alt_text"] == "Ảnh mẫu"
    assert image["content_type"] == "image/png"
    assert image["sha256"] == hashlib.sha256(PNG).hexdigest()
    assert (
        first["headers"]["default"]["paragraphs"][0]["images"][0]["target"]
        == image["target"]
    )
    assert body["paragraphs"][1]["page_hints"]["explicit_break_count"] == 1


def test_hyperlink_runs_use_paragraph_offsets(tmp_path):
    document = Document()
    paragraph = document.add_paragraph("Xem ")
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(
        qn("r:id"),
        paragraph.part.relate_to(
            "https://example.com", RELATIONSHIP_TYPE.HYPERLINK, is_external=True
        ),
    )
    hyperlink.append(paragraph.add_run("tài liệu")._r)
    paragraph._p.append(hyperlink)
    paragraph.add_run(" này")
    path = tmp_path / "link.docx"
    document.save(path)

    parsed = parse_docx(path)["body"]["paragraphs"][0]
    assert parsed["text"] == "Xem tài liệu này"
    for run_data in parsed["runs"]:
        assert (
            parsed["text"][run_data["char_start"] : run_data["char_end"]]
            == run_data["text"]
        )
    assert len(parsed["runs"]) == 3


def test_floating_linked_image_records_target_without_loading_it(tmp_path):
    document = Document()
    picture = document.add_picture(BytesIO(PNG))
    inline = picture._inline
    inline.tag = qn("wp:anchor")
    target = "https://example.invalid/image.png"
    relationship_id = document.part.relate_to(
        target, RELATIONSHIP_TYPE.IMAGE, is_external=True
    )
    blip = next(inline.iter(qn("a:blip")))
    del blip.attrib[qn("r:embed")]
    blip.set(qn("r:link"), relationship_id)
    path = tmp_path / "linked.docx"
    document.save(path)

    image = parse_docx(path)["body"]["paragraphs"][0]["images"][0]
    assert image["placement"] == "floating"
    assert image["reference_type"] == "link"
    assert image["external"] is True
    assert image["target"] == target
    assert image["sha256"] is None


@pytest.mark.parametrize(
    "fixture", sorted(FIXTURES.glob("*.docx")), ids=lambda path: path.stem
)
def test_existing_fixture_schema_and_package(fixture):
    parsed = parse_docx(fixture)
    assert parsed == parse_docx(fixture)
    assert (
        parsed["source"]["sha256"] == hashlib.sha256(fixture.read_bytes()).hexdigest()
    )
    with ZipFile(fixture) as archive:
        parts = {part["name"]: part for part in parsed["package"]["parts"]}
        assert parts.keys() == {
            entry.filename for entry in archive.infolist() if not entry.is_dir()
        }
        for name, part in parts.items():
            assert part["crc"] == f"{archive.getinfo(name).CRC:08x}"


@pytest.mark.parametrize("with_table", [False, True], ids=["text-only", "with-table"])
@pytest.mark.parametrize("with_image", [False, True], ids=["no-image", "with-image"])
@pytest.mark.parametrize("with_header", [False, True], ids=["no-header", "with-header"])
@pytest.mark.parametrize("italic", [False, True], ids=["plain", "italic"])
def test_generated_fixture_schema(
    tmp_path, with_table, with_image, with_header, italic
):
    document = Document()
    document.core_properties.title = "Tài liệu mẫu"
    paragraph = document.add_paragraph()
    paragraph.add_run("Kiểm tra").italic = italic
    if with_table:
        document.add_table(rows=1, cols=1).cell(0, 0).text = "Đã duyệt"
    if with_image:
        paragraph.add_run().add_picture(BytesIO(PNG))
    if with_header:
        document.sections[0].header.paragraphs[0].text = "Tiêu đề"
    path = tmp_path / "generated.docx"
    document.save(path)

    parsed = parse_docx(path)
    assert parsed == json.loads(json.dumps(parsed, ensure_ascii=False))
    assert parsed == parse_docx(path)
    assert parsed["schema_version"] == "normalized-document-v1"
    assert parsed["metadata"]["title"] == "Tài liệu mẫu"
    assert len(parsed["body"]["blocks"]) == 1 + with_table
    assert len(parsed["body"]["tables"]) == with_table
    normalized_paragraph = parsed["body"]["paragraphs"][0]
    assert normalized_paragraph["runs"][0]["style"]["italic"] is italic
    assert len(normalized_paragraph["images"]) == with_image
    assert (parsed["sections"][0]["headers"]["default"] is not None) == with_header


def test_inspect_cli_and_invalid_input(tmp_path):
    source = FIXTURES / "clean_vietnamese.docx"
    output = tmp_path / "nested" / "inspection.json"
    command = [sys.executable, "-m", "docforensics", "inspect-docx"]
    result = run(
        [*command, str(source), "-o", str(output)], check=False, capture_output=True
    )
    assert result.returncode == 0, result.stderr
    inspection = json.loads(output.read_text(encoding="utf-8"))
    parsed = parse_docx(source)
    assert inspection == {key: parsed[key] for key in ("source", "metadata", "package")}
    damaged = tmp_path / "damaged.docx"
    damaged.write_bytes(b"invalid")
    result = run([*command, str(damaged)], check=False, capture_output=True)
    assert result.returncode == 1
    assert b"Traceback" not in result.stderr


def test_parse_cli_prints_utf8_and_protects_input(tmp_path):
    source = tmp_path / "input.docx"
    source.write_bytes((FIXTURES / "clean_vietnamese.docx").read_bytes())
    original = source.read_bytes()
    command = [sys.executable, "-m", "docforensics.cli", "parse-docx", str(source)]
    result = run(command, check=False, capture_output=True)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout.decode("utf-8"))["body"]["paragraphs"][0][
        "text"
    ] == ("Biên bản kiểm tra tài liệu")
    result = run([*command, "-o", str(source)], check=False, capture_output=True)
    assert result.returncode == 2
    assert source.read_bytes() == original
