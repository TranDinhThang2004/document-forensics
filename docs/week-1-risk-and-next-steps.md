# Week 1 Risk and Next Steps

## Completed

- Initialized repository structure
- Added DOCX parser spike
- Added normalized-document-v1 schema
- Added CLI parse-docx command
- Added DOCX fixtures
- Added parser tests
- Verified Vietnamese Unicode support

## Current Limitations

- Images are not extracted as first-class objects yet
- Headers and footers are not extracted yet
- Sections are not extracted yet
- Paragraphs and tables are not preserved in full interleaved body order yet
- Exact diff is not implemented yet
- Visual diff is not implemented yet
- Fingerprint/provenance is not implemented yet

## Next Week

- Harden paragraph/run/table parser
- Add image extraction and media hash
- Add metadata/package inspector improvements
- Prepare for exact diff schema