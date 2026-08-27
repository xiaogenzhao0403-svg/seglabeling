from __future__ import annotations

import os
import unittest

import numpy as np

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from app.canvas_widget import ImageCanvas


class Stage4CanvasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_boundary_and_display_settings_do_not_modify_mask(self) -> None:
        canvas = ImageCanvas()
        image = np.zeros((20, 30, 3), dtype=np.uint8)
        mask = np.zeros((20, 30), dtype=np.uint8)
        mask[5:15, 8:22] = 255
        canvas.set_content(image, mask)
        before = canvas.mask_copy()

        canvas.set_original_visible(False)
        canvas.set_mask_visible(False)
        canvas.set_boundary_visible(True)
        canvas.set_overlay_opacity(72)
        canvas.set_overlay_color((255, 220, 0))

        self.assertGreater(int(np.count_nonzero(canvas._boundary_rgba[:, :, 3])), 0)
        self.assertTrue(np.array_equal(canvas.mask_copy(), before))
        canvas.close()


if __name__ == "__main__":
    unittest.main()
