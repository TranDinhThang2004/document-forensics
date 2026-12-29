"""Test DOCX paragraph locations and edit replay, not bounding boxes or semantics."""

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

from docforensics.exact_diff import compare_documents
from docforensics.parsers.docx_parser import parse_docx
from docforensics.team import project_changes

from . import LAB, OUT, save
from .corpus import DATA, load


@lru_cache(maxsize=4)
def original(path):
    return parse_docx(path)


def replay(before, after, edits):
    x = y = 0
    for event in edits:
        a, b = event["original"], event["modified"]
        i, j = a["char_start"], b["char_start"]
        if (
            i < x
            or j < y
            or before[x:i] != after[y:j]
            or before[i : a["char_end"]] != a["text"]
            or after[j : b["char_end"]] != b["text"]
        ):
            return False
        x, y = a["char_end"], b["char_end"]
    return bool(edits) and before[x:] == after[y:]


def evaluate(row):
    base = original(DATA / row["original"])
    revised = parse_docx(DATA / row["modified"])
    changes = compare_documents(base, revised)["changes"]
    events, _ = project_changes([base, revised], changes)
    expected = row["body_paragraph_index"]
    edits = [c for c in changes if c["type"].startswith("text.")]
    correct = [
        c
        for c in edits
        if all(
            (c["location"][side] or {}).get("paragraph_index") == expected
            for side in ("original", "modified")
        )
    ]
    return {
        "id": row["row_id"],
        "layout": row["layout"],
        "source": row["source_id"],
        "paragraph": expected,
        "located": bool(correct),
        "text_events": len(edits),
        "extra_events": len(events) - len(correct),
        "exact": bool(correct)
        and len(correct) == len(events)
        and replay(row["before_paragraph"], row["after_paragraph"], correct),
    }


def run():
    rows = [r for r in load() if r["split"] == "test"]
    results = []
    with ProcessPoolExecutor(max_workers=3) as pool:
        for i, item in enumerate(pool.map(evaluate, rows, chunksize=10)):
            results.append(item)
            if i % 60 == 0:
                print(i, item["id"], flush=True)
    # Evaluate one self-comparison per distinct test baseline.
    controls = {r["original"] for r in rows}
    false_positives = []
    for filename in sorted(controls):
        base = original(DATA / filename)
        if compare_documents(base, base)["changes"]:
            false_positives.append(filename)
    summary = {
        "count": len(results),
        "located": sum(item["located"] for item in results),
        "exact": sum(item["exact"] for item in results),
        "controls": len(controls),
        "false_positives": false_positives,
        "layouts": Counter(item["layout"] for item in results),
        "per_source": {
            k: {
                "total": sum(i["source"] == k for i in results),
                "exact": sum(i["source"] == k and i["exact"] for i in results),
            }
            for k in sorted({i["source"] for i in results})
        },
    }
    print(summary)
    save(LAB / "forensics.json", summary)
    save(OUT / "forensic_results.json", results)


if __name__ == "__main__":
    run()
