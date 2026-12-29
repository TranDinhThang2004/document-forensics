"""Generate one synthetic text edit with independently verifiable ground truth."""

import hashlib
import json
import random
import re
import shutil
from collections.abc import Iterator
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from tempfile import TemporaryDirectory

from docx.document import Document as WordDocument
from docx.oxml.ns import qn
from docx.text.run import Run

from .docx_io import check_input_file, open_docx, write_edited_docx

GROUND_TRUTH_VERSION = "0.1.0"
WORD_PARAGRAPH_CHILDREN = {qn("w:pPr"), qn("w:r")}
WORD_RUN_CHILDREN = {qn("w:rPr"), qn("w:t")}
WORD_TEXT = qn("w:t")
INVALID_EDIT_CHARACTERS = re.compile(r"[\x00-\x1f\ud800-\udfff\ufffe\uffff]")


class Operation(StrEnum):
    """Supported character edit intents."""

    INSERTION = "text_insertion"
    DELETION = "text_deletion"
    REPLACEMENT = "text_replacement"


@dataclass(frozen=True)
class EditSpec:
    """Locate a literal anchor and describe the intended run edit."""

    operation: Operation
    anchor: str
    text: str = ""

    def validate(self) -> None:
        """Reject empty anchors, no-op replacements and unsupported control characters."""
        if not self.anchor or INVALID_EDIT_CHARACTERS.search(self.anchor + self.text):
            raise ValueError(
                "An anchor and XML-compatible single-line text are required"
            )
        if self.operation == Operation.DELETION:
            if self.text:
                raise ValueError("Deletion does not take replacement text")
        elif not self.text or (
            self.operation == Operation.REPLACEMENT and self.text == self.anchor
        ):
            raise ValueError(
                "Insertion or replacement requires a non-empty, effective edit"
            )


@dataclass(frozen=True)
class Match:
    """Identify one occurrence within a paragraph and run using zero-based offsets."""

    paragraph_index: int
    run_index: int
    run_offset: int
    paragraph_offset: int


def iter_text_matches(document: WordDocument, anchor: str) -> Iterator[Match]:
    """Find literal occurrences in supported body runs in document order."""
    for paragraph_index, paragraph in enumerate(document.paragraphs):
        if any(child.tag not in WORD_PARAGRAPH_CHILDREN for child in paragraph._p):
            continue
        runs = paragraph.runs
        if any(not is_plain_run(run) for run in runs):
            continue
        paragraph_offset = 0
        for run_index, run in enumerate(runs):
            text = run.text
            start = text.find(anchor)
            while start != -1:
                yield Match(paragraph_index, run_index, start, paragraph_offset + start)
                start = text.find(anchor, start + 1)
            paragraph_offset += len(text)


def is_plain_run(run: Run) -> bool:
    """Check that rewriting a run can preserve its supported child elements."""
    children = [child.tag for child in run._r]
    return (
        all(tag in WORD_RUN_CHILDREN for tag in children)
        and children.count(WORD_TEXT) <= 1
    )


def _seeded_match(document: WordDocument, anchor: str, seed: int) -> Match:
    randomizer = random.Random(seed)
    selected = None
    for count, match in enumerate(iter_text_matches(document, anchor), start=1):
        if randomizer.randrange(count) == 0:
            selected = match
    if selected is None:
        raise ValueError("Anchor not found in a supported body paragraph run")
    return selected


def sha256(path: Path) -> str:
    """Hash a file without loading its contents into memory."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def generate_pair(
    source: Path,
    output: Path,
    spec: EditSpec,
    *,
    template_id: str,
    source_id: str,
    seed: int,
) -> Path:
    """Publish a source copy, its edited counterpart and a synthetic truth record."""
    spec.validate()
    if not template_id.strip() or not source_id.strip():
        raise ValueError("Template ID and source ID must not be blank")
    check_input_file(source)
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(output)
    with TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp) / "pair"
        stage.mkdir()
        original_path = stage / "original.docx"
        modified_path = stage / "modified.docx"
        shutil.copyfile(source, original_path)
        document = open_docx(original_path)
        match = _seeded_match(document, spec.anchor, seed)
        paragraph = document.paragraphs[match.paragraph_index]
        run = paragraph.runs[match.run_index]
        before = spec.anchor
        paragraph_start = match.paragraph_offset
        run_start = match.run_offset
        if spec.operation == Operation.INSERTION:
            paragraph_start += len(spec.anchor)
            run_start += len(spec.anchor)
            before = ""
        after = spec.text
        expected_paragraph = (
            paragraph.text[:paragraph_start]
            + after
            + paragraph.text[paragraph_start + len(before) :]
        )
        run.text = run.text[:run_start] + after + run.text[run_start + len(before) :]
        write_edited_docx(original_path, document, modified_path)
        verified = open_docx(modified_path).paragraphs[match.paragraph_index]
        if verified.text != expected_paragraph:
            raise ValueError("Reopened DOCX does not match the intended edit")
        record = {
            "schema_version": GROUND_TRUTH_VERSION,
            "annotation_method": "synthetic_text_generator_v0",
            "template_id": template_id,
            "source_id": source_id,
            "seed": seed,
            "change_type": spec.operation.value,
            "location": {
                "body_paragraph_index": match.paragraph_index,
                "run_index": match.run_index,
                "offset_unit": "unicode_code_point",
            },
            "original": {
                "file": original_path.name,
                "sha256": sha256(original_path),
                "text": before,
                "start": paragraph_start,
                "end": paragraph_start + len(before),
            },
            "modified": {
                "file": modified_path.name,
                "sha256": sha256(modified_path),
                "text": after,
                "start": paragraph_start,
                "end": paragraph_start + len(after),
            },
        }
        (stage / "ground_truth.json").write_text(
            json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        stage.rename(output)
    return output / "ground_truth.json"
