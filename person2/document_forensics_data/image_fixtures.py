"""Author image geometry and relationship fixtures with isolated evidence."""

from dataclasses import dataclass
from itertools import count
from pathlib import Path

from docx.document import Document as WordDocument
from docx.oxml.ns import qn

from .docx_io import MAIN_PART, open_docx, replace_package_parts, write_edited_docx
from .structured_edits import png_snapshot

EMBED_ATTRIBUTE = qn("r:embed")
RELATIONSHIP_NAMESPACE = EMBED_ATTRIBUTE.split("}")[0] + "}"
DOCUMENT_RELS = "word/_rels/document.xml.rels"


def _snapshot(document: WordDocument, index: int) -> dict[str, str | int]:
    details = png_snapshot(document, index)
    blip = document.inline_shapes[index]._inline.xpath(".//a:blip")[0]
    return {**details, "relationship_id": blip.get(EMBED_ATTRIBUTE)}


@dataclass(frozen=True)
class ImageGeometryEdit:
    """Resize an embedded picture while keeping the source media and relationship."""

    index: int
    width_emu: int
    height_emu: int
    change_type = "image_geometry_change"

    def apply(self, original: Path, modified: Path) -> dict[str, object]:
        """Verify reopened image geometry and that the media hash stays equal."""
        if min(self.width_emu, self.height_emu) <= 0:
            raise ValueError("Image geometry must be positive")
        document = open_docx(original)
        before = _snapshot(document, self.index)
        expected = {
            **before,
            "width_emu": self.width_emu,
            "height_emu": self.height_emu,
        }
        if before == expected:
            raise ValueError("Expected a non-identical display size")
        shape = document.inline_shapes[self.index]
        shape.width = self.width_emu
        shape.height = self.height_emu
        write_edited_docx(original, document, modified)
        after = _snapshot(open_docx(modified), self.index)
        if after != expected:
            raise ValueError("Reopened image did not preserve the expected evidence")
        return {
            "location": {"inline_index": self.index},
            "before": before,
            "after": after,
        }


@dataclass(frozen=True)
class ImageRelationshipEdit:
    """Renumber one isolated image relationship without changing its target."""

    index: int
    change_type = "image_relationship_change"

    def apply(self, original: Path, modified: Path) -> dict[str, object]:
        """Confirm the same media bytes and display size after OOXML relabeling."""
        document = open_docx(original)
        before = _snapshot(document, self.index)
        previous_id = str(before["relationship_id"])
        related_references = sum(
            name.startswith(RELATIONSHIP_NAMESPACE) and value == previous_id
            for node in document.part.element.iter()
            for name, value in node.attrib.items()
        )
        if related_references != 1:
            raise ValueError(
                "Relationship renumbering expects a single drawing reference"
            )
        relationships = document.part.rels
        current = relationships[previous_id]
        candidate_ids = (f"rId{index}" for index in count(1))
        new_id = next(value for value in candidate_ids if value not in relationships)
        relationships.add_relationship(current.reltype, current.target_part, new_id)
        blip = document.inline_shapes[self.index]._inline.xpath(".//a:blip")[0]
        blip.set(EMBED_ATTRIBUTE, new_id)
        del relationships[previous_id]
        replace_package_parts(
            original,
            modified,
            {
                MAIN_PART: document.part.blob,
                DOCUMENT_RELS: relationships.xml,
            },
        )
        after = _snapshot(open_docx(modified), self.index)
        if after != {**before, "relationship_id": new_id}:
            raise ValueError(
                "Reopened image did not preserve the expected relationship evidence"
            )
        return {
            "location": {"inline_index": self.index},
            "before": before,
            "after": after,
        }
