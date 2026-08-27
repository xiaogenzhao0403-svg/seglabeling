from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from utils.resource_path import get_app_data_dir, get_resource_path


class ResourcePathTests(unittest.TestCase):
    def test_source_resource_path_uses_project_root(self) -> None:
        expected = Path(__file__).resolve().parents[1] / "example.txt"
        self.assertEqual(get_resource_path("example.txt"), expected)

    def test_frozen_resource_path_uses_meipass(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            with patch.object(sys, "_MEIPASS", temporary, create=True):
                self.assertEqual(
                    get_resource_path("assets/icon.ico"),
                    Path(temporary) / "assets" / "icon.ico",
                )

    def test_app_data_dir_uses_localappdata(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            with patch.dict(os.environ, {"LOCALAPPDATA": temporary}):
                self.assertEqual(
                    get_app_data_dir(),
                    Path(temporary) / "MaskCorrectionTool",
                )


if __name__ == "__main__":
    unittest.main()

