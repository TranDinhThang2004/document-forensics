# Fingerprint and Provenance v1

fingerprint_docx produces document-fingerprint-v1 using SHA-256 over canonical
JSON. The normalized-components-2 profile covers body, nested cells and shared
header/footer stories. Compare hashes only within the same profile.
The package component excludes docProps/core.xml because the metadata
component hashes its selected properties. The source SHA-256 covers all bytes.
It returns hashes for content, structure, styles, media,
metadata and package members, followed by a composite fingerprint. Volatile
core properties such as modified time, last modifier, revision and last printed
time are excluded from the metadata component. A meaningful change therefore
identifies its affected component.

ProvenanceStore is a small SQLite repository with documents and linked versions.
Each version records the source SHA-256, composite fingerprint, normalized
fingerprint payload, creation time and optional parent version. It provides a
history query ordered by creation time and insertion order.

The PDF adapter emits normalized-document-v1 paragraph objects from selectable
PDF text using PyMuPDF. Its confidence is null because PDF text extraction does
not provide OCR confidence. ocr_status reports whether pytesseract and a
Tesseract executable are available. Scanned-PDF OCR is an optional follow-up
and is not silently substituted for selectable text.
