import assert from "node:assert/strict";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { withBrowserSession } from "../../frontend/tools/browser-session.mjs";

const here = fileURLToPath(new URL(".", import.meta.url));
const frontend = fileURLToPath(new URL("../../frontend", import.meta.url));
const output = join(here, "presentation");
await mkdir(output, { recursive: true });
const locked = JSON.parse(await readFile(join(here, "RESULTS_LOCK.json"), "utf8"));

const style = `
*{box-sizing:border-box} body{margin:0;background:#f0f4f5;color:#172a35;font:17px/1.45 "Segoe UI",sans-serif}
h1,h2,h3,p{margin:0} h1{font-size:49px;letter-spacing:-.04em;line-height:1.13}
h2{font-size:28px;line-height:1.15;letter-spacing:-.02em} h3{font-size:18px;margin-bottom:8px}
.kicker{font-weight:650;color:#0d6f67;letter-spacing:.045em;margin-bottom:8px}
.sheet{width:1100px;margin:0 auto;padding:44px;display:grid;gap:25px;background:#f6f8f7}
.paper{background:white;border:1px solid #d7e2e3;border-radius:14px;padding:22px}
header p{margin-top:9px;max-width:900px;color:#345463}
.panels{display:grid;grid-template-columns:1fr 1fr;gap:15px}
.strip{color:#fff;background:#12313e;border-radius:12px;padding:17px 22px}
figure{margin:0} figure img{width:100%;display:block;border:1px solid #d7e2e3;border-radius:8px}
figcaption,.note{color:#38515c;font-size:14px;margin-top:6px}
.bar-row{margin:10px 0 13px}.bar-label{display:flex;justify-content:space-between;gap:12px}
.bar-track{height:11px;background:#e2eceb;border-radius:6px;overflow:hidden;margin-top:4px}
.bar{height:100%;background:#14786f;border-radius:6px}.axis{display:flex;justify-content:space-between;color:#38515c;font-size:13px}
.matrix{width:100%;border-collapse:collapse;text-align:center;margin-top:10px;font-variant-numeric:tabular-nums}
.matrix th,.matrix td{border:1px solid #d7e2e3;padding:7px}.matrix td.diag{background:#b9ded7;font-weight:700}
.figure{width:960px;padding:28px;display:grid;gap:15px}
.section-copy{margin-top:8px}.figure small{font-size:14px}.sheet footer{border-top:1px solid #c5d7d8;padding-top:12px}
@media print{body{background:white}.sheet{width:auto;margin:0;padding:0}.paper,figure,.strip{break-inside:avoid}}
`;

const html = (title, content) => `<!doctype html><html lang="vi"><meta charset="utf-8"><title>${title}</title><style>${style}</style><body>${content}</body></html>`;
const byMethod = (id) => locked.metrics.find(({ method }) => method === id);
const semantic = byMethod("context_logistic");
const rules = byMethod("rule");
const axis = '<div class="axis"><span>0</span><span>0,5</span><span>1</span></div>';
const value = (number) => number.toFixed(3).replace(".", ",");
function bar(label, number) {
  return `<div class="bar-row"><div class="bar-label"><span>${label}</span><strong>${value(number)}</strong></div><div class="bar-track"><div class="bar" style="width:${100 * number}%"></div></div></div>`;
}
function matrix(entry) {
  return `<table class="matrix"><thead><tr><th>Thật ↓ / Dự đoán →</th>${entry.label_order.map((label) => `<th>${label}</th>`).join("")}</tr></thead><tbody>${
    entry.confusion_matrix.map((row, i) => `<tr><th>${entry.label_order[i]}</th>${row.map((n, j) => `<td class="${i === j ? "diag" : ""}">${n}</td>`).join("")}</tr>`).join("")
  }</tbody></table>`;
}
const charts = `<div class="panels"><div class="paper"><h3>Semantic · Macro F1</h3>${bar("Cosine threshold", byMethod("cosine_threshold").macro_f1)}${bar("Logistic có ngữ cảnh", semantic.macro_f1)}${axis}<p class="note">120 mẫu tổng hợp, 40 mẫu mỗi lớp.</p></div><div class="paper"><h3>Risk/Anomaly · F1 lớp tampered</h3>${bar("Weighted rules", rules.f1)}${bar("Isolation Forest", byMethod("anomaly").f1)}${axis}<p class="note">48 mẫu tổng hợp, 24 mẫu mỗi lớp.</p></div></div>`;

