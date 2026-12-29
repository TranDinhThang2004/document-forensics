import hashlib
import json
import struct
import sys
import zlib
from io import BytesIO
from pathlib import Path
from subprocess import run

import pytest
from docx import Document
from docx.shared import Inches

from docforensics.exact_diff import compare_documents, compare_docx
from docforensics.parsers.docx_parser import parse_docx


def _save_pair(tmp_path, original, modified):
    paths = tmp_path / "original.docx", tmp_path / "modified.docx"
    for document, path in zip((original, modified), paths):
        document.save(path)
    return paths


def _content_events(report):
    return [
        event
        for event in report["changes"]
        if event["type"].startswith(("text.", "table.", "image."))
        and "story"
        not in (event["location"]["original"] or event["location"]["modified"])
    ]


def _png(red):
    header = bytes.fromhex(
        "89504e470d0a1a0a0000000d4948445200000001000000010802000000907753de"
    )
    chunks = ((b"IDAT", zlib.compress(bytes((0, red, 0, 0)))), (b"IEND", b""))
    return header + b"".join(
        struct.pack(">I", len(data))
        + kind
        + data
        + struct.pack(">I", zlib.crc32(kind + data))
        for kind, data in chunks
    )


def test_text_changes_keep_independent_locations_and_run_boundaries(tmp_path):
    original, modified = Document(), Document()
    original.add_paragraph("Bỏ dòng này")
    for document in (original, modified):
        document.add_paragraph("Mốc đầu")
        paragraph = document.add_paragraph("Giá ")
        if document is original:
            paragraph.add_run("12")
            paragraph.add_run("3").bold = True
        else:
            paragraph.add_run("456").italic = True
        paragraph.add_run(" đồng")
        document.add_paragraph("Mốc cuối")
    modified.add_paragraph("Thêm dòng mới")
    report = compare_docx(*_save_pair(tmp_path, original, modified))

    deleted, replaced, added = _content_events(report)
    assert [event["type"] for event in _content_events(report)] == [
        "text.deletion",
        "text.replacement",
        "text.insertion",
    ]
    assert deleted["modified"] is None
    assert added["original"] is None
    assert replaced["location"]["original"]["paragraph_index"] == 2
    assert replaced["location"]["modified"]["paragraph_index"] == 1
    assert replaced["original"]["text"] == "123"
    assert replaced["modified"]["text"] == "456"
    assert [
        (run["char_start"], run["char_end"]) for run in replaced["original"]["runs"]
    ] == [
        (4, 6),
        (6, 7),
    ]
    assert replaced["original"]["runs"][1]["style"]["bold"] is True
    assert replaced["modified"]["runs"][0]["style"]["italic"] is True
    assert len(_content_events(report)) == 3


@pytest.mark.parametrize(
    ("before", "after", "kind", "old_text", "new_text"),
    [
        ("Ký hợp đồng", "Ký lại hợp đồng", "text.insertion", "", "lại "),
        ("Ký lại hợp đồng", "Ký hợp đồng", "text.deletion", "lại ", ""),
    ],
)
def test_inline_edits(tmp_path, before, after, kind, old_text, new_text):
    original, modified = Document(), Document()
    original.add_paragraph(before)
    modified.add_paragraph(after)
    (event,) = _content_events(compare_docx(*_save_pair(tmp_path, original, modified)))
    assert (event["type"], event["original"]["text"], event["modified"]["text"]) == (
        kind,
        old_text,
        new_text,
    )


def test_table_edit_localization_and_row_alignment(tmp_path):
    original, modified = Document(), Document()
    for document, values in (
        (original, ["Bỏ", "Giữ", "123", "Mốc"]),
        (modified, ["Giữ", "456", "Mốc", "Thêm"]),
    ):
        table = document.add_table(rows=len(values), cols=1)
        for row, value in zip(table.rows, values):
            row.cells[0].text = value

    report = compare_docx(*_save_pair(tmp_path, original, modified))
    removed, replaced, added = _content_events(report)
    assert [event["type"] for event in _content_events(report)] == [
        "table.cell.removed",
        "table.cell.modified",
        "table.cell.added",
    ]
    assert removed["original"]["text"] == "Bỏ"
    assert added["modified"]["text"] == "Thêm"
    before = replaced["location"]["original"]
    after = replaced["location"]["modified"]
    assert (before["row_index"], after["row_index"], after["column_index"]) == (2, 1, 0)
    assert (
        replaced["evidence"]["text_ranges"][0]["modified_fragments"][0]["runs"][0][
            "text"
        ]
        == "456"
    )


def test_nested_table_id_in_change_location(tmp_path):
    original, modified = Document(), Document()
    for doc, text in ((original, "Cũ"), (modified, "Mới")):
        cell = doc.add_table(rows=1, cols=1).cell(0, 0)
        cell.add_table(rows=1, cols=1).cell(0, 0).text = text
    (event,) = _content_events(compare_docx(*_save_pair(tmp_path, original, modified)))
    assert event["type"] == "table.cell.modified"
    assert (
        event["location"]["modified"]["parent_cell_id"] == "tbl-0000-row-0000-cell-0000"
    )
    assert event["modified"]["text"] == "Mới"


