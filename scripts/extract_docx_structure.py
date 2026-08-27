from __future__ import annotations

import argparse
from pathlib import Path

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph


def emit_document(path: Path) -> None:
    document = Document(path)
    print(f"# FILE: {path}")

    for item in document.iter_inner_content():
        if isinstance(item, Paragraph):
            text = item.text.strip()
            if text:
                print(f"[P:{item.style.name}] {text}")
        elif isinstance(item, Table):
            print(f"[TABLE rows={len(item.rows)} cols={len(item.columns)}]")
            for row_index, row in enumerate(item.rows, start=1):
                cells = [" ".join(cell.text.split()) for cell in row.cells]
                print(f"  [R{row_index}] " + " | ".join(cells))

    for section_index, section in enumerate(document.sections, start=1):
        header_text = " ".join(
            paragraph.text.strip()
            for paragraph in section.header.paragraphs
            if paragraph.text.strip()
        )
        footer_text = " ".join(
            paragraph.text.strip()
            for paragraph in section.footer.paragraphs
            if paragraph.text.strip()
        )
        if header_text:
            print(f"[HEADER {section_index}] {header_text}")
        if footer_text:
            print(f"[FOOTER {section_index}] {footer_text}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("docx", type=Path)
    args = parser.parse_args()
    emit_document(args.docx.resolve())


if __name__ == "__main__":
    main()
