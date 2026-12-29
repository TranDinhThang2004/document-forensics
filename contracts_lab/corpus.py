"""Build paired DOCX files from preassigned source groups, before running either model."""

import json
from collections import Counter

from docx import Document
from docx.shared import Cm, Pt

from person2.document_forensics_data.docx_io import write_docx, write_edited_docx
from person2.document_forensics_data.semantic_dataset import _minimal_edit

from . import INDEX, LAB, OUT, save, sha, verified
from .scenarios import PROFILES, REASONS, rules

DATA = OUT / "data"
MARK = "MÔ PHỎNG HỌC THUẬT • KHÔNG DÙNG ĐỂ KÝ"
LABELS = ("LOW", "MEDIUM", "HIGH")


def rows():
    for n, (key, obj, field, task, right) in enumerate(PROFILES):
        ref = INDEX[key]
        tid = f"vn-{key}-{n + 1:02}"
        for i, frame, initial, choices in rules(n, ref["split"]):
            for j, value in enumerate(choices, 1):
                before, after = (frame.replace("@", v) for v in (initial, value))
                intent = f"{tid}-{i + 1}-{j}"
                for view, prefix in [
                    ("short", ""),
                    ("context", f"Đối tượng đối chiếu là hồ sơ {obj}. "),
                ]:
                    a, b = prefix + before, prefix + after
                    start, removed, inserted = _minimal_edit(a, b)
                    yield {
                        "row_id": f"{intent}-{view}",
                        "intent_id": intent,
                        "template_id": tid,
                        "source_id": key,
                        "source_group": ref["group"],
                        "source_sha256": ref["sha256"],
                        "split": ref["split"],
                        "subject": obj,
                        "label": LABELS[i // 2],
                        "label_reason": REASONS[i],
                        "language": "vi",
                        "view": view,
                        "rule": i + 1,
                        "annotation_method": "authored_synthetic_scenario",
                        "before_clause": before,
                        "after_clause": after,
                        "context": "",
                        "before_paragraph": a,
                        "after_paragraph": b,
                        "char_start": start,
                        "removed": removed,
                        "inserted": inserted,
                    }


def check_groups(records):
    owners, ids = {}, set()
    for row in records:
        rid = row["row_id"]
        if rid in ids or row["before_paragraph"] == row["after_paragraph"]:
            raise ValueError(f"Duplicate ID or empty edit: {rid}")
        ids.add(rid)
        for key in (
            "template_id",
            "intent_id",
            "source_group",
            "source_sha256",
            "original_sha256",
            "modified_sha256",
        ):
            if key not in row:
                continue
            namespace = "file" if key.endswith("sha256") else key
            token = namespace, row[key]
            if owners.setdefault(token, row["split"]) != row["split"]:
                raise ValueError(f"Cross-split overlap: {rid} / {key}")
        for kind in ("clause", "paragraph"):
            token = (
                kind,
                *sorted(
                    " ".join(row[side + "_" + kind].casefold().split())
                    for side in ("before", "after")
                ),
            )
            if owners.setdefault(token, row["split"]) != row["split"]:
                raise ValueError(f"Repeated text across splits: {rid}")


def prepare(row):
    # Contextual housing examples retain the public layout, with a marked simulation appendix.
    key = row["source_id"]
    imported = row["view"] == "context" and INDEX[key]["file"].endswith(".docx")
    if imported:
        doc = Document(verified(key))
        doc.paragraphs[0].insert_paragraph_before(MARK)
        doc.add_page_break()
    else:
        doc = Document()
        doc.styles["Normal"].font.name = "Times New Roman"
        doc.styles["Normal"].font.size = Pt(13)
        doc.sections[0].page_width, doc.sections[0].page_height = Cm(21), Cm(29.7)
        doc.core_properties.author = "Nhóm 22AD • dữ liệu giả lập"
    doc.add_paragraph(MARK).runs[0].bold = True
    heading = doc.add_paragraph().add_run("Phiếu đối chiếu điều khoản")
    heading.bold = True
    heading.font.size = Pt(16)
    doc.add_paragraph("Hạng mục • " + row["subject"].capitalize())
    doc.add_paragraph("Điều khoản cần rà soát").runs[0].bold = True
    doc.add_paragraph(row["before_paragraph"])
    doc.add_paragraph("Các thông tin trong phiếu này là giả định dùng để kiểm thử.")
    if not imported:
        table = doc.add_table(rows=2, cols=2, style="Table Grid")
        for c, t in zip(
            (c for r in table.rows for c in r.cells),
            ("Mã hồ sơ", "Ngôn ngữ", row["template_id"], "Tiếng Việt"),
        ):
            c.text = t
    return doc, len(doc.paragraphs) - 2, imported


def build():
    items = list(rows())
    check_groups(items)
    for key, entry in INDEX.items():
        if entry["split"] != "external":
            verified(key)
    previous = None
    for i, row in enumerate(items):
        if i % 60 == 0:
            print(i, row["template_id"], flush=True)
        # Single and contextual have different baselines. Cache only within each rule.
        if previous != (row["template_id"], row["rule"]):
            previous = row["template_id"], row["rule"]
            cache = {}
        if row["view"] not in cache:
            doc, idx, imported = prepare(row)
            base = (
                DATA / "originals" / f"{previous[0]}-{previous[1]}-{row['view']}.docx"
            )
            base.parent.mkdir(exist_ok=True, parents=True)
            write_docx(doc, base)
            cache[row["view"]] = doc, idx, imported, base, sha(base)
        doc, idx, imported, original, digest = cache[row["view"]]
        modified = DATA / "modified" / (row["row_id"] + ".docx")
        modified.parent.mkdir(exist_ok=True, parents=True)
        doc.paragraphs[idx].runs[0].text = row["after_paragraph"]
        write_edited_docx(original, doc, modified)
        row.update(
            original=original.relative_to(DATA).as_posix(),
            modified=modified.relative_to(DATA).as_posix(),
            original_sha256=digest,
            modified_sha256=sha(modified),
            body_paragraph_index=idx,
            layout="public_with_simulated_appendix" if imported else "simulation",
        )
        # Verify the intended content by opening the resulting Word file.
        if Document(modified).paragraphs[idx].text != row["after_paragraph"]:
            raise ValueError(row["row_id"])
    check_groups(items)
    path = DATA / "ground_truth.jsonl"
    path.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in items),
        encoding="utf8",
        newline="\n",
    )
    save(
        LAB / "corpus.json",
        {
            "sha256": sha(path),
            "rows": len(items),
            "per_split": Counter(r["split"] for r in items),
            "profiles": len({r["template_id"] for r in items}),
            "intents": len({r["intent_id"] for r in items}),
            "layouts": Counter(r["layout"] for r in items),
            "labels": Counter(r["label"] for r in items),
        },
    )


def load():
    path = DATA / "ground_truth.jsonl"
    if sha(path) != json.loads((LAB / "corpus.json").read_text())["sha256"]:
        raise ValueError("Changed contract manifest")
    items = [json.loads(s) for s in path.read_text(encoding="utf8").splitlines()]
    check_groups(items)
    for r in items:
        for side in ("original", "modified"):
            if sha(DATA / r[side]) != r[side + "_sha256"]:
                raise ValueError("Changed DOCX: " + r[side])
    return items


if __name__ == "__main__":
    build()
