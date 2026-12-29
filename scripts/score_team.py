"""Report count-by-type detection, normalized visual mask overlap and component checks."""

import json
from collections import Counter
from pathlib import Path
from statistics import mean, median
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops, ImageDraw

from docforensics.api import compare_documents, parse_docx
from docforensics.fingerprint import fingerprint_docx
from docforensics.render import RenderedPage
from docforensics.team import project_changes
from docforensics.visual_diff import compare_pages

from .benchmark_team import base, cases, digest, inputs, out, read, sides, visual


def aligned(ref, folder):
    """Isolate the pixel detector from layout differences between DOCX renderers."""
    pairs = []
    for side in sides:
        pages = []
        for i, page in enumerate(ref["pages"], 1):
            if page[side]:
                asset = page[side]
                path = folder / asset["url"]
                assert digest(path) == asset["sha256"]
                pages.append(RenderedPage(i, path, str(i)))
        pairs.append(pages)
    with TemporaryDirectory() as tmp:
        pages = compare_pages(*pairs, Path(tmp)).model_dump()["pages"]
    return overlap(
        ref, {"pages": [{**p, "pixel_regions": p["regions"]} for p in pages]}
    )


def fingerprint():
    folder = base / "artifacts/week_08/fingerprint"
    rows = []
    for row in read(folder / "manifest.json")["cases"]:
        paths = [folder / row[s] for s in sides]
        hashes = [digest(p) for p in paths]
        assert hashes == [row["raw_sha256"][s] for s in sides]
        a, b = [fingerprint_docx(p)["components"] for p in paths]
        delta = {"style" if k == "styles" else k for k in a if a[k] != b[k]}
        gt = row["proposed_components"]
        ok = (
            not delta.intersection(gt["same"])
            and delta.issuperset(gt["changed"])
            and (not gt["any_changed"] or bool(delta.intersection(gt["any_changed"])))
        )
        rows.append(
            {
                "case": row["case_id"],
                "raw_ok": (hashes[0] == hashes[1]) == (row["raw_relation"] == "equal"),
                "components_ok": ok,
                "changed": sorted(delta),
            }
        )
    return rows


def overlap(ref, result):
    scores = []
    for i in range(max(len(ref["pages"]), len(result["pages"]))):
        for side in sides:
            truth = Image.new("1", (1000, 1000))
            found = Image.new("1", truth.size)
            if i < len(ref["pages"]):
                p = ref["pages"][i]
                for c in ref["changes"]:
                    for r in c["regions"]:
                        if r["side"] == side and r["page_id"] == p["id"]:
                            x, y = r["x"], r["y"]
                            ImageDraw.Draw(truth).rectangle(
                                [
                                    x * 1000,
                                    y * 1000,
                                    (x + r["width"]) * 1000,
                                    (y + r["height"]) * 1000,
                                ],
                                fill=1,
                            )
            if i < len(result["pages"]):
                p = result["pages"][i]
                if p[side]:
                    w, h = p[side]["width"], p[side]["height"]
                    for x, y, r, b in p["pixel_regions"]:
                        ImageDraw.Draw(found).rectangle(
                            [1000 * x / w, 1000 * y / h, 1000 * r / w, 1000 * b / h],
                            fill=1,
                        )
            union = ImageChops.logical_or(truth, found).histogram()[255]
            if union:
                scores.append(
                    ImageChops.logical_and(truth, found).histogram()[255] / union
                )
    return scores


def score():
    fp = fingerprint()
    counts = Counter()
    rows = []
    times = []
    sources = {name: paths for name, paths, _ in inputs()}
    for i, c in enumerate(cases):
        row = read(out / f"{i}.json")
        assert row["hashes"] == {s: c[s + "_sha256"] for s in sides}
        times.append(row["seconds"])
        expected = Counter(c["expected_types"])
        paths = sources[str(i)]
        assert all(digest(paths[s]) == row["hashes"][s] for s in sides)
        docs = [parse_docx(paths[s]) for s in sides]
        events, _ = project_changes(docs, compare_documents(*docs)["changes"])
        actual = Counter(e["type"] for e in events)
        counts.update(
            tp=sum((expected & actual).values()),
            fp=sum((actual - expected).values()),
            fn=sum((expected - actual).values()),
        )
        rows.append(
            {
                "case": c["pair_id"],
                "expected": expected,
                "observed": actual,
                "match": expected == actual,
            }
        )
    tp, fp_count, fn = counts["tp"], counts["fp"], counts["fn"]
    comparisons = []
    scores = []
    controls = []
    for f in read(visual / "index.json")["fixtures"]:
        d = read(out / "visual" / (f["id"] + ".json"))["result"]
        ref = read(visual / f["url"])
        assert all(
            d["documents"][s]["sha256"] == ref["documents"][s]["sha256"] for s in sides
        )
        values = overlap(ref, d)
        aligned_values = aligned(ref, (visual / f["url"]).parent)
        controls.extend(aligned_values)
        scores.extend(values)
        comparisons.append(
            {
                "case": f["id"],
                "events": len(d["changes"]),
                "linked": sum(bool(e["regions"]) for e in d["changes"]),
                "iou": mean(values) if values else None,
                "same_renderer_iou": mean(aligned_values) if aligned_values else None,
                "visual_change": any(p["pixel_regions"] for p in d["pages"]),
            }
        )
    report = {
        "scope": "synthetic; event type counts per pair, no localization; nonempty page-side masks on 1000x1000 grid, renderer dependent",
        "summary": dict(
            **counts,
            matched_pairs=sum(r["match"] for r in rows),
            pairs=len(rows),
            precision=tp / (tp + fp_count),
            recall=tp / (tp + fn),
            f1=2 * tp / (2 * tp + fp_count + fn),
            median_seconds=median(times),
            mean_iou=mean(scores) if scores else None,
            same_renderer_iou=mean(controls) if controls else None,
            raw_pass=sum(r["raw_ok"] for r in fp),
            component_pass=sum(r["components_ok"] for r in fp),
        ),
        "visual": comparisons,
        "fingerprints": fp,
        "regression": rows,
    }
    path = Path("docs/benchmark-team.json")
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")
    print(report["summary"], comparisons)


if __name__ == "__main__":
    score()
