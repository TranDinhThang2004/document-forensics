const isRecord = (value) => value !== null && typeof value === "object" && !Array.isArray(value);
const isText = (value) => typeof value === "string" && Boolean(value.trim());
const isNumber = (value, min, max) => Number.isFinite(value) && value >= min && value <= max;

export function scoreLabel(value, digits) {
  return value.toLocaleString("vi", { maximumFractionDigits: digits, minimumFractionDigits: digits });
}

function readAnomaly(value) {
  if (!isRecord(value)) return null;
  if (
    value.status === "unavailable" &&
    ["not_enabled", "model_unavailable", "partial_features", "inference_failed"].includes(value.reason)
  ) return value;
  if (
    value.status === "scored" && value.method === "isolation_forest" && value.model_version === "1.0.0" && value.experimental === true &&
    isNumber(value.score, 0, 1) && isNumber(value.threshold, 0, 1) && typeof value.flagged === "boolean"
  ) return value;
  return null;
}

export function parseRiskResult(value, eventIds) {
  if (!isRecord(value)) return null;
  if (value.status === "unavailable" && ["missing_document_stats", "unsupported_events"].includes(value.reason)) {
    return { status: value.status, reason: value.reason };
  }
  if (
    value.status !== "scored" || value.method !== "weighted_rules" || value.policy_version !== "1.0.0" ||
    !isNumber(value.score, 0, 100) || !["LOW", "MEDIUM", "HIGH"].includes(value.severity) ||
    !Number.isInteger(value.unsupported_event_count) || value.unsupported_event_count < 0 ||
    !Array.isArray(value.contributions)
  ) return null;
  const used = new Set();
  for (const entry of value.contributions) {
    if (
      !isRecord(entry) || ![entry.feature, entry.label, entry.reason].every(isText) || used.has(entry.feature) ||
      !Number.isFinite(entry.observed) || entry.observed <= 0 || !Number.isFinite(entry.cap) || entry.cap <= 0 ||
      !isNumber(entry.weight, 0, 100) || !isNumber(entry.points, 0, 100) || entry.points <= 0 ||
      !Array.isArray(entry.event_ids) || !entry.event_ids.length ||
      new Set(entry.event_ids).size !== entry.event_ids.length || !entry.event_ids.every((id) => eventIds.has(id))
    ) return null;
    used.add(entry.feature);
  }
  const anomaly = readAnomaly(value.anomaly);
  return { ...value, anomaly: anomaly ?? { status: "unavailable", reason: "model_unavailable" } };
}
