"""Private, single-process PDF raster worker."""

import json
import math
import sys
from pathlib import Path

import pymupdf


def rasterize(pdf, destination, side, manifest, dpi, max_pages, max_page_pixels):
    texts = []
    with pymupdf.open(pdf) as document:
        if not 0 < len(document) <= max_pages:
            raise ValueError("PDF page count is outside the supported range.")
        for number, page in enumerate(document, start=1):
            width = math.ceil(page.rect.width * dpi / 72)
            height = math.ceil(page.rect.height * dpi / 72)
            if width * height > max_page_pixels:
                raise ValueError("Rendered page exceeds the pixel limit.")
            pixmap = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csRGB, alpha=False)
            pixmap.save(destination / f"{side}-{number:04d}.png")
            words = []
            for x0, y0, x1, y1, word, *_ in page.get_text("words")[:12000]:
                box = pymupdf.Rect(x0, y0, x1, y1) * page.rotation_matrix
                words.append([word, *[v * dpi / 72 for v in box]])
            texts.append(
                {"text": " ".join(page.get_text().split())[:8000], "words": words}
            )
    manifest.write_text(json.dumps(texts, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    pdf, destination, side, manifest, dpi, max_pages, max_pixels = sys.argv[1:]
    rasterize(
        Path(pdf),
        Path(destination),
        side,
        Path(manifest),
        int(dpi),
        int(max_pages),
        int(max_pixels),
    )
