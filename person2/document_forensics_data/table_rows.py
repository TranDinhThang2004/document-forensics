"""Author deterministic row additions and removals for table ground truth."""

from dataclasses import asdict, dataclass
from pathlib import Path

from docx.table import Table

from .docx_io import open_docx, write_edited_docx
from .generator import INVALID_EDIT_CHARACTERS
from .structured_edits import CellAddress


def _values(table: Table) -> list[tuple[str, ...]]:
    width = len(table.columns)
    rows = []
    for row in table.rows:
        if len(row.cells) != width or any(
            cell.grid_span != 1 or cell._tc.vMerge is not None or cell.tables
            for cell in row.cells
        ):
            raise ValueError("Row fixtures require a rectangular, non-merged table")
        rows.append(tuple(cell.text for cell in row.cells))
    return rows


@dataclass(frozen=True)
class TableRowEdit:
    """Append a row or delete an authored row, recording each affected grid cell."""

    table_index: int
    row_index: int
    values: tuple[str, ...]
    add: bool
    change_type = "table_row_change"

    def apply(self, original: Path, modified: Path) -> dict[str, object]:
        """Verify the entire reopened table and return per-cell ground truth."""
        document = open_docx(original)
        if not 0 <= self.table_index < len(document.tables):
            raise ValueError("Top-level table index is out of bounds")
        table = document.tables[self.table_index]
        expected = _values(table)
        if len(self.values) != len(table.columns) or any(
            INVALID_EDIT_CHARACTERS.search(value) for value in self.values
        ):
            raise ValueError("Expected one single-line value per table column")
        if self.add:
            if self.row_index != len(expected):
                raise ValueError("Row addition must be at the end of the table")
            for cell, value in zip(table.add_row().cells, self.values, strict=True):
                cell.text = value
            expected.append(self.values)
        else:
            if (
                not 0 <= self.row_index < len(expected)
                or expected[self.row_index] != self.values
            ):
                raise ValueError("Original row differs from the authored row")
            table._tbl.remove(table.rows[self.row_index]._tr)
            expected.pop(self.row_index)
        write_edited_docx(original, document, modified)
        if _values(open_docx(modified).tables[self.table_index]) != expected:
            raise ValueError("Reopened table differs from the expected rows")
        changes = []
        for column, value in enumerate(self.values):
            location = CellAddress(self.table_index, self.row_index, column)
            observed = {"table_path": [asdict(location)], "text": value}
            changes.append(
                {
                    "change_type": "table_cell_added"
                    if self.add
                    else "table_cell_removed",
                    "before": None if self.add else observed,
                    "after": observed if self.add else None,
                }
            )
        return {"changes": changes}
