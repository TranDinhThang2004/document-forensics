import { createHash } from "node:crypto";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { dirname, isAbsolute, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";
import { withBrowserSession } from "./browser-session.mjs";

const frontend = fileURLToPath(new URL("..", import.meta.url));
const workspace = resolve(frontend, "..");
const { values } = parseArgs({
  options: {
    week03: { type: "string" },
    output: { type: "string" },
    report: { type: "string" },
    multipage: { type: "string" },
  },
});
const digest = (data) => createHash("sha256").update(data).digest("hex");
const readJson = async (path) => JSON.parse(await readFile(path, "utf8"));
const writeJson = (path, data) => writeFile(path, JSON.stringify(data, null, 2) + "\n", { flag: "wx" });

function within(root, path) {
  const destination = resolve(root, path);
  const short = relative(root, destination);
  if (isAbsolute(short) || short === ".." || short.startsWith("../") || short.startsWith("..\\")) {
    throw new Error("Artifact path is outside the configured dataset");
  }
  return destination;
}

async function render(page, bytes, side, folder, locator) {
  const started = performance.now();
  const dimensions = await page.evaluate((base64) => window.renderDocx(base64), bytes.toString("base64"));
  if (!dimensions.length) throw new Error("Renderer produced zero pages");
  const assets = [];
  for (const [index, dimension] of dimensions.entries()) {
    if (dimension.width < 1 || dimension.height < 1) throw new Error("Empty page in render output");
    const name = `${side}-${String(index + 1).padStart(3, "0")}.png`;
    const pageElement = page.locator("#document section.docx").nth(index);
    const png = await pageElement.screenshot({ animations: "disabled", path: folder ? join(folder, name) : undefined });
    assets.push({ url: `./${name}`, ...dimension, sha256: digest(png) });
  }
  const region = locator ? await page.evaluate((input) => window.fixtureEvidence(input), { locator, side }) : null;
  return { assets, region, elapsed_ms: Math.round(performance.now() - started) };
}

async function renderCorpus(page, dataset) {
  const manifest = await readJson(join(dataset, "manifest.json"));
  const cases = manifest.pairs.filter((row) => row.pair_id.startsWith("week02/text/"));
  if (cases.length !== 20 || new Set(cases.map((row) => row.template_id)).size !== 20) {
    throw new Error("Expected one Week 3 text pair per each of the 20 templates");
  }
  const rows = [];
  for (const row of cases) {
    const sides = {};
    try {
      for (const side of ["original", "modified"]) {
        const bytes = await readFile(within(dataset, row[side]));
        if (digest(bytes) !== row[`${side}_sha256`]) throw new Error("DOCX hash differs from the manifest");
        const result = await render(page, bytes, side);
        sides[side] = {
          pages: result.assets.map(({ width, height, sha256 }) => ({ width, height, sha256 })),
          elapsed_ms: result.elapsed_ms,
        };
      }
      rows.push({ pair_id: row.pair_id, status: "passed", ...sides });
    } catch (error) {
      rows.push({ pair_id: row.pair_id, status: "failed", error: error.message, ...sides });
    }
  }
  return rows;
}

function concise(value) {
  if (value && typeof value === "object" && Number.isInteger(value.accepted_items)) {
    return `${value.accepted_items} thiết bị đạt yêu cầu`;
  }
  if (value && typeof value === "object" && ("direct_bold" in value)) {
    return value.direct_bold ? "In đậm trực tiếp" : "Theo định dạng mặc định";
  }
  return value == null ? "" : String(value);
}

async function readFixtureInputs(fixture, catalog, catalogRoot, multipage) {
  if (fixture.external_pair) {
    const report = await readJson(join(multipage, "ground_truth.json"));
    const original = await readFile(within(multipage, report.original.file));
    const modified = await readFile(within(multipage, report.modified.file));
    if (digest(original) !== report.original.sha256 || digest(modified) !== report.modified.sha256) {
      throw new Error("Multipage fixture does not agree with ground-truth SHA-256");
    }
    return {
      original, modified, originalName: report.original.file, modifiedName: report.modified.file,
      type: report.change_type, before: report.original.text, after: report.modified.text,
    };
  }
  const truth = catalog.cases.find((entry) => entry.modified === fixture.file);
  if (!truth) throw new Error("Unknown reference fixture " + fixture.file);
  return {
    original: await readFile(join(catalogRoot, catalog.original)),
    modified: await readFile(within(catalogRoot, fixture.file)),
    originalName: catalog.original, modifiedName: fixture.file,
    type: truth.change_type, before: truth.before, after: truth.after,
  };
}

async function renderShowcase(page, output, multipage) {
  const catalogRoot = join(workspace, "data/week_01/fixtures");
  const catalog = await readJson(join(catalogRoot, "catalog.json"));
  const scenarios = await readJson(join(workspace, "configs/week_05_visual_cases.json"));
  const fixtureIndex = [];
  for (const fixture of scenarios) {
    if (!/^[a-z0-9-]+$/.test(fixture.id)) throw new Error("Invalid visual fixture ID");
    const { original: originalBytes, modified: modifiedBytes, originalName, modifiedName, type, before, after } =
      await readFixtureInputs(fixture, catalog, catalogRoot, multipage);
    const folder = join(output, fixture.id);
    await mkdir(folder);
    const original = await render(page, originalBytes, "original", folder, fixture.locator);
    const modified = await render(page, modifiedBytes, "modified", folder, fixture.locator);
    if ((type === "unchanged") !== (digest(originalBytes) === digest(modifiedBytes))) {
      throw new Error("Fixture identity does not match its label");
    }
    const toPageId = (index) => `page-${String(index + 1).padStart(3, "0")}`;
    const pages = Array.from({ length: Math.max(original.assets.length, modified.assets.length) }, (_, index) => ({
      id: toPageId(index),
      original: original.assets[index] ?? null,
      modified: modified.assets[index] ?? null,
      difference: null,
    }));
    let changes = [];
    if (fixture.locator) {
      const boxes = [["original", original.region], ["modified", modified.region]].map(([side, region]) => {
        const { pageIndex, ...rect } = region;
        return { side, page_id: toPageId(pageIndex), ...rect };
      });
      changes = [{
        id: `${fixture.id}-001`,
        type,
        title: fixture.title,
        before: concise(before),
        after: concise(after),
        regions: boxes,
      }];
    }
    await writeJson(join(folder, "result.json"), {
      schema_version: "0.1.0",
      source: "fixture",
      analysis_id: fixture.id,
      documents: {
        original: { name: originalName, sha256: digest(originalBytes) },
        modified: { name: modifiedName, sha256: digest(modifiedBytes) },
      },
      pages,
      changes,
    });
    fixtureIndex.push({ id: fixture.id, name: fixture.name, url: `./${fixture.id}/result.json` });
  }
  await writeJson(join(output, "index.json"), { fixtures: fixtureIndex });
}

async function main() {
  if (!values.week03 || !values.output || !values.report || !values.multipage) {
    throw new Error("Use --week03 <dataset> --multipage <pair folder> --output <new fixture folder> --report <new JSON file>");
  }
  const output = resolve(values.output);
  const report = resolve(values.report);
  await mkdir(dirname(output), { recursive: true });
  await mkdir(output);
  await mkdir(dirname(report), { recursive: true });
  await withBrowserSession(frontend, async (browser, url) => {
    const page = await browser.newPage({ viewport: { width: 1200, height: 1400 }, deviceScaleFactor: 1 });
    await page.goto(new URL("tools/renderer.html", url).href);
    await page.waitForFunction(() => typeof window.renderDocx === "function");
    const corpus = await renderCorpus(page, resolve(values.week03));
    await writeJson(report, {
      renderer: "docx-preview 0.3.7",
      browser: browser.version(),
      phase: "browser_renderer_qa",
      total_pairs: corpus.length,
      passed_pairs: corpus.filter((row) => row.status === "passed").length,
      pairs: corpus,
    });
    if (corpus.some((row) => row.status !== "passed")) throw new Error("One or more render pairs failed. Inspect the JSON report.");
    await renderShowcase(page, output, resolve(values.multipage));
    console.log(`Rendered ${corpus.length} corpus pairs and wrote the visual fixture index.`);
  }, { renderer: true });
}

main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
