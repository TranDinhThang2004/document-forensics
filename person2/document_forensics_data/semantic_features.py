"""Extract deterministic features from text and aligned surrounding paragraphs."""

import re
from dataclasses import dataclass

FEATURES = (
    "sentence_cosine",
    "context_cosine",
    "token_distance",
    "length_delta",
    "numeric_token_changed",
    "negation_changed",
)
TOKEN = re.compile(r"\w+", re.UNICODE)
NUMBER = re.compile(r"\d+(?:[.,:/-]\d+)*", re.UNICODE)
NEGATION = frozenset({"không", "chưa", "chẳng", "cấm", "not", "never", "without", "no"})


@dataclass(frozen=True)
class SemanticInput:
    """The affected clauses, their paragraphs and an optional unchanged neighbor."""

    before: str
    after: str
    before_paragraph: str
    after_paragraph: str
    context: str = ""

    @classmethod
    def from_row(cls, row: dict) -> "SemanticInput":
        """Read only the fields available at comparison time."""
        return cls(
            row["before_clause"],
            row["after_clause"],
            row["before_paragraph"],
            row["after_paragraph"],
            row["context"],
        )


def _contextual(paragraph: str, neighbor: str) -> str:
    return f"{paragraph}\n{neighbor}" if neighbor else paragraph


def _lexical(item: SemanticInput) -> tuple[float, float, float, float]:
    original, modified = (
        set(TOKEN.findall(item.before.casefold())),
        set(TOKEN.findall(item.after.casefold())),
    )
    combined = original | modified
    token_distance = 1 - len(original & modified) / len(combined) if combined else 0.0
    length_delta = abs(len(item.before) - len(item.after)) / max(
        1, len(item.before), len(item.after)
    )
    number_changed = float(NUMBER.findall(item.before) != NUMBER.findall(item.after))
    negation_changed = float((original & NEGATION) != (modified & NEGATION))
    return token_distance, length_delta, number_changed, negation_changed


def extract_features(
    inputs: list[SemanticInput], encoder
) -> tuple[list[list[float]], int]:
    """Deduplicate requested texts, batch the encoder, and return one vector per event."""
    sequences = [
        (
            item.before,
            item.after,
            _contextual(item.before_paragraph, item.context),
            _contextual(item.after_paragraph, item.context),
        )
        for item in inputs
    ]
    texts = list(dict.fromkeys(text for row in sequences for text in row))
    vectors = dict(zip(texts, encoder.encode(texts), strict=True))

    def similarity(left: str, right: str) -> float:
        return max(-1.0, min(1.0, float(vectors[left] @ vectors[right])))

    features = [
        [
            similarity(before, after),
            similarity(before_context, after_context),
            *_lexical(item),
        ]
        for item, (before, after, before_context, after_context) in zip(
            inputs, sequences, strict=True
        )
    ]
    return features, len(texts)
