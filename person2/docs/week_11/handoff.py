"""Package the frozen Person 2 RC and verify a standalone submission archive."""

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[2]
RELEASE = Path("data/week_10/release_candidate.json")
SUMS = "SHA256SUMS.json"
DOC_EXTENSIONS = {
    ".md",
    ".csv",
    ".json",
    ".png",
    ".pdf",
    ".html",
    ".docx",
    ".webm",
    ".py",
    ".mjs",
}
REQUIRED = {
    "README.md",
    "docs/week_11/REPORT_AI_DATA.docx",
    "docs/week_11/REPORT_AI_DATA.pdf",
    "docs/week_11/RESULTS_LOCK.json",
    "docs/week_11/presentation/poster-a3.pdf",
    "docs/week_11/presentation/demo-fixture.webm",
    "data/week_06/classifier.json",
    "data/week_07/isolation_forest.joblib",
    "configs/week_06_model.json",
    RELEASE.as_posix(),
}


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verify(archive_path: Path) -> int:
    """Verify the internal archive manifest and check required submission entries."""
    with ZipFile(archive_path) as archive:
        names = archive.namelist()
        if len(set(names)) != len(names) or any(
            PurePosixPath(name).is_absolute()
            or ".." in PurePosixPath(name).parts
            or ":" in name
            or "\\" in name
            for name in names
        ):
            raise ValueError("Archive contains unsafe or duplicate entry names")
        manifest = json.loads(archive.read(SUMS))
        entries = manifest["files"]
        if set(names) != {*entries, SUMS} or REQUIRED - entries.keys():
            raise ValueError("Archive file list differs from the submission manifest")
        for name, expected in entries.items():
            if digest(archive.read(name)) != expected:
                raise ValueError(f"Submission digest mismatch: {name}")
        rc = json.loads(archive.read(RELEASE.as_posix()))
        if any(entries.get(item["path"]) != item["sha256"] for item in rc["files"]):
            raise ValueError("The archive differs from the frozen source release")
        return len(entries)


def pack(output: Path) -> int:
    """Package only frozen sources, documentation, and explicitly produced artifacts."""
    if output.exists():
        raise FileExistsError(output)
    rc = json.loads((ROOT / RELEASE).read_text(encoding="utf-8"))
    pinned = {row["path"]: row["sha256"] for row in rc["files"]}
    selected = set(pinned) | {
        RELEASE.as_posix(),
        ".gitignore",
        "README.md",
        "PROGRESS.md",
    }
    selected.update(
        path.relative_to(ROOT).as_posix()
        for path in (ROOT / "docs").rglob("*")
        if path.is_file() and path.suffix.lower() in DOC_EXTENSIONS
    )
    selected.update(
        path.relative_to(ROOT).as_posix() for path in (ROOT / "data").rglob("*.md")
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        dir=output.parent, suffix=".zip", delete=False
    ) as stage_file:
        stage = Path(stage_file.name)
    try:
        sums = {}
        with ZipFile(stage, "w") as archive:
            for name in sorted(selected):
                source = (ROOT / name).resolve()
                if not source.is_relative_to(ROOT):
                    raise ValueError(f"File is outside the project: {name}")
                data = source.read_bytes()
                sums[name] = digest(data)
                if name in pinned and sums[name] != pinned[name]:
                    raise ValueError(f"Frozen source differs: {name}")
                archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
            metadata = {
                "scope": "person2_submission",
                "rc": rc["version"],
                "files": sums,
            }
            archive.writestr(
                ZipInfo(SUMS),
                json.dumps(metadata, indent=2) + "\n",
                compress_type=ZIP_DEFLATED,
            )
        count = verify(stage)
        stage.rename(output)
        return count
    finally:
        stage.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("pack", "verify"))
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    count = (pack if args.command == "pack" else verify)(args.archive)
    print(f"{count} submission entries verified: {args.archive}")
