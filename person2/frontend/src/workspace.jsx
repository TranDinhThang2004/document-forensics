import React, { useEffect, useRef, useState } from "react";
import { analyzePair, checkDocument, checkDocx, fetchFixtureIndex, findUploadedFixture, loadFixture, parseAnalysis } from "./analysis.js";
import { AnalysisResult } from "./results.jsx";
import { Inspect, Cases, Evidence } from "./inspection.jsx";

const ENDPOINT = import.meta.env.VITE_ANALYZE_URL?.trim();
const INDEX_URL = new URL(`${import.meta.env.BASE_URL}fixtures/week05/index.json`, window.location.origin);

function FilePicker({ side, label, value, disabled, onChange }) {
  const [dragging, setDragging] = useState(false);
  return (
    <label
      className={`file-picker ${dragging ? "file-picker--active" : ""}`}
      onDragOver={(event) => { event.preventDefault(); if (!disabled) setDragging(true); }}
      onDragLeave={() => setDragging(false)}
      onDrop={(event) => {
        event.preventDefault();
        setDragging(false);
        if (!disabled && event.dataTransfer.files[0]) onChange(side, event.dataTransfer.files[0]);
      }}
    >
      <span className="file-glyph" aria-hidden="true">▤</span>
      <span className="file-copy">
        <strong>{label}</strong>
        <small title={value?.name}>{value?.name ?? "Chọn hoặc kéo thả tệp"}</small>
      </span>
      <span className="file-action" aria-hidden="true">{value ? "Đổi tệp" : "Chọn tệp"}</span>
      <input
        type="file"
        accept={ENDPOINT ? ".docx,.xlsx,.pptx,.pdf" : ".docx"}
        name={side}
        aria-label={`Chọn ${label}`}
        disabled={disabled}
        onChange={(event) => {
          if (event.target.files[0]) onChange(side, event.target.files[0]);
          event.target.value = "";
        }}
      />
    </label>
  );
}

function Header({ endpoint }) {
  const mode = new URLSearchParams(location.search).get("mode");
  return (
    <header className="app-header">
      <div className="header-inner">
        <div className="brand">
          <span className="brand-icon" aria-hidden="true"><i /><i /><i /></span>
          <span>Document Forensics</span>
        </div>
        <nav aria-label="Điều hướng workspace">
          <a aria-current={!mode || mode==="compare" ? "page" : undefined} href={endpoint ? "/app/" : "#comparison"}>So sánh</a>
          {endpoint ? <><a aria-current={mode==="inspect"?"page":undefined} href="?mode=inspect">Giám định một tệp</a><a aria-current={mode==="cases"?"page":undefined} href="?mode=cases">Lịch sử</a></> : <><a href="#events">Thay đổi</a><a href="#report">Báo cáo</a></>}
        </nav>
        <span className={`api-status ${endpoint ? "api-status--configured" : ""}`}>
          <i aria-hidden="true" /> {endpoint ? "Analyze API đã cấu hình" : "Chưa cấu hình Analyze API"}
        </span>
      </div>
    </header>
  );
}

export function App() {
  const params = new URLSearchParams(location.search);
  const mode = params.get("mode");
  if (ENDPOINT && ["inspect","cases"].includes(mode)) return <><Header endpoint={ENDPOINT}/>{mode==="inspect" ? <Inspect id={params.get("id")}/> : <Cases/>}</>;
  return <Compare/>;
}

