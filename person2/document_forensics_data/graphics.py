"""Generate small, deterministic PNG assets for synthetic DOCX documents."""

import struct
import zlib
from io import BytesIO

CHART_WIDTH, CHART_HEIGHT = 120, 16
ACTIVE_COLOR = bytes((24, 107, 117))
TRACK_COLOR = bytes((220, 229, 232))


def _png_chunk(kind: bytes, data: bytes) -> bytes:
    return (
        struct.pack(">I", len(data))
        + kind
        + data
        + struct.pack(">I", zlib.crc32(kind + data))
    )


def progress_image(completed: int, total: int = 100) -> BytesIO:
    """Draw a horizontal indicator for a bounded fraction."""
    if not 0 <= completed <= total or total == 0:
        raise ValueError("The chart fraction must be between zero and one")
    filled = CHART_WIDTH * completed // total
    scanline = b"\x00" + ACTIVE_COLOR * filled + TRACK_COLOR * (CHART_WIDTH - filled)
    header = struct.pack(">IIBBBBB", CHART_WIDTH, CHART_HEIGHT, 8, 2, 0, 0, 0)
    return BytesIO(
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", header)
        + _png_chunk(b"IDAT", zlib.compress(scanline * CHART_HEIGHT))
        + _png_chunk(b"IEND", b"")
    )
