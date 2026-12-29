import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import { parseAnalysis } from "../src/analysis.js";

test("risk sidecar ties scores to valid evidence IDs and leaves exact diff usable on invalid risk", async () => {
  const root = new URL("../public/fixtures/", import.meta.url);
  const payload = JSON.parse(await readFile(new URL("week05/deadline/result.json", root)));
  const preview = JSON.parse(await readFile(new URL("week07/risk-preview.json", root)));
  const scored = preview.results.find((entry) => entry.analysis_id === "deadline");
  assert.equal(scored.document_sha256.original, payload.documents.original.sha256);
  payload.risk = scored.risk;
  const base = "http://127.0.0.1/fixtures/week05/deadline/result.json";
  const result = parseAnalysis(payload, "fixture", base);
  assert.ok(result.risk.score > 0);
  assert.equal(result.risk.anomaly.experimental, true);
  const invalid = structuredClone(payload);
  invalid.risk.contributions[0].event_ids[0] = "absent-id";
  const fallback = parseAnalysis(invalid, "fixture", base);
  assert.equal(fallback.risk, null);
  assert.equal(fallback.changes[0].regions.length, 2);
});
