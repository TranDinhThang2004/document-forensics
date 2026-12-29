import assert from "node:assert/strict";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { withBrowserSession } from "../tools/browser-session.mjs";

const frontend = fileURLToPath(new URL("..", import.meta.url));
const workspace = fileURLToPath(new URL("../..", import.meta.url));
const output = join(workspace, "artifacts/week_05/browser");
const shots = [];
await mkdir(output, { recursive: true });

await withBrowserSession(frontend, async (browser, url) => {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto(url);
  await page.getByRole("heading", { name: "Đối chiếu trực quan" }).waitFor();
  assert.equal(await page.getByTestId("event-total").textContent(), "1");
  const rendered = page.getByRole("img", { name: "Trang bản gốc" });
  await rendered.evaluate((image) => image.decode());
  assert.equal(await page.getByRole("button", { name: "Mở kết quả mẫu" }).isDisabled(), true);
  await page.screenshot({ path: join(output, "desktop.png"), fullPage: true });
  shots.push("desktop.png");

  const toggle = page.getByRole("checkbox", { name: "Vùng thay đổi" });
  await toggle.uncheck();
  assert.equal(await page.locator(".region-box").count(), 0);
  await toggle.check();
  assert.equal(await page.locator(".region-box").count(), 2);
  const search = page.getByRole("searchbox", { name: "Tìm thay đổi" });
  await search.fill("missing-result");
  await page.getByText("Không có thay đổi khớp bộ lọc.").waitFor();
  await search.clear();
  await page.getByRole("combobox", { name: "Lọc loại thay đổi" }).selectOption("text_replacement");
  assert.equal(await page.locator("tbody tr").count(), 1);

  const fixtures = page.getByRole("combobox", { name: "Bộ mẫu kiểm chứng" });
  await fixtures.selectOption("appendix-page");
  await page.getByRole("button", { name: "Trang 2 ↗" }).waitFor();
  assert.equal(await page.getByRole("combobox", { name: "Chọn trang" }).inputValue(), "page-001");
  await page.getByRole("button", { name: "Trang 2 ↗" }).click();
  assert.equal(await page.getByRole("combobox", { name: "Chọn trang" }).inputValue(), "page-002");
  assert.equal(await page.locator(".region-box").count(), 2);
  await page.getByRole("button", { name: "Trang trước" }).click();
  assert.equal(await page.locator(".region-box").count(), 0);
  await page.getByRole("button", { name: "Trang sau" }).click();
  assert.equal(await page.locator(".region-box").count(), 2);

  await fixtures.selectOption("unchanged");
  await page.getByText("Không có thay đổi trong kết quả này.").waitFor();
  await fixtures.selectOption("");
  await page.getByRole("heading", { name: "Chưa có kết quả đối chiếu" }).waitFor();
  await fixtures.selectOption("deadline");
  await page.getByRole("heading", { name: "Đối chiếu trực quan" }).waitFor();
  await page.locator('input[name="original"]').setInputFiles({
    name: "incorrect.txt", mimeType: "text/plain", buffer: Buffer.from("text"),
  });
  await page.getByRole("alert").getByText(/đuôi .docx/).waitFor();

  const demoFiles = join(workspace, "data/week_01/fixtures");
  await page.locator('input[name="original"]').setInputFiles(join(demoFiles, "original.docx"));
  await page.locator('input[name="modified"]').setInputFiles(join(demoFiles, "text.docx"));
  await page.getByRole("button", { name: "Mở kết quả mẫu" }).click();
  await page.getByText("Bộ mẫu kiểm chứng · deadline", { exact: true }).waitFor();
  assert.equal(await page.getByTestId("event-total").textContent(), "1");
  await page.locator('input[name="original"]').setInputFiles(join(demoFiles, "text.docx"));
  await page.locator('input[name="modified"]').setInputFiles(join(demoFiles, "original.docx"));
  await page.getByRole("button", { name: "Mở kết quả mẫu" }).click();
  await page.getByRole("alert").getByText(/chưa có trong bộ mẫu/).waitFor();
  assert.equal(await page.getByRole("region", { name: "Báo cáo pháp chứng" }).count(), 0);
  await fixtures.selectOption("deadline");
  await page.getByText("Bộ mẫu kiểm chứng · deadline", { exact: true }).waitFor();

  await page.setViewportSize({ width: 390, height: 844 });
  const viewport = await page.evaluate(() => ({
    width: window.innerWidth, content: document.documentElement.scrollWidth,
  }));
  assert.ok(viewport.content <= viewport.width, `Horizontal overflow: ${JSON.stringify(viewport)}`);
  await page.screenshot({ path: join(output, "mobile.png"), fullPage: true });
  shots.push("mobile.png");
  assert.deepEqual(errors, []);
});

process.env.VITE_ANALYZE_URL = "/__qa_analyze";
await withBrowserSession(frontend, async (browser, url) => {
  const page = await browser.newPage();
  const data = JSON.parse(await readFile(join(frontend, "public/fixtures/week05/deadline/result.json")));
  const payload = { ...data, source: "exact_diff", analysis_id: "browser-contract-qa" };
  for (const comparisonPage of payload.pages) {
    for (const side of ["original", "modified"]) {
      comparisonPage[side].url = new URL(comparisonPage[side].url, new URL("fixtures/week05/deadline/result.json", url)).pathname;
    }
  }
  const mismatched = structuredClone(payload);
  mismatched.documents.modified.sha256 = payload.documents.original.sha256;
  let requests = 0;
  await page.route("**/__qa_analyze", async (route) => {
    const request = route.request();
    assert.equal(request.method(), "POST");
    assert.match(request.headers()["content-type"], /^multipart\/form-data/);
    const raw = request.postDataBuffer().toString("latin1");
    assert.match(raw, /name="original"; filename="original.docx"/);
    assert.match(raw, /name="modified"; filename="text.docx"/);
    requests += 1;
    if (requests === 1) await route.fulfill({ json: payload });
    else if (requests === 2) await route.fulfill({ json: mismatched });
    else await route.fulfill({ status: 503, body: "unavailable" });
  });
  await page.goto(url);
  const sources = join(workspace, "data/week_01/fixtures");
  await page.locator('input[name="original"]').setInputFiles(join(sources, "original.docx"));
  await page.locator('input[name="modified"]').setInputFiles(join(sources, "text.docx"));
  await page.getByRole("button", { name: "Phân tích DOCX" }).click();
  await page.getByText("Kết quả từ Analyze API", { exact: true }).waitFor();
  await page.getByRole("region", { name: "Báo cáo pháp chứng" })
    .getByText("Kết quả từ Analyze API · browser-contract-qa", { exact: true }).waitFor();
  await page.getByRole("button", { name: "Phân tích DOCX" }).click();
  await page.getByRole("alert").getByText(/SHA-256.*không khớp/).waitFor();
  assert.equal(await page.getByRole("region", { name: "Báo cáo pháp chứng" }).count(), 0);
  await page.getByRole("button", { name: "Phân tích DOCX" }).click();
  await page.getByRole("alert").getByText(/HTTP 503/).waitFor();
  assert.equal(requests, 3);
});

await writeFile(join(output, "smoke.json"), JSON.stringify({
  fixture_viewer: "passed",
  filters: "passed",
  multipage_navigation: "passed",
  empty_and_invalid_input: "passed",
  mobile_no_horizontal_overflow: "passed",
  analyze_transport_contract_with_browser_interception: "passed",
  demo_docx_pair_hash_matching: "passed",
  screenshots: shots,
}, null, 2) + "\n");
console.log("Browser smoke passed for fixtures and the isolated Analyze transport contract.");
