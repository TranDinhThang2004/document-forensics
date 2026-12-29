"""Generate a known second-page change for the visual fixture workbench."""

import argparse
import logging
from pathlib import Path

from .dataset_io import new_output
from .docx_io import open_docx, write_docx
from .generator import EditSpec, Operation, generate_pair

REFERENCE_BEFORE = "AR-15"
REFERENCE_AFTER = "AR-51"


def build_multipage_fixture(source: Path, output: Path) -> Path:
    """Add a shared second page, then author and verify a small text change on it."""
    document = open_docx(source)
    document.add_page_break()
    document.add_heading("Phụ lục theo dõi hiệu chuẩn", level=1)
    document.add_paragraph(
        f"Biên bản kiểm tra bổ sung có mã {REFERENCE_BEFORE}. "
        "Tổ tiếp nhận đối chiếu mã này trước khi đóng hồ sơ."
    )
    document.add_paragraph(
        "Nhật ký hiệu chuẩn ghi kết quả thử lại sau khi thiết bị được bàn giao."
    )
    with new_output(output) as stage:
        prepared = stage / "prepared.docx"
        write_docx(document, prepared)
        generate_pair(
            prepared,
            stage / "pair",
            EditSpec(Operation.REPLACEMENT, REFERENCE_BEFORE, REFERENCE_AFTER),
            template_id="week05-acceptance-appendix-vi",
            source_id="original_synthetic_week05",
            seed=27,
        )
        prepared.unlink()
    return output / "pair" / "ground_truth.json"


def main() -> int:
    """Create the local fixture pair used by the visual renderer QA."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(build_multipage_fixture(args.source, args.output))
    except (OSError, ValueError) as exc:
        logging.error("%s", exc)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
