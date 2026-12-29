"""Build benign OPC part and relationship regression fixtures."""

from itertools import count
from pathlib import Path
from zipfile import ZipFile

from lxml import etree

from .docx_io import open_docx, write_package_changes
from .image_fixtures import DOCUMENT_RELS, ImageRelationshipEdit

ROOT_RELS = "_rels/.rels"
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
RELATIONSHIP = f"{{{REL_NS}}}Relationship"
CUSTOM_XML_TYPE = (
    "http://schemas.openxmlformats.org/officeDocument/2006/relationships/customXml"
)
THUMBNAIL_TYPE = f"{REL_NS}/metadata/thumbnail"
CUSTOM_XML_NS = "urn:document-forensics:week04"


def _xml(raw: bytes) -> etree._Element:
    return etree.fromstring(
        raw, etree.XMLParser(resolve_entities=False, no_network=True)
    )


def _part_xml(path: Path, part: str) -> etree._Element:
    with ZipFile(path) as archive:
        return _xml(archive.read(part))


def _write_xml(element: etree._Element) -> bytes:
    return etree.tostring(
        element, encoding="UTF-8", xml_declaration=True, standalone=True
    )


def add_custom_xml(original: Path, modified: Path, case_id: str, label: str) -> dict:
    """Register an internal XML note using the package's existing XML default type."""
    part = f"customXml/{case_id}.xml"
    target = f"../{part}"
    with ZipFile(original) as archive:
        if part in archive.namelist():
            raise ValueError("Fixture XML part already exists")
        types = _xml(archive.read("[Content_Types].xml"))
    if not any(item.get("Extension") == "xml" for item in types):
        raise ValueError("Expected the package's default XML content type")
    relationships = _part_xml(original, DOCUMENT_RELS)
    ids = {item.get("Id") for item in relationships}
    relationship_id = next(
        f"rId{candidate}" for candidate in count(1) if f"rId{candidate}" not in ids
    )
    etree.SubElement(
        relationships,
        RELATIONSHIP,
        Id=relationship_id,
        Type=CUSTOM_XML_TYPE,
        Target=target,
    )
    note = etree.Element(f"{{{CUSTOM_XML_NS}}}fixture")
    note.text = label
    write_package_changes(
        original,
        modified,
        {part: _write_xml(note), DOCUMENT_RELS: _write_xml(relationships)},
    )
    document = open_docx(modified)
    related = document.part.related_parts[relationship_id]
    if str(related.partname).lstrip("/") != part or _xml(related.blob).text != label:
        raise ValueError(
            "Internal XML relationship does not resolve to the new fixture part"
        )
    return {
        "change_type": "package_part_added",
        "location": {"kind": "package_part", "part": part},
        "before": None,
        "after": {
            "part": part,
            "relationship_id": relationship_id,
            "relationship_type": CUSTOM_XML_TYPE,
        },
        "added_parts": [part],
        "changed_parts": [DOCUMENT_RELS],
    }


def remove_thumbnail(original: Path, modified: Path) -> dict:
    """Remove the optional package thumbnail and its single root relationship."""
    relationships = _part_xml(original, ROOT_RELS)
    entries = [item for item in relationships if item.get("Type") == THUMBNAIL_TYPE]
    if len(entries) != 1 or entries[0].get("TargetMode") == "External":
        raise ValueError("Expected one internal thumbnail")
    relation = entries[0]
    part = relation.get("Target").lstrip("/")
    if part != "docProps/thumbnail.jpeg":
        raise ValueError("Unexpected thumbnail path in source fixture")
    relationship_id = relation.get("Id")
    relationships.remove(relation)
    write_package_changes(
        original, modified, {part: None, ROOT_RELS: _write_xml(relationships)}
    )
    open_docx(modified)
    if any(
        item.get("Type") == THUMBNAIL_TYPE for item in _part_xml(modified, ROOT_RELS)
    ):
        raise ValueError("Thumbnail relationship is still present")
    return {
        "change_type": "package_part_removed",
        "location": {"kind": "package_part", "part": part},
        "before": {
            "part": part,
            "relationship_id": relationship_id,
            "relationship_type": THUMBNAIL_TYPE,
        },
        "after": None,
        "removed_parts": [part],
        "changed_parts": [ROOT_RELS],
    }


def renumber_media_relationship(original: Path, modified: Path, index: int) -> dict:
    """Record a relationship-only observation reusing the verified Week 3 fixture."""
    observation = ImageRelationshipEdit(index).apply(original, modified)
    return {
        "change_type": "package_relationship_id_changed",
        "location": {
            "kind": "relationship",
            "part": DOCUMENT_RELS,
            "relationship_id": observation["after"]["relationship_id"],
        },
        "before": observation["before"],
        "after": observation["after"],
        "changed_parts": [DOCUMENT_RELS, "word/document.xml"],
    }
