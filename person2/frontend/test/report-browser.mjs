import assert from "node:assert/strict";
import { mkdir, readFile } from "node:fs/promises";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { withBrowserSession } from "../tools/browser-session.mjs";

const frontend = fileURLToPath(new URL("..", import.meta.url));
const output = process.env.REPORT_DEMO_OUTPUT;
if (output) await mkdir(output, { recursive: true });

await withBrowserSession(frontend, async (browser, url) => {
  const page = await browser.newPage({ viewport: { width: 1366, height: 1024 } });
  await page.goto(url);
  const panel = page.getByRole("region", { name: "Báo cáo pháp chứng" });
  const summary = panel.getByText("Xem nội dung báo cáo", { exact: true });
  await summary.click();
  await panel.getByText("Bộ mẫu kiểm chứng · deadline", { exact: true }).waitFor();
  await panel.getByText("Tác động ngữ nghĩa HIGH", { exact: true }).waitFor();
  await panel.getByText(/2 phiên bản/).waitFor();
  const choice = page.getByRole("combobox", { name: "Bộ mẫu kiểm chứng" });
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    panel.getByRole("button", { name: "Tải JSON" }).click(),
  ]);
  assert.equal(download.suggestedFilename(), "forensic-report.json");
  const json = JSON.parse(await readFile(await download.path(), "utf8"));
  assert.equal(json.source, "fixture");
  assert.equal(json.analysis_id, "deadline");
  assert.equal(json.changes[0].semantic.label, "HIGH");
  assert.equal(json.provenance.versions.length, 2);
  assert.equal(json.risk.status, "scored");
  assert.ok(json.changes[0].regions.length);
  assert.ok(json.pages[0].original.sha256);
  if (output) {
    await download.saveAs(join(output, "deadline-report.json"));
    await panel.screenshot({ path: join(output, "01-report.png"), animations: "disabled" });
  }

  await panel.getByRole("button", { name: "Xem vùng" }).click();
  const viewer = page.getByRole("region", { name: "Đối chiếu trực quan" });
  await viewer.scrollIntoViewIfNeeded();
  await viewer.locator("img").last().evaluate((image) => image.decode());
  if (output) await viewer.screenshot({ path: join(output, "02-visual-evidence.png"), animations: "disabled" });

  await page.evaluate(() => {
    window.print = () => { window.reportWasOpen = document.querySelector(".report-details").open; };
  });
  await summary.click();
  await panel.getByRole("button", { name: "In / lưu PDF" }).click();
  assert.equal(await page.evaluate(() => window.reportWasOpen), true);
  assert.equal(await panel.locator("details").evaluate((details) => details.open), false);
  await summary.click();
  await page.emulateMedia({ media: "print" });
  assert.equal(await viewer.isVisible(), false);
  assert.equal(await panel.isVisible(), true);
  const pdf = await page.pdf({ format: "A4", path: output ? join(output, "deadline-report.pdf") : undefined });
  assert.equal(pdf.subarray(0, 5).toString(), "%PDF-");
  await page.emulateMedia({ media: "screen" });

  await choice.selectOption("unchanged");
  await panel.getByText("Bộ mẫu kiểm chứng · unchanged", { exact: true }).waitFor();
  await panel.getByText("Xem nội dung báo cáo", { exact: true }).click();
  await panel.getByText("Không ghi nhận thay đổi trong kết quả này.", { exact: true }).waitFor();
  if (output) await panel.screenshot({ path: join(output, "03-unchanged.png"), animations: "disabled" });
  await page.close();
});
console.log("Report smoke passed for JSON download, evidence navigation, print PDF and zero changes.");
