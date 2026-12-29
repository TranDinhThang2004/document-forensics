# Exact Diff Report and Change Event v1

`compare_docx(original, modified)` compares two DOCX paths.
`compare_documents(original, modified)` accepts two `normalized-document-v1`
objects. Both return the same JSON-serializable report.

## Report

- `schema_version` is `change-report-v1`.
- `event_schema_version` is `change-event-v1`.
- `original` and `modified` contain the source filename and SHA-256.
- `options.ignore_metadata` contains the sorted names of suppressed metadata fields.
- `summary` contains `total` and counts `by_type`.
- `changes` contains the ordered events. An identical pair yields an empty list.

## ChangeEvent

| Field | Value |
|---|---|
| `id` | Zero-based sequence ID within the report, for example `chg-000000`. |
| `type` | A dotted event name from the families below. |
| `location` | `original` and `modified` normalized coordinates with node IDs. An absent node has a null location. Image locations also carry `paragraph_id`. |
| `original`, `modified` | Before and after values for the event type. An absent node has a null value. |
| `evidence` | Comparison level or method, changed fields, or changed text ranges, depending on the family. |
| `source` | `exact_diff`. |

### Text and runs

Text values contain `text`, `char_start`, `char_end`, and the overlapping
`runs`. Offsets are zero-based Unicode code point positions in the respective
paragraph, with an exclusive end. Each run entry contains its ID, clipped
text and offsets, and the parser's style properties. An inline insertion or
deletion has a zero-width span on one side. A whole-paragraph insertion or
deletion has a null value on the absent side.

### Tables

Table addition and removal report the table shape and physical cells and emit
separately located cell events. Each cell event records text, horizontal span,
vertical merge state, and width. A modified cell's `evidence.text_ranges`
gives changed spans relative to the cell text. The corresponding fragments
carry paragraph IDs and paragraph-local run offsets. Table locations follow
the normalized grid, and nested tables carry the ID of their parent cell.

### Images

An image event records the normalized relationship ID, target, SHA-256 for
embedded media, dimensions, placement, reference mode, and other normalized
image attributes. The comparison uses the embedded hash or external target
with drawing dimensions, placement, reference mode, and content type.
Renumbering internal media paths or relationship IDs alone produces zero image
events. Image coordinates use the containing paragraph and occurrence ID.

## Alignment and scope

Within each body or cell container, ordered exact matches anchor paragraph,
table, row, and image alignment. The comparator pairs unmatched items between
anchors by position. Repeated content and mixed insertions and substitutions
between the same anchors can have multiple plausible alignments. Cell
correspondence within an aligned row uses the starting grid column.

Content events use `text.insertion|deletion|replacement`,
`table.added|removed`, `table.cell.added|removed|modified`, and
`image.added|removed|modified`. Text, table, image and formatting events
inside headers/footers also carry a story kind, variant and section coordinate.
Shared inherited parts are compared once per original/modified part pair.

## Formatting and document structure

| Event family | Evidence and alignment |
|---|---|
| `format.run.modified` | Changed direct font, size, color, emphasis, and character style fields. Ranges are aligned on shared text, so a run split with identical formatting produces no formatting event. Text edits carry the styles of their own affected fragments. |
| `format.paragraph.modified`, `format.table.modified` | Changed direct alignment, layout and style assignment fields available in the normalized data. |
| `style.definition.added\|removed\|modified` | Named OOXML style definitions matched by style ID, including font and based-on references. |
| `metadata.modified` | A named core property and its before/after values. All extracted fields are compared by default. Supply `ignore_metadata` or repeat `--ignore-metadata FIELD` to suppress selected property events. |
| `numbering.paragraph.modified`, `numbering.definition.added\|removed\|modified` | Paragraph numbering resolved through direct or inherited style properties, level and normalized list definition with overrides. Definition events are keyed by `numId`. |
| `section.added\|removed\|modified`, `section.membership.modified` | Page layout and settings by section order. When section counts match, aligned body blocks that change sections have their own events. |
| `header.added\|removed\|modified`, `footer.added\|removed\|modified` | Section variant bindings and inheritance changes. Content edits are emitted separately as text, table, image, and formatting events with story context. |
| `package.part.added\|removed\|modified` | Package path and byte-level evidence. Content SHA-256 is independent of ZIP order and compression. Older v1 JSON uses CRC and size when a digest is absent. |
| `package.relationship.added\|removed\|modified` | Relationships are matched first by source, type, target and mode. Remaining relationships are matched by source and relationship ID for retargeting. External links are compared as stored strings. |

A content edit may also change the bytes of its OOXML part. Report totals count
events across both levels. Metadata ignores apply to the metadata layer and
retain raw package evidence. This baseline compares stored properties and named
style definitions. Resolving their final rendered appearance and cross-block
move identity requires further analysis.

Older normalized v1 inputs can omit styles, numbering, relationship inventories
and other additive fields. Comparison of an optional feature that requires
those fields uses the evidence available on both sides.
