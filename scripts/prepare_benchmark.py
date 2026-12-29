"""Rebuild the synthetic benchmark inputs from checked-in sources without overwrites."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "person2"
JOBS = [
    (
        "week_03/week02-source",
        "week02 dataset --config configs/week_02_templates.json --edits configs/week_02_edits.json --templates data/week_02/templates --seed 27",
    ),
    (
        "week_03/dataset",
        "week03 dataset --config configs/week_03_cases.json --templates data/week_02/templates --week02 artifacts/week_03/week02-source",
    ),
    (
        "week_04/structural",
        "week04 fixtures --config configs/week_04_cases.json --templates data/week_02/templates",
    ),
    ("week_05/multipage", "week05 --source data/week_01/fixtures/original.docx"),
    (
        "week_08/fingerprint",
        "week08 fingerprint-corpus --config configs/week_08_fingerprint_cases.json --source data/week_01/fixtures/original.docx --week03 artifacts/week_03/dataset --week04 artifacts/week_04/structural",
    ),
]


def main():
    for folder, command in JOBS:
        dest = ROOT / "artifacts" / folder
        if dest.exists():
            print("Existing", dest)
            continue
        module, *args = command.split()
        subprocess.run(
            [
                sys.executable,
                "-m",
                "document_forensics_data." + module,
                *args,
                "--output",
                "artifacts/" + folder,
            ],
            cwd=ROOT,
            check=True,
        )


if __name__ == "__main__":
    main()
