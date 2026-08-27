from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.brush_enhanced_window import MainWindow
from app.theme import configure_application_style
from core.mask_editor import BrushShape


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Capture enhanced brush options.")
    parser.add_argument("sample_dir", type=Path)
    parser.add_argument("output", type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    app = QApplication.instance() or QApplication([])
    configure_application_style(app)
    window = MainWindow()
    window.resize(1600, 1000)
    window.images_edit.setText(str(args.sample_dir / "images"))
    window.masks_edit.setText(str(args.sample_dir / "predicted_masks"))
    window.output_edit.setText(str(args.sample_dir / "corrected_masks"))
    if not window.load_project():
        raise RuntimeError("示例项目加载失败")
    shape_index = window.shape_combo.findData(BrushShape.DIAMOND.value)
    window.shape_combo.setCurrentIndex(shape_index)
    window.stroke_mode_combo.setCurrentIndex(1)
    window.brush_size_preset_combo.setCurrentIndex(3)
    window.show_boundary_checkbox.setChecked(True)
    window.show()
    app.processEvents()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    if not window.grab().save(str(args.output), "PNG"):
        raise RuntimeError(f"无法保存界面预览：{args.output}")
    window.hide()
    window.close()


if __name__ == "__main__":
    main()
