from io import BytesIO
from pathlib import Path

import pytest
from docx import Document
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from docforensics.api import create_app
from docforensics.render import RenderedPage, RendererUnavailable, _find_renderer
from docforensics.visual_diff import align_pages, compare_pages

DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def _page(folder, side, number, text, mark=None, size=(100, 100)):
    path = folder / f"{side}-{number:04d}.png"
    image = Image.new("RGB", size, "white")
    if mark is not None:
        ImageDraw.Draw(image).rectangle(mark, fill="black")
    image.save(path)
    return RenderedPage(number, path, text)


def _docx(*pages):
    document = Document()
    for index, text in enumerate(pages):
        if index:
            document.add_page_break()
        document.add_paragraph(text)
    stream = BytesIO()
    document.save(stream)
    return stream.getvalue()


@pytest.mark.parametrize("filename", ["text", "original", "table", "style", "image"])
def test_team_workspace(tmp_path, filename):
    def render_fixture(source, destination, side):
        return [_page(destination, side, 1, "test")]

    client = TestClient(create_app(tmp_path, renderer=render_fixture))
    fixtures = Path(__file__).resolve().parents[1] / "person2/data/week_01/fixtures"
    response = client.post(
        "/api/analyze",
        files={
            side: (
                name + ".docx",
                (fixtures / (name + ".docx")).read_bytes(),
                DOCX_MIME,
            )
            for side, name in (("original", "original"), ("modified", filename))
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["source"] == "exact_diff"
    assert client.get("/api/analyze/" + data["analysis_id"]).json() == data
    report = client.get(data["report_url"]).json()
    assert client.get(data["pages"][0]["difference"]["url"]).status_code == 200
    rows = data["provenance"]["versions"]
    assert rows[1]["parent_version_id"] == rows[0]["version_id"]
    assert [r["raw_sha256"] for r in rows] == [r["sha256"] for r in report["versions"]]
    ids = {event["id"] for event in data["changes"]}
    assert ids <= {event["id"] for event in report["exact_diff"]["changes"]}
    assert data["risk"]["status"] == "scored"
    for item in data["risk"]["contributions"]:
        assert set(item["event_ids"]) <= ids
    if filename == "original":
        assert not ids and data["risk"]["score"] == 0
    elif filename == "text":
        (change,) = data["changes"]
        assert change["type"] == "text_replacement"
        assert (
            change["semantic"].get("label") == "HIGH"
            or change["semantic"].get("reason") == "model_unavailable"
        )
    else:
        assert {
            "image": "image_replacement",
            "style": "run_formatting",
            "table": "table_cell_edit",
        }[filename] in {e["type"] for e in data["changes"]}


def test_aligned_pages_preserve_later_pages_after_insertion_and_deletion(tmp_path):
    first = (5, 5, 8, 8)
    second = (30, 30, 33, 33)
    extra = (70, 70, 73, 73)
    original = [
        _page(tmp_path, "original", 1, "alpha first chapter", first),
        _page(tmp_path, "original", 2, "beta second chapter", second),
    ]
    modified = [
        _page(tmp_path, "modified", 1, "alpha first chapter", first),
        _page(tmp_path, "modified", 2, "added standalone section", extra),
        _page(tmp_path, "modified", 3, "beta second chapter", second),
    ]
    assert align_pages(original, modified) == [(0, 0), (None, 1), (1, 2)]
    assert align_pages(modified, original) == [(0, 0), (1, None), (2, 1)]
    report = compare_pages(original, modified, tmp_path)
    assert [page.status for page in report.pages] == ["unchanged", "added", "unchanged"]
    inserted = report.pages[1]
    assert inserted.original is None
    assert inserted.modified.page_number == 2
    assert inserted.changed_pixels == 10000
    assert inserted.regions == [(0, 0, 100, 100)]


def test_overlay_localizes_pixels_and_tracks_page_dimensions(tmp_path):
    original = _page(tmp_path, "original", 1, "shared text")
    modified = _page(tmp_path, "modified", 1, "shared text", (4, 5, 8, 9))
    (change,) = compare_pages([original], [modified], tmp_path).pages
    assert change.status == "modified"
    assert change.regions == [(4, 5, 9, 10)]
    assert change.changed_pixels == 25
    overlay = tmp_path / change.difference_url
    with Image.open(overlay) as image:
        assert image.getpixel((0, 0)) == (255, 255, 255)
        assert image.getpixel((6, 7))[0] > image.getpixel((6, 7))[1]

    wider = _page(tmp_path, "modified", 1, "shared text", size=(103, 100))
    (resize,) = compare_pages([original], [wider], tmp_path).pages
    assert resize.changed_pixels == 300
    assert resize.regions == [(100, 0, 103, 100)]


def test_visual_overlay_reproducibility(tmp_path):
    original = _page(tmp_path, "original", 1, "")
    modified = _page(tmp_path, "modified", 1, "", (2, 2, 5, 5))
    first = compare_pages([original], [modified], tmp_path)
    path = tmp_path / first.pages[0].difference_url
    png = path.read_bytes()
    assert compare_pages([original], [modified], tmp_path) == first
    assert path.read_bytes() == png


def test_analyze_returns_exact_and_visual_assets_and_cleans_uploads(tmp_path):
    def render_fixture(source, destination, side):
        assert source.exists()
        box = (5, 5, 8, 8) if side == "modified" else None
        return [_page(destination, side, 1, "shared text", box)]

    client = TestClient(create_app(tmp_path, renderer=render_fixture))
    response = client.post(
        "/analyze",
        files={
            "original": ("gốc.docx", _docx("Điều khoản 123"), DOCX_MIME),
            "modified": ("sửa.docx", _docx("Điều khoản 456"), DOCX_MIME),
        },
    )
    assert response.status_code == 200, response.text
    report = response.json()
    assert report["schema_version"] == "analysis-v1"
    assert report["exact_diff"]["original"]["filename"] == "gốc.docx"
    assert report["exact_diff"]["changes"][0]["type"] == "text.replacement"
    assert report["semantic"][0]["critical_tokens_changed"]
    assert report["risk"]["features"]["semantic_impact"] == 1
    assert report["versions"][1]["parent_id"] == report["versions"][0]["id"]
    assert (
        client.get(report["report_url"] + "/versions").json()[1]["fingerprint"]
        == report["versions"][1]["fingerprint"]
    )
    assert client.get("/history").json()[0]["url"] == report["viewer_url"]
    assert client.get(report["report_url"]).json() == report
    viewer = client.get(report["viewer_url"])
    assert viewer.status_code == 200
    assert 'id="pages"' in viewer.text
    (page,) = report["visual_diff"]["pages"]
    assert page["status"] == "modified"
    for url in (
        page["original"]["url"],
        page["modified"]["url"],
        page["difference_url"],
    ):
        asset = client.get(url)
        assert asset.headers["content-type"] == "image/png"
        assert asset.content.startswith(b"\x89PNG")
    assert client.get(f"{report['report_url']}/assets/report.json").status_code == 404
    assert len(list(tmp_path.iterdir())) == 1
    assert not list(tmp_path.rglob("*.docx"))


def test_failed_analysis_cleans_temporary_files(tmp_path):
    def unavailable(source, destination, side):
        if side == "original":
            return [_page(destination, side, 1, "first")]
        raise RendererUnavailable("No renderer")

    client = TestClient(create_app(tmp_path, renderer=unavailable))
    first = ("first.docx", _docx("first"), DOCX_MIME)
    second = ("second.docx", _docx("second"), DOCX_MIME)
    for upload, expected in [
        (("broken.docx", b"broken", DOCX_MIME), 422),
        (("wrong.txt", b"broken", "text/plain"), 422),
        (second, 503),
    ]:
        response = client.post(
            "/analyze", files={"original": first, "modified": upload}
        )
        assert response.status_code == expected
        assert list(tmp_path.iterdir()) == []


def test_analyze_smoke_with_real_docx_renderer(tmp_path):
    try:
        _find_renderer()
    except RendererUnavailable as error:
        pytest.skip(str(error))
    first = "First chapter with distinctive content and stable font sizes"
    second = "Last chapter is an independent closing page"
    original = _docx(first, second)
    modified = _docx(first, "A new page describing the financial results", second)
    client = TestClient(create_app(tmp_path))
    response = client.post(
        "/analyze",
        files={
            "original": ("original.docx", original, DOCX_MIME),
            "modified": ("modified.docx", modified, DOCX_MIME),
        },
    )
    assert response.status_code == 200, response.text
    report = response.json()
    pages = report["visual_diff"]["pages"]
    assert [page["status"] for page in pages] == ["unchanged", "added", "unchanged"]
    assert pages[-1]["original"]["page_number"] == 2
    assert pages[-1]["modified"]["page_number"] == 3
    assert client.get(pages[1]["difference_url"]).content.startswith(b"\x89PNG")
    (directory,) = tmp_path.iterdir()
    assert (Path(directory) / "report.json").is_file()
