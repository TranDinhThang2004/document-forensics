"""Deterministic comparison of normalized DOCX content and structure."""

from __future__ import annotations

from collections import Counter, defaultdict, deque
from collections.abc import Callable, Iterable, Iterator
from difflib import SequenceMatcher
from itertools import zip_longest
from pathlib import Path
from typing import Any

from typing_extensions import TypedDict

from docforensics.parsers.docx_parser import SCHEMA_VERSION, parse_docx

Node = dict[str, Any]


class ChangeEvent(TypedDict):
    id: str
    type: str
    location: dict[str, Node | None]
    original: Node | None
    modified: Node | None
    evidence: Node
    source: str


def compare_docx(
    original: str | Path, modified: str | Path, *, ignore_metadata: Iterable[str] = ()
) -> Node:
    return compare_documents(
        parse_docx(original), parse_docx(modified), ignore_metadata=ignore_metadata
    )


def compare_documents(
    original: Node, modified: Node, *, ignore_metadata: Iterable[str] = ()
) -> Node:
    """Compare two normalized-document-v1 payloads in original-to-modified order."""
    for document in (original, modified):
        if document.get("schema_version") != SCHEMA_VERSION:
            raise ValueError(f"Expected {SCHEMA_VERSION} comparison inputs.")
    ignored_fields = sorted(set(ignore_metadata))
    comparison = _Comparison(original.get("numbering"), modified.get("numbering"))
    comparison.compare_container(original["body"], modified["body"], body=True)
    comparison.compare_sections(original.get("sections"), modified.get("sections"))
    comparison.compare_definitions(
        "style", original.get("styles"), modified.get("styles")
    )
    comparison.compare_definitions(
        "numbering", original.get("numbering"), modified.get("numbering")
    )
    comparison.compare_metadata(
        original.get("metadata", {}), modified.get("metadata", {}), ignored_fields
    )
    comparison.compare_package(original.get("package", {}), modified.get("package", {}))
    counts = Counter(event["type"] for event in comparison.events)
    return {
        "schema_version": "change-report-v1",
        "event_schema_version": "change-event-v1",
        "original": original["source"],
        "modified": modified["source"],
        "options": {"ignore_metadata": ignored_fields},
        "summary": {
            "total": len(comparison.events),
            "by_type": dict(sorted(counts.items())),
        },
        "changes": comparison.events,
    }


def _align(
    original: list[Node], modified: list[Node], key: Callable[[Node], Any]
) -> Iterator[tuple[Node | None, Node | None]]:
    """Anchor identical items, then pair items in each unmatched gap in order."""
    matcher = SequenceMatcher(
        None,
        [key(item) for item in original],
        [key(item) for item in modified],
        autojunk=False,
    )
    for _, a, b, c, d in matcher.get_opcodes():
        yield from zip_longest(original[a:b], modified[c:d])


def _paragraph_key(paragraph: Node) -> tuple:
    text = paragraph["text"]
    return text, () if text else tuple(
        _image_key(image) for image in paragraph.get("images", [])
    )


def _row_key(row: Node) -> tuple:
    return tuple(
        (
            cell["column"],
            cell["text"],
            cell.get("grid_span"),
            cell.get("vertical_merge"),
            tuple(_table_key(table) for table in cell.get("tables", [])),
        )
        for cell in row["cells"]
    )


def _table_key(table: Node) -> tuple:
    return tuple(_row_key(row) for row in table["rows"])


def _image_key(image: Node) -> tuple:
    return (
        image.get("sha256"),
        None if image.get("sha256") else image.get("target"),
        image.get("width_emu"),
        image.get("height_emu"),
        image.get("placement"),
        image.get("reference_type"),
        image.get("external"),
        image.get("content_type"),
    )


def _location(node: Node) -> Node:
    return {"id": node["id"], **node.get("location", {})}


def _run_location(run: Node, paragraph: Node, start: int, end: int) -> Node:
    return {
        "id": run["id"],
        "location": {
            **paragraph["location"],
            "paragraph_id": paragraph["id"],
            "char_start": start,
            "char_end": end,
        },
    }


