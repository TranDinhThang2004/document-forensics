"""Install pinned Vietnamese and English OCR data for PyMuPDF."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

DEST = Path(__file__).resolve().parents[1] / "outputs/models/tessdata"
HASHES = {
    "vie": "79df64caf7bcfb2a27df5042ecb6121e196eada34da774956995747636d5bfa1",
    "eng": "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2",
}


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    for lang, expected in HASHES.items():
        target = DEST / (lang + ".traineddata")
        if not target.is_file() or sha256(target.read_bytes()).hexdigest() != expected:
            with urlopen(
                "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/"
                + target.name,
                timeout=90,
            ) as response:
                data = response.read(16 * 1024 * 1024)
            if sha256(data).hexdigest() != expected:
                raise ValueError("SHA-256 mismatch for " + target.name)
            with TemporaryDirectory(dir=DEST) as tmp:
                stage = Path(tmp) / target.name
                stage.write_bytes(data)
                stage.replace(target)
        print("OCR data verified", lang)


if __name__ == "__main__":
    main()
