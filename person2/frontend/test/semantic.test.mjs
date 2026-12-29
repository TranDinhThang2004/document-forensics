import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import { parseAnalysis, parseSemanticResult } from "../src/analysis.js";

const fixture = new URL("../public/fixtures/week05/deadline/result.json", import.meta.url);
const prediction = new URL("../public/fixtures/week06/semantic-preview.json", import.meta.url);

test("semantic status stays optional and does not break exact-diff results", async () => {
  const analysis = JSON.parse(await readFile(fixture));
  const preview = JSON.parse(await readFile(prediction));
  assert.equal(preview.document_sha256.original, analysis.documents.original.sha256);
  const real = parseSemanticResult(preview.semantic);
  assert.equal(real.status, "scored");
  assert.equal(preview.event_id, analysis.changes[0].id);
  for (const [input, status] of [
    [real, "scored"],
    [{ ...real, model_version: "2.0.0" }, "scored"],
    [{ ...real, model_version: "unrecognized" }, undefined],
    [{ status: "unavailable", reason: "model_unavailable" }, "unavailable"],
    [{ ...real, similarity: 2 }, undefined],
    [undefined, undefined],
  ]) {
    const payload = structuredClone(analysis);
    payload.changes[0].semantic = input;
    const result = parseAnalysis(payload, "fixture", "http://127.0.0.1/fixtures/week05/deadline/result.json");
    assert.equal(result.changes[0].semantic?.status, status);
    assert.equal(result.changes[0].regions.length, 2);
  }
});
