from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.main_window import MainWindow


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Capture the stage-1 GUI preview.")
    parser.add_argument("sample_dir", type=Path)
    parser.add_argument("output", type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.images_edit.setText(str(args.sample_dir / "images"))
    window.masks_edit.setText(str(args.sample_dir / "predicted_masks"))
    window.output_edit.setText(str(args.sample_dir / "corrected_masks"))
    window.load_project()
    window.show()
    app.processEvents()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    if not window.grab().save(str(args.output), "PNG"):
        raise RuntimeError(f"无法保存界面预览：{args.output}")
    window.close()


if __name__ == "__main__":
    main()
