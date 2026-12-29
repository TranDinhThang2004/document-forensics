import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import { checkDocx, parseAnalysis } from "../src/analysis.js";
import { buildReport } from "../src/report.js";

test("the JSON report keeps event references and asset digests without temporary URLs", async () => {
  const payload = JSON.parse(await readFile(new URL("../public/fixtures/week05/deadline/result.json", import.meta.url)));
  const analysis = parseAnalysis(payload, "fixture", "http://127.0.0.1/demo/result.json");
  const report = buildReport(analysis);
  assert.equal(report.source, "fixture");
  assert.equal(report.documents.original.sha256, payload.documents.original.sha256);
  assert.equal(report.pages[0].modified.sha256, payload.pages[0].modified.sha256);
  assert.deepEqual(report.changes[0].regions, payload.changes[0].regions);
  assert.equal(report.risk, null);
  assert.equal(report.provenance, null);
  assert.equal("url" in report.pages[0].modified, false);
  assert.deepEqual(buildReport(analysis), report);
});

test("DOCX selection checks the filename and valid measured size", () => {
  assert.match(checkDocx({ name: "folder/record.docx", size: 8 }), /Tên tệp/);
  assert.match(checkDocx({ name: "record.docx", size: NaN }), /20 MiB/);
  assert.equal(checkDocx({ name: "Hợp đồng.DOCX", size: 8 }), "");
});