def _image_with_location(image: Node, paragraph: Node) -> Node:
    return {
        **image,
        "location": {**paragraph["location"], "paragraph_id": paragraph["id"]},
    }


def _text_fragment(paragraph: Node, start: int, end: int) -> Node:
    runs = []
    for run in paragraph.get("runs", []):
        left = max(start, run["char_start"])
        right = min(end, run["char_end"])
        if left < right:
            runs.append(
                {
                    "id": run["id"],
                    "char_start": left,
                    "char_end": right,
                    "text": paragraph["text"][left:right],
                    "style": run["style"],
                }
            )
    return {
        "text": paragraph["text"][start:end],
        "char_start": start,
        "char_end": end,
        "runs": runs,
    }


def _text_edits(
    original: str, modified: str
) -> Iterator[tuple[str, int, int, int, int]]:
    limit = min(len(original), len(modified))
    start = 0
    while start < limit and original[start] == modified[start]:
        start += 1
    if start == len(original) == len(modified):
        return
    suffix = 0
    while suffix < limit - start and original[-suffix - 1] == modified[-suffix - 1]:
        suffix += 1
    matcher = SequenceMatcher(
        None,
        original[start : len(original) - suffix],
        modified[start : len(modified) - suffix],
        autojunk=False,
    )
    for tag, a, b, c, d in matcher.get_opcodes():
        if tag != "equal":
            yield tag, start + a, start + b, start + c, start + d


def _matching_spans(original: str, modified: str) -> Iterator[tuple[int, int, int]]:
    left = right = 0
    for _, start, end, _, modified_end in _text_edits(original, modified):
        if start > left:
            yield left, right, start - left
        left, right = end, modified_end
    if left < len(original):
        yield left, right, len(original) - left


def _cell_value(cell: Node) -> Node:
    return {
        key: cell.get(key)
        for key in ("text", "grid_span", "vertical_merge", "width_twips")
    }


def _cell_fragments(cell: Node, start: int, end: int) -> list[Node]:
    fragments = []
    offset = 0
    for paragraph in cell.get("paragraphs", []):
        paragraph_end = offset + len(paragraph["text"])
        left, right = max(start, offset), min(end, paragraph_end)
        if left < right:
            fragments.append(
                {
                    "paragraph_id": paragraph["id"],
                    **_text_fragment(paragraph, left - offset, right - offset),
                }
            )
        offset = paragraph_end + 1
    return fragments


def _table_value(table: Node) -> Node:
    return {
        "row_count": table["row_count"],
        "column_count": table["column_count"],
        "rows": [
            [{"column": cell["column"], **_cell_value(cell)} for cell in row["cells"]]
            for row in table["rows"]
        ],
    }


