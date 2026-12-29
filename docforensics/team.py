"""Project the shared forensic evidence into the React Analyze v0 contract."""

import json
import logging
import os
import unicodedata
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

from person2.document_forensics_data.analyze_integration import enrich_analysis
from person2.document_forensics_data.anomaly_model import (
    feature_vector,
    fit_normal_reference,
)
from person2.document_forensics_data.risk_scoring import RuleRiskScorer
from person2.document_forensics_data.risk_service import RiskService
from person2.document_forensics_data.semantic_features import SemanticInput
from person2.document_forensics_data.semantic_service import SemanticImpactService

from .fingerprint import containers

ROOT = Path(__file__).resolve().parents[1]
P2 = ROOT / "person2"
SIDES = ("original", "modified")
TYPES = {
    "text.insertion": "text_insertion",
    "text.deletion": "text_deletion",
    "text.replacement": "text_replacement",
    "table.cell.modified": "table_cell_edit",
    "table.cell.added": "table_cell_added",
    "table.cell.removed": "table_cell_removed",
    "format.run.modified": "run_formatting",
    "format.paragraph.modified": "paragraph_formatting",
    "metadata.modified": "metadata_edit",
    "package.part.added": "package_part_added",
    "package.part.removed": "package_part_removed",
}


def anomaly_reference():
    # Reproduce the experiment from numeric data without deserializing a pickle.
    folder = P2 / "data/week_07"
    manifest = json.loads(
        (folder / "dataset_manifest.json").read_text(encoding="utf-8")
    )
    data = (folder / "features.jsonl").read_bytes()
    if sha256(data).hexdigest() != manifest["features_sha256"]:
        raise ValueError("Risk reference data failed verification")
    rows = [json.loads(line) for line in data.splitlines() if line.strip()]
    train, validation = [
        [
            feature_vector(row["features"])
            for row in rows
            if row["split"] == split and row["label"] == "normal"
        ]
        for split in ("train", "validation")
    ]
    config = json.loads(
        (P2 / "configs/week_07_anomaly.json").read_text(encoding="utf-8")
    )
    return fit_normal_reference(train, validation, config, manifest["model_seed"])


@lru_cache(maxsize=1)
def services():
    version = os.getenv("DOCFORENSICS_CLASSIFIER", "v1")
    classifier = {"v1": "week_06", "v2": "contracts"}.get(version)
    if classifier is None:
        raise ValueError("DOCFORENSICS_CLASSIFIER must be v1 or v2")
    semantic = SemanticImpactService.load(
        P2 / "configs/week_06_model.json",
        Path(os.getenv("DOCFORENSICS_MODEL_CACHE") or ROOT / "outputs/models/minilm"),
        P2 / "data" / classifier / "classifier.json",
        device="cpu",
    )
    policy = json.loads(
        (P2 / "configs/week_07_weights.json").read_text(encoding="utf-8")
    )
    try:
        anomaly = anomaly_reference()
    except (ImportError, OSError, ValueError, KeyError) as exc:
        logging.getLogger(__name__).warning("Anomaly detection unavailable: %s", exc)
        anomaly = None
    return semantic, RiskService(RuleRiskScorer(policy), anomaly)


def event_type(event):
    kind = event["type"]
    node = event["location"]["modified"] or event["location"]["original"] or {}
    if node.get("field") and not kind.startswith("text."):
        return kind
    if kind.startswith("text.") and node.get("story") in ("header", "footer"):
        return node["story"] + "_edit"
    if kind == "section.modified" and any(
        "margin" in key or "gutter" in key for key in event["modified"] or {}
    ):
        return "section_margin_edit"
    if kind == "image.modified":
        a, b = event["original"], event["modified"]
        if a.get("sha256") != b.get("sha256"):
            return "image_replacement"
        if any(a.get(k) != b.get(k) for k in ("width_emu", "height_emu")):
            return "image_geometry_change"
        return "image_relationship_change"
    if kind.startswith("style.definition."):
        return "style_change"
    if kind.startswith("numbering.definition."):
        return "numbering_definition_edit"
    return TYPES.get(kind, kind)


