from __future__ import annotations

import argparse
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create readable PDF-page contact sheets.")
    parser.add_argument("pages_dir", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--pages-per-sheet", type=int, default=4)
    parser.add_argument("--thumb-width", type=int, default=900)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    page_paths = sorted(args.pages_dir.glob("page-*.png"))
    if not page_paths:
        raise FileNotFoundError(f"No rendered pages found in {args.pages_dir}")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    font = ImageFont.load_default()
    margin = 24
    label_height = 30
    columns = 2
    rows = math.ceil(args.pages_per_sheet / columns)

    for sheet_index in range(0, len(page_paths), args.pages_per_sheet):
        batch = page_paths[sheet_index : sheet_index + args.pages_per_sheet]
        thumbnails: list[tuple[Path, Image.Image]] = []
        max_height = 0
        for page_path in batch:
            with Image.open(page_path) as image:
                rgb = image.convert("RGB")
            height = round(rgb.height * args.thumb_width / rgb.width)
            thumbnail = rgb.resize((args.thumb_width, height), Image.Resampling.LANCZOS)
            thumbnails.append((page_path, thumbnail))
            max_height = max(max_height, height)

        sheet_width = columns * args.thumb_width + (columns + 1) * margin
        sheet_height = rows * (max_height + label_height) + (rows + 1) * margin
        sheet = Image.new("RGB", (sheet_width, sheet_height), "white")
        draw = ImageDraw.Draw(sheet)

        for item_index, (page_path, thumbnail) in enumerate(thumbnails):
            row, column = divmod(item_index, columns)
            x = margin + column * (args.thumb_width + margin)
            y = margin + row * (max_height + label_height + margin)
            draw.text((x, y), page_path.stem, fill="black", font=font)
            sheet.paste(thumbnail, (x, y + label_height))

        first_page = sheet_index + 1
        last_page = sheet_index + len(batch)
        output_path = args.output_dir / f"contact_{first_page:02d}_{last_page:02d}.jpg"
        sheet.save(output_path, quality=88, optimize=True)


if __name__ == "__main__":
    main()
