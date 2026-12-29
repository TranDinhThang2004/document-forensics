const ordinal = (value) => Number.isSafeInteger(value) && value >= 0 ? value + 1 : null;

function position(node) {
  if (!node) return "";
  if (node.label) return [node.label, node.field].filter(Boolean).join(" · ");
  const table = ordinal(node.table_index);
  const row = ordinal(node.row_index);
  const cell = ordinal(node.column_index);
  if (table && row && cell) return `Bảng ${table}, hàng ${row}, cột ${cell}`;
  const paragraph = ordinal(node.paragraph_index);
  const story = node.story || node.scope;
  const prefix = story === "header" ? "Đầu trang · " : story === "footer" ? "Chân trang · " : "";
  return paragraph ? prefix + "Đoạn " + paragraph : "";
}

export function evidenceTitle(event) {
  const match = /^chg-(\d+)$/.exec(event.id);
  if (!match) return event.title;
  const original = position(event.location?.original);
  const modified = position(event.location?.modified);
  const fallback = /^p-(\d+)\b/.exec(event.title);
  const where = original && modified && original !== modified
    ? original + " → " + modified
    : modified || original || (fallback ? "Đoạn " + ordinal(Number(fallback[1])) : "");
  return [where, "Thay đổi số " + ordinal(Number(match[1]))].filter(Boolean).join(" – ");
}

export function pageLabel(change, pages) {
  const labels = new Set();
  for (const region of change.regions) {
    const i = pages.findIndex(p => p.id === region.page_id);
    if (i < 0) continue;
    const page = pages[i];
    const n = page[region.side]?.page_number;
    if (!Number.isInteger(n)) labels.add("Trang đối chiếu " + (i + 1));
    else if (page.original?.page_number === page.modified?.page_number && change.location?.original && change.location?.modified)
      labels.add("Trang " + n);
    else labels.add("Trang " + n + (region.side === "original" ? " bản gốc" : " bản sửa"));
  }
  return [...labels].join(" · ") || "Chưa xác định trang";
}

export function excerpt(change, side) {
  const text = change[side];
  if (text) return text;
  if (side === "after" && /(?:deletion|removed)$/.test(change.type)) return "Đã xóa";
  if (side === "before" && /(?:insertion|added)$/.test(change.type)) return "Chưa có";
  return "—";
}
