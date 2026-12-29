import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { withBrowserSession } from "../tools/browser-session.mjs";

const frontend = fileURLToPath(new URL("..", import.meta.url));
const workspace = fileURLToPath(new URL("../..", import.meta.url));

process.env.VITE_ANALYZE_URL = "/__qa_risk";
await withBrowserSession(frontend, async (browser, url) => {
  const page = await browser.newPage({ viewport: { width: 1280, height: 960 } });
  await page.goto(url);
  const section = page.getByRole("region", { name: "Điểm rà soát" });
  await section.getByText("Bằng chứng góp điểm").waitFor();
  await section.getByText("Độ bất thường thống kê · thử nghiệm").waitFor();
  await section.getByRole("button", { name: "Thay thời hạn thực hiện ↗" }).first().click();
  assert.equal(await page.locator(".region-box--active").count(), 2);
  await page.getByRole("combobox", { name: "Bộ mẫu kiểm chứng" }).selectOption("unchanged");
  await section.getByText("Không có bằng chứng góp điểm.").waitFor();
  assert.equal(await page.getByTestId("risk-score").textContent(), "0,00");

  const payload = JSON.parse(await readFile(join(frontend, "public/fixtures/week05/deadline/result.json")));
  payload.source = "exact_diff";
  payload.analysis_id = "risk-fallback-check";
  payload.risk = { status: "unavailable", reason: "missing_document_stats" };
  for (const comparisonPage of payload.pages) {
    for (const side of ["original", "modified"]) {
      comparisonPage[side].url = new URL(comparisonPage[side].url, new URL("fixtures/week05/deadline/result.json", url)).pathname;
    }
  }
  await page.route("**/__qa_risk", (route) => route.fulfill({ json: payload }));
  const documents = join(workspace, "data/week_01/fixtures");
  await page.locator('input[name="original"]').setInputFiles(join(documents, "original.docx"));
  await page.locator('input[name="modified"]').setInputFiles(join(documents, "text.docx"));
  await page.getByRole("button", { name: "Phân tích DOCX" }).click();
  await section.getByText("Đang thiếu thống kê tài liệu gốc.").waitFor();
  assert.equal(await page.getByTestId("event-total").textContent(), "1");
});
console.log("Risk browser smoke passed for real fixture scores, evidence, zero change and Analyze fallback.");