class _Comparison:
    def __init__(
        self, original_numbering: Node | None, modified_numbering: Node | None
    ) -> None:
        self.events: list[ChangeEvent] = []
        self.numbering = original_numbering or {}, modified_numbering or {}
        self.body_pairs: list[tuple[Node, Node]] = []

    def emit(
        self,
        kind: str,
        original: Node | None,
        modified: Node | None,
        before: Node | None,
        after: Node | None,
        evidence: Node,
    ) -> None:
        self.events.append(
            {
                "id": f"chg-{len(self.events):06d}",
                "type": kind,
                "location": {
                    "original": _location(original) if original is not None else None,
                    "modified": _location(modified) if modified is not None else None,
                },
                "original": before,
                "modified": after,
                "evidence": evidence,
                "source": "exact_diff",
            }
        )

    def compare_container(
        self, original: Node, modified: Node, *, cell: bool = False, body: bool = False
    ) -> None:
        for before, after in _align(
            original.get("paragraphs", []),
            modified.get("paragraphs", []),
            _paragraph_key,
        ):
            if body and before is not None and after is not None:
                self.body_pairs.append((before, after))
            self.compare_paragraph(before, after, text_in_cell=cell)
        for before, after in _align(
            original.get("tables", []), modified.get("tables", []), _table_key
        ):
            if body and before is not None and after is not None:
                self.body_pairs.append((before, after))
            self.compare_table(before, after)

    def compare_paragraph(
        self,
        original: Node | None,
        modified: Node | None,
        *,
        text_in_cell: bool = False,
    ) -> None:
        if not text_in_cell:
            self.compare_text(original, modified)
        if original is not None and modified is not None:
            self.compare_fields(
                "format.paragraph.modified",
                original,
                modified,
                original["style"],
                modified["style"],
            )
            self.compare_run_formats(original, modified)
            if "numbering" in original and "numbering" in modified:
                before = self.numbered_value(original, self.numbering[0])
                after = self.numbered_value(modified, self.numbering[1])
                if before != after:
                    self.emit(
                        "numbering.paragraph.modified",
                        original,
                        modified,
                        before,
                        after,
                        {"method": "numbering_reference"},
                    )
        left = [
            _image_with_location(image, original)
            for image in (original or {}).get("images", [])
        ]
        right = [
            _image_with_location(image, modified)
            for image in (modified or {}).get("images", [])
        ]
        for before, after in _align(left, right, _image_key):
            if (
                before is not None
                and after is not None
                and _image_key(before) == _image_key(after)
            ):
                continue
            kind = (
                "added"
                if before is None
                else "removed"
                if after is None
                else "modified"
            )
            self.emit(
                f"image.{kind}",
                before,
                after,
                self.image_value(before),
                self.image_value(after),
                {"method": "image_reference"},
            )

    @staticmethod
    def image_value(image: Node | None) -> Node | None:
        if image is None:
            return None
        return {
            key: value for key, value in image.items() if key not in {"id", "location"}
        }

    def compare_text(self, original: Node | None, modified: Node | None) -> None:
        if original is None or modified is None:
            before = (
                _text_fragment(original, 0, len(original["text"])) if original else None
            )
            after = (
                _text_fragment(modified, 0, len(modified["text"])) if modified else None
            )
            if (before or after)["text"]:
                kind = "insertion" if original is None else "deletion"
                self.emit(
                    f"text.{kind}",
                    original,
                    modified,
                    before,
                    after,
                    {"level": "paragraph"},
                )
            return
        kinds = {"insert": "insertion", "delete": "deletion", "replace": "replacement"}
        for tag, a, b, c, d in _text_edits(original["text"], modified["text"]):
            self.emit(
                f"text.{kinds[tag]}",
                original,
                modified,
                _text_fragment(original, a, b),
                _text_fragment(modified, c, d),
                {"level": "run"},
            )

    def compare_table(self, original: Node | None, modified: Node | None) -> None:
        if original is None or modified is None:
            kind = "added" if original is None else "removed"
            self.emit(
                f"table.{kind}",
                original,
                modified,
                _table_value(original) if original else None,
                _table_value(modified) if modified else None,
                {"method": "table_alignment"},
            )
        else:
            self.compare_fields(
                "format.table.modified",
                original,
                modified,
                original["style"],
                modified["style"],
            )
        left = (original or {}).get("rows", [])
        right = (modified or {}).get("rows", [])
        for before, after in _align(left, right, _row_key):
            old_cells = {
                cell["column"]: cell for cell in (before or {}).get("cells", [])
            }
            new_cells = {
                cell["column"]: cell for cell in (after or {}).get("cells", [])
            }
            for column in sorted(old_cells.keys() | new_cells.keys()):
                self.compare_cell(old_cells.get(column), new_cells.get(column))

    def compare_cell(self, original: Node | None, modified: Node | None) -> None:
        before = _cell_value(original) if original else None
        after = _cell_value(modified) if modified else None
        if before != after:
            kind = (
                "added"
                if original is None
                else "removed"
                if modified is None
                else "modified"
            )
            evidence: Node = {"method": "table_grid"}
            if (
                original is not None
                and modified is not None
                and original["text"] != modified["text"]
            ):
                evidence["text_ranges"] = [
                    {
                        "operation": tag,
                        "original": [a, b],
                        "modified": [c, d],
                        "original_fragments": _cell_fragments(original, a, b),
                        "modified_fragments": _cell_fragments(modified, c, d),
                    }
                    for tag, a, b, c, d in _text_edits(
                        original["text"], modified["text"]
                    )
                ]
            self.emit(f"table.cell.{kind}", original, modified, before, after, evidence)
        self.compare_container(original or {}, modified or {}, cell=True)

    def compare_fields(
        self, kind: str, original: Node, modified: Node, before: Node, after: Node
    ) -> None:
        fields = [
            key
            for key in sorted(before.keys() & after.keys())
            if before[key] != after[key]
        ]
        if fields:
            self.emit(
                kind,
                original,
                modified,
                {key: before[key] for key in fields},
                {key: after[key] for key in fields},
                {"fields": fields},
            )

    def compare_run_formats(self, original: Node, modified: Node) -> None:
        left = iter(
            run for run in original["runs"] if run["char_end"] > run["char_start"]
        )
        right = iter(
            run for run in modified["runs"] if run["char_end"] > run["char_start"]
        )
        before, after = next(left, None), next(right, None)
        for a, b, size in _matching_spans(original["text"], modified["text"]):
            offset = 0
            while offset < size and before is not None and after is not None:
                if before["char_end"] <= a + offset:
                    before = next(left, None)
                    continue
                if after["char_end"] <= b + offset:
                    after = next(right, None)
                    continue
                end = min(size, before["char_end"] - a, after["char_end"] - b)
                old_run = _run_location(before, original, a + offset, a + end)
                new_run = _run_location(after, modified, b + offset, b + end)
                self.compare_fields(
                    "format.run.modified",
                    old_run,
                    new_run,
                    before["style"],
                    after["style"],
                )
                offset = end

    @staticmethod
    def numbered_value(paragraph: Node, definitions: Node) -> Node | None:
        ref = paragraph["numbering"]
        if ref is None:
            return None
        return {**ref, "definition": definitions.get(ref["num_id"])}

    def compare_definitions(
        self, category: str, original: Node | None, modified: Node | None
    ) -> None:
        if original is None or modified is None:
            return
        for key in sorted(original.keys() | modified.keys()):
            before, after = original.get(key), modified.get(key)
            if before == after:
                continue
            location = {"id": key, "location": {"scope": f"{category}_definition"}}
            family = (
                "style.definition" if category == "style" else "numbering.definition"
            )
            self.emit_difference(
                family, location, before, after, {"method": "normalized_xml"}
            )

    def compare_metadata(
        self, original: Node, modified: Node, ignored: list[str]
    ) -> None:
        for field in sorted((original.keys() & modified.keys()) - set(ignored)):
            if original[field] != modified[field]:
                node = {"id": field, "location": {"scope": "metadata", "field": field}}
                self.emit(
                    "metadata.modified",
                    node,
                    node,
                    {"value": original[field]},
                    {"value": modified[field]},
                    {"field": field},
                )

    def emit_difference(
        self,
        family: str,
        node: Node,
        before: Node | None,
        after: Node | None,
        evidence: Node,
    ) -> None:
        kind = "added" if before is None else "removed" if after is None else "modified"
        self.emit(
            f"{family}.{kind}",
            node if before is not None else None,
            node if after is not None else None,
            before,
            after,
            evidence,
        )

    def compare_sections(
        self, original: list[Node] | None, modified: list[Node] | None
    ) -> None:
        if original is None or modified is None:
            return
        if len(original) == len(modified):
            self.compare_section_membership(original, modified)
        compared_stories = set()
        for index, (before, after) in enumerate(zip_longest(original, modified)):
            node = {
                "id": f"sec-{index:04d}",
                "location": {"scope": "section", "section_index": index},
            }
            excluded = {"id", "order", "body_block_ids", "headers", "footers"}
            left = {
                key: value
                for key, value in (before or {}).items()
                if key not in excluded
            }
            right = {
                key: value
                for key, value in (after or {}).items()
                if key not in excluded
            }
            if before is None or after is None:
                self.emit_difference(
                    "section",
                    node,
                    left if before else None,
                    right if after else None,
                    {"method": "section_order"},
                )
            else:
                self.compare_fields("section.modified", node, node, left, right)
            for kind in ("header", "footer"):
                for variant in ("default", "first", "even"):
                    left_story = (before or {}).get(f"{kind}s", {}).get(variant)
                    right_story = (after or {}).get(f"{kind}s", {}).get(variant)
                    if left_story is None and right_story is None:
                        continue
                    context = {
                        "section_id": node["id"],
                        "section_index": index,
                        "story": kind,
                        "variant": variant,
                    }
                    old_binding = self.story_binding(left_story)
                    new_binding = self.story_binding(right_story)
                    if (
                        old_binding is None
                        or new_binding is None
                        or old_binding["inherited"] != new_binding["inherited"]
                    ):
                        story_node = {
                            "id": f"{node['id']}-{kind}-{variant}",
                            "location": {"scope": kind, **context},
                        }
                        self.emit_difference(
                            kind,
                            story_node,
                            old_binding,
                            new_binding,
                            {"method": "section_story_binding"},
                        )
                    pair = (
                        kind,
                        (left_story or {}).get("part"),
                        (right_story or {}).get("part"),
                    )
                    if pair in compared_stories:
                        continue
                    compared_stories.add(pair)
                    start = len(self.events)
                    self.compare_container(left_story or {}, right_story or {})
                    for event in self.events[start:]:
                        for location in event["location"].values():
                            if location is not None:
                                location.update(context)

    def compare_section_membership(
        self, original: list[Node], modified: list[Node]
    ) -> None:
        left, right = (
            {
                block_id: section["id"]
                for section in sections
                for block_id in section.get("body_block_ids", [])
            }
            for sections in (original, modified)
        )
        for before, after in self.body_pairs:
            old_section, new_section = left.get(before["id"]), right.get(after["id"])
            if (
                old_section is not None
                and new_section is not None
                and old_section != new_section
            ):
                self.emit(
                    "section.membership.modified",
                    before,
                    after,
                    {"section_id": old_section},
                    {"section_id": new_section},
                    {"method": "body_block_alignment"},
                )

    @staticmethod
    def story_binding(story: Node | None) -> Node | None:
        if story is None:
            return None
        return {key: story[key] for key in ("inherited", "relationship_id", "part")}

    def compare_package(self, original: Node, modified: Node) -> None:
        if "parts" in original and "parts" in modified:
            left = {part["name"]: part for part in original["parts"]}
            right = {part["name"]: part for part in modified["parts"]}
            for path in sorted(left.keys() | right.keys()):
                before, after = left.get(path), right.get(path)
                method = "part_inventory"
                if before is not None and after is not None:
                    method = (
                        "sha256"
                        if "sha256" in before and "sha256" in after
                        else "crc_and_size"
                    )
                    if method == "sha256" and before["sha256"] == after["sha256"]:
                        continue
                    if method == "crc_and_size" and (before["crc"], before["size"]) == (
                        after["crc"],
                        after["size"],
                    ):
                        continue
                node = {"id": path, "location": {"scope": "package_part", "part": path}}
                self.emit_difference(
                    "package.part", node, before, after, {"method": method}
                )
        if "relationships" in original and "relationships" in modified:
            self.compare_relationships(
                original["relationships"], modified["relationships"]
            )

    def compare_relationships(self, original: list[Node], modified: list[Node]) -> None:
        by_value = defaultdict(deque)
        for relation in modified:
            key = (
                relation["source"],
                relation["type"],
                relation["target"],
                relation["external"],
            )
            by_value[key].append(relation)
        remaining = {
            (relation["source"], relation["id"]): relation for relation in modified
        }
        unmatched = {}
        for relation in original:
            key = (
                relation["source"],
                relation["type"],
                relation["target"],
                relation["external"],
            )
            if by_value[key]:
                matched = by_value[key].popleft()
                remaining.pop((matched["source"], matched["id"]))
            else:
                unmatched[relation["source"], relation["id"]] = relation
        for source, identifier in sorted(unmatched.keys() | remaining.keys()):
            node = {
                "id": identifier,
                "location": {"scope": "package_relationship", "part": source},
            }
            self.emit_difference(
                "package.relationship",
                node,
                unmatched.get((source, identifier)),
                remaining.get((source, identifier)),
                {"method": "relationship_target"},
            )
