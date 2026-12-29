import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { withBrowserSession } from "../tools/browser-session.mjs";

const frontend = fileURLToPath(new URL("..", import.meta.url));

await withBrowserSession(frontend, async (browser, url) => {
  const page = await browser.newPage({ viewport: { width: 1280, height: 960 } });
  await page.goto(url);
  const history = page.getByRole("region", { name: "Lịch sử phiên bản" });
  await history.getByText("Lịch sử mẫu từ SQLite", { exact: false }).waitFor();
  const entries = history.getByRole("listitem");
  assert.equal(await entries.count(), 2);
  await entries.first().getByText("Phiên bản 2", { exact: true }).waitFor();
  await entries.first().getByText("Bản chỉnh sửa", { exact: true }).waitFor();
  await entries.last().getByText("Bản đầu tiên", { exact: false }).waitFor();
  await entries.first().getByText("Dấu vân tay và SHA-256", { exact: true }).click();
  const preview = JSON.parse(await readFile(join(frontend, "public/fixtures/week08/provenance-preview.json")));
  await entries.first().getByText(preview.document_sha256.modified, { exact: true }).waitFor();
  await entries.first().getByText("Phiên bản này chưa có fingerprint theo thành phần.").waitFor();
  await page.getByRole("combobox", { name: "Bộ mẫu kiểm chứng" }).selectOption("unchanged");
  await history.getByText("Chưa có lịch sử phiên bản cho kết quả này.").waitFor();
});
console.log("Version timeline smoke passed for SQLite history, raw hash and missing-history state.");
