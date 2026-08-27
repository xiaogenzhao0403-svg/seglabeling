from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from utils.path_utils import paths_refer_to_same_location


class PathUtilsTests(unittest.TestCase):
    def test_same_normalized_path_is_detected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path = root / "mask.png"
            self.assertTrue(paths_refer_to_same_location(path, root / "." / "mask.png"))
            self.assertFalse(paths_refer_to_same_location(path, root / "other.png"))


if __name__ == "__main__":
    unittest.main()
