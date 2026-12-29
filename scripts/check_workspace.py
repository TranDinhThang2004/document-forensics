"""Optional Chrome smoke check. Writes synthetic cases into the running local app."""

from pathlib import Path

import pymupdf
from playwright.sync_api import sync_playwright


def run():
    url = "http://127.0.0.1:8018/app/"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        ids = []
        for path in (
            "fixtures/docx/clean_vietnamese.docx",
            "fixtures/docx/inspection_demo.docx",
        ):
            page.goto(url + "?mode=inspect")
            page.locator("input[type=file]").set_input_files(path)
            page.locator("form button").click()
            page.get_by_text("Khớp niêm phong", exact=True).wait_for()
            ids.append(page.url.split("id=")[-1])
        page.get_by_text("30 ngày", exact=True).wait_for()
        print("Inspection", page.url, flush=True)
        page.reload()
        page.get_by_text("Khớp niêm phong", exact=True).wait_for()
        page.pdf(path="outputs/inspection-demo.pdf", format="A4")
        with pymupdf.open("outputs/inspection-demo.pdf") as doc:
            assert "inspection_demo.docx" in "".join(p.get_text() for p in doc)
        page.goto(url + "?mode=cases")
        for case in ids:
            page.locator('article:has(a[href*="' + case + '"]) input').check()
        page.get_by_text("So dấu vân tay", exact=False).click()
        page.get_by_text("Thành phần khác biệt", exact=False).wait_for()
        page.locator("input[type=search]").fill("inspection_demo")
        page.locator("article a").first.click()
        page.get_by_text("Khớp niêm phong", exact=True).wait_for()
        page.goto(url)
        for side, name in (("original", "original"), ("modified", "text")):
            page.locator("input[name=" + side + "]").set_input_files(
                Path("person2/data/week_01/fixtures") / (name + ".docx")
            )
        page.locator("form button").click()
        page.get_by_text("Khớp niêm phong", exact=True).wait_for(timeout=120000)
        page.locator("button.region-box").first.wait_for()
        print("Comparison", page.url, flush=True)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    run()
