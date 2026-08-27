from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from app.main_window import MainWindow
from utils.image_utils import read_image_unicode


def _write_png(path: Path, image: np.ndarray) -> None:
    ok, encoded = cv2.imencode(".png", image)
    if not ok:
        raise AssertionError("测试图像编码失败")
    path.write_bytes(encoded.tobytes())


class Stage3MainWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_auto_save_before_switch_updates_status_and_output(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            images = root / "images"
            masks = root / "masks"
            output = root / "output"
            images.mkdir()
            masks.mkdir()
            output.mkdir()
            for index in (1, 2):
                _write_png(
                    images / f"image_{index}.png",
                    np.zeros((24, 32, 3), dtype=np.uint8),
                )
                _write_png(
                    masks / f"image_{index}.png",
                    np.zeros((24, 32), dtype=np.uint8),
                )

            window = MainWindow()
            window.images_edit.setText(str(images))
            window.masks_edit.setText(str(masks))
            window.output_edit.setText(str(output))
            window.load_project()
            edited = window.canvas.mask_copy()
            self.assertIsNotNone(edited)
            edited[4:9, 6:12] = 255
            window.canvas.replace_mask(edited)
            window._on_mask_changed()
            window.auto_save_checkbox.setChecked(True)

            window._switch_to_index(1)

            saved = read_image_unicode(output / "image_1.png", cv2.IMREAD_UNCHANGED)
            self.assertEqual(window.current_index, 1)
            self.assertTrue(window.items[0].is_saved)
            self.assertEqual(int(saved[5, 7]), 255)
            self.assertIn("已完成：1", window.file_list.progress_label.text())
            window.close()


if __name__ == "__main__":
    unittest.main()
