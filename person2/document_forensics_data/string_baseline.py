"""Exact character alignment for already-paired text snippets."""

from dataclasses import dataclass
from difflib import SequenceMatcher

from .generator import Operation


@dataclass(frozen=True)
class TextSpan:
    """A half-open range of Unicode code points and the observed fragment."""

    start: int
    end: int
    text: str


@dataclass(frozen=True)
class TextDifference:
    """One non-equal alignment between two already-matched blocks."""

    change_type: Operation
    original: TextSpan
    modified: TextSpan


OPCODE_OPERATIONS = {
    "insert": Operation.INSERTION,
    "delete": Operation.DELETION,
    "replace": Operation.REPLACEMENT,
}


def compare_text(original: str, modified: str) -> list[TextDifference]:
    """Compare raw code points, including whitespace, punctuation and marks."""
    if original == modified:
        return []
    matcher = SequenceMatcher(a=original, b=modified, autojunk=False)
    return [
        TextDifference(
            OPCODE_OPERATIONS[tag],
            TextSpan(start_a, end_a, original[start_a:end_a]),
            TextSpan(start_b, end_b, modified[start_b:end_b]),
        )
        for tag, start_a, end_a, start_b, end_b in matcher.get_opcodes()
        if tag != "equal"
    ]
