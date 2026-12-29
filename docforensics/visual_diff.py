"""Ordered page alignment and pixel-region overlays for rendered DOCX pages."""

from __future__ import annotations

import hashlib
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from PIL import Image, ImageChops, ImageDraw
from pydantic import BaseModel

from docforensics.render import DPI, RenderedPage

Box = tuple[int, int, int, int]


class PageAsset(BaseModel):
    page_number: int
    url: str
    width: int
    height: int


class PageChange(BaseModel):
    order: int
    status: Literal["unchanged", "modified", "added", "removed"]
    original: PageAsset | None
    modified: PageAsset | None
    difference_url: str
    canvas_width: int
    canvas_height: int
    changed_pixels: int
    regions: list[Box]


class VisualDiff(BaseModel):
    dpi: int
    pages: list[PageChange]


@dataclass
class _Signature:
    digest: bytes
    text: Counter[str]
    thumbnail: Image.Image
    ink: int


def _signature(page: RenderedPage) -> _Signature:
    with Image.open(page.path) as image:
        thumbnail = image.convert("L").resize((32, 32), Image.Resampling.BOX)
    ink = sum((255 - tone) * count for tone, count in enumerate(thumbnail.histogram()))
    return _Signature(
        hashlib.sha256(page.path.read_bytes()).digest(),
        Counter(page.text.casefold().split()),
        thumbnail,
        ink,
    )


def _similarity(left: _Signature, right: _Signature) -> float:
    if left.digest == right.digest:
        return 1.0
    delta = ImageChops.difference(left.thumbnail, right.thumbnail).histogram()
    error = sum(tone * count for tone, count in enumerate(delta))
    visual = 1 - error / max(1, left.ink + right.ink)
    words = left.text.total() + right.text.total()
    if words:
        text = 2 * (left.text & right.text).total() / words
        return 0.85 * text + 0.14 * visual
    return 0.99 * visual


def align_pages(
    original: list[RenderedPage], modified: list[RenderedPage]
) -> list[tuple[int | None, int | None]]:
    """Return zero-based page pairs in reading order using an insertion/deletion cost."""
    left, right = (
        [_signature(page) for page in original],
        [_signature(page) for page in modified],
    )
    n, m = len(left), len(right)
    gap = 0.65
    costs = [[0.0] * (m + 1) for _ in range(n + 1)]
    moves = [["pair"] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        costs[i][0], moves[i][0] = i * gap, "remove"
    for j in range(1, m + 1):
        costs[0][j], moves[0][j] = j * gap, "add"
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            pair = costs[i - 1][j - 1] + 1.10 * (
                1 - _similarity(left[i - 1], right[j - 1])
            )
            choices = (
                (pair, "pair"),
                (costs[i - 1][j] + gap, "remove"),
                (costs[i][j - 1] + gap, "add"),
            )
            costs[i][j], moves[i][j] = min(choices, key=lambda item: item[0])
    result = []
    while n or m:
        move = moves[n][m]
        result.append(
            (n - 1 if move != "add" else None, m - 1 if move != "remove" else None)
        )
        n -= move != "add"
        m -= move != "remove"
    return list(reversed(result))


def _regions(mask: Image.Image, tile: int = 32) -> list[Box]:
    """Merge neighboring dirty tiles and return tight boxes around their pixels."""
    dirty = {}
    bounds = mask.getbbox()
    if bounds is None:
        return []
    for y in range(bounds[1] // tile, (bounds[3] - 1) // tile + 1):
        for x in range(bounds[0] // tile, (bounds[2] - 1) // tile + 1):
            left, top = x * tile, y * tile
            rect = mask.crop(
                (left, top, min(left + tile, mask.width), min(top + tile, mask.height))
            ).getbbox()
            if rect:
                dirty[x, y] = (
                    rect[0] + left,
                    rect[1] + top,
                    rect[2] + left,
                    rect[3] + top,
                )
    result = []
    for tile_position in sorted(dirty, key=lambda item: (item[1], item[0])):
        if tile_position not in dirty:
            continue
        boxes = [dirty.pop(tile_position)]
        stack = [tile_position]
        while stack:
            x, y = stack.pop()
            for neighbor in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if neighbor in dirty:
                    boxes.append(dirty.pop(neighbor))
                    stack.append(neighbor)
        result.append(
            (
                min(box[0] for box in boxes),
                min(box[1] for box in boxes),
                max(box[2] for box in boxes),
                max(box[3] for box in boxes),
            )
        )
    return result


def _read(page: RenderedPage | None) -> Image.Image | None:
    if page is None:
        return None
    with Image.open(page.path) as source:
        return source.convert("RGB")


def _canvas(image: Image.Image | None, size: tuple[int, int]) -> Image.Image:
    canvas = Image.new("RGB", size, "white")
    if image is not None:
        canvas.paste(image, (0, 0))
    return canvas


def _pixel_mask(
    before: Image.Image, after: Image.Image, left: Image.Image, right: Image.Image
) -> Image.Image:
    red, green, blue = ImageChops.difference(left, right).split()
    mask = ImageChops.lighter(ImageChops.lighter(red, green), blue).point(
        [0] + [255] * 255
    )
    if before.size != after.size:
        coverages = []
        for image in (before, after):
            coverage = Image.new("L", mask.size)
            coverage.paste(255, (0, 0, image.width, image.height))
            coverages.append(coverage)
        mask = ImageChops.lighter(mask, ImageChops.difference(*coverages))
    return mask


def compare_pages(
    original: list[RenderedPage], modified: list[RenderedPage], destination: Path
) -> VisualDiff:
    pages = []
    for order, (a, b) in enumerate(align_pages(original, modified), start=1):
        old = original[a] if a is not None else None
        new = modified[b] if b is not None else None
        before, after = _read(old), _read(new)
        images = [image for image in (before, after) if image is not None]
        size = (
            max(image.width for image in images),
            max(image.height for image in images),
        )
        left, right = _canvas(before, size), _canvas(after, size)
        if before is None or after is None:
            mask = Image.new("L", size, 255)
            regions = [(0, 0, *size)]
            status = "added" if before is None else "removed"
        else:
            mask = _pixel_mask(before, after, left, right)
            regions = _regions(mask)
            status = "modified" if regions else "unchanged"
        overlay = right if after is not None else left
        if regions:
            highlight = Image.new("RGB", size, "#d12646")
            overlay = Image.composite(
                Image.blend(overlay, highlight, 0.45), overlay, mask
            )
            draw = ImageDraw.Draw(overlay)
            for x0, y0, x1, y1 in regions:
                draw.rectangle((x0, y0, x1 - 1, y1 - 1), outline="#a11532", width=2)
        name = f"difference-{order:04d}.png"
        overlay.save(destination / name)
        pages.append(
            PageChange(
                order=order,
                status=status,
                original=_asset(old, before),
                modified=_asset(new, after),
                difference_url=name,
                canvas_width=size[0],
                canvas_height=size[1],
                changed_pixels=mask.histogram()[255],
                regions=regions,
            )
        )
    return VisualDiff(dpi=DPI, pages=pages)


def _asset(page: RenderedPage | None, image: Image.Image | None) -> PageAsset | None:
    if page is None or image is None:
        return None
    return PageAsset(
        page_number=page.number,
        url=page.path.name,
        width=image.width,
        height=image.height,
    )
