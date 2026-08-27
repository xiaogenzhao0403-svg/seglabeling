from __future__ import annotations

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from app.theme import APP_STYLESHEET, configure_application_style


class ThemeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_theme_can_be_applied_without_changing_widgets(self) -> None:
        configure_application_style(self.app)

        self.assertIn("QMainWindow", self.app.styleSheet())
        self.assertIn("#2f6bff", APP_STYLESHEET)
        self.assertGreaterEqual(self.app.font().pointSize(), 9)


if __name__ == "__main__":
    unittest.main()
