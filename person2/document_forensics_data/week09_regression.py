"""Validate synthetic fixture pairs locally and prepare the shared Analyze suite."""

from collections import Counter
from pathlib import Path

from .dataset_io import new_output, read_json, write_json
from .docx_io import open_docx
from .generator import sha256
from .structural_corpus import changed_package_parts
from .templates import ID_PATTERN
from .week09_release import SIDES, corpus_path, verify_pair


def _types(
    corpus: str, row: dict, truth: dict, original: Path, modified: Path
) -> Counter:
    if truth["pair_id"] != row["pair_id"] or truth["template_id"] != row["template_id"]:
        raise ValueError("Ground-truth identity mismatch")
    if corpus == "week04":
        kind = row["change_type"]
        if (
            truth["evidence"]["observation_type"] != kind
            or changed_package_parts(original, modified) != truth["package_delta"]
        ):
            raise ValueError("Structural expectation differs from the package")
        return Counter({kind: 1})
    types = [change["change_type"] for change in truth["changes"]]
    if (
        types != row["change_types"]
        or len(types) != row["change_count"]
        or bool(types) == (row["original_sha256"] == row["modified_sha256"])
    ):
        raise ValueError("Change expectations contradict the pair manifest")
    return Counter(types)


def run_regression(week03: Path, week04: Path, golden: Path, output: Path) -> dict:
    """Reopen and check all DOCX pairs, preserving per-case results for review."""
    settings = read_json(golden)
    index = {(row["corpus"], row["pair_id"]): row for row in settings}
    ids = {row["id"] for row in settings}
    if (
        len(settings) != 10
        or len(index) != 10
        or len(ids) != 10
        or not all(ID_PATTERN.fullmatch(item) for item in ids)
    ):
        raise ValueError("The regression suite requires ten distinct golden cases")
    records = []
    golden_cases = {}
    source_hashes = {}
    visited = set()
    for corpus, root in (("week03", week03), ("week04", week04)):
        manifest = read_json(root / "manifest.json")
        source_hashes[corpus] = sha256(root / "manifest.json")
        rows = manifest["pairs"]
        if len(rows) != manifest["pair_count"]:
            raise ValueError(f"Wrong number of cases in {corpus}")
        for row in rows:
            key = (corpus, row["pair_id"])
            if key in visited:
                raise ValueError(f"Duplicate regression pair: {key}")
            visited.add(key)
            selection = index.get(key)
            result = {"corpus": corpus, "pair_id": key[1], "status": "passed"}
            try:
                truth = verify_pair(root, row)
                original, modified = (corpus_path(root, row[side]) for side in SIDES)
                open_docx(original)
                open_docx(modified)
                types = dict(
                    sorted(_types(corpus, row, truth, original, modified).items())
                )
                if selection is not None and selection["types"] != types:
                    raise ValueError(
                        "Golden change types differ from authored ground truth"
                    )
                result["expected_types"] = types
                if selection is not None:
                    golden_cases[selection["id"]] = {
                        **selection,
                        "note": truth["annotation_method"],
                        "template_id": row["template_id"],
                        "original": row["original"],
                        "modified": row["modified"],
                        "ground_truth": row["ground_truth"],
                        "ground_truth_sha256": sha256(
                            corpus_path(root, row["ground_truth"])
                        ),
                        "original_sha256": row["original_sha256"],
                        "modified_sha256": row["modified_sha256"],
                    }
                result.update(
                    {
                        key: row[key]
                        for key in (
                            "original",
                            "modified",
                            "original_sha256",
                            "modified_sha256",
                        )
                    }
                )
            except (OSError, ValueError, KeyError, TypeError) as exc:
                result.update(status="failed", error=str(exc))
            records.append(result)
    if len(records) < 50 or index.keys() - visited:
        raise ValueError("Regression requires at least 50 pairs and all golden cases")
    counts = Counter(row["status"] for row in records)
    report = {
        "scope": "offline_fixture_integrity",
        "total": len(records),
        "passed": counts["passed"],
        "failed": counts["failed"],
        "analyze_api": {"status": "not_run", "pairs": 0},
        "source_manifest_sha256": source_hashes,
        "cases": records,
    }
    with new_output(output) as stage:
        write_json(stage / "regression.json", report)
        if not report["failed"]:
            write_json(
                stage / "golden.json",
                {
                    "scope": "authored_synthetic_regression",
                    "cases": [golden_cases[row["id"]] for row in settings],
                },
            )
    return report
