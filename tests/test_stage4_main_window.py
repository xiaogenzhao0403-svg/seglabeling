from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from app.main_window import MainWindow


def _write_png(path: Path, image: np.ndarray) -> None:
    ok, encoded = cv2.imencode(".png", image)
    if not ok:
        raise AssertionError("测试图像编码失败")
    path.write_bytes(encoded.tobytes())


class Stage4MainWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_operation_undo_redo_and_statistics(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            images = root / "images"
            masks = root / "masks"
            output = root / "output"
            images.mkdir()
            masks.mkdir()
            output.mkdir()
            _write_png(images / "sample.png", np.zeros((20, 30, 3), dtype=np.uint8))
            _write_png(masks / "sample.png", np.zeros((20, 30), dtype=np.uint8))

            window = MainWindow()
            window.images_edit.setText(str(images))
            window.masks_edit.setText(str(masks))
            window.output_edit.setText(str(output))
            self.assertTrue(window.load_project())

            def add_region(mask: np.ndarray) -> np.ndarray:
                mask[5:10, 7:13] = 255
                return mask

            self.assertTrue(window._apply_mask_operation("测试编辑", add_region))
            self.assertTrue(window.undo_action.isEnabled())
            window.undo_mask()
            self.assertEqual(int(np.count_nonzero(window.canvas.mask_copy())), 0)
            self.assertTrue(window.redo_action.isEnabled())
            window.redo_mask()
            self.assertEqual(int(np.count_nonzero(window.canvas.mask_copy())), 30)
            self.assertIn("30", window.foreground_label.text())
            window.close()

    def test_project_file_restores_saved_mask_and_settings(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            images = root / "原图"
            masks = root / "预测"
            output = root / "修正"
            images.mkdir()
            masks.mkdir()
            output.mkdir()
            _write_png(images / "田块.png", np.zeros((20, 30, 3), dtype=np.uint8))
            _write_png(masks / "田块.png", np.zeros((20, 30), dtype=np.uint8))
            project_path = root / "项目.json"

            window = MainWindow()
            window.images_edit.setText(str(images))
            window.masks_edit.setText(str(masks))
            window.output_edit.setText(str(output))
            self.assertTrue(window.load_project())
            edited = window.canvas.mask_copy()
            edited[4:9, 6:12] = 255
            window.canvas.replace_mask(edited)
            window._on_mask_changed()
            self.assertTrue(window.save_current_mask())
            window.mask_color_combo.setCurrentIndex(3)
            window.opacity_slider.setValue(58)
            window.brush_slider.setValue(24)
            window.auto_save_checkbox.setChecked(True)
            window._project_path = project_path
            self.assertTrue(window.save_project_file())
            window.close()

            restored = MainWindow()
            with patch(
                "app.main_window.QFileDialog.getOpenFileName",
                return_value=(str(project_path), "掩码项目 (*.json)"),
            ):
                self.assertTrue(restored.open_project_file())
            loaded_mask = restored.canvas.mask_copy()
            self.assertEqual(int(loaded_mask[5, 7]), 255)
            self.assertEqual(restored.opacity_slider.value(), 58)
            self.assertEqual(restored.brush_slider.value(), 24)
            self.assertTrue(restored.auto_save_checkbox.isChecked())
            self.assertEqual(restored._selected_mask_color(), (255, 220, 0))
            restored.close()


if __name__ == "__main__":
    unittest.main()
