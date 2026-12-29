"""Compare unedited Common Paper DOCX releases and selected publisher changelog items."""

import itertools
from collections import Counter, defaultdict

from docx import Document

from docforensics.exact_diff import compare_documents
from docforensics.parsers.docx_parser import parse_docx
from docforensics.team import project_changes

from . import INDEX, LAB, OUT, save, verified

# One check per named release, selected from publisher summaries. Not exhaustive.
CHECKS = {
    "cloud-service-agreement-1.1": ("Disclosing Party", "Discloser"),
    "cloud-service-agreement-2.0": ("", "Framework Terms"),
    "cloud-service-agreement-2.1": ("Version 2.0", "Version 2.1"),
    "cloud-service-agreement-3.0": ("", "Supercap"),
    "data-processing-agreement-1.1": (
        "the terms of Agreement",
        "the terms of the Agreement",
    ),
    "data-processing-agreement-1.2": ("", "Personnel Confidentiality"),
    "design-partner-agreement-1.1": ("Disclosing Party", "Discloser"),
    "design-partner-agreement-1.3": ("allow any anyone else", "allow anyone else"),
    "mutual-nda-1.1": (
        "no less protective",
        "no less protective of the Disclosing Party",
    ),
    "partnership-agreement-1.1": (
        "Limitation not Liability",
        "Limitation of Liability",
    ),
    "partnership-agreement-1.2": ("Payment & Fees", "Payment & Taxes"),
    "professional-services-agreement-1.1": ("Disclosing Party", "Discloser"),
    "service-level-agreement-2.0": ("", "Response Time"),
}


def pairs():
    groups = defaultdict(list)
    for key, item in INDEX.items():
        if item["split"] == "external":
            groups[item["group"]].append(key)
    for group in sorted(groups):
        order = sorted(
            groups[group], key=lambda k: tuple(map(int, INDEX[k]["version"].split(".")))
        )
        yield from itertools.pairwise(order)


def matches(before, after, anchor):
    a, b = (s.casefold() for s in anchor)
    left, right = (s.casefold() for s in (before, after))
    # A term can already occur elsewhere in the same clause.
    return (
        a in left
        and right.count(b) > left.count(b)
        and (not a or a in b or left.count(a) > right.count(a))
    )


def wording(path):
    doc = Document(path)
    return "\n".join(
        [p.text for p in doc.paragraphs]
        + [c.text for t in doc.tables for r in t.rows for c in r.cells]
    )


def run():
    summary = []
    for old, new in pairs():
        paths = [verified(k) for k in (old, new)]
        docs = [parse_docx(f) for f in paths]
        report = compare_documents(*docs)
        events, _ = project_changes(docs, report["changes"])
        info = {
            "original": old,
            "modified": new,
            "source": INDEX[new]["page"],
            "changes": len(events),
            "counts": dict(Counter(e["type"] for e in events)),
        }
        anchor = CHECKS.get(new[3:])
        if anchor:
            before, after = [wording(f) for f in paths]
            # Check expected wording independently of the application output.
            in_files = matches(before, after, anchor)
            hits = [
                e["id"]
                for e in events
                if e["type"].startswith(("text_", "table_cell_"))
                and matches(e["before"] or "", e["after"] or "", anchor)
            ]
            info.update(
                anchor=anchor, in_files=in_files, matched=bool(hits), event_ids=hits[:3]
            )
        summary.append(info)
        save(OUT / "comparisons" / (new + ".json"), {"pair": info, "events": events})
        print(new, len(events), info.get("in_files"), info.get("matched"), flush=True)
    save(LAB / "public_pairs.json", summary)


if __name__ == "__main__":
    run()
