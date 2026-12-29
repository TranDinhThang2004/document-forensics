"""Check Week 1 schema examples and reject incompatible payloads."""

import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

CONTRACTS = Path(__file__).resolve().parents[1] / "contracts"


def read_json(path: Path) -> dict:
    """Read a UTF-8 contract or example."""
    return json.loads(path.read_text(encoding="utf-8"))


class ContractTests(unittest.TestCase):
    def test_examples_validate(self) -> None:
        for name in ("normalized_document", "change_event"):
            with self.subTest(name=name):
                schema = read_json(CONTRACTS / f"{name}.schema.json")
                Draft202012Validator.check_schema(schema)
                example = read_json(CONTRACTS / "examples" / f"{name}.json")
                Draft202012Validator(schema).validate(example)

    def test_incompatible_event_is_rejected(self) -> None:
        schema = read_json(CONTRACTS / "change_event.schema.json")
        example = read_json(CONTRACTS / "examples" / "change_event.json")
        example["change_type"] = "text_insertion"
        self.assertFalse(Draft202012Validator(schema).is_valid(example))

    def test_unicode_offsets_select_expected_original_text(self) -> None:
        document = read_json(CONTRACTS / "examples" / "normalized_document.json")
        event = read_json(CONTRACTS / "examples" / "change_event.json")
        block = document["blocks"][0]
        side = event["original"]
        self.assertEqual(side["document_id"], document["document_id"])
        self.assertEqual(side["paragraph_id"], block["block_id"])
        text = "".join(run["text"] for run in block["runs"])
        self.assertEqual(text[side["start"] : side["end"]], side["text"])
