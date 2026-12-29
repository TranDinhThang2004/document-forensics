"""Enrich aligned changes using the same parsed documents as Exact Diff."""

import json
import logging
import re

from docforensics.fingerprint import containers, fingerprint_document
from docforensics.provenance import ProvenanceStore
from docforensics.risk import analyze_report
from docforensics.semantic import HashEmbedding, SemanticConfig, batch_compare

CRITICAL = re.compile(
    r"\d+(?:[.,]\d+)*|\b(?:không|cấm|phải|chưa|not|never|must)\b", re.IGNORECASE
)


def semantic_changes(documents, changes):
    indexes = [
        {p["id"]: p["text"] for group in containers(doc) for p in group["paragraphs"]}
        for doc in documents
    ]
    groups = {}
    for event in changes:
        if not event["type"].startswith(("text.", "table.cell.")):
            continue
        texts = []
        for side, index in zip(("original", "modified"), indexes):
            location = event["location"][side] or {}
            texts.append(
                index.get(location.get("id"), (event[side] or {}).get("text", ""))
            )
        if texts[0] != texts[1]:
            groups.setdefault(tuple(texts), []).append(event["id"])
    if not groups:
        return []
    try:
        scores = batch_compare(list(groups))
    except Exception:
        logging.getLogger(__name__).exception(
            "Embedding unavailable, using lexical fallback"
        )
        scores = batch_compare(list(groups), backend=HashEmbedding(SemanticConfig()))
    for (before, after), score in zip(groups, scores, strict=True):
        score["change_ids"] = groups[before, after]
        score["scope"] = "paragraph_or_cell"
        score["critical_tokens_changed"] = CRITICAL.findall(
            before.casefold()
        ) != CRITICAL.findall(after.casefold())
        if score["critical_tokens_changed"]:
            score["semantic_impact"] = "HIGH"
        elif not before.strip() or not after.strip():
            score["semantic_impact"] = (
                "HIGH" if before.strip() or after.strip() else "LOW"
            )
        if not before.strip() or not after.strip():
            score["similarity"] = None
    return scores


def enrich(documents, exact, destination, analysis_id):
    scores = semantic_changes(documents, exact["changes"])
    risk = analyze_report(exact, semantic_events=scores)
    store = ProvenanceStore(destination / "versions.sqlite3")
    document_id = store.add_document(exact["original"]["filename"], analysis_id)
    parent = None
    for document in documents:
        fingerprint = fingerprint_document(document)
        parent = store.record(
            document_id, document["source"]["sha256"], fingerprint, parent
        )
    versions = store.history(document_id)
    for row, side in zip(versions, ("original", "modified"), strict=True):
        row["filename"] = exact[side]["filename"]
        payload = json.loads(row.pop("payload"))
        row["components"] = payload["components"]
        row["profile"] = payload["profile"]
    return {"semantic": scores, "risk": risk, "versions": versions}
