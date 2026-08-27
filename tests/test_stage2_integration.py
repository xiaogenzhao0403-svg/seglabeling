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


class Stage2IntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_edit_cache_and_save_current_mask(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            images = root / "原图"
            masks = root / "预测掩码"
            output = root / "修正掩码"
            images.mkdir()
            masks.mkdir()
            output.mkdir()
            _write_png(images / "田块_1.png", np.zeros((30, 40, 3), dtype=np.uint8))
            _write_png(masks / "田块_1.png", np.zeros((30, 40), dtype=np.uint8))

            window = MainWindow()
            window.images_edit.setText(str(images))
            window.masks_edit.setText(str(masks))
            window.output_edit.setText(str(output))
            window.load_project()

            edited = window.canvas.mask_copy()
            self.assertIsNotNone(edited)
            edited[10:15, 12:18] = 255
            window.canvas.replace_mask(edited)
            window._on_mask_changed()
            window.save_current_mask()

            saved_path = output / "田块_1.png"
            saved = read_image_unicode(saved_path, cv2.IMREAD_UNCHANGED)
            self.assertTrue(window.items[0].is_modified)
            self.assertTrue(window.items[0].is_saved)
            self.assertEqual(saved.ndim, 2)
            self.assertEqual(saved.shape, (30, 40))
            self.assertEqual(set(np.unique(saved).tolist()), {0, 255})
            window.close()


if __name__ == "__main__":
    unittest.main()
