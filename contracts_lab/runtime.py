"""Rescore each held-out paragraph separately, as the web service receives it."""

import csv
from collections import defaultdict

from person2.document_forensics_data.semantic_experiment import _score
from person2.document_forensics_data.semantic_features import SemanticInput
from person2.document_forensics_data.semantic_service import SemanticImpactService

from . import LAB, ROOT, save
from .train import FROZEN, MODEL, P2, records


def main():
    stream = [r for r in records() if r["split"] == "test"]
    models = [
        SemanticImpactService.load(
            P2 / "configs/week_06_model.json",
            ROOT / "outputs/models/minilm",
            path,
            device="cpu",
        )
        for path in [FROZEN, MODEL]
    ]
    groups = defaultdict(list)
    with (LAB / "runtime.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["row_id", "suite", "language", "truth", "v1", "v2"])
        for row in stream:
            a, b = row["before_paragraph"], row["after_paragraph"]
            item = SemanticInput(a, b, a, b)
            predictions = [
                model.score(
                    [{"type": "text_replacement", "id": "edit"}], {"edit": item}
                )[0]["label"]
                for model in models
            ]
            group = (
                "legacy"
                if row["source_id"] == "original_synthetic_week06"
                else "contracts"
            )
            writer.writerow(
                [row["row_id"], group, row["language"], row["label"], *predictions]
            )
            for name in (
                group,
                group
                + "_"
                + (row["language"] if group == "legacy" else row["source_id"]),
            ):
                groups[name].append([row["label"], *predictions])
    summary = {}
    for name, entries in sorted(groups.items()):
        truth, one, two = zip(*entries)
        summary[name] = {"v1": _score(truth, one), "v2": _score(truth, two)}
        print(
            name,
            len(entries),
            [
                (round(m["macro_f1"], 4), m["by_label"]["HIGH"]["recall"])
                for m in summary[name].values()
            ],
        )
    save(LAB / "runtime.json", summary)


if __name__ == "__main__":
    main()
