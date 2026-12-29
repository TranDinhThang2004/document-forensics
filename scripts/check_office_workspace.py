"""Optional Chrome smoke test against a local server. Generates synthetic cases."""

import sys
from pathlib import Path

import pymupdf
from playwright.sync_api import sync_playwright


def check(port=8018):
    url = f"http://127.0.0.1:{int(port)}/app/"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        for ext, signal, location in (
            ("xlsx", "Trang tính ẩn", "Ô B2"),
            ("pptx", "Slide ẩn", "Ghi chú thuyết trình"),
            ("pdf", "Bình luận", "Trang 2"),
        ):
            folder = Path("fixtures/office")
            page.goto(url + "?mode=inspect")
            page.locator("input[type=file]").set_input_files(
                folder / ("modified." + ext)
            )
            page.locator("form button").click()
            page.get_by_text("Khớp niêm phong", exact=True).wait_for(timeout=120000)
            body = page.locator("body").inner_text()
            assert signal in body, body[:500]
            print("inspect", ext, page.url, flush=True)
            page.goto(url)
            for side in ("original", "modified"):
                page.locator("input[name=" + side + "]").set_input_files(
                    folder / (side + "." + ext)
                )
            page.locator("form button").click()
            page.get_by_text("Khớp niêm phong", exact=True).wait_for(timeout=150000)
            assert location in page.locator("body").inner_text()
            page.locator("#report details").first.evaluate("node => node.open = true")
            dest = Path("outputs") / ("demo-" + ext + ".pdf")
            page.pdf(path=str(dest), format="A4")
            with pymupdf.open(dest) as doc:
                text = " ".join(p.get_text() for p in doc)
                assert "original." + ext in text and "thử nghiệm" in text, text[:500]
            print("compare", ext, page.url, flush=True)
            assert not errors, errors
        browser.close()


if __name__ == "__main__":
    check(*sys.argv[1:])
