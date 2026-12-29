# ADR-001: DOCX Normalization First

## Status

Accepted

## Context

The system needs reliable evidence before exact diff, visual diff, semantic AI,
risk scoring, and report generation can be built. DOCX is the first supported
format, while PDF/OCR is deferred until the DOCX core is stable.

## Decision

Start with a deterministic DOCX parser that emits `normalized-document-v1`.
The parser extracts:

- source filename and SHA-256
- core metadata
- body paragraphs and runs
- basic paragraph/run styles
- simple tables
- DOCX package-part inventory

IDs are based on document order for the first milestone. Later milestones may
add stronger location identifiers when exact diff and provenance require them.

## Consequences

- Exact diff can operate over normalized JSON instead of raw OOXML.
- Tests can validate Vietnamese Unicode and stable ordering early.
- AI, UI, and risk scoring remain outside this milestone.
