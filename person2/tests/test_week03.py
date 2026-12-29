"""Exercise the Week 3 corpus and ChangeEvent proposal at their real entry points."""

import copy
import unittest
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from docx import Document
from docx.oxml.ns import qn

from document_forensics_data.change_events import baseline_events, validate_events
from document_forensics_data.corpus import build_pairs
from document_forensics_data.dataset_io import read_json
from document_forensics_data.docx_io import MAIN_PART
from document_forensics_data.generator import EditSpec, Operation, sha256
from document_forensics_data.image_fixtures import DOCUMENT_RELS
from document_forensics_data.multi_text import MultiTextEdit, TextInstruction
from document_forensics_data.string_baseline import compare_text
from document_forensics_data.week03_corpus import build_week03_cases

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "contracts/proposals/change_event.v1.schema.json"
TEMPLATES = ROOT / "data/week_02/templates"


class Week03Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.root = Path(cls.enterClassContext(TemporaryDirectory()))
        week02 = cls.root / "week02"
        build_pairs(
            ROOT / "configs/week_02_templates.json",
            ROOT / "configs/week_02_edits.json",
            TEMPLATES,
            week02,
            seed=27,
        )
        cls.dataset = cls.root / "week03"
        cls.manifest = read_json(
            build_week03_cases(
                ROOT / "configs/week_03_cases.json", TEMPLATES, week02, cls.dataset
            )
        )

    def test_corpus_and_review_annotations_are_reproducible(self) -> None:
        self.assertEqual(
            self.manifest, read_json(ROOT / "data/week_03/dataset_manifest.json")
        )
        rows = self.manifest["pairs"]
        self.assertEqual(len(rows), 50)
        self.assertEqual(self.manifest["new_pair_count"], 20)
        self.assertEqual(self.manifest["zero_content_event_pair_count"], 9)
        self.assertEqual(
            len({(row["original_sha256"], row["modified_sha256"]) for row in rows}), 50
        )
        reviews = read_json(self.dataset / "difficult_cases.json")
        self.assertEqual(reviews, read_json(ROOT / "data/week_03/difficult_cases.json"))
        self.assertEqual(reviews["review_count"], 13)
        self.assertTrue(
            {row["pair_id"] for row in reviews["pairs"]}
            <= {row["pair_id"] for row in rows}
        )
        for row in rows:
            with self.subTest(pair=row["pair_id"]):
                truth = read_json(self.dataset / row["ground_truth"])
                self.assertEqual(
                    truth["content_event_count"], row["content_event_count"]
                )
                for side in ("original", "modified"):
                    self.assertEqual(
                        sha256(self.dataset / row[side]), truth[side]["sha256"]
                    )
                    self.assertEqual(truth[side]["sha256"], row[f"{side}_sha256"])
                if row["change_count"] == 0:
                    self.assertEqual(row["original_sha256"], row["modified_sha256"])

    def test_all_text_spans_replay_the_edited_paragraphs(self) -> None:
        for row in self.manifest["pairs"]:
            if any(kind.startswith("text_") for kind in row["change_types"]):
                with self.subTest(pair=row["pair_id"]):
                    before = Document(self.dataset / row["original"])
                    after = Document(self.dataset / row["modified"])
                    truth = read_json(self.dataset / row["ground_truth"])
                    changes = defaultdict(list)
                    for record in truth["changes"]:
                        index = record["location"]["body_paragraph_index"]
                        changes[index].append(record)
                    for index, paragraph in enumerate(before.paragraphs):
                        original = paragraph.text
                        modified = after.paragraphs[index].text
                        replay = original
                        for change in reversed(changes[index]):
                            a, b = change["before"], change["after"]
                            self.assertEqual(original[a["start"] : a["end"]], a["text"])
                            self.assertEqual(modified[b["start"] : b["end"]], b["text"])
                            replay = (
                                replay[: a["start"]] + b["text"] + replay[a["end"] :]
                            )
                        self.assertEqual(replay, modified)

    def test_new_table_ground_truth_and_proposed_event_shape(self) -> None:
        for row in self.manifest["pairs"]:
            if row["pair_id"].startswith("week03/table/") or row["change_types"] == [
                "table_cell_edit"
            ]:
                with self.subTest(pair=row["pair_id"]):
                    truth = read_json(self.dataset / row["ground_truth"])
                    events = []
                    for index, change in enumerate(truth["changes"]):
                        event = {
                            "schema_version": "1.0.0",
                            "event_id": f"table-{index}",
                            "source": "exact_diff",
                            "confidence_source": "table_alignment",
                            "change_type": change["change_type"],
                        }
                        for side, key in (
                            ("original", "before"),
                            ("modified", "after"),
                        ):
                            observed = change[key]
                            if observed is None:
                                event[side] = None
                                continue
                            if isinstance(observed, str):
                                observed = {
                                    "text": observed,
                                    "table_path": change["location"]["table_path"],
                                }
                            tables = Document(self.dataset / row[side]).tables
                            for location in observed["table_path"]:
                                cell = tables[location["table"]].cell(
                                    location["row"], location["column"]
                                )
                                tables = cell.tables
                            self.assertEqual(cell.text, observed["text"])
                            event[side] = {"document_id": side, **observed}
                        events.append(event)
                    self.assertEqual(validate_events(events, SCHEMA), len(events))
                    if row["pair_id"].startswith("week03/table/"):
                        original_rows = list(
                            Document(self.dataset / row["original"]).tables[0].rows
                        )
                        modified_rows = list(
                            Document(self.dataset / row["modified"]).tables[0].rows
                        )
                        self.assertEqual(
                            len(modified_rows) - len(original_rows),
                            1 if events[0]["change_type"] == "table_cell_added" else -1,
                        )

    def test_image_evidence_and_package_differences(self) -> None:
        for row in self.manifest["pairs"]:
            if not row["change_types"] or not row["change_types"][0].startswith(
                "image_"
            ):
                continue
            with self.subTest(pair=row["pair_id"]):
                change = read_json(self.dataset / row["ground_truth"])["changes"][0]
                event = {
                    "schema_version": "1.0.0",
                    "event_id": "image-observation",
                    "source": "exact_diff",
                    "confidence_source": "media_comparison",
                    "change_type": change["change_type"],
                }
                for side, key in (("original", "before"), ("modified", "after")):
                    values = dict(change[key])
                    values.pop("chart_percent", None)
                    document = Document(self.dataset / row[side])
                    shape = document.inline_shapes[change["location"]["inline_index"]]
                    image = shape._inline.xpath(".//a:blip")[0]
                    relation = image.get(qn("r:embed"))
                    self.assertEqual(
                        (int(shape.width), int(shape.height)),
                        (values["width_emu"], values["height_emu"]),
                    )
                    self.assertEqual(
                        document.part.related_parts[relation].partname,
                        f"/{values['part']}",
                    )
                    if "relationship_id" in values:
                        self.assertEqual(relation, values["relationship_id"])
                    event[side] = {
                        "document_id": side,
                        "image_id": "figure-1",
                        **values,
                    }
                self.assertEqual(validate_events([event], SCHEMA), 1)
                with (
                    ZipFile(self.dataset / row["original"]) as old,
                    ZipFile(self.dataset / row["modified"]) as new,
                ):
                    self.assertEqual(set(old.namelist()), set(new.namelist()))
                    changed_parts = {
                        key for key in old.namelist() if old.read(key) != new.read(key)
                    }
                expected_parts = {
                    "image_replacement": {change["before"]["part"]},
                    "image_geometry_change": {MAIN_PART},
                    "image_relationship_change": {MAIN_PART, DOCUMENT_RELS},
                }
                self.assertEqual(changed_parts, expected_parts[event["change_type"]])

    def test_string_baseline_keeps_unicode_whitespace_and_checks_wire_contract(
        self,
    ) -> None:
        original, modified = "📋 Đợt 1\r\n", "📋 Đợt 2\n"
        self.assertEqual(compare_text(original, original), [])
        self.assertEqual(compare_text("", "đ")[0].change_type, Operation.INSERTION)
        self.assertEqual(compare_text("đ", "")[0].change_type, Operation.DELETION)
        ids = dict(
            original_document_id="orig",
            modified_document_id="mod",
            original_paragraph_id="p-1",
            modified_paragraph_id="p-1",
        )
        events = baseline_events(original, modified, **ids)
        self.assertEqual(validate_events(events, SCHEMA), 1)
        self.assertEqual(events[0]["original"]["start"], 6)
        self.assertEqual(events[0]["original"]["text"], "1\r")
        wrong = copy.deepcopy(events)
        wrong[0]["original"]["end"] += 1
        with self.assertRaisesRegex(ValueError, "Span length"):
            validate_events(wrong, SCHEMA)
        with self.assertRaisesRegex(ValueError, "Duplicate event ID"):
            validate_events(events + events, SCHEMA)
        wrong = copy.deepcopy(events)
        wrong[0]["confidence_source"] = "media_comparison"
        with self.assertRaises(ValueError):
            validate_events(wrong, SCHEMA)

    def test_no_content_controls_produce_no_text_baseline_events(self) -> None:
        controls = [
            row for row in self.manifest["pairs"] if row["content_event_count"] == 0
        ]
        self.assertEqual(len(controls), 9)
        for row in controls:
            with self.subTest(pair=row["pair_id"]):
                original = Document(self.dataset / row["original"])
                modified = Document(self.dataset / row["modified"])
                for before, after in zip(
                    original.paragraphs, modified.paragraphs, strict=True
                ):
                    self.assertEqual(compare_text(before.text, after.text), [])

    def test_multi_edit_ambiguous_and_overlapping_targets_are_rejected(self) -> None:
        source = TEMPLATES / "en-hosting-contract.docx"
        output = self.root / "should-not-be-written.docx"
        ambiguous = TextInstruction(
            EditSpec(Operation.INSERTION, "notice", " via mail")
        )
        first = TextInstruction(EditSpec(Operation.DELETION, "30 calendar days"))
        overlapping = TextInstruction(
            EditSpec(Operation.REPLACEMENT, "calendar days", "weeks")
        )
        for instructions, reason in (
            ((first, ambiguous), "Ambiguous"),
            ((first, overlapping), "Overlapping"),
        ):
            with (
                self.subTest(reason=reason),
                self.assertRaisesRegex(ValueError, reason),
            ):
                MultiTextEdit(instructions).apply(source, output)
            self.assertFalse(output.exists())
