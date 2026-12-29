"""Feature extraction for OOXML package relationships and definitions."""

from __future__ import annotations

import hashlib
import posixpath
from io import BytesIO
from zipfile import ZipFile

from docx.oxml.ns import qn
from lxml import etree

RELATIONSHIPS = "{http://schemas.openxmlformats.org/package/2006/relationships}"


def xml_value(element, *, omit=()):
    """Use expanded names so equivalent XML prefixes compare equally."""
    if element is None:
        return None
    value = {
        "tag": element.tag,
        "attributes": {
            key: item for key, item in sorted(element.attrib.items()) if key not in omit
        },
    }
    if element.text and element.text.strip():
        value["text"] = element.text
    children = [
        xml_value(child, omit=omit)
        for child in element
        if isinstance(child.tag, str) and child.tag not in omit
    ]
    if children:
        value["children"] = children
    return value


def package_inventory(content):
    parts = []
    relationships = []
    with ZipFile(BytesIO(content)) as archive:
        for index, info in enumerate(
            sorted(archive.infolist(), key=lambda entry: entry.filename)
        ):
            if info.is_dir():
                continue
            digest = hashlib.sha256()
            with archive.open(info) as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
            parts.append(
                {
                    "order": index,
                    "name": info.filename,
                    "size": info.file_size,
                    "compressed_size": info.compress_size,
                    "crc": f"{info.CRC:08x}",
                    "sha256": digest.hexdigest(),
                }
            )
            folder, name = posixpath.split(info.filename)
            if posixpath.basename(folder) == "_rels" and name.endswith(".rels"):
                source = posixpath.join(
                    posixpath.dirname(folder), name.removesuffix(".rels")
                )
                root = etree.fromstring(
                    archive.read(info),
                    parser=etree.XMLParser(resolve_entities=False, no_network=True),
                )
                for relation in root.findall(f"{RELATIONSHIPS}Relationship"):
                    target = relation.get("Target")
                    external = relation.get("TargetMode") == "External"
                    if target is not None and not external:
                        if target.startswith("/"):
                            target = posixpath.normpath(target).lstrip("/")
                        else:
                            target = posixpath.normpath(
                                posixpath.join(posixpath.dirname(source), target)
                            )
                    relationships.append(
                        {
                            "source": source or "/",
                            "id": relation.get("Id"),
                            "type": relation.get("Type"),
                            "target": target,
                            "external": external,
                        }
                    )
    return {
        "parts": parts,
        "relationships": sorted(
            relationships, key=lambda item: (item["source"], item["id"] or "")
        ),
    }


def style_definitions(document):
    return {
        style.style_id: xml_value(style.element, omit=(qn("w:styleId"),))
        for style in document.styles
    }


def numbering_definitions(document):
    from docx.opc.constants import RELATIONSHIP_TYPE

    parts = [
        relationship.target_part
        for relationship in document.part.rels.values()
        if relationship.reltype == RELATIONSHIP_TYPE.NUMBERING
        and not relationship.is_external
    ]
    if not parts:
        return {}
    root = parts[0].element
    abstract = {
        item.get(qn("w:abstractNumId")): item
        for item in root.findall(qn("w:abstractNum"))
    }
    definitions = {}
    for item in root.findall(qn("w:num")):
        definition = item.find(qn("w:abstractNumId"))
        base = (
            abstract.get(definition.get(qn("w:val")))
            if definition is not None
            else None
        )
        definitions[item.get(qn("w:numId"))] = {
            "abstract": xml_value(
                base, omit=(qn("w:abstractNumId"), qn("w:nsid"), qn("w:tmpl"))
            ),
            "overrides": [
                xml_value(override) for override in item.findall(qn("w:lvlOverride"))
            ],
        }
    return definitions


def paragraph_numbering(paragraph):
    styles = []
    style = paragraph.style
    seen = set()
    while style is not None and style.style_id not in seen:
        seen.add(style.style_id)
        styles.append(style.element)
        style = style.base_style
    fields = {}
    for element in (paragraph._p, *styles):
        for child in element.xpath("./w:pPr/w:numPr/*"):
            if child.tag in (qn("w:numId"), qn("w:ilvl")):
                fields.setdefault(child.tag, child.get(qn("w:val")))
    number = fields.get(qn("w:numId"))
    if number is None or number == "0":
        return None
    return {"num_id": number, "level": int(fields.get(qn("w:ilvl"), 0))}
