import React, { useState } from "react";
import { ProvenancePanel } from "./provenance-panel.jsx";
import { RiskPanel } from "./risk-panel.jsx";
import { ReportPanel } from "./report-panel.jsx";
import { evidenceTitle, excerpt, pageLabel } from "./evidence.js";

const CHANGE_LABELS = {
  text_insertion: "Chèn văn bản",
  text_replacement: "Thay văn bản",
  text_deletion: "Xóa văn bản",
  table_cell_edit: "Sửa ô bảng",
  table_cell_added: "Thêm ô bảng",
  table_cell_removed: "Xóa ô bảng",
  image_replacement: "Thay ảnh",
  image_geometry_change: "Đổi kích thước ảnh",
  image_relationship_change: "Đổi liên kết ảnh",
  run_formatting: "Đổi định dạng",
  metadata_edit: "Đổi metadata",
  "image.removed": "Xóa ảnh",
  "image.added": "Thêm ảnh",
  package_part_removed: "Xóa thành phần tài liệu",
  package_part_added: "Thêm thành phần tài liệu",
  "package.relationship.removed": "Xóa liên kết",
  "package.relationship.added": "Thêm liên kết",
  header_edit: "Sửa đầu trang",
  footer_edit: "Sửa chân trang",
  paragraph_formatting: "Đổi định dạng đoạn",
};

function changeLabel(type) {
  const [name, action] = type.split(".");
  const field = {formula:"công thức", visibility:"trạng thái ẩn/hiện", slide:"slide", sheet:"trang tính", page:"trang", structure:"cấu trúc", layout:"bố cục", format:"định dạng", media:"ảnh hoặc đa phương tiện",metadata:"thuộc tính"}[name];
  const verb = {added:"Thêm",removed:"Xóa",modified:"Đổi"}[action];
  return CHANGE_LABELS[type] ?? (field && verb ? verb + " " + field : type);
}

function AssetImage({ asset, label, children }) {
  const [failed, setFailed] = useState(false);
  if (!asset || failed) {
    return <div className="asset-empty">{failed ? "Không tải được ảnh trang." : "Phiên bản này không có ảnh cho trang đã chọn."}</div>;
  }
  return (
    <figure className="document-page" style={{ aspectRatio: `${asset.width}/${asset.height}` }}>
      <img src={asset.url} alt={label} width={asset.width} height={asset.height} onError={() => setFailed(true)} draggable="false" />
      {children}
    </figure>
  );
}

function RegionBox({ area, active, onSelect }) {
  return (
    <button
      className={`region-box ${active ? "region-box--active" : ""}`}
      type="button"
      aria-label={`Xem thay đổi: ${area.title}`}
      title={area.title}
      onClick={onSelect}
      style={{ left: `${area.x * 100}%`, top: `${area.y * 100}%`, width: `${area.width * 100}%`, height: `${area.height * 100}%` }}
    />
  );
}

function SidePage({ page, side, label, filename, regions, activeId, onChange, showEvidence }) {
  const asset = page[side];
  return (
    <section className={`side-card side-card--${side}`} aria-label={label}>
      <header className="side-heading">
        <span className="side-dot" aria-hidden="true" />
        <strong>{label}</strong>
        <span className="side-filename" title={filename}>{filename}</span>
      </header>
      <div className="paper-stage">
        <AssetImage key={page[side]?.url ?? "missing"} asset={page[side]} label={`Trang ${label.toLowerCase()}`}>
          {showEvidence && asset && page.pixel_regions.map(([x, y, right, bottom], index) =>
            x < asset.width && y < asset.height && (
              <span key={index} className="region-box" aria-hidden="true" style={{
                pointerEvents: "none", left: 100*x/asset.width + "%", top: 100*y/asset.height + "%",
                width: 100*(Math.min(right, asset.width)-x)/asset.width + "%",
                height: 100*(Math.min(bottom, asset.height)-y)/asset.height + "%",
              }} />
            ))}
          {regions.map((region, index) => (
            <RegionBox
              key={`${region.changeId}-${index}`}
              area={region}
              active={activeId === region.changeId}
              onSelect={() => onChange(region.changeId, false)}
            />
          ))}
        </AssetImage>
      </div>
    </section>
  );
}

function Summary({ result }) {
  const counts = result.pages.reduce((total, page) => ({
    original: total.original + Number(Boolean(page.original)),
    modified: total.modified + Number(Boolean(page.modified)),
  }), { original: 0, modified: 0 });
  const typeCount = new Set(result.changes.map(({ type }) => type)).size;
  return (
    <dl className="summary-grid" aria-label="Tóm tắt kết quả">
      <div className="summary-card surface"><dt>Trang bản gốc</dt><dd>{counts.original}</dd></div>
      <div className="summary-card surface"><dt>Trang bản sửa</dt><dd>{counts.modified}</dd></div>
      <div className="summary-card surface summary-card--accent"><dt>Thay đổi ghi nhận</dt><dd data-testid="event-total">{result.changes.length}</dd></div>
      <div className="summary-card surface"><dt>Loại thay đổi</dt><dd>{typeCount}</dd></div>
    </dl>
  );
}

