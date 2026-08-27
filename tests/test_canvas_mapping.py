from __future__ import annotations

import os
import unittest

import numpy as np

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPointF
from PySide6.QtWidgets import QApplication

from app.canvas_widget import ImageCanvas


class CanvasMappingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_fit_and_one_to_one_map_center_to_same_image_pixel(self) -> None:
        canvas = ImageCanvas()
        canvas.resize(600, 450)
        image = np.zeros((50, 100, 3), dtype=np.uint8)
        mask = np.zeros((50, 100), dtype=np.uint8)
        canvas.set_content(image, mask)
        center = QPointF(canvas.width() / 2, canvas.height() / 2)

        self.assertEqual(canvas.map_widget_to_image(center), (50, 25))
        self.assertAlmostEqual(canvas.zoom_percent, 600.0)

        canvas.one_to_one()
        self.assertEqual(canvas.map_widget_to_image(center), (50, 25))
        self.assertAlmostEqual(canvas.zoom_percent, 100.0)

    def test_zoom_keeps_anchor_on_same_image_coordinate(self) -> None:
        canvas = ImageCanvas()
        canvas.resize(600, 450)
        image = np.zeros((100, 200, 3), dtype=np.uint8)
        mask = np.zeros((100, 200), dtype=np.uint8)
        canvas.set_content(image, mask)
        anchor = QPointF(360, 250)
        before = canvas.map_widget_to_image(anchor)

        canvas.zoom_by(1.8, anchor)

        self.assertEqual(canvas.map_widget_to_image(anchor), before)


if __name__ == "__main__":
    unittest.main()
