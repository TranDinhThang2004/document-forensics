import React from "react";
import { scoreLabel } from "./risk.js";
import { excerpt, pageLabel } from "./evidence.js";

const BANDS = { LOW: "Thấp", MEDIUM: "Trung bình", HIGH: "Cao" };
const ANOMALY_STATES = {
  not_enabled: "Isolation Forest chưa được bật trong cấu hình rà soát.",
  model_unavailable: "Mô hình chưa sẵn sàng.",
  partial_features: "Có sự kiện nằm ngoài bộ đặc trưng.",
  inference_failed: "Chưa tính được điểm bất thường.",
};
const RISK_STATES = {
  missing_document_stats: "Đang thiếu thống kê tài liệu gốc.",
  unsupported_events: "Các sự kiện nằm ngoài phạm vi của bộ đặc trưng v1.",
};
export function RiskPanel({ risk, changes, pages, fixture, onSelect }) {
  const byId = new Map(changes.map(change => [change.id, change]));
  const scored = risk?.status === "scored";
  return (
    <section className="surface risk-panel" aria-labelledby="risk-title">
      <header className="section-head">
        <div>
          <h2 id="risk-title">Điểm rà soát</h2>
          <p>{fixture ? "Kết quả tính trên cặp DOCX kiểm chứng." : "Điểm và bằng chứng từ Analyze API."}</p>
        </div>
        {scored && (
          <div className="risk-score">
            <span className={`impact-label impact-label--${risk.severity.toLowerCase()}`}>{BANDS[risk.severity]}</span>
            <strong data-testid="risk-score">{scoreLabel(risk.score, 2)}</strong><small>/ 100</small>
          </div>
        )}
      </header>
      {!scored ? (
        <p className="semantic-message">{RISK_STATES[risk?.reason] ?? "Chưa có điểm rà soát cho kết quả này."}</p>
      ) : (
        <div className="risk-body">
          <div className="risk-anomaly">
            <strong>Độ bất thường thống kê{risk.anomaly.status === "scored" ? " · thử nghiệm" : ""}</strong>
            {risk.anomaly.status === "scored" ? (
              <span>{risk.anomaly.flagged ? "Vượt ngưỡng" : "Trong ngưỡng"} · {scoreLabel(risk.anomaly.score, 3)} / ngưỡng {scoreLabel(risk.anomaly.threshold, 3)}</span>
            ) : <span>{ANOMALY_STATES[risk.anomaly.reason]}</span>}
          </div>
          {risk.unsupported_event_count > 0 && <p className="risk-note">Có {risk.unsupported_event_count} sự kiện ngoài phạm vi chấm điểm v1.</p>}
          {risk.contributions.length ? (
            <details open className="risk-contributions">
              <summary>Bằng chứng góp điểm</summary>
              <ol>
                {risk.contributions.map((entry) => (
                  <li key={entry.feature}>
                    <div>
                      <strong>{entry.label}</strong>
                      <small>{entry.reason}</small>
                      <div className="risk-links">
                        {entry.event_ids.map((id) => {
                          const change = byId.get(id);
                          if (!change) return null;
                          const located = change.regions.length > 0;
                          return <div key={id} className="risk-evidence">
                            <div className="evidence-heading">
                              <button className="page-link" type="button" onClick={() => onSelect(id, located)}
                                title={located ? "Xem vùng thay đổi trên trang" : "Xem trong danh sách thay đổi"}>{change.title} ↗</button>
                              <span>{pageLabel(change, pages)}</span>
                            </div>
                            <dl className="evidence-pair">
                              {["before", "after"].map(side => {
                                const value = excerpt(change, side);
                                return <div key={side}>
                                  <dt>{side === "before" ? "Trước" : "Sau"}</dt>
                                  <dd>{value.length > 180
                                    ? <details><summary><span className="short-evidence">{value.slice(0, 175)}… </span><span className="expand">Xem đủ</span><span className="collapse">Thu gọn</span></summary>{value}</details>
                                    : value}</dd>
                                </div>;
                              })}
                            </dl>
                            {change.technicalTitle && <details className="technical-id">
                              <summary>Mã kỹ thuật</summary><code>{change.technicalTitle}</code>
                            </details>}
                          </div>;
                        })}
                      </div>
                    </div>
                    <span>+{scoreLabel(entry.points, 2)}</span>
                  </li>
                ))}
              </ol>
            </details>
          ) : <p className="risk-note">Không có bằng chứng góp điểm.</p>}
        </div>
      )}
    </section>
  );
}
