"""Week 5 Analyze API and result viewer."""

from __future__ import annotations

import json
import logging
import os
import re
from collections.abc import Callable
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Annotated, Literal
from uuid import UUID, uuid4
from zipfile import BadZipFile, ZipFile

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from lxml.etree import XMLSyntaxError
from pydantic import BaseModel

from docforensics.analysis import enrich
from docforensics.exact_diff import ChangeEvent, compare_documents
from docforensics.formats import (
    FormatError,
    compare_records,
    inspect_document,
    read_document,
)
from docforensics.inspection import inspect, now, seal, verify
from docforensics.parsers.docx_parser import parse_docx
from docforensics.provenance import ProvenanceStore
from docforensics.render import (
    RenderedPage,
    RenderError,
    RendererUnavailable,
    render_docx,
)
from docforensics.team import build_workspace
from docforensics.visual_diff import VisualDiff, compare_pages

MAX_UPLOAD = 20 * 1024 * 1024
MAX_UNPACKED = 150 * 1024 * 1024
ASSET_FILENAME = re.compile(r"(?:original|modified|difference)-[0-9]{4}\.png")
VIEWER = Path(__file__).with_name("viewer.html")
LOGGER = logging.getLogger(__name__)
Renderer = Callable[[Path, Path, str], list[RenderedPage]]


class DocumentSource(BaseModel):
    filename: str
    sha256: str


class Summary(BaseModel):
    total: int
    by_type: dict[str, int]


class ExactOptions(BaseModel):
    ignore_metadata: list[str]


class ExactReport(BaseModel):
    schema_version: Literal["change-report-v1"]
    event_schema_version: Literal["change-event-v1"]
    original: DocumentSource
    modified: DocumentSource
    options: ExactOptions
    summary: Summary
    changes: list[ChangeEvent]


class AnalysisResult(BaseModel):
    schema_version: Literal["analysis-v1"] = "analysis-v1"
    analysis_id: UUID
    report_url: str
    viewer_url: str
    exact_diff: ExactReport
    visual_diff: VisualDiff
    semantic: list[dict] = []
    risk: dict | None = None
    versions: list[dict] = []


def _extension(upload: UploadFile) -> str:
    ext = Path(upload.filename or "").suffix.lower()
    if ext not in (".docx", ".xlsx", ".pptx", ".pdf"):
        raise HTTPException(422, "Chọn DOCX, XLSX, PPTX hoặc PDF.")
    return ext


def _save_upload(upload: UploadFile, destination: Path) -> str:
    name = (upload.filename or "").replace("\\", "/").rsplit("/", 1)[-1]
    if upload.size is not None and upload.size > MAX_UPLOAD:
        raise HTTPException(413, "Tối đa 20 MiB mỗi tệp.")
    size = 0
    with destination.open("wb") as target:
        while chunk := upload.file.read(1024 * 1024):
            size += len(chunk)
            if size > MAX_UPLOAD:
                raise HTTPException(413, "Tối đa 20 MiB mỗi tệp.")
            target.write(chunk)
    if destination.suffix == ".pdf":
        with destination.open("rb") as stream:
            if not stream.read(5) == b"%PDF-":
                raise HTTPException(422, "Tệp PDF không hợp lệ.")
        return name
    with ZipFile(destination) as archive:
        entries = archive.infolist()
        if any(
            info.flag_bits & 1
            or ".." in info.filename.replace("\\", "/").split("/")
            or info.filename.startswith(("/", "\\"))
            or ":" in info.filename
            for info in entries
        ):
            raise HTTPException(
                422, "Đường dẫn trong gói Office không hợp lệ hoặc tệp đã mã hóa."
            )
        if (
            len(entries) > 3000
            or sum(info.file_size for info in entries) > MAX_UNPACKED
        ):
            raise HTTPException(413, "Gói Office vượt giới hạn sau giải nén.")
        if (
            len(set(archive.namelist())) != len(entries)
            or "[Content_Types].xml" not in archive.namelist()
        ):
            raise HTTPException(422, "Gói Office không hợp lệ.")
        expected = {
            ".docx": "word/document.xml",
            ".xlsx": "xl/workbook.xml",
            ".pptx": "ppt/presentation.xml",
        }
        if expected[destination.suffix] not in archive.namelist():
            raise HTTPException(422, "Cấu trúc tệp không khớp với phần mở rộng.")
    return name


