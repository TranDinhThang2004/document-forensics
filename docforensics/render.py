"""Render Office documents and PDFs with a local office converter and isolated raster process."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

DPI = 120
MAX_PAGES = 80
MAX_PAGE_PIXELS = 12_000_000


class RenderError(RuntimeError):
    pass


class RendererUnavailable(RenderError):
    pass


@dataclass(frozen=True)
class RenderedPage:
    number: int
    path: Path
    text: str
    words: tuple = ()


def _find_renderer() -> tuple[str, Path]:
    for variable, engine in (
        ("DOCFORENSICS_SOFFICE", "libreoffice"),
        ("DOCFORENSICS_X2T", "onlyoffice"),
    ):
        configured = os.environ.get(variable)
        if configured:
            executable = Path(configured).expanduser()
            if executable.is_file():
                return engine, executable.resolve()
            raise RendererUnavailable(
                f"{variable} does not identify a converter executable."
            )
    for name in ("soffice.com", "soffice", "libreoffice"):
        resolved = shutil.which(name)
        if resolved:
            return "libreoffice", Path(resolved)
    for name in ("ProgramFiles", "ProgramFiles(x86)"):
        directory = os.environ.get(name)
        if directory:
            executable = Path(directory) / "LibreOffice/program/soffice.com"
            if executable.is_file():
                return "libreoffice", executable
    for name in ("ProgramFiles", "ProgramFiles(x86)"):
        directory = os.environ.get(name)
        if directory:
            executable = Path(directory) / "ONLYOFFICE/DesktopEditors/converter/x2t.exe"
            if executable.is_file():
                return "onlyoffice", executable
    raise RendererUnavailable(
        "Install LibreOffice or configure a supported DOCX converter."
    )


def _run(command: list[str], cwd: Path, *, stage: str) -> None:
    try:
        subprocess.run(
            command,
            cwd=cwd,
            check=True,
            capture_output=True,
            timeout=90,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except subprocess.TimeoutExpired as error:
        raise RenderError(f"{stage} exceeded the 90 second timeout.") from error
    except (subprocess.CalledProcessError, OSError) as error:
        raise RenderError(f"{stage} failed.") from error


def _convert_to_pdf(source: Path, work: Path) -> Path:
    if source.suffix.lower() == ".pdf":
        return source
    engine, executable = _find_renderer()
    pdf = work / f"{source.stem}.pdf"
    if engine == "onlyoffice":
        local = os.environ.get("LOCALAPPDATA")
        default_fonts = (
            Path(local) / "ONLYOFFICE/DesktopEditors/data/fonts/AllFonts.js"
            if local
            else None
        )
        configured_fonts = os.environ.get("DOCFORENSICS_X2T_FONTS")
        fonts = (
            Path(configured_fonts).expanduser() if configured_fonts else default_fonts
        )
        if fonts is None or not fonts.is_file():
            raise RendererUnavailable(
                "Set DOCFORENSICS_X2T_FONTS to ONLYOFFICE's AllFonts.js."
            )
        parameters = ElementTree.Element("TaskQueueDataConvert")
        for name, value in {
            "m_sFileFrom": str(source),
            "m_sFileTo": str(pdf),
            "m_nFormatTo": "513",
            "m_sTempDir": str(work),
            "m_sAllFontsPath": str(fonts.resolve()),
        }.items():
            ElementTree.SubElement(parameters, name).text = value
        config = work / "convert.xml"
        ElementTree.ElementTree(parameters).write(
            config, encoding="utf-8", xml_declaration=True
        )
        _run(
            [str(executable), str(config)],
            executable.parent,
            stage="ONLYOFFICE Office to PDF conversion",
        )
    else:
        profile = (work / "profile").as_uri()
        _run(
            [
                str(executable),
                f"-env:UserInstallation={profile}",
                "--headless",
                "--norestore",
                "--convert-to",
                "pdf",
                "--outdir",
                str(work),
                str(source),
            ],
            work,
            stage="LibreOffice Office to PDF conversion",
        )
    if not pdf.is_file():
        raise RenderError("The converter did not produce a PDF.")
    return pdf


def render_docx(source: Path, destination: Path, side: str) -> list[RenderedPage]:
    if side not in ("original", "modified"):
        raise ValueError("Expected original or modified render side.")
    source, destination = source.resolve(), destination.resolve()
    destination.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="docforensics-render-") as scratch:
        work = Path(scratch)
        pdf = _convert_to_pdf(source, work)
        manifest = work / "pages.json"
        # Running the raster stage in its own process keeps PyMuPDF off ASGI threads.
        _run(
            [
                sys.executable,
                str(Path(__file__).with_name("raster.py").resolve()),
                str(pdf),
                str(destination),
                side,
                str(manifest),
                str(DPI),
                str(MAX_PAGES),
                str(MAX_PAGE_PIXELS),
            ],
            work,
            stage="PDF page rasterization",
        )
        entries = json.loads(manifest.read_text(encoding="utf-8"))
        if not entries:
            raise RenderError("The rendered document contained no pages.")
        return [
            RenderedPage(
                index,
                destination / f"{side}-{index:04d}.png",
                entry["text"],
                tuple(entry["words"]),
            )
            for index, entry in enumerate(entries, start=1)
        ]
