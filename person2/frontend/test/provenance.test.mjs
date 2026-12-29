import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import { parseAnalysis } from "../src/analysis.js";

const fixtureRoot = new URL("../public/fixtures/", import.meta.url);

test("history requires a valid chain, selected version hashes and component shape", async () => {
  const payload = JSON.parse(await readFile(new URL("week05/deadline/result.json", fixtureRoot)));
  const data = JSON.parse(await readFile(new URL("week08/provenance-preview.json", fixtureRoot)));
  payload.provenance = data.provenance;
  const url = "http://127.0.0.1/fixtures/week05/deadline/result.json";
  const result = parseAnalysis(payload, "fixture", url);
  assert.deepEqual(result.provenance.versions.map((entry) => entry.change_count), [0, 1]);
  assert.equal(result.provenance.versions[1].fingerprint, null);
  for (const change of [
    (value) => { value.versions[1].parent_version_id = "not-previous"; },
    (value) => { value.versions[1].raw_sha256 = "f".repeat(64); },
    (value) => { value.versions[1].fingerprint = { content: "a".repeat(64) }; },
  ]) {
    const mutated = structuredClone(payload);
    change(mutated.provenance);
    const fallback = parseAnalysis(mutated, "fixture", url);
    assert.equal(fallback.provenance, null);
    assert.equal(fallback.changes[0].regions.length, 2);
  }
});
