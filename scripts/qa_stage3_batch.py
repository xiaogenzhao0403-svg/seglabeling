from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from core.batch_exporter import export_all_masks
from core.image_loader import load_image_mask_item
from core.mask_matcher import match_image_mask_items
from utils.image_utils import read_image_unicode


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run stage-3 batch export QA.")
    parser.add_argument("sample_dir", type=Path)
    parser.add_argument("output_dir", type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    items = match_image_mask_items(
        args.sample_dir / "images",
        args.sample_dir / "predicted_masks",
        output_dir=args.output_dir,
    )

    loaded_second = load_image_mask_item(items[1])
    edited_second = loaded_second.mask.copy()
    cv2.rectangle(edited_second, (370, 370), (680, 430), 255, -1)
    items[1].image_size = loaded_second.image_size
    items[1].mask_size = loaded_second.mask_size
    items[1].is_modified = True

    summary = export_all_masks(
        items,
        {items[1].image_path: edited_second},
        args.output_dir,
    )

    outputs = []
    for item in items:
        output_path = args.output_dir / f"{item.file_stem}.png"
        mask = read_image_unicode(output_path, cv2.IMREAD_UNCHANGED)
        outputs.append(
            {
                "name": output_path.name,
                "shape": list(mask.shape),
                "dtype": str(mask.dtype),
                "values": np.unique(mask).tolist(),
                "foreground": int(np.count_nonzero(mask)),
            }
        )

    result = {
        "total": summary.total,
        "success": summary.success,
        "failed": summary.failed,
        "skipped": summary.skipped,
        "outputs": outputs,
    }
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
