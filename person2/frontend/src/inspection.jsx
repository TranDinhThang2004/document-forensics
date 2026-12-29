import React, { useEffect, useState } from "react";
import { checkDocument } from "./analysis.js";
import "./inspection.css";

const labels = {
  hidden_sheet: "Trang tính ẩn", hidden_row: "Hàng ẩn", hidden_column: "Cột ẩn",
  formula: "Công thức", hidden_slide: "Slide ẩn", speaker_notes: "Ghi chú thuyết trình",
  pdf_revision: "Lưu tăng dần", pdf_repaired: "Khôi phục cấu trúc PDF",
  ocr: "Chữ nhận dạng bằng OCR", scan_unread: "Trang chưa đọc được",
  media: "Ảnh hoặc đa phương tiện", empty_signature: "Ô chữ ký trống",
  hidden: "Văn bản ẩn trực tiếp",
  insert: "Chèn văn bản",
  delete: "Xóa văn bản",
  comment: "Bình luận",
  move_from: "Di chuyển từ",
  move_to: "Di chuyển đến",
  format_revision: "Đổi định dạng",
  embedded: "Tệp nhúng",
  external: "Liên kết ngoài",
  tracking_enabled: "Bật theo dõi chỉnh sửa",
  macro: "Thành phần macro",
  signature_part: "Thành phần chữ ký",
  time_order: "Ngày sửa sớm hơn ngày tạo",
  author: "Tác giả",
  last_modified_by: "Người lưu cuối",
  created: "Ngày tạo",
  modified: "Ngày sửa",
  revision: "Lần sửa",
  title: "Tiêu đề",
  subject: "Chủ đề",
  last_printed: "Lần in cuối",
  keywords: "Từ khóa",
  comments: "Ghi chú",
  category: "Danh mục",
};
const status = {
  verified: "Khớp niêm phong",
  changed: "Tệp đã thay đổi",
  invalid_seal: "Niêm phong không hợp lệ",
  unsealed: "Chưa có niêm phong",
  unverifiable: "Không thể xác minh",
};
const fmt = (t) => new Date(t).toLocaleString("vi-VN");
async function json(url, options) {
  const r = await fetch(url, options);
  if (!r.ok)
    throw new Error(
      (await r.json().catch(() => ({}))).detail || "Không thể đọc hồ sơ.",
    );
  return r.json();
}
export function Evidence({ id }) {
  const [data, set] = useState(null);
  const url = "/api/evidence/" + encodeURIComponent(id);
  async function check() {
    set(null);
    try {
      set(await json(url, { cache: "no-store" }));
    } catch {
      set({ status: "unverifiable" });
    }
  }
  useEffect(() => {
    check();
  }, [id]);
  return (
    <section className="surface custody">
      <div className="case-line">
        <strong
          role="status"
          className={data?.status === "verified" ? "good" : "warn"}
        >
          {data ? status[data.status] : "Đang xác minh…"}
        </strong>
        <button type="button" className="secondary-button" onClick={check}>
          Kiểm tra lại
        </button>
        <a href={url} download>
          Tải biên nhận
        </a>
      </div>
      {data?.changed?.length > 0 && (
        <p role="alert">{data.changed.join(", ")}</p>
      )}
      {data?.payload && (
        <details>
          <summary>
            Nhật ký xử lý · {Object.keys(data.payload.files).length} tệp
          </summary>
          {data.payload.events.map((e) => (
            <p key={e.action}>
              {e.action === "received" ? "Tiếp nhận" : "Niêm phong"} ·{" "}
              {fmt(e.time)}
            </p>
          ))}
          <p>
            SHA-256 của tài liệu đầu vào và kết quả được xác thực bằng khóa HMAC
            trên máy chủ. Trạng thái chỉ áp dụng cho hồ sơ lưu trên máy.
          </p>
          {Object.entries({
            ...data.payload.inputs,
            ...data.payload.files,
          }).map(([k, v]) => (
            <p key={k}>
              {k} · <code>{v}</code>
            </p>
          ))}
        </details>
      )}
    </section>
  );
}
export function Inspect({ id }) {
  const [file, pick] = useState(null),
    [report, set] = useState(null),
    [busy, wait] = useState(false),
    [error, fail] = useState("");
  async function load(data) {
    wait(true);
    fail("");
    set(null);
    try {
      const result = await json(
        "/api/inspect" + (data ? "" : "/" + encodeURIComponent(id)),
        data ? { method: "POST", body: data } : undefined,
      );
      set(result);
      history.replaceState(
        null,
        "",
        "?mode=inspect&id=" + encodeURIComponent(result.analysis_id),
      );
    } catch (e) {
      fail(e.message);
    } finally {
      wait(false);
    }
  }
  useEffect(() => {
    if (id) load(null);
  }, []);
  function submit(e) {
    e.preventDefault();
    const problem = checkDocument(file);
    if (problem) {
      fail(problem);
      return;
    }
    const data = new FormData();
    data.append("original", file);
    load(data);
  }
  return (
    <main className="workspace casebook">
      <h1>Giám định một tài liệu</h1>
      <p>
        Đọc dấu vết trong DOCX, XLSX, PPTX hoặc PDF mà không mở liên kết hoặc chạy tệp nhúng.
      </p>
      <form onSubmit={submit} className="surface case-line">
        <input
          type="file"
          aria-label="Tài liệu cần giám định"
          accept=".docx,.xlsx,.pptx,.pdf"
          disabled={busy}
          onChange={(e) => pick(e.target.files[0])}
        />
        <button className="primary-button" disabled={!file || busy}>
          Giám định tài liệu
        </button>
      </form>
      {error && <p role="alert">{error}</p>}
      {busy && <p role="status">Đang đọc hồ sơ…</p>}
      {report && (
        <>
          <Evidence key={report.analysis_id} id={report.analysis_id} />
          <section className="surface">
            <div className="case-line">
              <h2>{report.filename}</h2>
              <a
                href={"/api/inspect/" + encodeURIComponent(report.analysis_id)}
                download
              >
                Tải JSON
              </a>
              <button
                className="secondary-button"
                onClick={() => window.print()}
              >
                In / lưu PDF
              </button>
            </div>
            <p>
              {fmt(report.created_at)} · {report.analysis_id}
            </p>
            <p>
              SHA-256 · <code>{report.sha256}</code>
            </p>
            <p>
              Chữ ký số ·{" "}
              {report.signature_check
                ? "Đã kiểm tra các phần được ký, chưa xác minh độ tin cậy của chứng thư"
                : report.signature_status === "present_unverified"
                  ? "Có thành phần chữ ký, chưa kiểm tra hiệu lực"
                  : "Chưa thấy thành phần chữ ký"}
            </p>
            {report.signature_check?.signatures.map((sig) => (
              <article key={sig.signature}>
                <strong>
                  {sig.verification === "Success"
                    ? "Khớp chữ ký trên các phần được ký"
                    : sig.verification}
                </strong>
                <p>{sig.subject}</p>
                <p>Phạm vi · {sig.signedParts.join(", ")}</p>
              </article>
            ))}
            {report.summary && <div className="case-line">{Object.entries(report.summary).map(([k,v]) => <span className="case-chip" key={k}>{k} · {v}</span>)}</div>}
            {report.warnings?.map(w => <p key={w}>{w}</p>)}
            <h2>{report.total} dấu vết</h2>
            <p>
              Các trường tác giả và thời gian do tài liệu khai báo. Dấu vết có
              thể xuất hiện trong quá trình biên tập hợp lệ.
            </p>
            <div className="case-line">
              {Object.entries(report.counts).map(([k, v]) => (
                <span className="case-chip" key={k}>
                  {labels[k] || k} · {v}
                </span>
              ))}
            </div>
            {report.total > report.findings.length && (
              <p>Hiển thị tối đa 500 dấu vết.</p>
            )}
            {report.findings.map((f, i) => (
              <article key={i}>
                <strong>{labels[f.kind] || f.kind}</strong> · {f.part}
                <div>
                  {[f.author, f.date, f.id].filter(Boolean).join(" · ")}
                </div>
                <p>{f.text || f.target}</p>
                <code>{f.location}</code>
              </article>
            ))}
            <h2>Thuộc tính tài liệu</h2>
            {Object.entries(report.metadata)
              .filter(([, v]) => v != null)
              .map(([k, v]) => (
                <p key={k}>
                  {labels[k] || k} · {v}
                </p>
              ))}
            <h2>Dấu vân tay thành phần</h2>
            {Object.entries(report.fingerprint.components).map(([k, v]) => (
              <p key={k}>
                {k} · <code>{v}</code>
              </p>
            ))}
          </section>
        </>
      )}
    </main>
  );
}
export function Cases() {
  const [selected, choose] = useState([]),
    [versions, show] = useState([]);
  function toggle(id) {
    show([]);
    fail("");
    choose(
      selected.includes(id)
        ? selected.filter((x) => x !== id)
        : [...selected, id],
    );
  }
  async function compare() {
    fail("");
    show([]);
    try {
      const data = await Promise.all(
        selected.map(async (id) => {
          const report = await json("/api/inspect/" + id);
          const check = await json("/api/evidence/" + id);
          if (
            check.status !== "verified" ||
            report.sha256 !== check.payload.inputs.original
          )
            throw new Error(
              "Hồ sơ chưa được xác minh. Hãy kiểm tra niêm phong.",
            );
          return report;
        }),
      );
      show(data);
    } catch (e) {
      fail(e.message);
    }
  }
  const [rows, set] = useState([]),
    [term, search] = useState(""),
    [mode, filter] = useState(""),
    [error, fail] = useState("");
  useEffect(() => {
    json("/api/cases")
      .then(set)
      .catch((e) => fail(e.message));
  }, []);
  const list = rows.filter(
    (r) =>
      (!mode || r.mode === mode) &&
      [...r.names, r.id].join(" ").toLowerCase().includes(term.toLowerCase()),
  );
  const pairs = list.filter((r) => r.mode === "compare");
  return (
    <main className="workspace casebook">
      <h1>Lịch sử giám định</h1>
      <div className="surface case-line">
        <input
          type="search"
          placeholder="Tên tệp hoặc mã hồ sơ"
          aria-label="Tìm hồ sơ"
          value={term}
          onChange={(e) => search(e.target.value)}
        />
        <select
          aria-label="Lọc chế độ"
          value={mode}
          onChange={(e) => filter(e.target.value)}
        >
          <option value="">Tất cả chế độ</option>
          <option value="inspect">Một tệp</option>
          <option value="compare">So sánh</option>
        </select>
        <strong>
          {list.length} hồ sơ · {pairs.length} cặp so sánh
        </strong>
      </div>
      {error && <p role="alert">{error}</p>}
      {rows.some((r) => r.mode === "inspect") && (
        <section className="surface">
          <h2>Đối chiếu nhiều phiên bản</h2>
          <p>
            Chọn từ 2 đến 5 hồ sơ một tệp theo thứ tự cần đối chiếu. Mỗi bản
            được so với bản chọn đầu tiên.
          </p>
          <div className="case-line">
            <button
              className="secondary-button"
              disabled={selected.length < 2}
              onClick={compare}
            >
              So dấu vân tay ({selected.length})
            </button>
            <button
              className="secondary-button"
              onClick={() => {
                choose([]);
                show([]);
              }}
            >
              Bỏ chọn
            </button>
          </div>
          {versions.map((v, i) => {
            const first = versions[0],
              components = v.fingerprint.components;
            const changes = Object.keys(components).filter(
              (k) => components[k] !== first.fingerprint.components[k],
            );
            return (
              <article key={v.analysis_id}>
                <strong>
                  {i + 1}. {v.filename}
                </strong>
                <p>
                  {!i
                    ? "Bản tham chiếu"
                    : first.fingerprint.profile !== v.fingerprint.profile
                      ? "Khác phiên bản thuật toán"
                      : first.sha256 === v.sha256
                        ? "Trùng SHA-256"
                        : changes.length
                          ? "Thành phần khác biệt · " + changes.join(", ")
                          : "Khác SHA-256 nhưng các thành phần đã chuẩn hóa giống nhau"}
                </p>
                <code>{v.sha256}</code>
              </article>
            );
          })}
        </section>
      )}
      <section className="surface">
        <h2>Rủi ro theo cặp tài liệu</h2>
        {["HIGH", "MEDIUM", "LOW"].map((level) => {
          const n = pairs.filter((r) => r.level === level).length;
          return (
            <div className="case-bar" key={level}>
              {level}
              <progress value={n} max={pairs.length || 1} />
              {n}
            </div>
          );
        })}
        <small>Chưa chấm điểm · {pairs.filter((r) => !r.level).length}</small>
      </section>
      <section className="surface">
        {list.map((r) => (
          <article key={r.id}>
            <a href={"?mode=" + r.mode + "&id=" + r.id}>
              {r.names.join(" → ")}
            </a>
            {r.mode === "inspect" && (
              <label>
                {" "}
                <input
                  type="checkbox"
                  checked={selected.includes(r.id)}
                  disabled={selected.length >= 5 && !selected.includes(r.id)}
                  onChange={() => toggle(r.id)}
                />{" "}
                {selected.includes(r.id)
                  ? "Bản " + (selected.indexOf(r.id) + 1)
                  : "Chọn đối chiếu"}
              </label>
            )}
            <p>
              {fmt(r.time * 1000)} · {r.count}{" "}
              {r.mode === "inspect" ? "dấu vết" : "thay đổi"} {r.level || ""}
            </p>
          </article>
        ))}
        {!list.length && <p>Không có hồ sơ phù hợp.</p>}
        <a href="/#history">Tra cứu báo cáo phiên bản cũ</a>
      </section>
    </main>
  );
}
