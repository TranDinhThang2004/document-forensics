"""Validate a human-edited DOCX holdout against the frozen synthetic release."""

from collections import Counter
from pathlib import Path

from .dataset_io import read_json
from .docx_io import open_docx
from .generator import sha256
from .semantic_dataset import LABELS
from .week09_release import SIDES, corpus_path

MANUAL_MIN = 100
MANUAL_MAX = 200


def audit_manual(index: Path, release: Path) -> dict:
    """Audit submitted provenance and split isolation. Human review verifies the edits."""
    from jsonschema import Draft202012Validator

    schema = {
        "type": "object",
        "required": ["cases"],
        "properties": {
            "cases": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": [
                        "pair_id",
                        "template_id",
                        "language",
                        "source",
                        "permission",
                        "editor_id",
                        "reviewer_id",
                        "original",
                        "modified",
                        "ground_truth",
                    ],
                    "properties": {
                        name: {"type": "string", "minLength": 1, "pattern": r"\S"}
                        for name in (
                            "pair_id",
                            "template_id",
                            "source",
                            "permission",
                            "editor_id",
                            "reviewer_id",
                            "original",
                            "modified",
                            "ground_truth",
                        )
                    }
                    | {"language": {"enum": ["vi", "en"]}},
                },
            }
        },
    }
    submitted = read_json(index)
    Draft202012Validator(schema).validate(submitted)
    reference = read_json(release)
    synthetic_templates = set()
    synthetic_hashes = set()
    for task in reference["tasks"].values():
        for split in task["splits"].values():
            path = corpus_path(release.parent, split["path"])
            if sha256(path) != split["sha256"]:
                raise ValueError(f"Synthetic release split hash mismatch: {path.name}")
            for item in read_json(path)["rows"]:
                synthetic_templates.add(item["template_id"])
                synthetic_hashes.update(item[f"{side}_sha256"] for side in SIDES)

    pairs, ids = set(), set()
    by_language, by_workflow, by_impact = Counter(), Counter(), Counter()
    for row in submitted["cases"]:
        pair_id = row["pair_id"]
        if (
            pair_id in ids
            or row["template_id"] in synthetic_templates
            or row["editor_id"].strip().casefold()
            == row["reviewer_id"].strip().casefold()
        ):
            raise ValueError(
                f"Duplicate ID, synthetic template overlap or self-review: {pair_id}"
            )
        ids.add(pair_id)
        truth = read_json(corpus_path(index.parent, row["ground_truth"]))
        if (
            truth["pair_id"] != pair_id
            or truth["annotation_method"] != "human_edited_and_reviewed"
            or truth["workflow"]
            not in {"unchanged", "authorized_edit", "unauthorized_edit"}
            or not isinstance(truth["changes"], list)
        ):
            raise ValueError(f"Missing human provenance or invalid workflow: {pair_id}")
        hashes = []
        for side in SIDES:
            path = corpus_path(index.parent, row[side])
            open_docx(path)
            digest = sha256(path)
            if truth[side]["sha256"] != digest or digest in synthetic_hashes:
                raise ValueError(f"Hash mismatch or synthetic input overlap: {pair_id}")
            hashes.append(digest)
        pair_digest = tuple(sorted(hashes))
        if (
            pair_digest in pairs
            or (
                hashes[0] == hashes[1]
                and (truth["changes"] or truth["workflow"] != "unchanged")
            )
            or (truth["workflow"] == "unchanged" and truth["changes"])
            or (truth["workflow"] != "unchanged" and not truth["changes"])
        ):
            raise ValueError(f"Duplicate or inconsistent control: {pair_id}")
        pairs.add(pair_digest)
        for change in truth["changes"]:
            if (
                not isinstance(change["type"], str)
                or not change["type"].strip()
                or not isinstance(change["location"], dict)
                or not change["location"]
                or (change["before"] is None and change["after"] is None)
            ):
                raise ValueError(f"Incomplete event annotation: {pair_id}")
            impact = change.get("semantic_impact")
            if impact is not None:
                if (
                    impact not in LABELS
                    or not isinstance(change.get("label_reason"), str)
                    or not change["label_reason"].strip()
                ):
                    raise ValueError(
                        f"Missing justification for impact label: {pair_id}"
                    )
                by_impact[impact] += 1
        by_language[row["language"]] += 1
        by_workflow[truth["workflow"]] += 1

    count = len(ids)
    return {
        "scope": "human_edited_holdout",
        "status": "unavailable" if not count else "audited",
        "pair_count": count,
        "target_range": [MANUAL_MIN, MANUAL_MAX],
        "target_reached": MANUAL_MIN <= count <= MANUAL_MAX,
        "counts_by_language": dict(sorted(by_language.items())),
        "counts_by_workflow": dict(sorted(by_workflow.items())),
        "labeled_impact_events": dict(sorted(by_impact.items())),
        "metrics": None,
        "metrics_status": "no_adjudicated_inputs"
        if not count
        else "predictions_not_evaluated",
    }
