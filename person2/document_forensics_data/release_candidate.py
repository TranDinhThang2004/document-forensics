"""Create and verify the independent Person 2 source release candidate."""

from pathlib import Path

from .dataset_io import read_json
from .generator import sha256
from .week09_release import corpus_path

VERSION = "1.0.0-rc.3"
ROOT_FILES = (
    ".env.example",
    "requirements.txt",
    "requirements-ai.txt",
    "requirements-dev.txt",
    "requirements-win-py313.lock.txt",
    "frontend/.env.example",
    "frontend/index.html",
    "frontend/package.json",
    "frontend/package-lock.json",
    "docs/week_07/metrics.json",
    "docs/week_07/test_predictions.csv",
)
TREES = {
    "configs": {".json"},
    "contracts": {".json"},
    "data": {".json", ".docx", ".joblib"},
    "document_forensics_data": {".py", ".sql"},
    "tests": {".py"},
    "frontend/src": {".js", ".jsx", ".css"},
    "frontend/public": {".json", ".png"},
    "frontend/tools": {".mjs", ".html"},
    "frontend/test": {".mjs"},
}
SELF = "data/week_10/release_candidate.json"


def _source_paths(root: Path) -> list[str]:
    paths = list(ROOT_FILES)
    for name, extensions in TREES.items():
        paths.extend(
            path.relative_to(root).as_posix()
            for path in (root / name).rglob("*")
            if path.is_file()
            and path.suffix in extensions
            and path.relative_to(root).as_posix() != SELF
        )
    return sorted(paths)


def candidate_manifest(root: Path) -> dict:
    """Snapshot the independent code, configs, dependencies and fixture inputs."""
    entries = []
    for relative in _source_paths(root):
        path = corpus_path(root, relative)
        entries.append(
            {"path": relative, "sha256": sha256(path), "bytes": path.stat().st_size}
        )
    return {
        "version": VERSION,
        "scope": "person2_docx",
        "integrated_release": "pending_shared_backend",
        "files": entries,
    }


def verify_candidate(root: Path, manifest: Path) -> int:
    """Check the exact candidate file list and byte hashes."""
    expected = read_json(manifest)
    actual = candidate_manifest(root)
    if expected != actual:
        prior = {entry["path"]: entry for entry in expected["files"]}
        current = {entry["path"]: entry for entry in actual["files"]}
        changed = sorted(
            path
            for path in prior.keys() | current.keys()
            if prior.get(path) != current.get(path)
        )
        raise ValueError(
            "Release candidate mismatch: " + (", ".join(changed[:10]) or "metadata")
        )
    return len(actual["files"])
