"""DOCX package checks and reproducible serialization for small research inputs."""

from io import BytesIO
from pathlib import Path
from stat import S_ISREG
from zipfile import ZIP_DEFLATED, BadZipFile, ZipFile, ZipInfo
from zlib import error as CompressionError

from docx import Document
from docx.document import Document as WordDocument
from docx.opc.exceptions import PackageNotFoundError
from lxml import etree

MAX_PACKAGE_BYTES = 20 * 1024 * 1024
MAX_EXPANDED_BYTES = 100 * 1024 * 1024
MAX_PARTS = 2048
MAIN_PART = "word/document.xml"
REQUIRED_PARTS = frozenset(("[Content_Types].xml", "_rels/.rels", MAIN_PART))
GENERIC_PACKAGE_ERROR = "Cannot read a valid DOCX package"


def check_input_file(path: Path) -> None:
    """Reject unsupported filenames and files exceeding the input size limit."""
    if path.suffix.lower() != ".docx":
        raise ValueError("Input must have a .docx extension")
    status = path.stat()
    if not S_ISREG(status.st_mode):
        raise ValueError("DOCX input must be a regular file")
    if status.st_size == 0:
        raise ValueError("DOCX input is empty")
    if status.st_size > MAX_PACKAGE_BYTES:
        raise ValueError("DOCX input exceeds the compressed size limit")


def inspect_docx(path: Path) -> list[dict[str, str | int]]:
    """Return the package inventory for a conventional, small DOCX file."""
    check_input_file(path)
    try:
        with ZipFile(path) as archive:
            parts = archive.infolist()
            names = {part.filename for part in parts}
            if (
                len(parts) > MAX_PARTS
                or sum(part.file_size for part in parts) > MAX_EXPANDED_BYTES
            ):
                raise ValueError("DOCX input exceeds the package expansion limits")
            if len(names) != len(parts) or REQUIRED_PARTS - names:
                raise ValueError("DOCX package has duplicate or missing parts")
            if any(
                any(
                    segment in {"", ".", ".."}
                    for segment in part.orig_filename.removesuffix("/").split("/")
                )
                or any(char in part.orig_filename for char in ("\\", ":", "\0"))
                for part in parts
            ):
                raise ValueError("DOCX package contains an invalid part name")
            if any(part.flag_bits & 1 for part in parts):
                raise ValueError("Encrypted DOCX parts are unsupported")
            if archive.testzip() is not None:
                raise ValueError("DOCX package contains a damaged ZIP entry")
            return [
                {"name": part.filename, "size_bytes": part.file_size}
                for part in sorted(parts, key=lambda part: part.filename)
            ]
    except (BadZipFile, CompressionError, NotImplementedError) as exc:
        raise ValueError(GENERIC_PACKAGE_ERROR) from exc


def open_docx(path: Path) -> WordDocument:
    """Load a checked package as a Word document for fixture editing."""
    inspect_docx(path)
    try:
        document = Document(path)
    except (BadZipFile, PackageNotFoundError, KeyError, etree.LxmlError) as exc:
        raise ValueError(GENERIC_PACKAGE_ERROR) from exc
    if str(document.part.partname) != f"/{MAIN_PART}":
        raise ValueError("The main DOCX part must use the conventional path")
    return document


def write_docx(document: WordDocument, path: Path) -> None:
    """Write the library's OPC parts in a fixed ZIP order with fixed timestamps."""
    buffer = BytesIO()
    document.save(buffer)
    buffer.seek(0)
    with ZipFile(buffer) as raw:
        _write_parts(raw, path)


def write_edited_docx(original: Path, document: WordDocument, path: Path) -> None:
    """Replace only the main part and retain the byte content of all other parts."""
    replace_package_part(original, path, MAIN_PART, document.part.blob)


def replace_package_part(
    original: Path, output: Path, name: str, content: bytes
) -> None:
    """Replace exactly one existing part of a previously checked package."""
    replace_package_parts(original, output, {name: content})


def replace_package_parts(
    original: Path, output: Path, replacements: dict[str, bytes]
) -> None:
    """Replace a set of existing parts, retaining byte content of all others."""
    with ZipFile(original) as raw:
        for name in replacements:
            raw.getinfo(name)
        _write_parts(raw, output, replacements)


def _write_parts(
    raw: ZipFile, path: Path, replacements: dict[str, bytes | None] | None = None
) -> None:
    changes = replacements or {}
    with ZipFile(path, "w") as canonical:
        for name in sorted(set(raw.namelist()) | changes.keys()):
            data = changes[name] if name in changes else raw.read(name)
            if data is not None:
                canonical.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)


def write_package_changes(
    original: Path, output: Path, changes: dict[str, bytes | None]
) -> None:
    """Write authored fixture parts. A null payload removes an optional part."""
    with ZipFile(original) as raw:
        for name, content in changes.items():
            if content is None and (
                name in REQUIRED_PARTS or name not in raw.namelist()
            ):
                raise ValueError(f"Cannot remove package part: {name}")
        _write_parts(raw, output, changes)
