"""Apply multiple text edits in original DOCX coordinates."""

from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path

from docx.document import Document as WordDocument

from .docx_io import open_docx, write_edited_docx
from .generator import EditSpec, Operation, iter_text_matches
from .string_baseline import TextSpan


@dataclass(frozen=True)
class TextInstruction:
    """Select a literal edit target, optionally pinning a repeated occurrence."""

    spec: EditSpec
    occurrence: int | None = None


@dataclass(frozen=True)
class _LocatedEdit:
    operation: Operation
    paragraph: int
    run: int
    run_start: int
    original: TextSpan
    replacement: str


def _locate(document: WordDocument, instruction: TextInstruction) -> _LocatedEdit:
    spec = instruction.spec
    spec.validate()
    matches = iter_text_matches(document, spec.anchor)
    occurrence = instruction.occurrence
    if occurrence is None:
        match = next(matches, None)
        if next(matches, None) is not None:
            raise ValueError(
                f"Ambiguous anchor requires an explicit occurrence: {spec.anchor!r}"
            )
    else:
        if occurrence < 0:
            raise ValueError("Anchor occurrence must be zero or greater")
        match = next(
            (item for index, item in enumerate(matches) if index == occurrence), None
        )
    if match is None:
        raise ValueError(f"Anchor occurrence not found: {spec.anchor!r}")
    start = match.paragraph_offset
    run_start = match.run_offset
    before = spec.anchor
    if spec.operation == Operation.INSERTION:
        start += len(before)
        run_start += len(before)
        before = ""
    return _LocatedEdit(
        spec.operation,
        match.paragraph_index,
        match.run_index,
        run_start,
        TextSpan(start, start + len(before), before),
        spec.text,
    )


def _apply_paragraph(
    document: WordDocument, index: int, edits: list[_LocatedEdit]
) -> tuple[str, list[dict]]:
    paragraph = document.paragraphs[index]
    original = paragraph.text
    edits.sort(key=lambda change: change.original.start)
    truth = []
    chunks = []
    last_end = 0
    last_start = None
    shift = 0
    for change in edits:
        span = change.original
        if span.start < last_end or span.start == last_start:
            raise ValueError(f"Overlapping text edits in body paragraph {index}")
        modified_start = span.start + shift
        new_span = TextSpan(
            modified_start, modified_start + len(change.replacement), change.replacement
        )
        truth.append(
            {
                "change_type": change.operation.value,
                "location": {
                    "body_paragraph_index": index,
                    "run_index": change.run,
                    "offset_unit": "unicode_code_point",
                },
                "original_span": asdict(span),
                "modified_span": asdict(new_span),
            }
        )
        chunks.extend((original[last_end : span.start], change.replacement))
        shift += len(change.replacement) - len(span.text)
        last_start, last_end = span.start, span.end
    chunks.append(original[last_end:])
    for change in reversed(edits):
        run = paragraph.runs[change.run]
        start = change.run_start
        run.text = (
            run.text[:start]
            + change.replacement
            + run.text[start + len(change.original.text) :]
        )
    return "".join(chunks), truth


@dataclass(frozen=True)
class MultiTextEdit:
    """Write a single DOCX containing two or more explicitly authored edits."""

    instructions: tuple[TextInstruction, ...]
    change_type = "multiple_text_changes"

    def apply(self, original: Path, modified: Path) -> dict[str, object]:
        """Resolve every target before editing; verify all affected paragraphs independently."""
        if len(self.instructions) < 2:
            raise ValueError("A multi-edit pair needs at least two instructions")
        document = open_docx(original)
        by_paragraph = defaultdict(list)
        for instruction in self.instructions:
            edit = _locate(document, instruction)
            by_paragraph[edit.paragraph].append(edit)
        expected = {}
        changes = []
        for index, edits in sorted(by_paragraph.items()):
            expected[index], results = _apply_paragraph(document, index, edits)
            changes.extend(results)
        write_edited_docx(original, document, modified)
        reopened = open_docx(modified)
        for index, paragraph in expected.items():
            if reopened.paragraphs[index].text != paragraph:
                raise ValueError(
                    f"Reopened multi-edit paragraph {index} differs from expectation"
                )
        return {"changes": changes}