def display(value):
    if value is None:
        return None
    if isinstance(value, dict) and isinstance(value.get("text"), str):
        return value["text"]
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def project_changes(documents, changes):
    indexes = [
        {p["id"]: p["text"] for group in containers(doc) for p in group["paragraphs"]}
        for doc in documents
    ]
    events, contexts = [], {}
    has_edits = any(c["type"] != "package.part.modified" for c in changes)
    parts = {
        (c["type"].split(".")[-1], (c["original"] or c["modified"])["name"]): c["id"]
        for c in changes
        if c["type"] in ("package.part.added", "package.part.removed")
    }
    stories = {}
    related = {}
    for c in changes:
        if c["type"] in ("package.relationship.added", "package.relationship.removed"):
            rel = c["original"] or c["modified"]
            owner = parts.get((c["type"].split(".")[-1], rel["target"]))
            if owner and not rel["external"]:
                related.setdefault(owner, []).append(c["id"])
    children = {eid for group in related.values() for eid in group}
    for change in changes:
        # XML checksums duplicate higher-level edits. Retain them in the full report.
        if (change["type"] == "package.part.modified" and has_edits) or change[
            "id"
        ] in children:
            continue
        kind = event_type(change)
        loc = change["location"]
        node = loc["modified"] or loc["original"] or {}
        values = [display(change[side]) for side in SIDES]
        if kind in ("header_edit", "footer_edit"):
            story_key = (kind, *((loc[s] or {}).get("id") for s in SIDES))
            if story_key in stories:
                stories[story_key].append(change["id"])
                continue
            stories[story_key] = related.setdefault(change["id"], [])
        if kind.startswith("text_") or kind in ("header_edit", "footer_edit"):
            paragraphs = [
                index.get((loc[side] or {}).get("id"), value)
                for side, index, value in zip(SIDES, indexes, values, strict=True)
            ]
            if all(paragraphs) and kind.startswith("text_"):
                contexts[change["id"]] = SemanticInput(*paragraphs, *paragraphs)
            values = paragraphs
        events.append(
            {
                "id": change["id"],
                "type": kind,
                "title": f"{node.get('id') or node.get('scope') or kind} · {change['id']}",
                "before": values[0],
                "after": values[1],
                "regions": [],
                "location": loc,
                "exact_type": change["type"],
                "related_ids": related.get(change["id"], []),
            }
        )
    return events, contexts


def history(versions, count):
    rows = []
    for number, row in enumerate(versions, 1):
        components = row["components"]
        rows.append(
            {
                "version_id": row["id"],
                "version_number": number,
                "parent_version_id": row["parent_id"],
                "file_name": row["filename"],
                "recorded_at": row["created_at"],
                "raw_sha256": row["sha256"],
                "change_count": count if number == 2 else 0,
                "fingerprint": {
                    "algorithm_version": row.get("profile", "normalized-components-3"),
                    "content": components["content"],
                    "structure": components["structure"],
                    "media": components["media"],
                    "style": components["styles"],
                },
            }
        )
    first = versions[0]
    return {
        "schema_version": "1.0.0",
        "document": {
            "document_id": first["document_id"],
            "title": first["filename"],
            "created_at": first["created_at"],
        },
        "versions": rows,
        "comparison": {
            f"{side}_version_id": row["id"]
            for side, row in zip(SIDES, versions, strict=True)
        },
    }


def compact(value):
    return "".join(
        c
        for c in unicodedata.normalize("NFD", value.casefold())
        if not c.isspace() and not unicodedata.combining(c)
    )


