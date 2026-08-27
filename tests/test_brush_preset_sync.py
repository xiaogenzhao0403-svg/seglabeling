from __future__ import annotations

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from app.brush_enhanced_window import MainWindow


class BrushPresetSyncTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_manual_size_uses_custom_and_preset_updates_slider(self) -> None:
        window = MainWindow()
        window.brush_slider.setValue(37)
        self.assertIsNone(window.brush_size_preset_combo.currentData())

        preset_index = window.brush_size_preset_combo.findData(5)
        window.brush_size_preset_combo.setCurrentIndex(preset_index)
        self.assertEqual(window.brush_slider.value(), 5)
        window.close()


if __name__ == "__main__":
    unittest.main()
