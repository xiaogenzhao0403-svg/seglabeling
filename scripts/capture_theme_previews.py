from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter
from PySide6.QtWidgets import QApplication

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.brush_enhanced_window import MainWindow
from app.theme import configure_application_style
from app.theme_presets import THEME_OPTIONS, apply_application_theme
from core.mask_editor import BrushShape


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Capture workbench theme previews.")
    parser.add_argument("sample_dir", type=Path)
    parser.add_argument("output_dir", type=Path)
    return parser.parse_args()


def prepare_window(sample_dir: Path, theme_key: str) -> MainWindow:
    app = QApplication.instance()
    if app is None:
        raise RuntimeError("QApplication 尚未创建")
    apply_application_theme(app, theme_key)
    window = MainWindow()
    window.resize(1600, 1000)
    window.images_edit.setText(str(sample_dir / "images"))
    window.masks_edit.setText(str(sample_dir / "predicted_masks"))
    window.output_edit.setText(str(sample_dir / "corrected_masks"))
    if not window.load_project():
        raise RuntimeError("示例项目加载失败")
    window.shape_combo.setCurrentIndex(
        window.shape_combo.findData(BrushShape.DIAMOND.value)
    )
    window.stroke_mode_combo.setCurrentIndex(1)
    window.brush_size_preset_combo.setCurrentIndex(3)
    window.show_boundary_checkbox.setChecked(True)
    window.show()
    app.processEvents()
    return window


def save_overview(
    captures: list[tuple[str, str, str, QImage]],
    output_path: Path,
    columns: int,
) -> None:
    cell_width, cell_height = 800, 500
    rows = math.ceil(len(captures) / columns)
    overview = QImage(
        cell_width * columns,
        cell_height * rows,
        QImage.Format.Format_RGB32,
    )
    overview.fill(QColor("#e8edf3"))
    painter = QPainter(overview)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    label_font = QFont("Microsoft YaHei UI", 13)
    label_font.setBold(True)
    painter.setFont(label_font)

    for index, (_key, display_name, accent, source) in enumerate(captures):
        x = index % columns * cell_width
        y = index // columns * cell_height
        scaled = source.scaled(
            cell_width,
            cell_height,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        painter.drawImage(x, y, scaled)
        painter.fillRect(x + 12, y + 12, 164, 34, QColor("#0b111bdd"))
        painter.fillRect(x + 12, y + 12, 6, 34, QColor(accent))
        painter.setPen(QColor("#ffffff"))
        painter.drawText(
            x + 28,
            y + 12,
            140,
            34,
            Qt.AlignmentFlag.AlignVCenter,
            display_name,
        )

    painter.end()
    if not overview.save(str(output_path), "PNG"):
        raise RuntimeError(f"无法保存主题对照预览：{output_path}")


def main() -> None:
    args = parse_args()
    app = QApplication.instance() or QApplication([])
    configure_application_style(app)
    args.output_dir.mkdir(parents=True, exist_ok=True)

    captures: list[tuple[str, str, str, QImage]] = []
    for theme_key, display_name, accent in THEME_OPTIONS:
        window = prepare_window(args.sample_dir, theme_key)
        image = window.grab().toImage()
        output_path = args.output_dir / f"theme_{theme_key}.png"
        if not image.save(str(output_path), "PNG"):
            raise RuntimeError(f"无法保存界面预览：{output_path}")
        captures.append((theme_key, display_name, accent, image))
        window.close()

    dark_captures = [item for item in captures if not item[0].startswith("light_")]
    light_captures = [item for item in captures if item[0].startswith("light_")]
    save_overview(dark_captures, args.output_dir / "dark_theme_overview.png", 2)
    save_overview(light_captures, args.output_dir / "light_theme_overview.png", 3)
    save_overview(captures, args.output_dir / "theme_overview.png", 2)


if __name__ == "__main__":
    main()

