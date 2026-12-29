"""Stage a bounded pair of untrusted DOCX streams for the Analyze adapter."""

import re
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import BinaryIO

from .docx_io import MAX_PACKAGE_BYTES, inspect_docx

UPLOAD_CHUNK_BYTES = 64 * 1024
UPLOAD_MAX_NAME_LENGTH = 255
INVALID_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f\x7f]')


@dataclass(frozen=True)
class UploadInput:
    """Untrusted display name and a streaming file supplied by the API adapter."""

    filename: str
    stream: BinaryIO


def _receive(upload: UploadInput, path: Path) -> None:
    name = upload.filename
    if (
        not isinstance(name, str)
        or not 5 < len(name) <= UPLOAD_MAX_NAME_LENGTH
        or name != name.strip()
        or INVALID_NAME.search(name)
        or not name.lower().endswith(".docx")
    ):
        raise ValueError("Upload name must be a single valid .docx filename")
    size = 0
    with path.open("xb") as output:
        while chunk := upload.stream.read(UPLOAD_CHUNK_BYTES):
            size += len(chunk)
            if size > MAX_PACKAGE_BYTES:
                raise ValueError("DOCX upload exceeds the compressed size limit")
            output.write(chunk)
    if not size:
        raise ValueError("DOCX upload is empty")
    inspect_docx(path)


@contextmanager
def stage_docx_pair(
    original: UploadInput, modified: UploadInput, *, temp_root: Path | None = None
) -> Iterator[tuple[Path, Path]]:
    """Use fixed internal names and clean both files when the Analyze job exits."""
    with TemporaryDirectory(prefix="analyze-", dir=temp_root) as directory:
        pair = Path(directory) / "original.docx", Path(directory) / "modified.docx"
        _receive(original, pair[0])
        _receive(modified, pair[1])
        yield pair
