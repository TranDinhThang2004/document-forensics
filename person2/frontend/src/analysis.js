import { parseProvenance } from "./provenance.js";
import { parseRiskResult } from "./risk.js";

export const MAX_DOCX_BYTES = 20 * 1024 * 1024;

const SIDES = ["original", "modified"];
const DIGEST = /^[a-f0-9]{64}$/;
const INVALID_FILENAME = /[<>:"/\\|?*\x00-\x1f\x7f]/;
const isText = (value) => typeof value === "string" && Boolean(value.trim());
const isRecord = (value) => value !== null && typeof value === "object" && !Array.isArray(value);
const isDigest = (value) => typeof value === "string" && DIGEST.test(value);

function invalid(message) {
  throw new Error(`Kết quả phân tích sai định dạng. ${message}`);
}

function safeAssetUrl(path, responseUrl) {
  if (!isText(path)) invalid("Đường dẫn ảnh bị thiếu.");
  const base = new URL(responseUrl);
  const asset = new URL(path, base);
  if (!["https:", "http:"].includes(asset.protocol) || asset.origin !== base.origin || asset.username || asset.password) {
    invalid("Ảnh phải được phục vụ từ cùng nguồn với kết quả.");
  }
  return asset.href;
}

function resolveAsset(asset, responseUrl) {
  if (asset === null) return null;
  if (
    !isRecord(asset) ||
    !Number.isInteger(asset.width) || asset.width < 1 ||
    !Number.isInteger(asset.height) || asset.height < 1 ||
    (asset.sha256 !== undefined && !isDigest(asset.sha256))
  ) invalid("Kích thước hoặc hash ảnh không hợp lệ.");
  return { ...asset, url: safeAssetUrl(asset.url, responseUrl) };
}

export function parseSemanticResult(value) {
  if (!isRecord(value)) return null;
  if (
    value.status === "scored" &&
    ["LOW", "MEDIUM", "HIGH"].includes(value.label) &&
    value.method === "context_logistic" && ["1.0.0", "2.0.0"].includes(value.model_version) &&
    [value.similarity, value.context_similarity].every((score) => Number.isFinite(score) && score >= -1 && score <= 1)
  ) return value;
  if (
    (value.status === "unavailable" && ["missing_context", "model_unavailable", "inference_failed"].includes(value.reason)) ||
    (value.status === "not_applicable" && value.reason === "non_text_change")
  ) return { status: value.status, reason: value.reason };
  return null;
}

export function parseAnalysis(payload, source, responseUrl) {
  if (
    !isRecord(payload) || payload.schema_version !== "0.1.0" ||
    !["fixture", "exact_diff"].includes(source) || payload.source !== source ||
    !isText(payload.analysis_id) || !isRecord(payload.documents) ||
    !Array.isArray(payload.pages) || !Array.isArray(payload.changes)
  ) invalid("Thiếu trường bắt buộc hoặc không đúng nguồn dữ liệu.");
  for (const side of SIDES) {
    const file = payload.documents[side];
    if (!isRecord(file) || !isText(file.name) || (file.sha256 !== undefined && !isDigest(file.sha256))) {
      invalid("Thông tin tệp tải lên không hợp lệ.");
    }
  }
  const pageMap = new Map();
  const pages = payload.pages.map((page) => {
    if (!isRecord(page) || !isText(page.id) || pageMap.has(page.id)) invalid("ID trang thiếu hoặc bị trùng.");
    const entry = {
      id: page.id,
      original: resolveAsset(page.original, responseUrl),
      modified: resolveAsset(page.modified, responseUrl),
      difference: resolveAsset(page.difference, responseUrl),
      pixel_regions: Array.isArray(page.pixel_regions) ? page.pixel_regions.filter(box =>
        Array.isArray(box) && box.length === 4 && box.every(Number.isSafeInteger) &&
        box[0] >= 0 && box[1] >= 0 && box[2] > box[0] && box[3] > box[1]) : [],
    };
    if (!entry.original && !entry.modified) invalid("Trang không có ảnh của cả hai tài liệu.");
    pageMap.set(entry.id, entry);
    return entry;
  });
  const ids = new Set();
  const changes = payload.changes.map((event) => {
    if (
      !isRecord(event) || !isText(event.id) || ids.has(event.id) || !isText(event.type) ||
      !isText(event.title) || ![event.before, event.after].every((value) => value === null || typeof value === "string") ||
      !Array.isArray(event.regions)
    ) invalid("Bản ghi thay đổi bị thiếu dữ liệu hoặc trùng ID.");
    ids.add(event.id);
    for (const region of event.regions) {
      if (!isRecord(region) || !SIDES.includes(region.side) || !pageMap.get(region.page_id)?.[region.side]) {
        invalid("Vùng đánh dấu trỏ tới trang hoặc phía không tồn tại.");
      }
      const { x, y, width, height } = region;
      if (
        ![x, y, width, height].every(Number.isFinite) ||
        x < 0 || y < 0 || width <= 0 || height <= 0 || x + width > 1.00000001 || y + height > 1.00000001
      ) invalid("Tọa độ vùng đánh dấu nằm ngoài ảnh.");
    }
    return { ...event, semantic: parseSemanticResult(event.semantic) };
  });
  return {
    ...payload, pages, changes,
    risk: parseRiskResult(payload.risk, ids),
    provenance: parseProvenance(payload.provenance, payload.documents),
  };
}

export function checkDocument(file) {
  const name = file?.name;
  if (typeof name !== "string" || !/^.+\.(docx|xlsx|pptx|pdf)$/i.test(name)) return "Chọn tệp DOCX, XLSX, PPTX hoặc PDF.";
  if (name.length > 255 || name !== name.trim() || INVALID_FILENAME.test(name)) return "Tên tệp không hợp lệ.";
  if (!Number.isSafeInteger(file.size) || file.size < 1 || file.size > MAX_DOCX_BYTES) return "Tệp phải có dữ liệu và tối đa 20 MiB.";
  return "";
}

export function checkDocx(file) {
  const name = file?.name;
  if (typeof name !== "string" || !name.toLowerCase().endsWith(".docx")) return "Chọn tệp có đuôi .docx.";
  if (name.length < 6 || name.length > 255 || name !== name.trim() || INVALID_FILENAME.test(name)) return "Tên tệp DOCX không hợp lệ.";
  if (!Number.isSafeInteger(file.size) || file.size < 1 || file.size > MAX_DOCX_BYTES) return "Tệp DOCX phải có dữ liệu và tối đa 20 MiB.";
  return "";
}

async function readResponse(response) {
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    if (typeof body?.detail === "string") throw new Error(body.detail);
    throw new Error(
      response.status === 413
        ? "Máy chủ từ chối vì tệp vượt giới hạn."
        : `Không nhận được kết quả (HTTP ${response.status}).`,
    );
  }
  try {
    return await response.json();
  } catch {
    throw new Error("Máy chủ không trả về JSON hợp lệ.");
  }
}

