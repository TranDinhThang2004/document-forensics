import os
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pytest
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from fastapi.testclient import TestClient

from docforensics.api import create_app
from docforensics.render import RenderedPage
from docforensics.team import link_regions


def sample():
    doc = Document()
    doc.core_properties.author = "Nguyễn An"
    p = doc.add_paragraph("Hợp đồng dịch vụ")
    p.add_run("Văn bản ẩn").font.hidden = True
    p.add_run("Công khai").font.hidden = False
    for kind in ["ins", "del"]:
        tag = OxmlElement("w:" + kind)
        tag.set(qn("w:author"), "Biên tập viên")
        tag.set(qn("w:id"), "1" if kind == "ins" else "2")
        run = OxmlElement("w:r")
        t = OxmlElement("w:t" if kind == "ins" else "w:delText")
        t.text = "30 ngày" if kind == "ins" else "15 ngày"
        run.append(t)
        tag.append(run)
        p._p.append(tag)
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DOCFORENSICS_KEY_DIR", str(tmp_path / "keys"))
    return TestClient(create_app(tmp_path / "cases"))


def test_traces_and_seal(tmp_path, client):
    r = client.post("/api/inspect", files={"original": ("demo.docx", sample())})
    assert r.status_code == 200
    data = r.json()
    assert data["counts"]["hidden"] == 1
    assert {f.get("text") for f in data["findings"]} >= {
        "30 ngày",
        "15 ngày",
        "Văn bản ẩn",
    }
    assert data["metadata"]["author"] == "Nguyễn An"
    case = data["analysis_id"]
    url = "/api/evidence/" + case
    assert client.get(url).json()["status"] == "verified"
    assert client.get("/api/inspect/" + case).json() == data
    assert client.get("/api/cases").json()[0]["id"] == case
    folder = tmp_path / "cases" / case
    assert not list(folder.glob("*.docx"))
    (folder / "inspection.json").write_bytes(b"{}")
    assert client.get(url).json()["changed"] == ["inspection.json"]
    (folder / "seal.json").write_bytes(b"{}")
    assert client.get(url).json()["status"] == "unverifiable"


def test_invalid_input(client):
    assert (
        client.post(
            "/api/inspect", files={"original": ("demo.docx", b"bad")}
        ).status_code
        == 422
    )
    assert client.get("/api/cases").json() == []


@pytest.mark.skipif(os.name != "nt", reason="Windows OPC verifier")
def test_signature_and_modified_copy(client):
    source = Path(__file__).parents[1] / "fixtures/docx/signed_demo.docx"
    report = client.post(
        "/api/inspect", files={"original": ("signed.docx", source.read_bytes())}
    ).json()
    assert report["signature_check"]["signatures"][0]["verification"] == "Success"
    assert report["signature_check"]["certificateTrust"] == "not_checked"
    output = BytesIO()
    with ZipFile(source) as src, ZipFile(output, "w") as dest:
        for entry in src.namelist():
            data = src.read(entry)
            if entry == "word/document.xml":
                data = data.replace(b"30 ", b"45 ")
            dest.writestr(entry, data)
    report = client.post(
        "/api/inspect", files={"original": ("modified.docx", output.getvalue())}
    ).json()
    assert (
        report["signature_check"]["signatures"][0]["verification"] == "InvalidSignature"
    )


def test_localization():
    event = {
        "type": "text_replacement",
        "before": "Hiệu chuẩn",
        "after": "",
        "regions": [],
    }
    page = {
        "id": "page-1",
        "original": {"page_number": 1, "width": 100, "height": 100},
        "modified": None,
        "pixel_regions": [[5, 5, 10, 10]],
    }
    sheet = RenderedPage(
        1,
        Path("x"),
        "",
        (["Hie", 1, 1, 12, 12], ["u", 15, 1, 21, 12], ["chuẩn", 25, 1, 44, 12]),
    )
    link_regions([event], [page], ([sheet], []))
    assert len(event["regions"]) == 1
    event["regions"] = []
    link_regions(
        [event], [page], ([sheet, RenderedPage(2, Path("y"), "", sheet.words)], [])
    )
    assert event["regions"] == []
