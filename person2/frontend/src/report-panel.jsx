import React, { useEffect, useRef } from "react";
import { downloadReport } from "./report.js";
import { scoreLabel } from "./risk.js";

export function ReportPanel({ result, originalResult, onSelect }) {
  const details = useRef(null);
  const { analysis_id: analysisId, changes, documents, pages, provenance, risk, source } = result;
  const pageNumbers = new Map(pages.map((page, index) => [page.id, index + 1]));

  useEffect(() => {
    const panel = details.current;
    let previous;
    const expand = () => { previous = panel.open; panel.open = true; };
    const restore = () => { if (previous !== undefined) panel.open = previous; };
    window.addEventListener("beforeprint", expand);
    window.addEventListener("afterprint", restore);
    return () => {
      window.removeEventListener("beforeprint", expand);
      window.removeEventListener("afterprint", restore);
    };
  }, []);

  function printReport() {
    const panel = details.current;
    const wasOpen = panel.open;
    panel.open = true;
    try {
      window.print();
    } finally {
      panel.open = wasOpen;
    }
  }

  return (
    <section className="surface forensic-report" id="report" aria-labelledby="report-title">
      <div className="section-head">
        <div>
          <h2 id="report-title">Báo cáo pháp chứng</h2>
          <p>{source === "fixture" ? "Bộ mẫu kiểm chứng" : "Kết quả từ Analyze API"} · {analysisId}</p>
        </div>
        <div className="report-actions">
          <button className="secondary-button" type="button" onClick={() => downloadReport(originalResult)}>Tải JSON</button>
          <button className="secondary-button" type="button" onClick={printReport}>In / lưu PDF</button>
        </div>
      </div>
      <details ref={details} className="report-details">
        <summary>Xem nội dung báo cáo</summary>
        {result.warnings?.map(w => <p key={w}>{w}</p>)}
        {Object.values(documents).map((doc,i) => doc.ocr_pages?.length > 0 && <p key={i}>{doc.name} · OCR {doc.ocr_pages.join(", ")}</p>)}
        <dl className="report-files">
          {[["original", "Bản gốc"], ["modified", "Bản chỉnh sửa"]].map(([side, label]) => (
            <div key={side}>
              <dt>{label}</dt>
              <dd>{documents[side].name}</dd>
              <dd><code>{documents[side].sha256 ?? "Chưa có SHA-256"}</code></dd>
            </div>
          ))}
        </dl>
        <p>{changes.length} thay đổi · {pages.length} trang có ảnh · {provenance ? `${provenance.versions.length} phiên bản` : "Chưa có lịch sử phiên bản"}</p>
        <div className="report-risk">
          <h3>Đánh giá rủi ro</h3>
          {risk?.status === "scored" ? (
            <>
              <p>{scoreLabel(risk.score, 2)}/100 · {risk.severity} · Chính sách {risk.policy_version}</p>
              {risk.contributions.length > 0 && (
                <ul>{risk.contributions.map((entry) => (
                  <li key={entry.feature}>{entry.label} ({scoreLabel(entry.points, 2)} điểm). {entry.reason} · {entry.event_ids.map(id => changes.find(change => change.id === id)?.title ?? id).join(", ")}</li>
                ))}</ul>
              )}
            </>
          ) : <p>Chưa có điểm rủi ro.</p>}
        </div>
        <h3>Thay đổi và bằng chứng</h3>
        <p>Kết quả phục vụ rà soát. Điểm rủi ro không xác định tác giả, quyền chỉnh sửa hay hành vi giả mạo.</p>
        {changes.length === 0 ? <p>Không ghi nhận thay đổi trong kết quả này.</p> : (
          <ol className="report-events">
            {changes.map((change) => (
              <li key={change.id}>
                <div className="report-event-title">
                  <strong>{change.title}</strong>
                  <span>{change.id} · {change.type}</span>
                  {!!change.related_ids?.length && <span>Bằng chứng liên quan · {change.related_ids.join(", ")}</span>}
                </div>
                {(change.before !== null || change.after !== null) && (
                  <dl className="report-excerpts">
                    <div><dt>Trước</dt><dd>{change.before ?? "—"}</dd></div>
                    <div><dt>Sau</dt><dd>{change.after ?? "—"}</dd></div>
                  </dl>
                )}
                  {change.semantic?.status === "scored" && <p>Tác động ngữ nghĩa {change.semantic.label} · Mô hình {change.semantic.model_version}</p>}
                {change.regions.length > 0 ? (
                  <p>
                    Vùng bằng chứng ở trang {Array.from(new Set(change.regions.map((region) => pageNumbers.get(region.page_id)))).join(", ")}.
                    {" "}<button className="report-evidence" type="button" onClick={() => onSelect(change.id, true)}>Xem vùng</button>
                  </p>
                ) : <p>Chưa có vùng bằng chứng trên ảnh.</p>}
              </li>
            ))}
          </ol>
        )}
      </details>
    </section>
  );
}