export async function fetchFixtureIndex(indexUrl, signal) {
  const response = await fetch(indexUrl, { signal, redirect: "error" });
  const listing = await readResponse(response);
  if (!Array.isArray(listing?.fixtures) || !listing.fixtures.every((item) => isText(item?.id) && isText(item.name))) {
    throw new Error("Danh sách fixture sai định dạng.");
  }
  return listing.fixtures.map((item) => ({ ...item, url: safeAssetUrl(item.url, response.url) }));
}

async function optionalFixtureSidecar(relative, responseUrl, signal) {
  try {
    return await readResponse(await fetch(new URL(relative, responseUrl), { signal, redirect: "error" }));
  } catch (error) {
    if (signal.aborted) throw error;
    return null;
  }
}

function matchesFixture(record, result) {
  return record?.analysis_id === result.analysis_id &&
    SIDES.every((side) => result.documents[side].sha256 && record.document_sha256?.[side] === result.documents[side].sha256);
}

async function attachFixtureResults(result, responseUrl, signal) {
  const [semantic, risk, provenance] = await Promise.all([
    result.changes.length ? optionalFixtureSidecar("../../week06/semantic-preview.json", responseUrl, signal) : null,
    optionalFixtureSidecar("../../week07/risk-preview.json", responseUrl, signal),
    optionalFixtureSidecar("../../week08/provenance-preview.json", responseUrl, signal),
  ]);
  if (semantic?.source === "week06_local_inference" && matchesFixture(semantic, result)) {
    const value = parseSemanticResult(semantic.semantic);
    if (value) result.changes = result.changes.map((event) => event.id === semantic.event_id ? { ...event, semantic: value } : event);
  }
  if (risk?.source === "week07_local_inference" && Array.isArray(risk.results)) {
    const record = risk.results.find((item) => matchesFixture(item, result));
    if (record) result.risk = parseRiskResult(record.risk, new Set(result.changes.map((event) => event.id)));
  }
  if (provenance?.source === "week08_local_sqlite" && matchesFixture(provenance, result)) {
    result.provenance = parseProvenance(provenance.provenance, result.documents);
  }
  return result;
}

