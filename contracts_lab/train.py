"""Compare the frozen head against two refits. No test examples enter fitting or selection."""

import csv
from collections import Counter

import numpy as np

from person2.document_forensics_data.contract_features import (
    CONTRACT_FEATURES,
    CONTRACT_VERSION,
    extra,
)
from person2.document_forensics_data.dataset_io import read_json
from person2.document_forensics_data.semantic_dataset import build_semantic_corpus
from person2.document_forensics_data.semantic_embeddings import MiniLMEncoder
from person2.document_forensics_data.semantic_experiment import (
    _fit_classifier,
    _score,
    load_corpus,
    threshold_predict,
)
from person2.document_forensics_data.semantic_features import (
    SemanticInput,
    extract_features,
)

from . import LAB, ROOT, save, sha
from .corpus import check_groups, load

P2 = ROOT / "person2"
MODEL = P2 / "data/contracts/classifier.json"
FROZEN = P2 / "data/week_06/classifier.json"


def records():
    folder = P2 / "artifacts/week_06/dataset"
    if not folder.exists():
        build_semantic_corpus(
            P2 / "configs/week_06_impact_cards.json",
            P2 / "configs/week_02_templates.json",
            P2 / "data/week_02/templates",
            folder,
        )
    manifest, old = load_corpus(folder)
    if (
        manifest["corpus_sha256"]
        != read_json(P2 / "data/week_06/dataset_manifest.json")["corpus_sha256"]
    ):
        raise ValueError("Legacy release differs")
    for r in old:
        for side in ("original", "modified"):
            if sha(folder / r[side]) != r[side + "_sha256"]:
                raise ValueError("Legacy DOCX mismatch")
    dataset = old + load()
    check_groups(dataset)
    return dataset


def fit():
    rows = records()
    cfg = read_json(P2 / "configs/week_06_model.json")
    inputs = [SemanticInput.from_row(r) for r in rows]
    encoder = MiniLMEncoder(cfg, ROOT / "outputs/models/minilm", "cpu")
    # Dynamic INT8 ranges depend on batch composition. Keep test and training
    # embeddings separate, and never mix the archived and new evaluations.
    raw = [None] * len(rows)
    for scope in ("original_synthetic_week06", "contracts"):
        for split in ("train", "validation", "test"):
            idx = [
                i
                for i, r in enumerate(rows)
                if r["split"] == split
                and (r["source_id"] == "original_synthetic_week06")
                == (scope != "contracts")
            ]
            values, n = extract_features([inputs[i] for i in idx], encoder)
            for i, value in zip(idx, values, strict=True):
                raw[i] = value
            print("Encoded", scope, split, n, flush=True)
    x = np.array([vec + extra(item) for vec, item in zip(raw, inputs, strict=True)])
    labels = np.array([r["label"] for r in rows])
    train, valid, test = [
        np.array([r["split"] == s for r in rows])
        for s in ("train", "validation", "test")
    ]
    old = np.array([r["source_id"] == "original_synthetic_week06" for r in rows])
    frozen = read_json(FROZEN)
    tuned = read_json(P2 / "docs/week_10/semantic/metrics.json")["validation_selection"]
    # Same published thresholds and weights on both test suites.
    scaled = (x[:, :6] - frozen["scaler_mean"]) / frozen["scaler_scale"]
    pred = {
        "cosine": np.array(
            [threshold_predict(v[0], tuned["high_max"], tuned["low_min"]) for v in x]
        ),
        "v1": np.array(frozen["classes"])[
            (scaled @ np.array(frozen["coefficients"]).T + frozen["intercept"]).argmax(
                axis=1
            )
        ],
    }
    selections = {}
    for name, width in [("refit6", 6), ("v2", len(CONTRACT_FEATURES))]:
        model, value, strength = _fit_classifier(
            x[train, :width],
            labels[train],
            x[valid, :width],
            labels[valid],
            cfg["regularization_candidates"],
            63,
        )
        selections[name] = {"C": strength, "validation_macro_f1": value}
        pred[name] = model.predict(x[:, :width])
        if name == "v2":
            scale, lr = model.steps[0][1], model.steps[1][1]
            save(
                MODEL,
                dict(
                    frozen,
                    model_version=CONTRACT_VERSION,
                    feature_names=list(CONTRACT_FEATURES),
                    classes=lr.classes_.tolist(),
                    scaler_mean=scale.mean_.tolist(),
                    scaler_scale=scale.scale_.tolist(),
                    coefficients=lr.coef_.tolist(),
                    intercept=lr.intercept_.tolist(),
                    legacy_sha256=sha(FROZEN),
                    corpus_sha256=read_json(LAB / "corpus.json")["sha256"],
                ),
            )
    summary = {
        "selection": selections,
        "splits": Counter(r["split"] for r in rows),
        "seed": 63,
        "model_sha256": sha(MODEL),
        "labels": ["LOW", "MEDIUM", "HIGH"],
        "results": {},
    }
    vi = np.array([r["language"] == "vi" for r in rows])
    groups = {
        "legacy": test & old,
        "legacy_vi": test & old & vi,
        "legacy_en": test & old & ~vi,
        "contracts": test & ~old,
        "contracts_short": test & ~old & np.array([r["view"] == "short" for r in rows]),
    }
    for key, subset in groups.items():
        results = {
            name: _score(labels[subset], guess[subset]) for name, guess in pred.items()
        }
        summary["results"][key] = results
        print(
            key,
            int(subset.sum()),
            {
                k: (round(v["macro_f1"], 4), v["by_label"]["HIGH"]["recall"])
                for k, v in results.items()
            },
            flush=True,
        )
    with (LAB / "predictions.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as stream:
        writer = csv.writer(stream)
        writer.writerow(
            ["id", "source", "split", "language", "intent", "truth", *pred.keys()]
        )
        for i in np.where(test)[0]:
            r = rows[i]
            writer.writerow(
                [
                    r["row_id"],
                    r["source_id"],
                    r["split"],
                    r["language"],
                    r["intent_id"],
                    r["label"],
                    *[col[i] for col in pred.values()],
                ]
            )
    save(LAB / "metrics.json", summary)


if __name__ == "__main__":
    fit()
