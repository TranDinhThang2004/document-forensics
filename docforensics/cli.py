from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from zipfile import BadZipFile

from lxml.etree import XMLSyntaxError

from docforensics.exact_diff import compare_docx
from docforensics.fingerprint import fingerprint_docx
from docforensics.parsers.docx_parser import inspect_docx, parse_docx
from docforensics.pdf_adapter import parse_pdf
from docforensics.risk import analyze_report
from docforensics.semantic import compare_text


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="docforensics")
    subparsers = parser.add_subparsers(dest="command", required=True)

    for command, handler, description in (
        ("parse-pdf", parse_pdf, "Extract selectable PDF text by page."),
        (
            "fingerprint-docx",
            fingerprint_docx,
            "Compute document and component hashes.",
        ),
        ("parse-docx", parse_docx, "Parse a .docx file into normalized JSON."),
        ("inspect-docx", inspect_docx, "Inspect DOCX metadata and package parts."),
    ):
        subparser = subparsers.add_parser(command, help=description)
        subparser.set_defaults(handler=handler)
        subparser.add_argument("input", type=Path, help="Path to the input document.")
        subparser.add_argument(
            "--output", "-o", type=Path, help="Optional path to write JSON."
        )

    comparison = subparsers.add_parser(
        "compare-docx", help="Compare two DOCX files and report exact changes."
    )
    comparison.add_argument("original", type=Path)
    comparison.add_argument("modified", type=Path)
    comparison.add_argument(
        "--output", "-o", type=Path, help="Write the report to a file."
    )
    comparison.add_argument(
        "--ignore-metadata",
        action="append",
        default=[],
        metavar="FIELD",
        help="Omit a core metadata field from comparison. Repeat for multiple fields.",
    )
    comparison.add_argument(
        "--format",
        choices=("text", "json"),
        help="Report format. Defaults to text on stdout and JSON for --output.",
    )
    semantic = subparsers.add_parser(
        "semantic-compare",
        help="Compute semantic similarity features for two text fragments.",
    )
    semantic.add_argument("original_text")
    semantic.add_argument("modified_text")
    semantic.add_argument("--original-context", default="")
    semantic.add_argument("--modified-context", default="")
    semantic.add_argument("--output", "-o", type=Path)
    risk = subparsers.add_parser(
        "risk-report",
        help="Score an exact-diff JSON report with transparent features.",
    )
    risk.add_argument("input", type=Path)
    risk.add_argument("--output", "-o", type=Path)
    return parser


def _same_file(input_path: Path, output_path: Path) -> bool:
    return input_path.resolve() == output_path.resolve() or (
        input_path.exists()
        and output_path.exists()
        and input_path.samefile(output_path)
    )


def _text_report(report: dict) -> str:
    lines = [
        f"Original: {report['original']['filename']}",
        f"Modified: {report['modified']['filename']}",
        f"Changes: {report['summary']['total']}",
    ]
    for event in report["changes"]:
        locations = []
        excerpts = []
        for side in ("original", "modified"):
            location = event["location"][side]
            locations.append(location["id"] if location is not None else "-")
            value = event[side]
            if value:
                excerpt = value.get("text") if "text" in value else value.get("target")
                if excerpt is not None:
                    excerpts.append(f"{side}={excerpt!r}")
        details = " ".join(excerpts)
        if not details:
            details = ", ".join(event["evidence"].get("fields", []))
            if "field" in event["evidence"]:
                details = (
                    f"{event['original']['value']!r} -> {event['modified']['value']!r}"
                )
        lines.append(
            f"  {event['type']} [{locations[0]} -> {locations[1]}] {details}".rstrip()
        )
    return "\n".join(lines)


def main() -> None:
    parser = build_arg_parser()
    args = parser.parse_args()

    try:
        comparison = args.command == "compare-docx"
        if args.command == "semantic-compare":
            result = compare_text(
                args.original_text,
                args.modified_text,
                context_original=args.original_context,
                context_modified=args.modified_context,
            )
            payload = json.dumps(result, ensure_ascii=False, indent=2)
            if args.output:
                args.output.parent.mkdir(parents=True, exist_ok=True)
                args.output.write_text(payload + "\n", encoding="utf-8")
            else:
                sys.stdout.buffer.write((payload + "\n").encode("utf-8"))
            return
        if args.command == "risk-report":
            if args.output and _same_file(args.input, args.output):
                parser.error("Input and output must be different files.")
            data = json.loads(args.input.read_text(encoding="utf-8-sig"))
            if not isinstance(data, dict):
                parser.error("Expected an analysis or change report.")
            result = analyze_report(
                data.get("exact_diff", data), semantic_events=data.get("semantic", [])
            )
            payload = json.dumps(result, ensure_ascii=False, indent=2)
            if args.output:
                args.output.parent.mkdir(parents=True, exist_ok=True)
                args.output.write_text(payload + "\n", encoding="utf-8")
            else:
                sys.stdout.buffer.write((payload + "\n").encode("utf-8"))
            return
        inputs = (args.original, args.modified) if comparison else (args.input,)
        if args.output and any(_same_file(path, args.output) for path in inputs):
            parser.error("Input and output must be different files.")
        result = (
            compare_docx(*inputs, ignore_metadata=args.ignore_metadata)
            if comparison
            else args.handler(args.input)
        )
        as_text = comparison and (
            args.format == "text" or (args.format is None and not args.output)
        )
        payload = (
            _text_report(result)
            if as_text
            else json.dumps(result, ensure_ascii=False, indent=2)
        )
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(payload + "\n", encoding="utf-8")
        else:
            sys.stdout.buffer.write((payload + "\n").encode("utf-8"))
    except (
        OSError,
        BadZipFile,
        XMLSyntaxError,
        ValueError,
        KeyError,
        TypeError,
        RuntimeError,
        ImportError,
    ) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
