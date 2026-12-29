"""Offline contract experiments, separate from the frozen week 6 and 10 studies."""

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "outputs/contracts"
SOURCES = OUT / "sources"
LAB = ROOT / "docs/contracts"
INDEX = json.loads((HERE / "sources.json").read_text(encoding="utf8"))


def save(target, obj):
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verified(key):
    entry = INDEX[key]
    path = SOURCES / entry["file"]
    if not path.is_file() or sha(path) != entry["sha256"]:
        raise ValueError(
            f"Missing or changed source {key}. Run contracts_lab/fetch.ps1"
        )
    return path
