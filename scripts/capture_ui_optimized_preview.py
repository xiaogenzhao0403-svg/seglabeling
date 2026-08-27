from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.canvas_widget import CanvasTool
from app.main_window import MainWindow
from app.theme import configure_application_style


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Capture the optimized GUI.")
    parser.add_argument("sample_dir", type=Path)
    parser.add_argument("output", type=Path)
    return parser.parse_args()


def as_point(position: QPointF) -> QPoint:
    return QPoint(round(position.x()), round(position.y()))


def draw_stroke(
    window: MainWindow,
    start: tuple[int, int],
    end: tuple[int, int],
) -> None:
    start_point = as_point(window.canvas.map_image_to_widget(start))
    end_point = as_point(window.canvas.map_image_to_widget(end))
    QTest.mousePress(window.canvas, Qt.MouseButton.LeftButton, pos=start_point)
    QTest.mouseMove(window.canvas, end_point)
    QTest.mouseRelease(window.canvas, Qt.MouseButton.LeftButton, pos=end_point)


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
    window.show()
    app.processEvents()

    window._select_tool(CanvasTool.ADD)
    window.brush_slider.setValue(24)
    draw_stroke(window, (350, 395), (690, 410))
    window.mask_color_combo.setCurrentIndex(3)
    window.opacity_slider.setValue(58)
    window.show_boundary_checkbox.setChecked(True)
    app.processEvents()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    if not window.grab().save(str(args.output), "PNG"):
        raise RuntimeError(f"无法保存界面预览：{args.output}")
    window.hide()
    window.close()


if __name__ == "__main__":
    main()
