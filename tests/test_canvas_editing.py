from __future__ import annotations

import os
import unittest

import numpy as np

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from app.canvas_widget import CanvasTool, ImageCanvas


def _point(position: QPointF) -> QPoint:
    return QPoint(round(position.x()), round(position.y()))


class CanvasEditingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_stroke_after_zoom_and_pan_updates_original_mask_coordinates(self) -> None:
        canvas = ImageCanvas()
        canvas.resize(600, 450)
        canvas.show()
        image = np.zeros((100, 200, 3), dtype=np.uint8)
        mask = np.zeros((100, 200), dtype=np.uint8)
        canvas.set_content(image, mask)
        canvas.set_tool(CanvasTool.ADD)
        canvas.set_brush_size(5)

        canvas.zoom_by(1.8, QPointF(300, 225))
        QTest.mousePress(
            canvas,
            Qt.MouseButton.MiddleButton,
            pos=QPoint(300, 225),
        )
        QTest.mouseMove(canvas, QPoint(345, 255))
        QTest.mouseRelease(
            canvas,
            Qt.MouseButton.MiddleButton,
            pos=QPoint(345, 255),
        )

        start = _point(canvas.map_image_to_widget((25, 50)))
        end = _point(canvas.map_image_to_widget((175, 50)))
        QTest.mousePress(canvas, Qt.MouseButton.LeftButton, pos=start)
        QTest.mouseMove(canvas, end)
        QTest.mouseRelease(canvas, Qt.MouseButton.LeftButton, pos=end)

        edited = canvas.mask_copy()
        self.assertIsNotNone(edited)
        self.assertTrue(np.all(edited[50, 25:176] == 255))
        self.assertEqual(set(np.unique(edited).tolist()), {0, 255})
        canvas.close()


if __name__ == "__main__":
    unittest.main()