async function screen(page, path) {
  await page.screenshot({ path, animations: "disabled" });
  return "data:image/png;base64," + (await readFile(path)).toString("base64");
}

await withBrowserSession(frontend, async (browser, baseUrl) => {
  const page = await browser.newPage({ viewport: { width: 1220, height: 760 }, deviceScaleFactor: 1 });
  await page.goto(baseUrl);
  await page.getByRole("region", { name: "Đối chiếu trực quan" }).locator("img").last().evaluate((image) => image.decode());
  await page.getByRole("region", { name: "Đối chiếu trực quan" }).scrollIntoViewIfNeeded();
  const comparison = await screen(page, join(output, "01-comparison.png"));
  await page.getByRole("region", { name: "Điểm rà soát" }).scrollIntoViewIfNeeded();
  const risk = await screen(page, join(output, "02-risk.png"));
  const report = page.getByRole("region", { name: "Báo cáo pháp chứng" });
  await report.getByText("Xem nội dung báo cáo", { exact: true }).click();
  await report.getByText("Tác động ngữ nghĩa HIGH", { exact: true }).waitFor();
  await report.scrollIntoViewIfNeeded();
  const reportScreen = await screen(page, join(output, "03-report.png"));
  await page.getByRole("combobox", { name: "Bộ mẫu kiểm chứng" }).selectOption("unchanged");
  await report.getByText("Bộ mẫu kiểm chứng · unchanged", { exact: true }).waitFor();
  await report.getByText("Xem nội dung báo cáo", { exact: true }).click();
  await report.scrollIntoViewIfNeeded();
  const unchanged = await screen(page, join(output, "04-unchanged.png"));
  await page.close();

  const print = await browser.newPage({ viewport: { width: 1100, height: 1550 }, deviceScaleFactor: 1 });
  await print.setContent(html("Kết quả thực nghiệm DOCX", `<main class="figure"><h2>Kết quả trên tập test tổng hợp</h2>${charts}</main>`));
  await print.locator(".figure").screenshot({ path: join(output, "figure-results.png") });
  await print.setContent(html("Ma trận nhầm lẫn", `<main class="figure"><h2>Ma trận nhầm lẫn trên template test</h2><div class="panels"><div class="paper"><h3>Semantic logistic · 120 mẫu</h3>${matrix(semantic)}</div><div class="paper"><h3>Weighted risk rules · 48 mẫu</h3>${matrix(rules)}</div></div><p class="note">Hàng là nhãn ground truth. Cột là nhãn dự đoán.</p></main>`));
  await print.locator(".figure").screenshot({ path: join(output, "figure-confusion.png") });
  const poster = html("Poster AI/Data", `<main class="sheet">
    <header><div class="kicker">ĐỒ ÁN TỐT NGHIỆP · AI/DATA</div><h1>Pháp chứng tài liệu DOCX<br>có hỗ trợ AI</h1><p>AI-Assisted Document Forensics and Integrity Verification for Office Documents</p></header>
    <div class="strip">Hai phiên bản DOCX → Sự kiện và bằng chứng → Tác động ngữ nghĩa và điểm rà soát → Báo cáo pháp chứng</div>
    <div class="panels"><section class="paper"><h2>Dữ liệu và phương pháp</h2><p class="section-copy">20 template tiếng Việt và tiếng Anh. 600 cặp Semantic, 240 cặp Anomaly. Chia 12/4/4 template cho train/validation/test.</p></section>
    <section class="paper"><h2>Tách tín hiệu để rà soát</h2><p class="section-copy">MiniLM và logistic dùng câu/đoạn trước–sau. Điểm theo quy tắc hiển thị trọng số đóng góp và ID bằng chứng. SHA-256 định danh byte của phiên bản.</p></section></div>
    <section><h2>Đánh giá trên template held-out</h2>${charts}</section>
    <section><h2>Vùng bằng chứng trên ca thay thời hạn</h2><figure><img src="${comparison}" alt="Giao diện đối chiếu DOCX của ca deadline"><figcaption>Ảnh từ ca kiểm chứng cục bộ. Nhãn tác động HIGH đi kèm thay đổi từ 5 lên 10 ngày làm việc.</figcaption></figure></section>
    <footer><strong>Phạm vi đã đo</strong><p>70 cặp hồi quy và 22 cặp robustness đã xác minh cục bộ. Chưa có metric manual, exact-diff của backend nhóm hoặc IoU.</p></footer></main>`);
  await writeFile(join(output, "poster.html"), poster);
  await print.setContent(poster);
  await print.locator(".sheet").screenshot({ path: join(output, "poster.png") });
  await print.pdf({ path: join(output, "poster-a3.pdf"), format: "A3", scale: 0.90, printBackground: true, margin: { top: "9mm", bottom: "9mm", left: "9mm", right: "9mm" } });

  const frames = [
    [comparison, "01  Đối chiếu hai phiên bản DOCX", "Ca kiểm chứng deadline · từ 5 lên 10 ngày làm việc"],
    [risk, "02  Điểm rà soát có bằng chứng", "Weighted rules truy ngược từng tín hiệu tới ChangeEvent"],
    [reportScreen, "03  Báo cáo pháp chứng", "Có tác động HIGH, SHA-256, bằng chứng và xuất JSON / in PDF"],
    [unchanged, "04  Đối chứng không có thay đổi", "Diễn tập với fixture cục bộ · backend nhóm chưa nghiệm thu"],
  ];
  const video = await print.evaluate(async ({ frames }) => {
    const canvas = document.createElement("canvas");
    canvas.width = 1280;
    canvas.height = 800;
    const ctx = canvas.getContext("2d");
    const images = await Promise.all(frames.map(async ([src]) => {
      const img = new Image();
      img.src = src;
      await img.decode();
      return img;
    }));
    const stream = canvas.captureStream(20);
    const recorder = new MediaRecorder(stream, { mimeType: "video/webm;codecs=vp8", videoBitsPerSecond: 2600000 });
    const chunks = [];
    const completed = new Promise((resolve, reject) => {
      recorder.ondataavailable = ({ data }) => chunks.push(data);
      recorder.onerror = reject;
      recorder.onstop = () => resolve(new Blob(chunks, { type: "video/webm" }));
    });
    function draw(index, progress) {
      const [, title, caption] = frames[index];
      ctx.fillStyle = "#102c36";
      ctx.fillRect(0, 0, 1280, 800);
      ctx.drawImage(images[index], 126, 85, 1028, 640);
      ctx.fillStyle = "#fff";
      ctx.font = "600 32px Segoe UI";
      ctx.fillText(title, 125, 54);
      ctx.font = "19px Segoe UI";
      ctx.fillText(caption, 126, 763);
      ctx.fillStyle = "#3fd1b4";
      ctx.fillRect(0, 795, 1280 * progress, 5);
    }
    draw(0, 0);
    recorder.start(250);
    const steps = frames.length * 80;
    for (let step = 0; step < steps; step++) {
      draw(Math.floor(step / 80), step / steps);
      await new Promise((resolve) => setTimeout(resolve, 50));
    }
    recorder.stop();
    const clip = await completed;
    const bytes = new Uint8Array(await clip.arrayBuffer());
    const probe = document.createElement("video");
    probe.src = URL.createObjectURL(clip);
    probe.muted = true;
    await probe.play();
    const decoded = probe.videoWidth === 1280 && probe.videoHeight === 800;
    probe.pause();
    URL.revokeObjectURL(probe.src);
    stream.getTracks().forEach((track) => track.stop());
    return { bytes: Array.from(bytes), decoded };
  }, { frames });
  assert.ok(video.decoded);
  assert.ok(video.bytes.length > 100_000);
  await writeFile(join(output, "demo-fixture.webm"), Buffer.from(video.bytes));
  await print.close();
});
console.log("Four demo screenshots, two data figures, A3 poster and browser-decoded WebM saved.");
