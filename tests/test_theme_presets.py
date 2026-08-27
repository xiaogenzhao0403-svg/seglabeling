from __future__ import annotations

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from app.brush_enhanced_window import MainWindow
from app.theme import configure_application_style
from app.theme_presets import (
    DEFAULT_THEME_KEY,
    THEME_OPTIONS,
    THEME_PROPERTY_NAME,
    apply_application_theme,
    stylesheet_for_theme,
)


class ThemePresetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def tearDown(self) -> None:
        configure_application_style(self.app)
        self.app.setProperty(THEME_PROPERTY_NAME, DEFAULT_THEME_KEY)

    def test_dark_and_light_theme_palettes_are_available(self) -> None:
        self.assertEqual(len(THEME_OPTIONS), 10)
        light_keys = [
            key
            for key, _display_name, _accent in THEME_OPTIONS
            if key.startswith("light_")
        ]
        self.assertEqual(len(light_keys), 6)

        stylesheets = {
            key: stylesheet_for_theme(key)
            for key, _display_name, _accent in THEME_OPTIONS
        }
        self.assertEqual(len(set(stylesheets.values())), len(THEME_OPTIONS))
        self.assertIn("#20a97a", stylesheets["emerald"])
        self.assertIn("#7c5cff", stylesheets["violet"])
        self.assertIn("#d98a37", stylesheets["amber"])
        for light_key in light_keys:
            self.assertIn("#f7f9fc", stylesheets[light_key])
            self.assertIn("#263a50", stylesheets[light_key])

    def test_unknown_theme_falls_back_to_default(self) -> None:
        active_key = apply_application_theme(self.app, "unknown")

        self.assertEqual(active_key, DEFAULT_THEME_KEY)
        self.assertEqual(
            self.app.property(THEME_PROPERTY_NAME),
            DEFAULT_THEME_KEY,
        )
        self.assertIn("#2f6bff", self.app.styleSheet())

    def test_toolbar_selector_switches_to_light_theme(self) -> None:
        configure_application_style(self.app)
        window = MainWindow()

        self.assertEqual(window.theme_combo.count(), len(THEME_OPTIONS))
        light_blue_index = window.theme_combo.findData("light_blue")
        self.assertGreaterEqual(light_blue_index, 0)
        self.assertFalse(window.theme_combo.itemIcon(light_blue_index).isNull())
        window.theme_combo.setCurrentIndex(light_blue_index)
        self.app.processEvents()

        self.assertEqual(
            self.app.property(THEME_PROPERTY_NAME),
            "light_blue",
        )
        self.assertIn("#0b57d0", self.app.styleSheet())
        self.assertIn("#f7f9fc", self.app.styleSheet())

        window.close()


if __name__ == "__main__":
    unittest.main()

