const SIDES = ["original", "modified"];

function fileDetails({ name, sha256, summary, counts, ocr_pages }) {
  return { name, sha256: sha256 ?? null, ...(summary ? {summary, counts, ocr_pages} : {}) };
}

function assetDetails(asset) {
  if (!asset) return null;
  const { width, height, sha256 } = asset;
  return { width, height, sha256: sha256 ?? null };
}

/** Export the validated comparison record with evidence coordinates and asset digests. */
export function buildReport(result) {
  return {
    schema_version: "1.0.0",
    analysis_id: result.analysis_id,
    source: result.source,
    ...(result.format ? {format: result.format, warnings: result.warnings} : {}),
    documents: Object.fromEntries(SIDES.map((side) => [side, fileDetails(result.documents[side])])),
    changes: result.changes.map(({ id, type, title, before, after, regions, semantic, location }) => ({
      id, type, title, before, after, semantic, ...(location ? {location} : {}),
      regions: regions.map(({ side, page_id, x, y, width, height }) => ({ side, page_id, x, y, width, height })),
    })),
    pages: result.pages.map(({ id, original, modified, difference }) => ({
      id,
      original: assetDetails(original),
      modified: assetDetails(modified),
      difference: assetDetails(difference),
    })),
    risk: result.risk,
    provenance: result.provenance,
  };
}

export function downloadReport(result) {
  const content = JSON.stringify(buildReport(result), null, 2) + "\n";
  const url = URL.createObjectURL(new Blob([content], { type: "application/json" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = "forensic-report.json";
  try {
    link.click();
  } finally {
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
}
