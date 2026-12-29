"""Generate narrow, independently verified DOCX edits for structured fixtures."""

import re
import shutil
from dataclasses import asdict, dataclass
from hashlib import sha256 as hash_bytes
from pathlib import Path
from typing import Protocol

from docx.document import Document as WordDocument
from docx.image.exceptions import UnrecognizedImageError
from docx.image.image import Image
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor
from docx.table import _Cell
from docx.text.run import Run

from .dataset_io import new_output, write_json
from .docx_io import (
    check_input_file,
    open_docx,
    replace_package_part,
    write_edited_docx,
)
from .generator import (
    INVALID_EDIT_CHARACTERS,
    WORD_PARAGRAPH_CHILDREN,
    is_plain_run,
    sha256,
)
from .graphics import progress_image
from .templates import SOURCE_ID


class StructuredEdit(Protocol):
    """A controlled edit that verifies its result and reports observable values."""

    change_type: str

    def apply(self, original: Path, modified: Path) -> dict[str, object]:
        """Write the modified file and return the observable evidence."""
        ...


@dataclass(frozen=True)
class CellAddress:
    """One level of zero-based table, row and grid-column coordinates."""

    table: int
    row: int
    column: int


def _table_cell(document: WordDocument, path: tuple[CellAddress, ...]) -> _Cell:
    tables = document.tables
    for location in path:
        if min(location.table, location.row, location.column) < 0:
            raise ValueError("Table, row and grid column must be non-negative")
        try:
            row = tables[location.table].rows[location.row]
            local_column = location.column - row.grid_cols_before
            if local_column < 0:
                raise IndexError
            cell = row.cells[local_column]
        except IndexError as exc:
            raise ValueError(f"Table cell is out of bounds: {location}") from exc
        if cell.grid_span != 1 or cell._tc.vMerge is not None:
            raise ValueError(f"Merged target cells are unsupported: {location}")
        tables = cell.tables
    return cell


@dataclass(frozen=True)
class TableEdit:
    """Replace the text in one plain cell, possibly in a nested table."""

    path: tuple[CellAddress, ...]
    before: str
    after: str
    change_type = "table_cell_edit"

    def apply(self, original: Path, modified: Path) -> dict[str, object]:
        """Validate the old text and preserve the target run's formatting."""
        if (
            not self.path
            or self.before == self.after
            or INVALID_EDIT_CHARACTERS.search(self.after)
        ):
            raise ValueError(
                "An effective single-line change and cell path are required"
            )
        document = open_docx(original)
        cell = _table_cell(document, self.path)
        if cell.tables or len(cell.paragraphs) != 1 or cell.text != self.before:
            raise ValueError(
                "Expected exactly one plain target paragraph matching before"
            )
        paragraph = cell.paragraphs[0]
        runs = paragraph.runs
        if (
            any(child.tag not in WORD_PARAGRAPH_CHILDREN for child in paragraph._p)
            or len(runs) != 1
            or not is_plain_run(runs[0])
            or runs[0].text != self.before
        ):
            raise ValueError("Table edits require exactly one plain text run")
        runs[0].text = self.after
        write_edited_docx(original, document, modified)
        if _table_cell(open_docx(modified), self.path).text != self.after:
            raise ValueError("Table modification did not survive reopening")
        return {
            "location": {"table_path": [asdict(item) for item in self.path]},
            "before": self.before,
            "after": self.after,
        }


def png_snapshot(document: WordDocument, index: int) -> dict[str, str | int]:
    """Read the media part, hash and display geometry of one embedded PNG."""
    if not 0 <= index < len(document.inline_shapes):
        raise ValueError(f"Inline image index is out of bounds: {index}")
    shape = document.inline_shapes[index]
    blips = shape._inline.xpath(".//a:blip")
    relation = blips[0].get(qn("r:embed")) if len(blips) == 1 else None
    part = document.part.related_parts.get(relation)
    if part is None or part.content_type != "image/png":
        raise ValueError("Expected a single embedded PNG picture")
    return {
        "part": str(part.partname).lstrip("/"),
        "sha256": hash_bytes(part.blob).hexdigest(),
        "width_emu": int(shape.width),
        "height_emu": int(shape.height),
    }


