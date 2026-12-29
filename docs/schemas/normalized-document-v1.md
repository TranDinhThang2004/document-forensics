# Normalized Document Schema v1

`normalized-document-v1` is the initial JSON contract emitted by the DOCX parser.

## Top-Level Shape

```json
{
  "schema_version": "normalized-document-v1",
  "source": {},
  "metadata": {},
  "body": {
    "paragraphs": [],
    "tables": [],
    "blocks": []
  },
  "sections": [],
  "styles": {},
  "numbering": {},
  "package": {
    "parts": [],
    "relationships": []
  }
}
```

## Source

- `filename`: original file name
- `sha256`: SHA-256 digest of the DOCX file bytes

## Paragraph

- `id`: stable order-based ID, for example `p-0000`
- `order`: zero-based body paragraph order
- `location`: machine-readable location, such as body paragraph index or table
  cell coordinates
- `text`: paragraph text
- `text_length`: paragraph text length in Python Unicode code points
- `style`: basic paragraph style information
- `numbering`: list instance ID and level from direct or inherited style
  properties, or null
- `runs`: ordered text runs
- `images`: ordered DrawingML image references in the paragraph
- `page_hints`: direct `break_before` setting, explicit page break count, and
  stored rendered page break count

## Run

- `id`: stable order-based ID, for example `p-0000-r-0000`
- `order`: zero-based run order inside the paragraph
- `text`: run text
- `char_start`: zero-based start offset inside the parent paragraph text
- `char_end`: exclusive end offset inside the parent paragraph text
- `text_length`: run text length in Python Unicode code points
- `style`: bold, italic, underline, font name, font size, color, and style name

Offsets include runs inside hyperlinks and use Python Unicode code points.

## Table

- `id`: stable order-based ID, for example `tbl-0000`
- `order`: zero-based table order
- `location`: table location in the document body
- `style`: table style ID/name and alignment when available
- `row_count`: number of extracted rows
- `column_count`: width of the layout grid in columns
- `rows`: ordered rows with ordered cells

## Table Row

- `id`: stable order-based row ID
- `order`: zero-based row order inside the table
- `cell_count`: number of physical cell elements in the row
- `cells`: ordered cells

## Table Cell

- `id`: stable order-based cell ID
- `location`: table, row, and column coordinates
- `row`: zero-based row index
- `column`: zero-based layout grid column where the cell starts
- `text`: full cell text
- `text_length`: cell text length in Python Unicode code points
- `grid_span`: horizontal grid span, defaults to `1`
- `vertical_merge`: vertical merge state when present
- `width_twips`: cell width in twentieths of a point when present
- `paragraphs`: normalized paragraphs inside the cell
- `tables`: nested tables, with `parent_cell_id` in their location
- `blocks`: ordered paragraph and table references inside the cell

Merged cells are represented by their physical cell elements. A horizontal
span occupies multiple grid columns, and a vertical continuation has its own
row coordinate and `vertical_merge: "continue"`.

## Block Order

Each `blocks` entry contains `id`, `type` (`paragraph` or `table`), and
zero-based `order` within its container. The ID resolves to the matching object
in the same container's `paragraphs` or `tables` list.

## Image Reference

- `id`: paragraph-local occurrence ID
- `relationship_id`: OOXML relationship ID, scoped to the containing part
- `reference_type`: `embed` or `link`
- `placement`: `inline` or `floating`
- `target`: internal package path or external link target
- `external`: relationship mode, or `null` if unresolved
- `sha256` and `content_type`: embedded part digest and MIME type
- `width_emu`, `height_emu`, and `alt_text`: drawing extent and description

External targets are recorded as strings. Digest and MIME fields are null
when there is no internal part.

## Section

Sections have an ID, order, start type, orientation, and ordered
`body_block_ids`. Page dimensions, margins, gutter, and header/footer distances
are in points. `different_first_page` and `odd_and_even_pages` record the
settings that control which variants apply.

The `headers` and `footers` maps use `default`, `first`, and `even` variants.
Each defined variant contains its part path, relationship ID, inheritance flag,
and the same paragraph/table/block lists used in the body. Undefined variants
are null.
Stored page-numbering properties and column layout are represented as normalized
XML under `page_numbering` and `columns`.

## Style and Numbering Definitions

`styles` maps style IDs to normalized OOXML definitions. `numbering` maps
list-instance IDs to the corresponding abstract definition and level overrides.
XML names are namespace-expanded and attributes are represented as maps.

## Package Part

- `order`: index in the ZIP inventory sorted by path
- `name`: path inside the DOCX zip package
- `size`: uncompressed size
- `compressed_size`: compressed size
- `crc`: ZIP CRC as hexadecimal
- `sha256`: SHA-256 of the uncompressed member content

Each relationship carries its owning `source` part (or `/` for the package
root), relationship `id`, `type`, `target` and `external` flag. Internal
targets are resolved to package paths relative to the owning part. External
targets retain their literal value.

## Compatibility and Scope

The v1 top-level fields and ordinary body and cell IDs are preserved. Readers
of older v1 output should treat block order, sections, images, page hints, and
nested table lists as optional. Merged-cell coordinates and hyperlink run offsets
reflect the more complete extraction described above.
Style definitions, numbering, relationship inventories, part SHA-256, and
extended formatting and metadata fields are additive v1 fields.

Page-break hints reflect what is stored in OOXML. Computing actual page numbers
requires rendering. Image extraction covers DrawingML picture references.
