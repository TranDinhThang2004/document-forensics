import React from "react";

const LABELS = { content: "Nội dung", structure: "Cấu trúc", style: "Định dạng", media: "Ảnh và media" };
const TIMESTAMP = new Intl.DateTimeFormat("vi-VN", {
  dateStyle: "medium", timeStyle: "short", timeZone: "UTC",
});

function VersionDetails({ version }) {
  return (
    <details className="version-digests">
      <summary>Dấu vân tay và SHA-256</summary>
      <dl>
        <div><dt>SHA-256 của tệp</dt><dd><code>{version.raw_sha256}</code></dd></div>
        {version.fingerprint && (
          <>
            <div><dt>Phiên bản thuật toán</dt><dd>{version.fingerprint.algorithm_version}</dd></div>
            {Object.entries(LABELS).map(([key, label]) => (
              <div key={key}><dt>{label}</dt><dd><code>{version.fingerprint[key]}</code></dd></div>
            ))}
          </>
        )}
      </dl>
      {!version.fingerprint && <p>Phiên bản này chưa có fingerprint theo thành phần.</p>}
    </details>
  );
}

export function ProvenancePanel({ history, fixture }) {
  const versions = history ? [...history.versions].reverse() : [];
  return (
    <section className="surface provenance-panel" aria-labelledby="provenance-title">
      <header className="section-head">
        <div>
          <h2 id="provenance-title">Lịch sử phiên bản</h2>
          {history && <p>{history.document.title}{fixture ? " · Lịch sử mẫu từ SQLite" : ""}</p>}
        </div>
      </header>
      {versions.length === 0 ? <p className="semantic-message">Chưa có lịch sử phiên bản cho kết quả này.</p> : (
        <ol className="version-history">
          {versions.map((entry) => {
            const role = entry.version_id === history.comparison?.original_version_id
              ? "Bản gốc" : entry.version_id === history.comparison?.modified_version_id
                ? "Bản chỉnh sửa" : null;
            return (
              <li key={entry.version_id} className="version-entry">
                <div className="version-heading">
                  <strong>Phiên bản {entry.version_number}</strong>
                  {role && <span className="impact-label">{role}</span>}
                  <time dateTime={entry.recorded_at}>{TIMESTAMP.format(new Date(entry.recorded_at))} UTC</time>
                </div>
                <p>{entry.file_name} · {entry.parent_version_id ? entry.change_count + " thay đổi so với phiên bản trước" : "Bản đầu tiên"}</p>
                <VersionDetails version={entry} />
              </li>
            );
          })}
        </ol>
      )}
    </section>
  );
}
