"""Reproducible synthetic DOCX checks and a separate Vietnamese semantic fixture."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from docx import Document

from docforensics.analysis import semantic_changes
from docforensics.exact_diff import compare_documents
from docforensics.parsers.docx_parser import parse_docx
from docforensics.risk import analyze_report


def metrics(expected, predicted, labels):
    rows = {}
    for label in labels:
        hits = sum(a == b == label for a, b in zip(expected, predicted, strict=True))
        precision = hits / max(1, predicted.count(label))
        recall = hits / max(1, expected.count(label))
        rows[label] = {
            "support": expected.count(label),
            "precision": precision,
            "recall": recall,
            "f1": 2 * hits / max(1, predicted.count(label) + expected.count(label)),
        }
    return {
        "per_class": rows,
        "macro_f1": sum(row["f1"] for row in rows.values()) / len(rows),
    }


def document(path, template, edit):
    doc = Document()
    doc.add_heading(template, 1)
    if edit != "deletion":
        run = doc.add_paragraph(
            "Mã hồ sơ " + ("XYZ" if edit == "replacement" else "ABC")
        ).runs[0]
        if edit == "bold":
            run.bold = True
    if edit == "insertion":
        doc.add_paragraph("Yêu cầu đối chiếu phụ lục.")
    doc.add_table(rows=1, cols=1).cell(0, 0).text = "456" if edit == "cell" else "123"
    doc.save(path)
    return parse_docx(path)


def benchmark(folder):
    changes = {
        "same": "none",
        "insertion": "text.insertion",
        "deletion": "text.deletion",
        "replacement": "text.replacement",
        "bold": "format.run.modified",
        "cell": "table.cell.modified",
    }
    records = []
    for template in (
        "Hợp đồng",
        "Biên bản",
        "Thông báo",
        "Quyết định",
        "Đơn hàng",
        "Báo giá",
        "Phiếu thu",
        "Hóa đơn",
        "Đề nghị",
        "Cam kết",
    ):
        original = document(folder / "original.docx", template, "same")
        for edit, expected in changes.items():
            after = document(folder / "modified.docx", template, edit)
            result = compare_documents(original, after)
            events = [
                item["type"]
                for item in result["changes"]
                if not item["type"].startswith("package.")
            ]
            records.append(
                {
                    "title": template,
                    "expected": expected,
                    "predicted": "+".join(events) or "none",
                    "rule_score_without_semantics": analyze_report(result)["score"],
                }
            )
    return {
        "cases": records,
        **metrics(
            [r["expected"] for r in records],
            [r["predicted"] for r in records],
            list(changes.values()),
        ),
    }


def semantic_fixture():
    # Labels are illustrative review judgments, fixed before inference.
    pairs = [
        ("Hồ sơ đã được duyệt.", "Hồ sơ đã được duyệt!", "LOW"),
        ("Bên A giao hàng.", "BÊN A GIAO HÀNG.", "LOW"),
        ("Trân trọng cảm ơn.", "Xin trân trọng cảm ơn.", "LOW"),
        ("Gửi hồ sơ qua email.", "Gửi hồ sơ qua bưu điện.", "MEDIUM"),
        ("Cuộc họp tại tầng trệt.", "Cuộc họp tại phòng khách.", "MEDIUM"),
        ("Thông báo cho phòng kế toán.", "Thông báo cho phòng nhân sự.", "MEDIUM"),
        ("Phí dịch vụ là 500 đồng.", "Phí dịch vụ là 900 đồng.", "HIGH"),
        ("Bên mua được hoàn tiền.", "Bên mua không được hoàn tiền.", "HIGH"),
        (
            "Nhà cung cấp chịu chi phí vận chuyển.",
            "Khách hàng chịu chi phí vận chuyển.",
            "HIGH",
        ),
    ]
    events = [
        {
            "type": "table.cell.modified",
            "id": str(i),
            "location": {"original": None, "modified": None},
            "original": {"text": a},
            "modified": {"text": b},
        }
        for i, (a, b, _) in enumerate(pairs)
    ]
    results = semantic_changes([{"body": {"paragraphs": []}}] * 2, events)
    predicted = [row["semantic_impact"] for row in results]
    return {
        "backend": results[0]["backend"],
        "examples": pairs,
        "predicted": predicted,
        **metrics([item[2] for item in pairs], predicted, ["LOW", "MEDIUM", "HIGH"]),
    }


if __name__ == "__main__":
    start = perf_counter()
    with TemporaryDirectory() as directory:
        results = {
            "exact_synthetic": benchmark(Path(directory)),
            "semantic_examples": semantic_fixture(),
        }
    results["seconds"] = perf_counter() - start
    output = Path("outputs/evaluation.json")
    output.parent.mkdir(exist_ok=True)
    output.write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(
        output,
        results["exact_synthetic"]["macro_f1"],
        results["semantic_examples"]["macro_f1"],
    )