export async function loadFixture(url, signal) {
  const response = await fetch(url, { signal, redirect: "error" });
  const result = parseAnalysis(await readResponse(response), "fixture", response.url);
  return attachFixtureResults(result, response.url, signal);
}

async function fileDigest(file, signal) {
  const verifier = globalThis.crypto?.subtle;
  if (!verifier) throw new Error("Hãy mở giao diện qua HTTPS hoặc localhost để đối chiếu SHA-256.");
  signal.throwIfAborted();
  const bytes = await verifier.digest("SHA-256", await file.arrayBuffer());
  signal.throwIfAborted();
  return Array.from(new Uint8Array(bytes), (value) => value.toString(16).padStart(2, "0")).join("");
}

export async function findUploadedFixture(fixtures, files, signal) {
  const hashes = {};
  for (const side of SIDES) {
    const problem = checkDocx(files[side]);
    if (problem) throw new Error(problem);
    hashes[side] = await fileDigest(files[side], signal);
  }
  for (const fixture of fixtures) {
    const response = await fetch(fixture.url, { signal, redirect: "error" });
    const result = parseAnalysis(await readResponse(response), "fixture", response.url);
    if (SIDES.every((side) => result.documents[side].sha256 === hashes[side])) {
      return { id: fixture.id, result: await attachFixtureResults(result, response.url, signal) };
    }
  }
  throw new Error("Cặp DOCX này chưa có trong bộ mẫu kiểm chứng. Để phân tích DOCX mới, kết nối Analyze API.");
}

export async function analyzePair(endpoint, files, signal) {
  const body = new FormData();
  for (const side of SIDES) {
    const problem = checkDocument(files[side]);
    if (problem) throw new Error(problem);
    body.append(side, files[side], files[side].name);
  }
  if (files.original.name.split(".").pop().toLowerCase() !== files.modified.name.split(".").pop().toLowerCase())
    throw new Error("Hai phiên bản phải cùng định dạng.");
  const abort = AbortSignal.any([signal, AbortSignal.timeout(360_000)]);
  let response;
  try {
    response = await fetch(endpoint, { method: "POST", body, signal: abort, redirect: "error" });
  } catch (error) {
    if (signal.aborted) throw error;
    if (abort.aborted) throw new Error("Quá thời gian chờ kết quả phân tích.");
    throw new Error("Không kết nối được Analyze API. Kiểm tra địa chỉ cấu hình và trạng thái máy chủ.");
  }
  const result = parseAnalysis(await readResponse(response), "exact_diff", response.url);
  for (const side of SIDES) {
    const expected = result.documents[side].sha256;
    if (expected === undefined) continue;
    const actual = await fileDigest(files[side], signal);
    if (actual !== expected) {
      throw new Error(`SHA-256 của ${side === "original" ? "bản gốc" : "bản chỉnh sửa"} không khớp với tệp đã gửi.`);
    }
  }
  return result;
}