def link_regions(events, pages, rendered):
    """Use unique normalized spans intersecting changed pixels, never page order alone."""
    for side, sheets, key in zip(SIDES, rendered, ("before", "after"), strict=True):
        texts = {s.number: "".join(compact(w[0]) for w in s.words) for s in sheets}
        full = "\n".join(texts.values())
        for sheet in sheets:
            page = next(
                (
                    p
                    for p in pages
                    if p[side] and p[side]["page_number"] == sheet.number
                ),
                None,
            )
            if not page or not page["pixel_regions"] or not sheet.words:
                continue
            text = texts[sheet.number]
            offsets, pos = [], 0
            for word, *box in sheet.words:
                size = len(compact(word))
                offsets.append((pos, pos + size, box))
                pos += size
            for event in events:
                if not event["type"].startswith(("text_", "table_cell_")):
                    continue
                query = compact(event[key] or "")
                if not query or query not in text or full.count(query) != 1:
                    continue
                start = text.index(query)
                end = start + len(query)
                if len(query) < 5 and not any(
                    start == a and end == b for a, b, _ in offsets
                ):
                    continue
                boxes = [box for a, b, box in offsets if a < end and b > start]
                width, height = page[side]["width"], page[side]["height"]
                for x, y, r, b in page["pixel_regions"]:
                    hits = [
                        box
                        for box in boxes
                        if box[0] < r and box[2] > x and box[1] < b and box[3] > y
                    ]
                    if not hits:
                        continue
                    left = max(0, min(h[0] for h in hits))
                    top = max(0, min(h[1] for h in hits))
                    right = min(width, max(h[2] for h in hits))
                    bottom = min(height, max(h[3] for h in hits))
                    if right > left and bottom > top:
                        region = {
                            "side": side,
                            "page_id": page["id"],
                            "x": left / width,
                            "y": top / height,
                            "width": (right - left) / width,
                            "height": (bottom - top) / height,
                        }
                        if region not in event["regions"]:
                            event["regions"].append(region)


def build_workspace(documents, exact, result, destination, rendered):
    events, contexts = project_changes(documents, exact["changes"])
    pages = []
    for page in result.visual_diff.pages:
        pages.append(
            {
                "id": f"page-{page.order}",
                **{
                    side: asset.model_dump() if (asset := getattr(page, side)) else None
                    for side in SIDES
                },
                "difference": {
                    "url": page.difference_url,
                    "width": page.canvas_width,
                    "height": page.canvas_height,
                },
                "pixel_regions": page.regions,
            }
        )
    link_regions(events, pages, rendered)
    payload = {
        "schema_version": "0.1.0",
        "source": "exact_diff",
        "analysis_id": str(result.analysis_id),
        "viewer_url": result.viewer_url,
        "report_url": result.report_url,
        "documents": {
            s: {"name": exact[s]["filename"], "sha256": exact[s]["sha256"]}
            for s in SIDES
        },
        "pages": pages,
        "changes": events,
        "provenance": history(result.versions, len(events)),
    }
    semantic, risk = services()
    if "records" in documents[0]:
        risk = RiskService(risk.scorer)
        payload["format"] = documents[0]["format"]
        warnings = [
            "AI và điểm rủi ro trên định dạng này đang thử nghiệm. Mô hình được đánh giá trên DOCX. Đã tắt phát hiện bất thường bằng Isolation Forest."
        ]
        if not events and exact["original"]["sha256"] != exact["modified"]["sha256"]:
            warnings.append(
                "SHA-256 khác nhau dù chưa ghi nhận thay đổi ở các trường được so sánh."
            )
        for side, doc in zip(SIDES, documents, strict=True):
            payload["documents"][side].update(
                summary=doc["summary"],
                counts=doc["counts"],
                ocr_pages=[f["part"] for f in doc["findings"] if f["kind"] == "ocr"],
            )
            warnings.extend(doc["warnings"])
        payload["warnings"] = list(dict.fromkeys(warnings))
    output = enrich_analysis(
        payload,
        comparator_events=events,
        contexts=contexts,
        original_body_paragraph_count=len(documents[0]["body"]["paragraphs"]),
        semantic=semantic,
        risk=risk,
    )
    (destination / "workspace.json").write_text(
        json.dumps(output, ensure_ascii=False, allow_nan=False), encoding="utf-8"
    )
