"""Download the pinned multilingual MiniLM CPU model and verify both files."""

import hashlib
import shutil
import tempfile
from pathlib import Path
from urllib.request import urlopen

BASE = "https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/resolve/e8f8c211226b894fcb81acc59f3b34ba3efd5f42"
FILES = {
    "onnx/model_quint8_avx2.onnx": "98a01d88b7de996cdea58c32ca71208c09968d143798814b2ea09d3439dc334f",
    "tokenizer.json": "2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8",
}


def main():
    folder = Path(__file__).resolve().parents[1] / "outputs/models/minilm"
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder) as scratch:
        for name, expected in FILES.items():
            target = folder / Path(name).name
            if (
                target.exists()
                and hashlib.sha256(target.read_bytes()).hexdigest() == expected
            ):
                continue
            partial = Path(scratch) / target.name
            with (
                urlopen(f"{BASE}/{name}", timeout=90) as response,
                partial.open("wb") as stream,
            ):
                shutil.copyfileobj(response, stream)
            if hashlib.sha256(partial.read_bytes()).hexdigest() != expected:
                raise ValueError(f"Checksum mismatch for {name}")
            partial.replace(target)
    print("Verified MiniLM model:", folder)


if __name__ == "__main__":
    main()
