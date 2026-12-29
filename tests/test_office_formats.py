from pathlib import Path

import pymupdf
import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook

from docforensics import format_worker
from docforensics.api import create_app
from docforensics.fingerprint import fingerprint_document
from docforensics.formats import compare_records, read_document

ROOT = Path(__file__).resolve().parents[1] / "fixtures/office"


@pytest.mark.parametrize(
    ("ext", "types", "findings"),
    [
        (
            "xlsx",
            {"formula.modified", "format.added", "visibility.modified"},
            {"hidden_column", "hidden_row", "hidden_sheet", "formula"},
        ),
        (
            "pptx",
            {"slide.added", "visibility.modified", "format.modified"},
            {"hidden_slide", "speaker_notes"},
        ),
        (
            "pdf",
            {"structure.added", "metadata.modified", "media.modified"},
            {"media", "comment"},
        ),
    ],
)
def test_evidence_and_inspection(tmp_path, ext, types, findings):
    path = ROOT / ("modified." + ext)
    a, b = read_document(ROOT / ("original." + ext)), read_document(path)
    assert not compare_records(a, a)["changes"]
    events = compare_records(a, b)["changes"]
    assert types <= {e["type"] for e in events}
    assert any(
        e["type"] == "text.replacement" and "10 days" in e["modified"]["text"]
        for e in events
    )
    assert all(
        (e["location"]["original"] or e["location"]["modified"])["label"]
        for e in events
    )
    assert (
        fingerprint_document(a)["components"]["content"]
        != fingerprint_document(b)["components"]["content"]
    )
    with TestClient(create_app(tmp_path)) as client:
        response = client.post(
            "/api/inspect", files={"original": (path.name, path.read_bytes())}
        )
        assert response.status_code == 200, response.text
        report = response.json()
        assert report["format"] == ext.upper()
        assert findings <= report["counts"].keys()
        assert (
            client.get("/api/evidence/" + report["analysis_id"]).json()["status"]
            == "verified"
        )


def test_wrong_extension_mixed_and_corrupt(tmp_path):
    book = (ROOT / "original.xlsx").read_bytes()
    with TestClient(create_app(tmp_path)) as client:
        for name in ("bad.pdf", "bad.docx", "bad.pptx", "bad.xls"):
            assert (
                client.post(
                    "/api/inspect", files={"original": (name, book)}
                ).status_code
                == 422
            )
        assert (
            client.post(
                "/api/analyze",
                files={
                    "original": ("a.xlsx", book),
                    "modified": ("b.pdf", b"%PDF-bad"),
                },
            ).status_code
            == 422
        )
        assert (
            client.post(
                "/api/inspect", files={"original": ("bad.pdf", b"%PDF-bad")}
            ).status_code
            == 422
        )


def test_excel_type_and_formula_replaced_by_literal(tmp_path):
    docs = []
    for i in range(2):
        book = Workbook()
        book.active["A1"] = 1 if not i else "1"
        book.active["B1"] = "=1+1" if not i else 2
        path = tmp_path / f"{i}.xlsx"
        book.save(path)
        docs.append(read_document(path))
    changes = compare_records(*docs)["changes"]
    assert any(c["type"] == "formula.modified" for c in changes)
    assert any(
        c["type"] == "text.replacement" and c["original"] != c["modified"]
        for c in changes
    )


def test_scan_without_language_data(monkeypatch, tmp_path):
    monkeypatch.setattr(format_worker, "TESSDATA", tmp_path)
    worker = format_worker.Evidence(ROOT / "modified.pdf")
    worker.pdf()
    assert worker.data["counts"]["scan_unread"] == 1
    assert not worker.data["counts"]["ocr"]


def test_ocr_if_installed():
    if not (format_worker.TESSDATA / "eng.traineddata").exists():
        pytest.skip("Run scripts/setup_ocr.py to enable OCR")
    worker = format_worker.Evidence(ROOT / "modified.pdf")
    worker.pdf()
    assert any(
        f["kind"] == "ocr" and "10 days" in f["text"] for f in worker.data["findings"]
    )


def test_unsigned_pdf_field(tmp_path):
    path = tmp_path / "empty.pdf"
    with pymupdf.open() as doc:
        page = doc.new_page()
        widget = pymupdf.Widget()
        widget.field_name = "Signature"
        widget.field_type = pymupdf.PDF_WIDGET_TYPE_SIGNATURE
        widget.rect = pymupdf.Rect(20, 20, 140, 70)
        page.add_widget(widget)
        doc.save(path)
    data = read_document(path)
    assert data["counts"]["empty_signature"] == 1
    assert "signature_part" not in data["counts"]