def create_app(
    output_root: Path | None = None, *, renderer: Renderer = render_docx
) -> FastAPI:
    root = (
        output_root
        or Path(os.environ.get("DOCFORENSICS_OUTPUT_DIR", "outputs/visual-diff"))
    ).resolve()
    api = FastAPI(title="Document Forensics", version="0.9.0")
    frontend = VIEWER.parent.parent / "person2/frontend/dist"
    if (frontend / "index.html").is_file():
        api.mount("/app", StaticFiles(directory=frontend, html=True), name="workspace")

    @api.get("/", response_class=HTMLResponse)
    def home():
        return HTMLResponse(VIEWER.with_name("index.html").read_text(encoding="utf-8"))

    @api.post("/api/inspect")
    def inspect_file(original: UploadFile):
        received = now()
        case = uuid4()
        root.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix=".pending-", dir=root) as temp:
            source = Path(temp) / ("source" + _extension(original))
            try:
                name = _save_upload(original, source)
                result = (
                    inspect(source, name, case)
                    if source.suffix == ".docx"
                    else inspect_document(source, name, case)
                )
            except FormatError as error:
                raise HTTPException(422, str(error)) from error
            except (
                BadZipFile,
                KeyError,
                ValueError,
                XMLSyntaxError,
                IndexError,
                AttributeError,
                NotImplementedError,
            ) as error:
                raise HTTPException(422, "Không đọc được cấu trúc tài liệu.") from error
            published = Path(temp) / "result"
            published.mkdir()
            (published / "inspection.json").write_text(
                json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8"
            )
            seal(published, case, received, {"original": result["sha256"]})
            published.rename(root / str(case))
        return result

    @api.get("/api/inspect/{case}")
    def inspection(case: UUID):
        path = root / str(case) / "inspection.json"
        if not path.is_file():
            raise HTTPException(404, "Không tìm thấy hồ sơ.")
        return FileResponse(path, media_type="application/json")

    @api.get("/api/evidence/{case}")
    def evidence(case: UUID):
        folder = root / str(case)
        if not folder.is_dir():
            raise HTTPException(404, "Không tìm thấy hồ sơ.")
        return verify(folder)

    @api.get("/api/cases")
    def cases():
        rows = []
        for folder in root.glob("*"):
            try:
                case = UUID(folder.name)
                single = folder / "inspection.json"
                report = single if single.is_file() else folder / "workspace.json"
                data = json.loads(report.read_bytes())
                if report == single:
                    names = [data["filename"]]
                    count = data["total"]
                    level = None
                else:
                    names = [
                        data["documents"][s]["name"] for s in ("original", "modified")
                    ]
                    count = len(data["changes"])
                    level = data["risk"].get("severity")
                rows.append(
                    {
                        "id": str(case),
                        "mode": "inspect" if report == single else "compare",
                        "names": names,
                        "count": count,
                        "level": level,
                        "time": report.stat().st_mtime,
                    }
                )
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                continue
        return sorted(rows, key=lambda row: row["time"], reverse=True)

    @api.get("/history")
    def history():
        results = []
        for path in root.glob("*/report.json"):
            if not re.fullmatch(r"[0-9a-f-]{36}", path.parent.name):
                continue
            try:
                report = AnalysisResult.model_validate_json(path.read_bytes())
                results.append(
                    {
                        "original": report.exact_diff.original.filename,
                        "modified": report.exact_diff.modified.filename,
                        "url": report.viewer_url,
                        "workspace": f"/app/?id={path.parent.name}"
                        if (path.parent / "workspace.json").is_file()
                        and frontend.is_dir()
                        else None,
                        "time": path.stat().st_mtime,
                    }
                )
            except (OSError, ValueError):
                continue
        return sorted(results, key=lambda item: item["time"], reverse=True)

    @api.get("/analyze/{analysis_id}/versions")
    def versions(analysis_id: UUID):
        database = root / str(analysis_id) / "versions.sqlite3"
        if not database.is_file():
            raise HTTPException(404, "No version records.")
        return ProvenanceStore(database).history(analysis_id)

    @api.get("/api/analyze/{analysis_id}")
    def workspace_report(analysis_id: UUID):
        path = root / str(analysis_id) / "workspace.json"
        if not path.is_file():
            raise HTTPException(404, "Workspace report not found.")
        return FileResponse(path, media_type="application/json")

    @api.post("/api/analyze")
    def workspace_analyze(request: Request, original: UploadFile, modified: UploadFile):
        result = analyze(request, original, modified)
        return workspace_report(result.analysis_id)

    @api.post("/analyze", response_model=AnalysisResult)
    def analyze(
        request: Request,
        original: Annotated[UploadFile, File()],
        modified: Annotated[UploadFile, File()],
    ) -> AnalysisResult:
        analysis_id = uuid4()
        received = now()
        root.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix=".pending-", dir=root) as directory:
            work = Path(directory)
            published = work / "result"
            published.mkdir()
            ext = _extension(original)
            if ext != _extension(modified):
                raise HTTPException(422, "Hai phiên bản phải cùng định dạng.")
            original_path, modified_path = (
                work / ("original" + ext),
                work / ("modified" + ext),
            )
            try:
                original_name = _save_upload(original, original_path)
                modified_name = _save_upload(modified, modified_path)
                reader = parse_docx if ext == ".docx" else read_document
                documents = [reader(original_path), reader(modified_path)]
                exact = (
                    compare_documents(*documents)
                    if ext == ".docx"
                    else compare_records(*documents)
                )
            except FormatError as error:
                raise HTTPException(422, str(error)) from error
            except (
                BadZipFile,
                KeyError,
                ValueError,
                XMLSyntaxError,
                IndexError,
                AttributeError,
                NotImplementedError,
            ) as error:
                raise HTTPException(
                    422, "Không thể đọc cấu trúc một trong hai tệp."
                ) from error
            exact["original"]["filename"] = original_name
            exact["modified"]["filename"] = modified_name
            try:
                first = renderer(original_path, published, "original")
                second = renderer(modified_path, published, "modified")
                visual = compare_pages(first, second, published)
            except RendererUnavailable as error:
                raise HTTPException(503, str(error)) from error
            except RenderError as error:
                LOGGER.warning(
                    "Render failed for analysis %s", analysis_id, exc_info=True
                )
                raise HTTPException(422, str(error)) from error
            for page in visual.pages:
                page.difference_url = request.url_for(
                    "get_asset", analysis_id=analysis_id, filename=page.difference_url
                ).path
                for asset in (page.original, page.modified):
                    if asset:
                        asset.url = request.url_for(
                            "get_asset", analysis_id=analysis_id, filename=asset.url
                        ).path
            result = AnalysisResult(
                analysis_id=analysis_id,
                report_url=request.url_for(
                    "get_analysis", analysis_id=analysis_id
                ).path,
                viewer_url=request.url_for(
                    "view_analysis", analysis_id=analysis_id
                ).path,
                exact_diff=ExactReport.model_validate(exact),
                visual_diff=visual,
                **enrich(documents, exact, published, analysis_id),
            )
            build_workspace(documents, exact, result, published, (first, second))
            (published / "report.json").write_text(
                result.model_dump_json(indent=2), encoding="utf-8"
            )
            seal(
                published,
                analysis_id,
                received,
                {s: exact[s]["sha256"] for s in ("original", "modified")},
            )
            published.rename(root / str(analysis_id))
        return result

    @api.get("/analyze/{analysis_id}", response_model=AnalysisResult)
    def get_analysis(analysis_id: UUID) -> AnalysisResult:
        report = root / str(analysis_id) / "report.json"
        if not report.is_file():
            raise HTTPException(404, "Analysis not found.")
        return AnalysisResult.model_validate_json(report.read_bytes())

    @api.get("/analyze/{analysis_id}/assets/{filename}")
    def get_asset(analysis_id: UUID, filename: str) -> FileResponse:
        if ASSET_FILENAME.fullmatch(filename) is None:
            raise HTTPException(404, "Asset not found.")
        asset = root / str(analysis_id) / filename
        if not asset.is_file():
            raise HTTPException(404, "Asset not found.")
        return FileResponse(asset, media_type="image/png")

    @api.get("/analyze/{analysis_id}/view", response_class=HTMLResponse)
    def view_analysis(analysis_id: UUID) -> HTMLResponse:
        if not (root / str(analysis_id) / "report.json").is_file():
            raise HTTPException(404, "Analysis not found.")
        return HTMLResponse(VIEWER.read_text(encoding="utf-8"))

    return api


app = create_app()
