"""Score captured comparator and render evidence against the existing holdouts."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from .dataset_io import new_output, read_json, write_json
from .week09_release import SIDES, verify_pair


def _canonical_value(value):
    if not isinstance(value, dict):
        return value
    return {key: val for key, val in value.items() if key != "chart_percent"}


def _signature(kind: str, evidence: dict) -> tuple[str, str]:
    fields = {
        "location": evidence["location"],
        "before": _canonical_value(evidence["before"]),
        "after": _canonical_value(evidence["after"]),
    }
    return kind, json.dumps(fields, sort_keys=True, ensure_ascii=False, allow_nan=False)


def exact_counts(truth: dict, changes: list[dict]) -> dict[str, Counter] | None:
    """Match change type, canonical location and typed values one-to-one."""
    expected = Counter()
    if "evidence" in truth:
        event = truth["evidence"]
        expected[
            _signature(
                event["observation_type"],
                {
                    "location": event["location"],
                    "before": event["values"]["original"],
                    "after": event["values"]["modified"],
                },
            )
        ] += 1
    else:
        for event in truth["changes"]:
            expected[
                _signature(
                    event["change_type"], {**event, "location": event.get("location")}
                )
            ] += 1
    predicted = Counter()
    for event in changes:
        evidence = event.get("evaluation")
        if (
            not isinstance(evidence, dict)
            or not {"location", "before", "after"} <= evidence.keys()
        ):
            return None
        predicted[_signature(event["type"], evidence)] += 1
    result = defaultdict(Counter)
    for key in expected.keys() | predicted.keys():
        matched = min(expected[key], predicted[key])
        result[key[0]].update(
            tp=matched, fp=predicted[key] - matched, fn=expected[key] - matched
        )
    return dict(result)


def _dimensions(page: dict, side: str) -> tuple[int, int] | None:
    asset = page[side]
    if asset is None:
        return None
    shape = (
        (asset["width"], asset["height"]) if isinstance(asset, dict) else tuple(asset)
    )
    if len(shape) != 2 or any(type(size) is not int or size < 1 for size in shape):
        raise ValueError("Invalid page dimensions")
    return shape


def _boxes(payload: dict) -> dict:
    pages = {page["id"]: index for index, page in enumerate(payload["pages"])}
    groups = defaultdict(list)
    for event in payload["changes"]:
        for region in event["regions"]:
            box = tuple(region[key] for key in ("x", "y", "width", "height"))
            x, y, width, height = box
            if (
                region["side"] not in SIDES
                or region["page_id"] not in pages
                or not (
                    0 <= x < 1
                    and 0 <= y < 1
                    and width > 0
                    and height > 0
                    and x + width <= 1.00000001
                    and y + height <= 1.00000001
                )
            ):
                raise ValueError("Invalid normalized visual region")
            index = pages[region["page_id"]]
            if _dimensions(payload["pages"][index], region["side"]) is None:
                raise ValueError("Visual region refers to a missing page image")
            groups[(index, region["side"], event["type"])].append(box)
    return groups


def _iou(a: tuple, b: tuple) -> float:
    x, y, w, h = a
    xx, yy, ww, hh = b
    area = max(0.0, min(x + w, xx + ww) - max(x, xx)) * max(
        0.0, min(y + h, yy + hh) - max(y, yy)
    )
    return area / (w * h + ww * hh - area)


def visual_overlap(truth: dict, response: dict) -> dict | None:
    """Compute normalized region IoU on matching page, side and change type."""
    from scipy.optimize import linear_sum_assignment

    if len(truth["pages"]) != len(response["pages"]):
        return None
    for reference, rendered in zip(truth["pages"], response["pages"], strict=True):
        for side in SIDES:
            a, b = _dimensions(reference, side), _dimensions(rendered, side)
            if (a is None) != (b is None) or (a and b and a[0] * b[1] != b[0] * a[1]):
                return None
    expected, predicted = _boxes(truth), _boxes(response)
    total, paired = 0.0, 0
    for key in expected.keys() & predicted.keys():
        matrix = [[_iou(a, b) for b in predicted[key]] for a in expected[key]]
        rows, columns = linear_sum_assignment(matrix, maximize=True)
        for i, j in zip(rows, columns, strict=True):
            if matrix[i][j] > 0:
                total += matrix[i][j]
                paired += 1
    count = sum(map(len, expected.values()))
    return {
        "expected_regions": count,
        "matched_regions": paired,
        "unmatched_predicted_regions": sum(map(len, predicted.values())) - paired,
        "iou_sum": total,
        "mean_iou": total / count if count else None,
    }


def _scores(counts: Counter) -> dict:
    tp, fp, fn = (counts[k] for k in ("tp", "fp", "fn"))
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
        "f1": 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else None,
    }


def score_capture(
    capture: Path, week03: Path, week04: Path, visual: Path, output: Path
) -> dict:
    """Export coverage, exact change metrics and visual overlap from a captured run."""
    run = read_json(capture)
    if run.get("scope") != "analyze_api_response":
        raise ValueError("Use a captured Analyze response report")
    roots = {"week03": week03, "week04": week04}
    reference = {}
    for corpus, root in roots.items():
        for item in read_json(root / "manifest.json")["pairs"]:
            reference[(corpus, item["pair_id"])] = item
    for item in read_json(visual / "index.json")["fixtures"]:
        case_id = item["id"]
        if not case_id.replace("-", "").isalnum():
            raise ValueError("Invalid visual case ID")
        fixture = read_json(visual / case_id / "result.json")
        if fixture["source"] != "fixture" or fixture["analysis_id"] != case_id:
            raise ValueError("Visual reference identity mismatch")
        reference[("visual", case_id)] = fixture
    totals = defaultdict(Counter)
    records, overlaps, seen = [], [], set()
    metrics_totals = Counter()
    for item in run["cases"]:
        corpus, case_id = key = (item["corpus"], item["pair_id"])
        if key in seen or key not in reference:
            raise ValueError(f"Unknown or duplicate acceptance case: {key}")
        seen.add(key)
        expected = reference[key]
        response = item.get("response")
        record = {"corpus": corpus, "pair_id": case_id}
        if response is None:
            records.append(
                {**record, "status": "missing_response", "error": item.get("error")}
            )
            continue
        hashes = {
            side: expected["documents"][side]["sha256"]
            if corpus == "visual"
            else expected[f"{side}_sha256"]
            for side in SIDES
        }
        if hashes != response["document_sha256"]:
            raise ValueError(f"Captured input hashes differ from the reference: {key}")
        if corpus == "visual":
            overlap = visual_overlap(expected, response)
            if overlap is None:
                records.append({**record, "status": "incomparable_pages"})
            else:
                overlaps.append(overlap)
                records.append({**record, "status": "scored", **overlap})
            continue
        for_type = exact_counts(
            verify_pair(roots[corpus], expected), response["changes"]
        )
        if for_type is None:
            records.append({**record, "status": "missing_evaluation_evidence"})
            continue
        metrics_totals["cases"] += 1
        for kind, counts in for_type.items():
            totals[kind].update(counts)
            metrics_totals.update(counts)
        records.append({**record, "status": "scored", "counts_by_type": for_type})
    visual_total = sum(row["expected_regions"] for row in overlaps)
    report = {
        "scope": "integrated_analyze_capture",
        "expected_pairs": len(reference),
        "captured_pairs": len(seen),
        "responses": sum("response" in item for item in run["cases"]),
        "exact": {
            "expected_pairs": sum(corpus != "visual" for corpus, _ in reference),
            "scored_pairs": metrics_totals["cases"],
            "micro": _scores(metrics_totals) if metrics_totals["cases"] else None,
            "by_type": {
                kind: _scores(counts) for kind, counts in sorted(totals.items())
            },
        },
        "visual": {
            "expected_pairs": sum(corpus == "visual" for corpus, _ in reference),
            "scored_pairs": len(overlaps),
            "expected_regions": visual_total,
            "unmatched_predicted_regions": sum(
                row["unmatched_predicted_regions"] for row in overlaps
            ),
            "mean_iou": sum(row["iou_sum"] for row in overlaps) / visual_total
            if visual_total
            else None,
        },
        "cases": records,
    }
    with new_output(output) as stage:
        write_json(stage / "acceptance.json", report)
        with (stage / "exact-by-type.csv").open(
            "w", encoding="utf-8", newline=""
        ) as file:
            writer = csv.DictWriter(
                file, fieldnames=["type", "tp", "fp", "fn", "precision", "recall", "f1"]
            )
            writer.writeheader()
            writer.writerows(
                {"type": kind, **scores}
                for kind, scores in report["exact"]["by_type"].items()
            )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("capture", "week03", "week04", "visual", "output"):
        parser.add_argument(f"--{flag}", type=Path, required=True)
    args = parser.parse_args()
    report = score_capture(
        args.capture, args.week03, args.week04, args.visual, args.output
    )
    print(
        f"Exact pairs scored: {report['exact']['scored_pairs']}/{report['exact']['expected_pairs']}"
    )
    print(
        f"Visual pairs scored: {report['visual']['scored_pairs']}/{report['visual']['expected_pairs']}"
    )
    return int(
        report["exact"]["scored_pairs"] != report["exact"]["expected_pairs"]
        or report["visual"]["scored_pairs"] != report["visual"]["expected_pairs"]
    )


if __name__ == "__main__":
    raise SystemExit(main())
