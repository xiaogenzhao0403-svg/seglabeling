from __future__ import annotations

import argparse
import subprocess
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render every PDF page to PNG.")
    parser.add_argument("pdftoppm", type=Path)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--dpi", type=int, default=144)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    output_prefix = args.output_dir / "page"
    subprocess.run(
        [
            str(args.pdftoppm),
            "-png",
            "-r",
            str(args.dpi),
            str(args.pdf),
            str(output_prefix),
        ],
        check=True,
    )


if __name__ == "__main__":
    main()
