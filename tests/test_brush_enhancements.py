from __future__ import annotations

import os
import unittest

import numpy as np

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from app.brush_enhanced_window import MainWindow
from app.canvas_widget import BrushStrokeMode, CanvasTool, ImageCanvas
from core.mask_editor import BrushShape, apply_brush_segment


class BrushShapeTests(unittest.TestCase):
    def test_new_brush_tips_are_continuous_and_binary(self) -> None:
        for shape in (
            BrushShape.DIAMOND,
            BrushShape.HORIZONTAL,
            BrushShape.VERTICAL,
        ):
            with self.subTest(shape=shape):
                mask = np.zeros((80, 120), dtype=np.uint8)
                result = apply_brush_segment(
                    mask,
                    (10, 15),
                    (105, 65),
                    brush_size=12,
                    shape=shape,
                    value=255,
                )
                self.assertTrue(result.changed)
                self.assertEqual(set(np.unique(mask).tolist()), {0, 255})
                for x in range(10, 106):
                    y = round(15 + (65 - 15) * (x - 10) / (105 - 10))
                    self.assertEqual(int(mask[y, x]), 255)


class StraightStrokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_straight_mode_emits_one_change_and_escape_cancels_preview(self) -> None:
        canvas = ImageCanvas()
        canvas.resize(400, 300)
        canvas.show()
        canvas.set_content(
            np.zeros((100, 160, 3), dtype=np.uint8),
            np.zeros((100, 160), dtype=np.uint8),
        )
        canvas.set_tool(CanvasTool.ADD)
        canvas.set_brush_size(7)
        canvas.set_brush_stroke_mode(BrushStrokeMode.LINE)
        change_count = 0

        def count_change() -> None:
            nonlocal change_count
            change_count += 1

        canvas.maskChanged.connect(count_change)
        start = canvas.map_image_to_widget((20, 30)).toPoint()
        end = canvas.map_image_to_widget((130, 70)).toPoint()
        QTest.mousePress(canvas, Qt.MouseButton.LeftButton, pos=start)
        QTest.mouseMove(canvas, end)
        QTest.mouseRelease(canvas, Qt.MouseButton.LeftButton, pos=end)

        committed = canvas.mask_copy()
        self.assertEqual(change_count, 1)
        self.assertGreater(int(np.count_nonzero(committed)), 0)
        self.assertEqual(set(np.unique(committed).tolist()), {0, 255})

        before_cancel = committed.copy()
        QTest.mousePress(canvas, Qt.MouseButton.LeftButton, pos=QPoint(60, 80))
        QTest.mouseMove(canvas, QPoint(280, 200))
        canvas.keyPressEvent(
            QKeyEvent(
                QKeyEvent.Type.KeyPress,
                Qt.Key.Key_Escape,
                Qt.KeyboardModifier.NoModifier,
            )
        )
        self.assertTrue(np.array_equal(canvas.mask_copy(), before_cancel))
        self.assertEqual(change_count, 1)
        canvas.close()

    def test_enhanced_window_exposes_shapes_modes_and_size_presets(self) -> None:
        window = MainWindow()
        shape_values = {
            window.shape_combo.itemData(index)
            for index in range(window.shape_combo.count())
        }
        self.assertTrue(
            {
                BrushShape.DIAMOND.value,
                BrushShape.HORIZONTAL.value,
                BrushShape.VERTICAL.value,
            }.issubset(shape_values)
        )
        window.stroke_mode_combo.setCurrentIndex(1)
        self.assertEqual(window.canvas._brush_stroke_mode, BrushStrokeMode.LINE)
        window.brush_size_preset_combo.setCurrentIndex(4)
        self.assertEqual(window.brush_slider.value(), 80)
        window.close()


if __name__ == "__main__":
    unittest.main()
