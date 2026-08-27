from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Extract page text from a requirements PDF.")
    parser.add_argument("pdf", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--dependency-path",
        type=Path,
        help="Optional site-packages directory containing pypdf.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.dependency_path:
        sys.path.insert(0, str(args.dependency_path))

    from pypdf import PdfReader

    pdf_bytes = args.pdf.read_bytes()
    reader = PdfReader(args.pdf)
    sections = []
    for page_number, page in enumerate(reader.pages, start=1):
        page_text = page.extract_text() or ""
        sections.append(f"===== PAGE {page_number} =====\n{page_text.strip()}")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n\n".join(sections) + "\n", encoding="utf-8")

    print(
        json.dumps(
            {
                "pdf": str(args.pdf.resolve()),
                "output": str(args.output.resolve()),
                "pages": len(reader.pages),
                "sha256": hashlib.sha256(pdf_bytes).hexdigest(),
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