function ChangesTable({ changes, pages, activeId, onChange }) {
  const [query, setQuery] = useState("");
  const [selectedType, setSelectedType] = useState("");
  const availableTypes = Array.from(new Set(changes.map(({ type }) => type)));
  const filtered = changes.filter((event) => {
    if (selectedType && event.type !== selectedType) return false;
    return [event.title, event.technicalTitle, changeLabel(event.type), event.before, event.after]
      .some((part) => part?.toLocaleLowerCase("vi").includes(query.trim().toLocaleLowerCase("vi")));
  });
  return (
    <section className="surface changes-panel" id="events" aria-labelledby="changes-title">
      <header className="section-head">
        <div>
          <h2 id="changes-title">Danh sách thay đổi</h2>
          <p>{filtered.length} / {changes.length} mục</p>
        </div>
        {changes.length > 0 && (
          <div className="filters">
            <input type="search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Tìm thay đổi…" aria-label="Tìm thay đổi" />
            <select value={selectedType} onChange={(event) => setSelectedType(event.target.value)} aria-label="Lọc loại thay đổi">
              <option value="">Tất cả loại</option>
              {availableTypes.map((type) => <option key={type} value={type}>{changeLabel(type)}</option>)}
            </select>
          </div>
        )}
      </header>
      {filtered.length ? (
        <div className="table-scroll">
          <table>
            <thead><tr><th>Thay đổi</th><th>Trước</th><th>Sau</th><th>Vị trí</th></tr></thead>
            <tbody>
              {filtered.map((event) => {
                const index = pages.findIndex((page) => page.id === event.regions[0]?.page_id);
                return (
                  <tr key={event.id} className={activeId === event.id ? "active-row" : undefined}>
                    <td className="event-name">
                      <button className="event-select" type="button" onClick={() => onChange(event.id, false)}>{event.title}</button>
                      <small className="event-kind">{changeLabel(event.type)}</small>
                      {event.technicalTitle && <details className="technical-id">
                        <summary>Mã kỹ thuật</summary>
                        <code>{event.technicalTitle}</code>
                        {event.related_ids?.length > 0 && <p>Liên quan · {event.related_ids.join(", ")}</p>}
                      </details>}
                    </td>
                    <td className="fragment" data-label="Trước">{excerpt(event, "before")}</td>
                    <td className="fragment" data-label="Sau">{excerpt(event, "after")}</td>
                    <td className="event-location" data-label="Vị trí">
                      {index < 0 ? <span className="muted">Chưa định vị</span> : (
                        <button type="button" className="page-link" onClick={() => onChange(event.id, true)}>{pageLabel(event, pages)} ↗</button>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="table-empty">{changes.length ? "Không có thay đổi khớp bộ lọc." : "Không có thay đổi trong kết quả này."}</div>
      )}
    </section>
  );
}

const IMPACT_LABELS = { LOW: "Thấp", MEDIUM: "Trung bình", HIGH: "Cao" };
const SEMANTIC_MESSAGES = {
  non_text_change: "Phân tích ngữ nghĩa áp dụng cho thay đổi văn bản.",
  missing_context: "Thiếu câu hoặc đoạn văn trước và sau thay đổi.",
  model_unavailable: "Mô hình ngữ nghĩa hiện chưa sẵn sàng.",
  inference_failed: "Mô hình chưa trả được kết quả cho thay đổi này.",
};

function SemanticPanel({ event, fixture }) {
  const result = event?.semantic;
  return (
    <aside className="surface semantic-panel" aria-labelledby="semantic-title">
      <div className="section-head">
        <div>
          <h2 id="semantic-title">Tác động ngữ nghĩa</h2>
          {event && <p>{event.title}</p>}
        </div>
        {result?.status === "scored" && (
          <span className={`impact-label impact-label--${result.label.toLowerCase()}`}>
            {IMPACT_LABELS[result.label]} · {result.label}
          </span>
        )}
      </div>
      {result?.status === "scored" ? (
        <div className="semantic-values">
          <dl>
            <div><dt>Tương đồng câu</dt><dd>{result.similarity.toFixed(3)}</dd></div>
            <div><dt>Tương đồng có ngữ cảnh</dt><dd>{result.context_similarity.toFixed(3)}</dd></div>
          </dl>
          <small>MiniLM · bộ phân loại {result.model_version}{fixture ? " trên dữ liệu minh họa" : ""}. Điểm cosine cho biết độ tương đồng. Hãy đối chiếu điều khoản trước khi kết luận.</small>
        </div>
      ) : (
        <p className="semantic-message">
          {event ? SEMANTIC_MESSAGES[result?.reason] ?? "Chưa có dự đoán ngữ nghĩa cho thay đổi này." : "Kết quả này không có thay đổi để phân tích."}
        </p>
      )}
    </aside>
  );
}

export function AnalysisResult({ result: raw }) {
  const result = React.useMemo(() => ({
    ...raw,
    changes: raw.changes.map(event => ({
      ...event, title: evidenceTitle(event), technicalTitle: raw.source === "exact_diff" ? event.title : null,
    })),
  }), [raw]);
  const [tableKey, resetTable] = useState(0);
  const [pageId, setPageId] = useState(result.pages[0]?.id);
  const [activeId, setActiveId] = useState(result.changes[0]?.id);
  const [showEvidence, setShowEvidence] = useState(true);
  const [mode, setMode] = useState("side");
  const pageIndex = result.pages.findIndex((entry) => entry.id === pageId);
  const page = result.pages[pageIndex];
  const overlays = showEvidence
    ? result.changes.flatMap(({ id, title, regions }) => regions.filter((entry) => entry.page_id === pageId)
      .map((entry) => ({ ...entry, changeId: id, title })))
    : [];

  function switchPage(index) {
    const next = result.pages[index];
    if (!next) return;
    setPageId(next.id);
    if (!next.difference) setMode("side");
  }

  function selectChange(id, navigate) {
    setActiveId(id);
    if (!navigate) return;
    const event = result.changes.find((item) => item.id === id);
    const index = result.pages.findIndex((entry) => entry.id === event?.regions[0]?.page_id);
    switchPage(index);
    setShowEvidence(true);
    setMode("side");
    document.getElementById("viewer")?.scrollIntoView({ block: "start", behavior: "smooth" });
  }

  return (
    <div className="analysis-results">
      <Summary result={result} />
      <section className="surface viewer" id="viewer" aria-labelledby="viewer-title">
        <header className="section-head">
          <div>
            <h2 id="viewer-title">Đối chiếu trực quan</h2>
            <span className={`source-label source-label--${result.source}`}>
              {result.source === "fixture" ? "Vùng theo ground truth của fixture" : "Vùng ảnh theo điểm ảnh · Chỉ liên kết văn bản khi khớp duy nhất"}
            </span>
          </div>
          {page && (
            <div className="viewer-controls">
              <div className="view-toggle" aria-label="Chế độ xem">
                <button type="button" aria-pressed={mode === "side"} onClick={() => setMode("side")}>Song song</button>
                <button type="button" aria-pressed={mode === "difference"} disabled={!page.difference} onClick={() => setMode("difference")}>Ảnh sai khác</button>
              </div>
              <label className="evidence-toggle"><input type="checkbox" checked={showEvidence} disabled={mode === "difference"} onChange={(event) => setShowEvidence(event.target.checked)} /> Vùng thay đổi</label>
              <div className="pagination">
                <button type="button" aria-label="Trang trước" disabled={pageIndex <= 0} onClick={() => switchPage(pageIndex - 1)}>‹</button>
                <select aria-label="Chọn trang" value={pageId} onChange={(event) => switchPage(result.pages.findIndex((entry) => entry.id === event.target.value))}>
                  {result.pages.map((item, index) => <option key={item.id} value={item.id}>Trang {index + 1} / {result.pages.length}</option>)}
                </select>
                <button type="button" aria-label="Trang sau" disabled={pageIndex >= result.pages.length - 1} onClick={() => switchPage(pageIndex + 1)}>›</button>
              </div>
            </div>
          )}
        </header>
        {!page ? <div className="table-empty">Kết quả này chưa có ảnh trang.</div> : mode === "difference" ? (
          <div className="paper-stage difference-stage">
            <AssetImage key={page.difference?.url} asset={page.difference} label="Ảnh sai khác do backend trả về" />
          </div>
        ) : (
          <div className="document-grid">
            {[["original", "Bản gốc"], ["modified", "Bản chỉnh sửa"]].map(([side, label]) => (
              <SidePage key={side} page={page} side={side} label={label} filename={result.documents[side].name} showEvidence={showEvidence}
                regions={overlays.filter((area) => area.side === side)} activeId={activeId} onChange={selectChange} />
            ))}
          </div>
        )}
      </section>
      <RiskPanel risk={result.risk} pages={result.pages} changes={result.changes} fixture={result.source === "fixture"} onSelect={(id, located) => {
        selectChange(id, located);
        if (!located) {
          resetTable(key => key + 1);
          requestAnimationFrame(() => document.querySelector("#events .active-row .event-select")?.focus());
        }
      }} />
      <ChangesTable key={tableKey} changes={result.changes} pages={result.pages} activeId={activeId} onChange={selectChange} />
      <SemanticPanel event={result.changes.find((item) => item.id === activeId)} fixture={result.source === "fixture"} />
      <ProvenancePanel history={result.provenance} fixture={result.source === "fixture"} />
      <ReportPanel result={result} originalResult={raw} onSelect={selectChange} />
    </div>
  );
}
