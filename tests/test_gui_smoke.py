from __future__ import annotations

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from app.main_window import MainWindow


class GuiSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_main_window_can_be_constructed(self) -> None:
        window = MainWindow()
        self.assertIn("语义分割掩码辅助修正工具", window.windowTitle())
        self.assertEqual(window.position_label.text(), "0 / 0")
        window.close()


if __name__ == "__main__":
    unittest.main()
