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


class Stage2SourceProtectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_save_refuses_to_overwrite_prediction_mask(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            images = root / "images"
            masks = root / "masks"
            images.mkdir()
            masks.mkdir()
            image_path = images / "sample.png"
            mask_path = masks / "sample.png"
            _write_png(image_path, np.zeros((20, 30, 3), dtype=np.uint8))
            _write_png(mask_path, np.zeros((20, 30), dtype=np.uint8))

            window = MainWindow()
            window.images_edit.setText(str(images))
            window.masks_edit.setText(str(masks))
            window.output_edit.setText(str(masks))
            window.load_project()
            edited = np.full((20, 30), 255, dtype=np.uint8)
            window.canvas.replace_mask(edited)
            window._on_mask_changed()
            errors: list[str] = []
            window._show_error = errors.append

            window.save_current_mask()

            original_prediction = read_image_unicode(mask_path, cv2.IMREAD_UNCHANGED)
            self.assertEqual(int(original_prediction.max()), 0)
            self.assertFalse(window.items[0].is_saved)
            self.assertTrue(errors)
            window.close()


if __name__ == "__main__":
    unittest.main()