def test_image_diff_anchors_shared_images_and_detects_hash_and_size(tmp_path):
    original, modified = Document(), Document()
    for document, images in (
        (original, [(11, 1), (22, 1), (33, 1), (44, 1)]),
        (modified, [(22, 1), (55, 1), (44, 1), (66, 2)]),
    ):
        paragraph = document.add_paragraph("Hình")
        for red, width in images:
            paragraph.add_run().add_picture(BytesIO(_png(red)), width=Inches(width))
    paths = _save_pair(tmp_path, original, modified)
    report = compare_docx(*paths)
    removed, replaced, added = _content_events(report)
    assert [event["type"] for event in _content_events(report)] == [
        "image.removed",
        "image.modified",
        "image.added",
    ]
    assert removed["original"]["sha256"] == hashlib.sha256(_png(11)).hexdigest()
    assert replaced["original"]["sha256"] == hashlib.sha256(_png(33)).hexdigest()
    assert replaced["modified"]["sha256"] == hashlib.sha256(_png(55)).hexdigest()
    assert added["modified"]["width_emu"] == int(Inches(2))
    assert replaced["location"]["modified"]["paragraph_id"] == "p-0000"
    assert replaced["location"]["modified"]["id"] == "p-0000-img-0001"
    assert report == compare_docx(*paths)


def test_image_resize_in_added_or_existing_tables(tmp_path):
    original, modified = Document(), Document()
    for document, width in ((original, 1), (modified, 2)):
        cell = document.add_table(rows=1, cols=1).cell(0, 0)
        cell.paragraphs[0].add_run().add_picture(BytesIO(_png(88)), width=Inches(width))
    modified.add_table(rows=1, cols=1).cell(0, 0).text = "Mới"
    image, table, cell = _content_events(
        compare_docx(*_save_pair(tmp_path, original, modified))
    )
    assert image["type"] == "image.modified"
    assert image["original"]["sha256"] == image["modified"]["sha256"]
    assert image["original"]["width_emu"] != image["modified"]["width_emu"]
    assert image["location"]["modified"]["scope"] == "table_cell"
    assert table["type"] == "table.added"
    assert cell["type"] == "table.cell.added"


def test_same_document_and_internal_package_noise(tmp_path):
    original, modified = Document(), Document()
    for document in (original, modified):
        paragraph = document.add_paragraph("Giữ nội dung")
        paragraph.add_run().add_picture(BytesIO(_png(42)), width=Inches(1))
    modified.core_properties.title = "Tiêu đề khác"
    modified.sections[0].header.paragraphs[0].text = "Tiêu đề chạy"
    modified.paragraphs[0].runs[0].bold = True
    first, second = _save_pair(tmp_path, original, modified)
    assert compare_docx(first, first)["summary"] == {"total": 0, "by_type": {}}
    assert _content_events(compare_docx(first, second)) == []


def test_old_normalized_json_and_schema_rejection():
    fixture = (
        Path(__file__).resolve().parents[1] / "fixtures" / "docx" / "simple_table.docx"
    )
    parsed = parse_docx(fixture)
    legacy = json.loads(json.dumps(parsed))
    legacy.pop("sections")
    legacy["body"].pop("blocks")
    legacy["body"]["paragraphs"][0].pop("images")
    assert compare_documents(legacy, parsed)["changes"] == []
    with pytest.raises(ValueError, match="normalized-document-v1"):
        compare_documents({"schema_version": "unknown"}, parsed)


def test_serialized_events_have_consistent_locations_and_reconstruct_text(tmp_path):
    original, modified = Document(), Document()
    before = "ABC - keep one - DEF - keep two - GHI"
    after = "123 - keep one - DEFX - keep two - "
    original.add_paragraph(before)
    modified.add_paragraph(after)
    report = json.loads(
        json.dumps(compare_docx(*_save_pair(tmp_path, original, modified)))
    )

    changes = report["changes"]
    assert {"text.insertion", "text.deletion", "text.replacement"} == {
        event["type"] for event in _content_events(report)
    }
    assert sum(report["summary"]["by_type"].values()) == len(changes)
    for index, event in enumerate(changes):
        assert event.keys() == {
            "id",
            "type",
            "location",
            "original",
            "modified",
            "evidence",
            "source",
        }
        assert event["id"] == f"chg-{index:06d}"
        assert event["source"] == "exact_diff"
    for event in _content_events(report):
        for side, paragraph in (("original", before), ("modified", after)):
            assert event["location"][side]["id"] == "p-0000"
            fragment = event[side]
            assert (
                paragraph[fragment["char_start"] : fragment["char_end"]]
                == fragment["text"]
            )

    rebuilt = before
    for event in reversed(_content_events(report)):
        left = event["original"]
        rebuilt = (
            rebuilt[: left["char_start"]]
            + event["modified"]["text"]
            + rebuilt[left["char_end"] :]
        )
    assert rebuilt == after


def test_compare_cli_text_json_and_input_protection(tmp_path):
    original, modified = Document(), Document()
    original.add_paragraph("Cũ")
    modified.add_paragraph("Mới")
    paths = _save_pair(tmp_path, original, modified)
    command = [sys.executable, "-m", "docforensics", "compare-docx", *map(str, paths)]
    text = run(command, capture_output=True, check=True).stdout.decode("utf-8")
    assert "Mới" in text
    assert "text.replacement" in text
    output = tmp_path / "report.json"
    run([*command, "-o", str(output)], capture_output=True, check=True)
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload == compare_docx(*paths)
    assert payload["event_schema_version"] == "change-event-v1"
    raw = run([*command, "--format", "json"], capture_output=True, check=True).stdout
    assert json.loads(raw) == payload
    for path in paths:
        result = run([*command, "-o", str(path)], capture_output=True, check=False)
        assert result.returncode != 0
