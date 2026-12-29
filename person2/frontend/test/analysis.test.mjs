import assert from "node:assert/strict";
import { readFile, stat } from "node:fs/promises";
import { test } from "node:test";
import { analyzePair, checkDocument, checkDocx, MAX_DOCX_BYTES, parseAnalysis } from "../src/analysis.js";

const fixtureRoot = new URL("../public/fixtures/week05/", import.meta.url);
const documents = new URL("../../data/week_01/fixtures/", import.meta.url);
const base = "http://localhost:4173/fixtures/week05/deadline/result.json";
const deadline = JSON.parse(await readFile(new URL("deadline/result.json", fixtureRoot)));

async function deadlineFiles() {
  return {
    original: new File([await readFile(new URL("original.docx", documents))], "original.docx"),
    modified: new File([await readFile(new URL("text.docx", documents))], "modified.docx"),
  };
}

test("six exported fixture payloads and PNGs load through the UI contract", async () => {
  const { fixtures } = JSON.parse(await readFile(new URL("index.json", fixtureRoot)));
  assert.equal(fixtures.length, 6);
  for (const fixture of fixtures) {
    const path = new URL(fixture.url, fixtureRoot);
    const raw = JSON.parse(await readFile(path));
    const parsed = parseAnalysis(raw, "fixture", new URL(fixture.url, "http://localhost:4173/fixtures/week05/index.json").href);
    for (const page of raw.pages) {
      for (const side of ["original", "modified"]) {
        if (page[side]) assert.ok((await stat(new URL(page[side].url, path))).size > 100);
      }
    }
    if (fixture.id === "unchanged") assert.equal(parsed.changes.length, 0);
    if (fixture.id === "appendix-page") {
      assert.equal(parsed.pages.length, 2);
      assert.ok(parsed.changes[0].regions.every((region) => region.page_id === parsed.pages[1].id));
    }
  }
});

test("parser rejects bad source, duplicate identifiers, bad bounds and cross-origin assets", () => {
  assert.throws(() => parseAnalysis(deadline, "exact_diff", base), /sai định dạng/);
  const duplicate = structuredClone(deadline);
  duplicate.pages.push(duplicate.pages[0]);
  assert.throws(() => parseAnalysis(duplicate, "fixture", base), /ID trang/);
  const badRegion = structuredClone(deadline);
  badRegion.changes[0].regions[0].x = 1;
  assert.throws(() => parseAnalysis(badRegion, "fixture", base), /ngoài ảnh/);
  const foreign = structuredClone(deadline);
  foreign.pages[0].original.url = "https://example.test/foreign.png";
  assert.throws(() => parseAnalysis(foreign, "fixture", base), /cùng nguồn/);
});

test("DOCX input checks extension and byte limit before upload", () => {
  assert.equal(checkDocx({ name: "Review.DOCX", size: 1 }), "");
  assert.match(checkDocx({ name: "Review.pdf", size: 1 }), /đuôi/);
  assert.match(checkDocx({ name: "Review.docx", size: 0 }), /20 MiB/);
  assert.match(checkDocx({ name: "Review.docx", size: MAX_DOCX_BYTES + 1 }), /20 MiB/);
});

test("Analyze sends both real multipart field names and validates response source", async (context) => {
  const payload = { ...deadline, source: "exact_diff" };
  context.mock.method(globalThis, "fetch", async (url, request) => {
    assert.equal(url, "http://localhost:8000/analyze");
    assert.equal(request.method, "POST");
    assert.equal(request.body.get("original").name, "original.docx");
    assert.equal(request.body.get("modified").name, "modified.docx");
    return { ok: true, url, json: async () => payload };
  });
  const controller = new AbortController();
  const result = await analyzePair("http://localhost:8000/analyze", await deadlineFiles(), controller.signal);
  assert.equal(result.source, "exact_diff");
});

test("Analyze rejects a result whose SHA-256 belongs to a different DOCX", async (context) => {
  const payload = structuredClone(deadline);
  payload.source = "exact_diff";
  payload.documents.modified.sha256 = payload.documents.original.sha256;
  context.mock.method(globalThis, "fetch", async (url) => ({ ok: true, url, json: async () => payload }));
  const files = await deadlineFiles();
  await assert.rejects(
    analyzePair("http://localhost:8000/analyze", files, new AbortController().signal),
    /SHA-256.*không khớp/,
  );
});

test("Analyze retains support for responses without optional document hashes", async (context) => {
  const payload = structuredClone(deadline);
  payload.source = "exact_diff";
  delete payload.documents.original.sha256;
  delete payload.documents.modified.sha256;
  context.mock.method(globalThis, "fetch", async (url) => ({ ok: true, url, json: async () => payload }));
  const result = await analyzePair("http://localhost:8000/analyze", await deadlineFiles(), new AbortController().signal);
  assert.equal(result.documents.original.sha256, undefined);
  assert.equal(result.documents.modified.sha256, undefined);
});

test("Office and PDF upload validation keeps the fixture-only DOCX check separate", async () => {
  for (const ext of ["docx","XLSX","pptx","pdf"]) {
    assert.equal(checkDocument(new File(["sample"], "a."+ext)), "");
  }
  for (const name of ["a.doc", "a.xls", "a.ppt", "a.xlsm", "a.pdf.exe", "a/b.xlsx"]) {
    assert.ok(checkDocument(new File(["sample"], name)));
  }
  await assert.rejects(analyzePair("/api/analyze", {
    original: new File(["doc"], "a.xlsx"), modified: new File(["doc"], "b.pdf"),
  }, new AbortController().signal), /cùng định dạng/);
});