function Compare() {
  const [fixtures, setFixtures] = useState([]);
  const [files, setFiles] = useState({ original: null, modified: null });
  const [selectedFixture, setSelectedFixture] = useState("");
  const [result, setResult] = useState(null);
  const [phase, setPhase] = useState("loading-fixture");
  const [error, setError] = useState("");
  const [fileError, setFileError] = useState("");
  const request = useRef(null);

  function begin(nextPhase) {
    request.current?.abort();
    const controller = new AbortController();
    request.current = controller;
    setPhase(nextPhase);
    setError("");
    setResult(null);
    return controller;
  }

  function settle(controller, data, failure) {
    if (controller.signal.aborted) return;
    if (failure) {
      setError(failure.message);
      setPhase("error");
    } else {
      if (ENDPOINT && data.source === "exact_diff") {
        history.replaceState(null, "", "?id=" + encodeURIComponent(data.analysis_id));
      }
      setResult(data);
      setPhase("ready");
    }
  }

  useEffect(() => {
    const controller = begin("loading-fixture");
    async function loadInitialFixture() {
      try {
        const id = new URLSearchParams(location.search).get("id");
        if (ENDPOINT && id) {
          if (!/^[a-f0-9-]{36}$/.test(id)) throw new Error("Mã báo cáo không hợp lệ.");
          const response = await fetch(ENDPOINT + "/" + id, { signal: controller.signal });
          if (!response.ok) throw new Error("Không tìm thấy báo cáo đã lưu.");
          settle(controller, parseAnalysis(await response.json(), "exact_diff", response.url));
          return;
        }
        if (ENDPOINT) {
          setPhase("empty");
          return;
        }
        const index = await fetchFixtureIndex(INDEX_URL, controller.signal);
        if (controller.signal.aborted) return;
        setFixtures(index);
        if (!index.length) {
          setPhase("empty");
          return;
        }
        setSelectedFixture(index[0].id);
        const data = await loadFixture(index[0].url, controller.signal);
        settle(controller, data);
      } catch (failure) {
        settle(controller, null, failure);
      }
    }
    loadInitialFixture();
    return () => request.current?.abort();
  }, []);

  async function chooseFixture(id) {
    setSelectedFixture(id);
    if (!id) {
      begin("empty");
      return;
    }
    const fixture = fixtures.find((item) => item.id === id);
    if (!fixture) return;
    const controller = begin("loading-fixture");
    try {
      settle(controller, await loadFixture(fixture.url, controller.signal));
    } catch (failure) {
      settle(controller, null, failure);
    }
  }

  function chooseFile(side, file) {
    const problem = ENDPOINT ? checkDocument(file) : checkDocx(file);
    setFileError(problem ? `${side === "original" ? "Bản gốc" : "Bản chỉnh sửa"}. ${problem}` : "");
    setFiles((previous) => ({ ...previous, [side]: problem ? null : file }));
  }

  async function submit(event) {
    event.preventDefault();
    if ((!ENDPOINT && !fixtures.length) || !files.original || !files.modified) return;
    setSelectedFixture("");
    setFileError("");
    const controller = begin(ENDPOINT ? "analyzing" : "matching-fixture");
    try {
      if (ENDPOINT) {
        settle(controller, await analyzePair(ENDPOINT, files, controller.signal));
      } else {
        const match = await findUploadedFixture(fixtures, files, controller.signal);
        if (!controller.signal.aborted) setSelectedFixture(match.id);
        settle(controller, match.result);
      }
    } catch (failure) {
      settle(controller, null, failure);
    }
  }

  const busy = phase === "analyzing" || phase === "matching-fixture";
  return (
    <>
      <Header endpoint={ENDPOINT} />
      <main className="workspace" id="comparison">
        <div className="intro">
          <div>
            <h1>So sánh tài liệu</h1>
            <p>{ENDPOINT ? "Chọn hai tệp cùng định dạng DOCX, XLSX, PPTX hoặc PDF. Tối đa 20 MiB mỗi tệp." : "Đối chiếu hai phiên bản DOCX mẫu."}</p>
          </div>
          {!ENDPOINT && <label className="fixture-choice">
            <span>Bộ mẫu kiểm chứng</span>
            <select value={selectedFixture} onChange={(event) => chooseFixture(event.target.value)}>
              <option value="">Chọn một cặp DOCX</option>
              {fixtures.map((fixture) => <option key={fixture.id} value={fixture.id}>{fixture.name}</option>)}
            </select>
          </label>}
        </div>

        <form className="upload-panel surface" onSubmit={submit}>
          <FilePicker side="original" label="Bản gốc" value={files.original} disabled={busy} onChange={chooseFile} />
          <FilePicker side="modified" label="Bản chỉnh sửa" value={files.modified} disabled={busy} onChange={chooseFile} />
          <button className="primary-button" type="submit" disabled={busy || (!ENDPOINT && !fixtures.length) || !files.original || !files.modified}>
            {ENDPOINT ? "Phân tích tài liệu" : "Mở kết quả mẫu"} <span aria-hidden="true">→</span>
          </button>
          {fileError && <p className="form-message form-message--error" role="alert">{fileError}</p>}
          {!ENDPOINT && <p className="form-message">Chế độ kiểm chứng đối chiếu SHA-256 với bộ mẫu có sẵn. Để phân tích DOCX mới, kết nối Analyze API.</p>}
        </form>

        {phase === "ready" && result.source === "exact_diff" && (
          <p><a href={`/analyze/${encodeURIComponent(result.analysis_id)}/view`}>Xem bằng chứng và báo cáo chi tiết</a>
            {" · "}<a href={`/api/analyze/${encodeURIComponent(result.analysis_id)}`} download>Tải JSON tích hợp</a></p>
        )}
        {phase === "ready" && result.source === "exact_diff" && <Evidence key={result.analysis_id} id={result.analysis_id}/>}
        {phase === "ready" && result.warnings?.length > 0 && <section className="surface">
          <strong>Phạm vi đối chiếu {result.format}</strong>
          {Object.values(result.documents).map((doc,i) => <p key={i}>{doc.name} · {Object.entries(doc.summary || {}).map(([k,v]) => k + " " + v).join(" · ")}{doc.ocr_pages?.length > 0 && " · OCR " + doc.ocr_pages.join(", ")}</p>)}
          {result.warnings.map(w => <p key={w}>{w}</p>)}
        </section>}
        {phase === "ready" && <AnalysisResult key={result.analysis_id + result.source} result={result} />}
        {(phase === "loading-fixture" || busy) && (
          <section className="surface result-state" id="events" role="status">
            <span className="spinner" aria-hidden="true" />
            <h2>{phase === "analyzing" ? "Đang chờ kết quả phân tích" : "Đang mở bộ mẫu"}</h2>
          </section>
        )}
        {phase === "error" && (
          <section className="surface result-state result-state--error" id="events" role="alert">
            <h2>Không thể mở kết quả</h2>
            <p>{error}</p>
            {selectedFixture && (
              <button className="secondary-button" onClick={() => chooseFixture(selectedFixture)}>Tải lại bộ mẫu</button>
            )}
          </section>
        )}
        {phase === "empty" && (
          <section className="surface result-state" id="events">
            <h2>Chưa có kết quả đối chiếu</h2>
            <p>{ENDPOINT ? "Chọn bản gốc và bản chỉnh sửa rồi nhấn Phân tích tài liệu." : "Chọn một bộ mẫu hoặc tải lên hai phiên bản đã có."}</p>
          </section>
        )}
      </main>
    </>
  );
}
