# Analyze API v1

The local upload form is at `/`. `GET /history` lists saved comparisons.
New reports add `semantic` (paragraph/cell scores linked by change IDs),
`risk` (rule contributions), and `versions` (the two submitted versions).
Legacy reports default to empty lists and null risk. Each successful result
contains its own SQLite file. `GET /analyze/{analysis_id}/versions` reads it.
The viewer supports JSON download and a print layout containing all page pairs.

`POST /analyze` takes a multipart request with two DOCX files named `original`
and `modified`. A successful response includes:

| Field | Content |
|---|---|
| `schema_version` | `analysis-v1`. |
| `analysis_id` | UUID for this analysis. |
| `report_url` | Same-origin path to `GET /analyze/{analysis_id}`. |
| `viewer_url` | Same-origin path to the page comparison viewer. |
| `exact_diff` | Existing [change report](change-event-v1.md). |
| `visual_diff` | Render DPI and the ordered list of aligned page pairs. |

Each page pair carries `order` (one-based), `status` (`unchanged`, `modified`,
`added` or `removed`), `original` and `modified` page assets, and a
`difference_url` for the highlighted PNG. An asset gives its one-based
`page_number`, image `width` and `height`, and URL. The missing side of an
added or removed pair is null.

The overlay and `regions` use top-left-origin pixel coordinates on a
`canvas_width` by `canvas_height` canvas at 120 DPI. Region coordinates
`[x0, y0, x1, y1]` have exclusive right and bottom edges. Adjacent dirty
tiles are merged into regions. The regions outline evidence for review, and
`changed_pixels` counts actual changed pixels, including exposed page area
after a size change. An added or removed page counts its entire area.

Alignment preserves page order and uses exact rendered matches plus page text
and thumbnail similarity to place insertions and deletions. Repeated or
heavily repaginated pages can have several plausible alignments. Pages are
compared at their original scale from the top-left corner. Results depend on
the converter and fonts installed on the server.

The service saves successful reports and PNGs under `outputs/visual-diff`
by default. Set `DOCFORENSICS_OUTPUT_DIR` before starting the API to change
that location. Asset names are deterministic within a result, and report
URLs use a distinct UUID for each analysis. Uploaded DOCX files, intermediate
PDFs and per-job conversion files are temporary.

Each upload is limited to 20 MiB and 150 MiB uncompressed, and each document
can render up to 80 pages at up to 12 million pixels per page. Invalid
documents and render failures return HTTP 422, oversized uploads return
413, and a missing or unconfigured renderer returns 503. This API and viewer
are intended for a local demo with trusted files.
