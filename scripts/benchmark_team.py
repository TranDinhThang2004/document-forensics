"""Measure the local API on synthetic pairs, separate from user history."""

import hashlib
import json
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from docforensics.api import create_app

base = Path("person2")
out = Path("outputs/benchmark-team")
sides = ("original", "modified")


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(resume=False):
    out.mkdir(parents=True, exist_ok=True)
    (out / "visual").mkdir(exist_ok=True)
    with (
        TemporaryDirectory(dir=out) as tmp,
        TestClient(create_app(Path(tmp))) as client,
    ):
        for i, (name, paths, hashes) in enumerate(inputs()):
            for s, p in paths.items():
                if digest(p) != hashes[s]:
                    raise ValueError(str(p))
            target = (out if name.isdecimal() else out / "visual") / (name + ".json")
            if resume and target.exists() and read(target)["hashes"] == hashes:
                continue
            start = time.perf_counter()
            response = client.post(
                "/api/analyze",
                files={s: (p.name, p.read_bytes()) for s, p in paths.items()},
            )
            response.raise_for_status()
            row = {
                "hashes": hashes,
                "seconds": time.perf_counter() - start,
                "result": response.json(),
            }
            target.write_text(json.dumps(row, ensure_ascii=False), encoding="utf8")
            print(i, name, round(row["seconds"], 2), flush=True)


def inputs():
    for f in read(visual / "index.json")["fixtures"]:
        ref = read(visual / f["url"])
        folder = base / (
            "artifacts/week_05/multipage/pair"
            if f["id"] == "appendix-page"
            else "data/week_01/fixtures"
        )
        yield (
            f["id"],
            {s: folder / ref["documents"][s]["name"] for s in sides},
            {s: ref["documents"][s]["sha256"] for s in sides},
        )
    for i, c in enumerate(cases):
        folder = base / (
            "artifacts/week_03/dataset"
            if c["corpus"] == "week03"
            else "artifacts/week_04/structural"
        )
        yield (
            str(i),
            {s: folder / c[s] for s in sides},
            {s: c[s + "_sha256"] for s in sides},
        )


visual = base / "frontend/public/fixtures/week05"
cases = read(base / "docs/week_09/regression.json")["cases"]
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--resume", action="store_true")
    run(parser.parse_args().resume)
