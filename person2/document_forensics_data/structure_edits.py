"""Author verified structural changes within stories, sections and active lists."""

from pathlib import Path

from docx.document import Document as WordDocument
from docx.oxml.ns import qn
from docx.shared import Twips
from lxml import etree

from .docx_io import (
    MAIN_PART,
    open_docx,
    replace_package_part,
    write_docx,
    write_edited_docx,
)

SECTION_MARGINS = {
    "top_margin",
    "bottom_margin",
    "left_margin",
    "right_margin",
    "gutter",
}
NUMBERING_FIELDS = {"start", "numFmt", "lvlText"}
NUMBERING_PART = "word/numbering.xml"


def edit_story(original: Path, modified: Path, story_kind: str, value: str) -> dict:
    """Replace one direct paragraph in the first section's existing story part."""
    if story_kind not in {"header", "footer"}:
        raise ValueError("A story must be a header or footer")
    document = open_docx(original)
    story = getattr(document.sections[0], story_kind)
    if story.is_linked_to_previous or not story.paragraphs:
        raise ValueError("Expected an existing first-section story")
    paragraph = story.paragraphs[0]
    before = paragraph.text
    if not value or value == before:
        raise ValueError("Expected different non-empty story text")
    paragraph.text = value
    part = str(story.part.partname).lstrip("/")
    replace_package_part(original, modified, part, story.part.blob)
    reopened = getattr(open_docx(modified).sections[0], story_kind)
    if (
        reopened.paragraphs[0].text != value
        or str(reopened.part.partname).lstrip("/") != part
    ):
        raise ValueError("Reopened story does not match the requested change")
    return {
        "change_type": f"{story_kind}_edit",
        "location": {
            "kind": "story",
            "part": part,
            "story": story_kind,
            "section_index": 0,
            "paragraph_index": 0,
        },
        "before": before,
        "after": value,
        "changed_parts": [part],
    }


def edit_section(original: Path, modified: Path, field: str, value: int) -> dict:
    """Change one margin in twips without altering body text."""
    if (
        field not in SECTION_MARGINS
        or type(value) is not int
        or not 0 <= value <= 14400
    ):
        raise ValueError("Invalid section margin field or value")
    document = open_docx(original)
    section = document.sections[0]
    prior = getattr(section, field)
    before = prior.twips if prior is not None else None
    if before == value:
        raise ValueError("Section margin already equals the requested value")
    setattr(section, field, Twips(value))
    write_edited_docx(original, document, modified)
    observed = getattr(open_docx(modified).sections[0], field)
    if observed is None or observed.twips != value:
        raise ValueError("Reopened section margin differs from fixture truth")
    return {
        "change_type": "section_margin_edit",
        "location": {
            "kind": "section",
            "part": MAIN_PART,
            "section_index": 0,
            "field": field,
        },
        "before": before,
        "after": value,
        "unit": "twip",
        "changed_parts": [MAIN_PART],
    }


def _decimal_list(document: WordDocument) -> tuple[str, str, etree._Element]:
    root = document.part.numbering_part.element
    abstract_levels = {
        node.get(qn("w:abstractNumId")): node.find(qn("w:lvl"))
        for node in root.findall(qn("w:abstractNum"))
    }
    for instance in root.findall(qn("w:num")):
        abstract_id = instance.find(qn("w:abstractNumId")).get(qn("w:val"))
        level = abstract_levels.get(abstract_id)
        if (
            level is not None
            and level.find(qn("w:numFmt")).get(qn("w:val")) == "decimal"
        ):
            return instance.get(qn("w:numId")), abstract_id, level
    raise ValueError("Expected a level-zero decimal list in the stock template")


def prepare_numbering_source(source: Path, original: Path, *, vietnamese: bool) -> None:
    """Activate a concrete list in both sides of a numbering fixture."""
    document = open_docx(source)
    num_id, _, _ = _decimal_list(document)
    lines = (
        ("Kiểm tra danh mục", "Ghi nhận kết quả")
        if vietnamese
        else ("Check inventory", "Record the result")
    )
    for text in lines:
        paragraph = document.add_paragraph(text)
        numbering = paragraph._p.get_or_add_pPr().get_or_add_numPr()
        numbering.get_or_add_numId().val = int(num_id)
        numbering.get_or_add_ilvl().val = 0
    write_docx(document, original)


def edit_numbering(original: Path, modified: Path, field: str, value: str) -> dict:
    """Modify one property of the active level-zero list definition."""
    if field not in NUMBERING_FIELDS or not value:
        raise ValueError("Invalid numbering fixture field")
    document = open_docx(original)
    num_id, abstract_id, level = _decimal_list(document)
    node = level.find(qn(f"w:{field}"))
    before = node.get(qn("w:val"))
    if before == value:
        raise ValueError("Expected a different numbering value")
    node.set(qn("w:val"), value)
    replace_package_part(
        original, modified, NUMBERING_PART, document.part.numbering_part.blob
    )
    reopened = open_docx(modified)
    number_ref = reopened.paragraphs[-1]._p.pPr.numPr.numId
    definition = next(
        item
        for item in reopened.part.numbering_part.element.findall(qn("w:abstractNum"))
        if item.get(qn("w:abstractNumId")) == abstract_id
    )
    if (
        str(number_ref.val) != num_id
        or definition.find(qn("w:lvl")).find(qn(f"w:{field}")).get(qn("w:val")) != value
    ):
        raise ValueError(
            "The modified list does not retain its authored reference and value"
        )
    return {
        "change_type": "numbering_definition_edit",
        "location": {
            "kind": "numbering",
            "part": NUMBERING_PART,
            "num_id": num_id,
            "abstract_num_id": abstract_id,
            "level": 0,
            "field": field,
        },
        "before": before,
        "after": value,
        "changed_parts": [NUMBERING_PART],
    }
