import json

import pytest

from contracts_lab import INDEX, LAB, ROOT, sha
from contracts_lab.corpus import check_groups, rows
from contracts_lab.external import pairs
from contracts_lab.forensics import replay
from docforensics.exact_diff import compare_documents
from docforensics.parsers.docx_parser import parse_docx
from docforensics.team import project_changes
from person2.document_forensics_data.contract_features import (
    CONTRACT_FEATURES,
    extra,
    quantity,
)
from person2.document_forensics_data.semantic_features import SemanticInput
from person2.document_forensics_data.semantic_service import SemanticImpactService


def test_groups_and_intents_are_isolated():
    examples = list(rows())
    check_groups(examples)
    assert len(examples) == 1440
    assert len({r["intent_id"] for r in examples}) == 720
    assert len(
        {(r["before_paragraph"], r["after_paragraph"]) for r in examples}
    ) == len(examples)
    for row in examples:
        start, before = row["char_start"], row["before_paragraph"]
        assert before[start : start + len(row["removed"])] == row["removed"]
        assert (
            before[:start] + row["inserted"] + before[start + len(row["removed"]) :]
            == row["after_paragraph"]
        )
    for field in ["source_group", "source_sha256", "intent_id", "template_id"]:
        one, two = examples[0], examples[-1]
        with pytest.raises(ValueError, match="overlap"):
            check_groups([one, dict(two, **{field: one[field]})])


def test_public_pairs_are_ordered_separate_and_distinct():
    observed = list(pairs())
    assert len(observed) == 16
    for a, b in observed:
        left, right = INDEX[a], INDEX[b]
        assert left["split"] == right["split"] == "external"
        assert left["group"] == right["group"]
        assert left["version"] < right["version"]
        assert left["sha256"] != right["sha256"]


def test_replay_checks_character_coordinates():
    change = {
        "original": {"char_start": 1, "char_end": 2, "text": "5"},
        "modified": {"char_start": 1, "char_end": 3, "text": "10"},
    }
    assert replay("A5Z", "A10Z", [change])
    assert not replay("A5Z", "A10Q", [change])
    assert not replay("A5Z", "A10Z", [])


def test_features_distinguish_quantity_and_presentation():
    assert quantity("2,4") == quantity("2,40")
    assert quantity("2.400.000") != quantity("2.640.000")
    assert quantity("12/05/2026") != quantity("05/12/2026")
    for a, b, flags in [
        ("2,4 bar", "2,40 bar", [0, 1]),
        ("2,4 bar", "1,4 bar", [1, 0]),
    ]:
        assert extra(SemanticInput(a, b, a, b))[:2] == flags
    assert extra(SemanticInput("15 ngày", "15 giờ", "", ""))[2]


@pytest.mark.parametrize("label", ["HIGH", "MEDIUM", "LOW"])
def test_contract_fixture_and_compatible_service(label):
    folder = ROOT / "fixtures/contracts" / label
    case = json.loads((folder / "expected.json").read_text(encoding="utf8"))
    docs = []
    for side in ("original", "modified"):
        path = folder / case[side]
        assert sha(path) == case[side + "_sha256"]
        docs.append(parse_docx(path))
    changes = compare_documents(*docs)["changes"]
    events, contexts = project_changes(docs, changes)
    # The character diff can split a word substitution into more than one edit.
    assert events and len(events) == len(contexts)
    assert all(
        e["before"] == case["before_paragraph"]
        and e["after"] == case["after_paragraph"]
        for e in events
    )
    assert replay(
        case["before_paragraph"],
        case["after_paragraph"],
        [c for c in changes if c["type"].startswith("text.")],
    )
    head = ROOT / "person2/data/contracts/classifier.json"
    assert sha(head) == json.loads((LAB / "metrics.json").read_text())["model_sha256"]
    assert json.loads(head.read_text())["feature_names"] == list(CONTRACT_FEATURES)
    weights = ROOT / "outputs/models/minilm"
    if not (weights / "model_quint8_avx2.onnx").exists():
        pytest.skip("MiniLM not installed")
    model = SemanticImpactService.load(
        ROOT / "person2/configs/week_06_model.json", weights, head, device="cpu"
    )
    result = model.score(events, contexts)[0]
    assert result["status"] == "scored" and result["model_version"] == "2.0.0"
    assert result["label"] in ("LOW", "MEDIUM", "HIGH")
