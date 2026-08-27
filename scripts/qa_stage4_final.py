from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from core.batch_exporter import export_all_masks
from core.image_loader import load_image_mask_item
from core.mask_history import MaskHistory
from core.mask_matcher import match_image_mask_items
from core.mask_postprocess import fill_small_holes, remove_small_components
from core.project_state import ProjectState, load_project_state, save_project_state
from utils.image_utils import read_image_unicode


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run final real-data QA.")
    parser.add_argument("sample_dir", type=Path)
    parser.add_argument("artifact_dir", type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    output_dir = args.artifact_dir / "final_qa_output"
    output_dir.mkdir(parents=True, exist_ok=True)
    items = match_image_mask_items(
        args.sample_dir / "images",
        args.sample_dir / "predicted_masks",
        output_dir=output_dir,
    )
    loaded = load_image_mask_item(items[1])
    edited = loaded.mask.copy()
    edited[360:440, 330:700] = 255
    edited[390:400, 500:510] = 0
    edited = fill_small_holes(edited, 200)
    edited = remove_small_components(edited, 20)

    history = MaskHistory(loaded.mask)
    history.push(edited)
    undo_ok = np.array_equal(history.undo(), loaded.mask)
    redo_ok = np.array_equal(history.redo(), edited)

    summary = export_all_masks(
        items,
        {items[1].image_path: edited},
        output_dir,
    )
    validations: list[dict[str, object]] = []
    for item in items:
        path = output_dir / f"{item.file_stem}.png"
        mask = read_image_unicode(path)
        validations.append(
            {
                "file": path.name,
                "shape": list(mask.shape),
                "dtype": str(mask.dtype),
                "values": np.unique(mask).tolist(),
                "foreground": int(np.count_nonzero(mask)),
            }
        )

    project_path = args.artifact_dir / "sample_mask_project.json"
    state = ProjectState(
        images_dir=str(args.sample_dir / "images"),
        masks_dir=str(args.sample_dir / "predicted_masks"),
        output_dir=str(output_dir),
        current_index=1,
        saved_images=[item.image_path.name for item in items],
        modified_images=[items[1].image_path.name],
        mask_color=(255, 220, 0),
        mask_opacity=58,
        brush_size=24,
        auto_save=True,
    )
    save_project_state(project_path, state)
    restored = load_project_state(project_path)

    print(
        json.dumps(
            {
                "total": summary.total,
                "success": summary.success,
                "failed": summary.failed,
                "skipped": summary.skipped,
                "history_undo": undo_ok,
                "history_redo": redo_ok,
                "project_round_trip": restored == state,
                "outputs": validations,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