@dataclass(frozen=True)
class ImageEdit:
    """Replace a synthetic chart asset while retaining drawing relationships."""

    index: int
    before_percent: int
    after_percent: int
    change_type = "image_replacement"

    def apply(self, original: Path, modified: Path) -> dict[str, object]:
        """Replace an existing media part and check its hash and display size."""
        if self.before_percent == self.after_percent:
            raise ValueError("Image replacement must change the chart")
        before = png_snapshot(open_docx(original), self.index)
        expected_digest = hash_bytes(
            progress_image(self.before_percent).getvalue()
        ).hexdigest()
        if before["sha256"] != expected_digest:
            raise ValueError(
                "The embedded image did not match the expected source chart"
            )
        replacement = progress_image(self.after_percent).getvalue()
        try:
            image = Image.from_blob(replacement)
        except UnrecognizedImageError as exc:
            raise ValueError("Unable to recognize the replacement PNG") from exc
        if image.content_type != "image/png":
            raise ValueError("Replacement content must be PNG")
        replace_package_part(original, modified, str(before["part"]), replacement)
        after = png_snapshot(open_docx(modified), self.index)
        if after != {**before, "sha256": hash_bytes(replacement).hexdigest()}:
            raise ValueError(
                "Reopened image differs from expected media or display geometry"
            )
        return {
            "location": {"inline_index": self.index, "scope": "shared_media_part"},
            "before": {**before, "chart_percent": self.before_percent},
            "after": {**after, "chart_percent": self.after_percent},
        }


@dataclass(frozen=True)
class FormatEdit:
    """Change one direct formatting attribute while keeping text intact."""

    paragraph_text: str
    run_index: int
    attribute: str
    value: bool | int | str
    change_type = "run_formatting"

    def _value(self, run: Run) -> bool | int | float | str | None:
        if self.attribute == "bold":
            return run.bold
        if self.attribute == "italic":
            return run.italic
        if self.attribute == "size_pt":
            size = run.font.size
            return size.pt if size is not None else None
        rgb = run.font.color.rgb
        return str(rgb) if rgb is not None else None

    def _set_value(self, run: Run) -> None:
        if self.attribute in {"bold", "italic"} and isinstance(self.value, bool):
            setattr(run, self.attribute, self.value)
        elif (
            self.attribute == "size_pt"
            and type(self.value) is int
            and 1 <= self.value <= 200
        ):
            run.font.size = Pt(self.value)
        elif (
            self.attribute == "color_rgb"
            and isinstance(self.value, str)
            and re.fullmatch(r"[0-9A-F]{6}", self.value)
        ):
            run.font.color.rgb = RGBColor.from_string(self.value)
        else:
            raise ValueError(
                f"Unsupported formatting attribute or value: {self.attribute}"
            )

    def apply(self, original: Path, modified: Path) -> dict[str, object]:
        """Find one paragraph, record direct values and verify the reopened run."""
        document = open_docx(original)
        matches = [
            index
            for index, paragraph in enumerate(document.paragraphs)
            if paragraph.text == self.paragraph_text
        ]
        if len(matches) != 1 or not 0 <= self.run_index < len(
            document.paragraphs[matches[0]].runs
        ):
            raise ValueError(
                "Formatting edits require one exact paragraph and a valid run index"
            )
        index = matches[0]
        run = document.paragraphs[index].runs[self.run_index]
        if not run.text or not is_plain_run(run):
            raise ValueError("Formatting edit requires a non-empty plain text run")
        before = self._value(run)
        self._set_value(run)
        after = self._value(run)
        if before == after:
            raise ValueError("Formatting edit must change the property")
        write_edited_docx(original, document, modified)
        reopened = open_docx(modified).paragraphs[index]
        if (
            reopened.text != self.paragraph_text
            or self._value(reopened.runs[self.run_index]) != after
        ):
            raise ValueError(
                "Reopened formatting or paragraph text differs from expectation"
            )
        return {
            "location": {"body_paragraph_index": index, "run_index": self.run_index},
            "before": {self.attribute: before},
            "after": {self.attribute: after},
        }


def generate_structured_pair(
    source: Path,
    output: Path,
    edit: StructuredEdit,
    *,
    template_id: str,
) -> Path:
    """Store a byte-identical source, the verified edit and its ground-truth record."""
    check_input_file(source)
    with new_output(output) as stage:
        original = stage / "original.docx"
        modified = stage / "modified.docx"
        shutil.copyfile(source, original)
        details = edit.apply(original, modified)
        write_json(
            stage / "ground_truth.json",
            {
                "schema_version": "0.1.0",
                "annotation_method": "synthetic_structured_generator_v0",
                "template_id": template_id,
                "source_id": SOURCE_ID,
                "change_type": edit.change_type,
                **details,
                "original": {"file": original.name, "sha256": sha256(original)},
                "modified": {"file": modified.name, "sha256": sha256(modified)},
            },
        )
    return output / "ground_truth.json"
