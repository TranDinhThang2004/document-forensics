import { createHash } from "node:crypto";
import { readFile, realpath, stat, writeFile } from "node:fs/promises";
import { basename, isAbsolute, relative, resolve, sep } from "node:path";
import { parseArgs } from "node:util";
import { analyzePair, MAX_DOCX_BYTES } from "../src/analysis.js";

const { values } = parseArgs({
  options: { ...Object.fromEntries([
    "endpoint", "suite", "week03", "week04", "output",
    "visual-fixtures", "visual-documents", "visual-multipage",
  ].map((key) => [key, { type: "string" }])), "preflight": { type: "boolean" } },
});
for (const option of ["suite", "week03", "week04", "output"]) {
  if (!values[option]) throw new Error(`Provide --${option}`);
}
if (!values.preflight && !values.endpoint) throw new Error("Provide --endpoint or use --preflight");
const endpoint = values.preflight ? null : new URL(values.endpoint);
if (endpoint && (!["http:", "https:"].includes(endpoint.protocol) || endpoint.username || endpoint.password || endpoint.hash)) {
  throw new Error("Analyze requires a plain HTTP(S) endpoint URL");
}
const suite = JSON.parse(await readFile(values.suite, "utf8"));
const roots = new Map(await Promise.all(["week03", "week04"].map(async (name) => [name, await realpath(values[name])])));
if (suite.scope !== "offline_fixture_integrity" || suite.failed || suite.cases.length < 50) {
  throw new Error("Use the successful Week 9 offline regression report");
}

function changeCounts(changes) {
  const counts = new Map();
  for (const { type } of changes) counts.set(type, (counts.get(type) ?? 0) + 1);
  return Object.fromEntries([...counts].sort());
}

async function visualCases() {
  const paths = [values["visual-fixtures"], values["visual-documents"], values["visual-multipage"]];
  if (!paths.some(Boolean)) return [];
  if (!paths.every(Boolean)) throw new Error("Provide all three visual fixture paths");
  const [directory, documents, multipage] = await Promise.all(paths.map((path) => realpath(path)));
  const index = JSON.parse(await readFile(resolve(directory, "index.json"), "utf8"));
  return Promise.all(index.fixtures.map(async ({ id }) => {
    if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(id)) throw new Error("Invalid visual fixture ID");
    const reference = JSON.parse(await readFile(resolve(directory, id, "result.json"), "utf8"));
    if (reference.source !== "fixture" || reference.analysis_id !== id) {
      throw new Error("Visual fixture identity does not match its index");
    }
    return {
      corpus: "visual", pair_id: id, root: id === "appendix-page" ? multipage : documents,
      original: reference.documents.original.name, modified: reference.documents.modified.name,
      original_sha256: reference.documents.original.sha256, modified_sha256: reference.documents.modified.sha256,
      expected_types: changeCounts(reference.changes),
    };
  }));
}

async function inputFile(root, entry, expectedHash) {
  const path = await realpath(resolve(root, entry));
  const local = relative(root, path);
  if (!local || local === ".." || local.startsWith(".." + sep) || isAbsolute(local)) {
    throw new Error("DOCX path is outside the corpus");
  }
  const status = await stat(path);
  if (!status.isFile() || status.size > MAX_DOCX_BYTES) throw new Error("Unsupported DOCX input size");
  const stream = await readFile(path);
  if (stream.length > MAX_DOCX_BYTES || createHash("sha256").update(stream).digest("hex") !== expectedHash) {
    throw new Error("DOCX does not match the regression input");
  }
  return new File([stream], basename(path), { type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document" });
}

const cases = [];
for (const pair of [...suite.cases, ...await visualCases()]) {
  const record = { corpus: pair.corpus, pair_id: pair.pair_id, status: "failed" };
  try {
    const root = pair.root ?? roots.get(pair.corpus);
    const original = await inputFile(root, pair.original, pair.original_sha256);
    const modified = await inputFile(root, pair.modified, pair.modified_sha256);
    if (!endpoint) {
      cases.push({ ...record, status: "passed" });
      continue;
    }
    const started = performance.now();
    const result = await analyzePair(endpoint, { original, modified }, new AbortController().signal);
    record.client_elapsed_ms = performance.now() - started;
    record.analysis_id = result.analysis_id;
    if (result.documents.original.sha256 !== pair.original_sha256 ||
        result.documents.modified.sha256 !== pair.modified_sha256) {
      throw new Error("Analyze document hashes do not match the submitted bytes");
    }
    record.response = {
      document_sha256: {
        original: result.documents.original.sha256, modified: result.documents.modified.sha256,
      },
      pages: result.pages.map(({ id, original: before, modified: after }) => ({
        id, original: before && [before.width, before.height], modified: after && [after.width, after.height],
      })),
      changes: result.changes.map(({ id, type, before, after, regions, evaluation }) => (
        { id, type, before, after, regions, ...(evaluation !== undefined && { evaluation }) }
      )),
    };
    record.actual_types = changeCounts(result.changes);
    record.expected_types = pair.expected_types;
    if (Object.keys(record.actual_types).length !== Object.keys(pair.expected_types).length ||
        Object.entries(pair.expected_types).some(([type, count]) => record.actual_types[type] !== count)) {
      throw new Error("Change type counts differ from the proposed golden contract");
    }
    record.status = "passed";
  } catch (error) {
    record.error = error.message;
  }
  cases.push(record);
}
const passed = cases.filter((item) => item.status === "passed").length;
const metadata = { scope: endpoint ? "analyze_api_response" : "analyze_input_preflight", passed, failed: cases.length - passed, cases };
await writeFile(values.output, JSON.stringify(metadata, null, 2) + "\n", { flag: "wx" });
console.log(`${passed}/${cases.length} ${endpoint ? "Analyze responses" : "DOCX input pairs"} passed`);
process.exitCode = Number(passed !== cases.length);
