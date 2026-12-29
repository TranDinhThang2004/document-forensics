import json
from pathlib import Path

from docx import Document

from docforensics.fingerprint import fingerprint_document, fingerprint_docx
from docforensics.pdf_adapter import ocr_status, parse_pdf
from docforensics.provenance import ProvenanceStore

FIXTURE = Path(__file__).parents[1] / "fixtures" / "docx" / "clean_vietnamese.docx"


def test_real_docx_core_noise_and_direct_formatting(tmp_path):
    first = tmp_path / "first.docx"
    second = tmp_path / "second.docx"
    document = Document()
    run = document.add_paragraph("Điều khoản").runs[0]
    document.save(first)
    document.core_properties.last_modified_by = "Editor"
    document.save(second)
    baseline = fingerprint_docx(first)
    assert baseline == fingerprint_docx(second)
    run.bold = True
    document.save(second)
    changed = fingerprint_docx(second)
    assert baseline["components"]["styles"] != changed["components"]["styles"]
    assert baseline["components"]["content"] == changed["components"]["content"]


def test_fingerprint_is_deterministic_and_has_independent_components():
    document = json.loads(
        json.dumps(
            __import__(
                "docforensics.parsers.docx_parser", fromlist=["parse_docx"]
            ).parse_docx(FIXTURE),
            ensure_ascii=False,
        )
    )
    first = fingerprint_document(document)
    second = fingerprint_document(document)
    assert first == second
    assert set(first["components"]) == {
        "content",
        "structure",
        "styles",
        "media",
        "metadata",
        "package",
    }
    document["metadata"]["modified"] = "2026-12-16T00:00:00+00:00"
    assert fingerprint_document(document) == first
    document["body"]["paragraphs"][0]["text"] = "Nội dung khác"
    assert (
        fingerprint_document(document)["components"]["content"]
        != first["components"]["content"]
    )
    assert fingerprint_docx(FIXTURE)["fingerprint"] == first["fingerprint"]


def test_fingerprint_changes_style_and_media_components_only_when_relevant():
    document = {"metadata": {}, "body": {"paragraphs": [], "blocks": [], "tables": []}}
    first = fingerprint_document(document)
    document["styles"] = {"Normal": {"font": "Arial"}}
    second = fingerprint_document(document)
    assert second["components"]["styles"] != first["components"]["styles"]
    assert second["components"]["content"] == first["components"]["content"]


def test_provenance_store_links_versions_and_parents(tmp_path):
    store = ProvenanceStore(tmp_path / "provenance.sqlite3")
    document_id = store.add_document("sample.docx")
    first = store.add_version(document_id, FIXTURE)
    modified = tmp_path / "modified.docx"
    document = Document(str(FIXTURE))
    document.add_paragraph("Phiên bản hai")
    document.save(modified)
    second = store.add_version(document_id, modified, parent_id=first)
    history = store.history(document_id)
    assert [row["id"] for row in history] == [str(first), str(second)]
    assert history[1]["parent_id"] == str(first)
    assert history[0]["fingerprint"] != history[1]["fingerprint"]
    assert (
        json.loads(history[0]["payload"])["schema_version"] == "document-fingerprint-v1"
    )


def test_pdf_text_adapter_and_ocr_status(tmp_path):
    import pymupdf

    path = tmp_path / "sample.pdf"
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), "Tai lieu PDF mau")
    document.save(path)
    document.close()
    normalized = parse_pdf(path)
    assert normalized["schema_version"] == "normalized-document-v1"
    assert normalized["adapter"] == "pdf-text-pymupdf"
    assert "Tai lieu PDF mau" in normalized["body"]["paragraphs"][0]["text"]
    assert normalized["body"]["paragraphs"][0]["confidence"] is None
    assert "available" in ocr_status()
