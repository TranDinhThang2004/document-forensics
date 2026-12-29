const DIGEST = /^[a-f0-9]{64}$/;
const ISO_TIME = /T.+(?:Z|[+-]\d{2}:\d{2})$/;
const COMPONENTS = ["content", "structure", "style", "media"];
const isRecord = (item) => item !== null && typeof item === "object" && !Array.isArray(item);
const isText = (item) => typeof item === "string" && Boolean(item.trim());
const isDigest = (item) => typeof item === "string" && DIGEST.test(item);
const isTime = (item) => typeof item === "string" && ISO_TIME.test(item) && Number.isFinite(Date.parse(item));

function hasFingerprint(value) {
  return value === null || (isRecord(value) && isText(value.algorithm_version) &&
    COMPONENTS.every((name) => isDigest(value[name])));
}

export function parseProvenance(payload, documents) {
  if (
    !isRecord(payload) || payload.schema_version !== "1.0.0" ||
    !isRecord(payload.document) || !isText(payload.document.document_id) ||
    !isText(payload.document.title) || !isTime(payload.document.created_at) || !Array.isArray(payload.versions)
  ) return null;
  const versions = new Map();
  let parent = null;
  for (const [index, entry] of payload.versions.entries()) {
    if (
      !isRecord(entry) || !isText(entry.version_id) || versions.has(entry.version_id) ||
      entry.version_number !== index + 1 || entry.parent_version_id !== parent ||
      !isText(entry.file_name) || !isTime(entry.recorded_at) || !isDigest(entry.raw_sha256) ||
      !Number.isSafeInteger(entry.change_count) || entry.change_count < 0 || (index === 0 && entry.change_count !== 0) ||
      !hasFingerprint(entry.fingerprint)
    ) return null;
    parent = entry.version_id;
    versions.set(entry.version_id, entry);
  }
  if (payload.comparison !== undefined) {
    const choice = payload.comparison;
    if (!isRecord(choice) || choice.original_version_id === choice.modified_version_id) return null;
    for (const side of ["original", "modified"]) {
      const selected = versions.get(choice[`${side}_version_id`]);
      if (!selected || !isDigest(documents?.[side]?.sha256) || selected.raw_sha256 !== documents[side].sha256) return null;
    }
  }
  return payload;
}
