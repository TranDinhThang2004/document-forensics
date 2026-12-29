"""Optional PDF text adapter using PyMuPDF."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any


def parse_pdf(path: str | Path) -> dict[str, Any]:
    try:
        import pymupdf
    except ImportError as error:
        raise RuntimeError("Install pymupdf to parse PDF files.") from error
    pdf_path = Path(path)
    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError(f"Expected a .pdf file, got: {pdf_path}")
    digest = hashlib.sha256(pdf_path.read_bytes()).hexdigest()
    paragraphs = []
    with pymupdf.open(pdf_path) as document:
        for page_number, page in enumerate(document, start=1):
            text = page.get_text("text").strip()
            paragraphs.append(
                {
                    "id": f"p-{page_number - 1:04d}",
                    "order": page_number - 1,
                    "location": {"scope": "pdf_page", "page_number": page_number},
                    "text": text,
                    "text_length": len(text),
                    "style": {},
                    "runs": [],
                    "images": [],
                    "confidence": None,
                    "source": "pdf_text",
                }
            )
    return {
        "schema_version": "normalized-document-v1",
        "source": {"filename": pdf_path.name, "sha256": digest},
        "metadata": {},
        "body": {
            "paragraphs": paragraphs,
            "tables": [],
            "blocks": [
                {
                    "id": paragraph["id"],
                    "type": "paragraph",
                    "order": paragraph["order"],
                }
                for paragraph in paragraphs
            ],
        },
        "sections": [],
        "styles": {},
        "numbering": {},
        "package": {"parts": [], "relationships": []},
        "adapter": "pdf-text-pymupdf",
    }


def ocr_status() -> dict[str, Any]:
    """Report OCR availability without silently pretending PDF text is OCR."""
    try:
        import pytesseract
    except ImportError:
        return {
            "available": False,
            "engine": None,
            "reason": "pytesseract is not installed",
        }
    try:
        version = pytesseract.get_tesseract_version()
    except (OSError, RuntimeError) as error:  # pragma: no cover - machine dependent
        return {"available": False, "engine": "tesseract", "reason": str(error)}
    return {"available": True, "engine": "tesseract", "version": str(version)}
