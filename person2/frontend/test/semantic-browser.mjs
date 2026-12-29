import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { withBrowserSession } from "../tools/browser-session.mjs";

const frontend = fileURLToPath(new URL("..", import.meta.url));
const workspace = fileURLToPath(new URL("../..", import.meta.url));
const prediction = JSON.parse(await readFile(join(frontend, "public/fixtures/week06/semantic-preview.json")));

process.env.VITE_ANALYZE_URL = "/__qa_semantic";
await withBrowserSession(frontend, async (browser, url) => {
  const page = await browser.newPage({ viewport: { width: 1280, height: 960 } });
  await page.goto(url);
  const panel = page.getByRole("complementary", { name: "Tác động ngữ nghĩa" });
  await panel.getByText(prediction.semantic.label, { exact: false }).waitFor();
  await panel.getByText("Tương đồng có ngữ cảnh").waitFor();
  await panel.getByText("Dự đoán MiniLM v1", { exact: false }).waitFor();

  const payload = JSON.parse(await readFile(join(frontend, "public/fixtures/week05/deadline/result.json")));
  payload.source = "exact_diff";
  payload.analysis_id = "semantic-fallback-qa";
  payload.changes[0].semantic = { status: "unavailable", reason: "model_unavailable" };
  for (const comparisonPage of payload.pages) {
    for (const side of ["original", "modified"]) {
      comparisonPage[side].url = new URL(comparisonPage[side].url, new URL("fixtures/week05/deadline/result.json", url)).pathname;
    }
  }
  await page.route("**/__qa_semantic", (route) => route.fulfill({ json: payload }));
  const documents = join(workspace, "data/week_01/fixtures");
  await page.locator('input[name="original"]').setInputFiles(join(documents, "original.docx"));
  await page.locator('input[name="modified"]').setInputFiles(join(documents, "text.docx"));
  await page.getByRole("button", { name: "Phân tích DOCX" }).click();
  await panel.getByText("Mô hình ngữ nghĩa hiện chưa sẵn sàng.").waitFor();
  assert.equal(await page.getByTestId("event-total").textContent(), "1");
  assert.equal(await page.locator(".region-box").count(), 2);
});
console.log("Semantic panel shows measured fixture output and preserves exact diff when the model is unavailable.");
