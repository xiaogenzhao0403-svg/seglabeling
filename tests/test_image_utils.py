from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from utils.image_utils import (
    convert_image_to_rgb,
    normalize_mask,
    read_image_unicode,
)


class ImageUtilsTests(unittest.TestCase):
    def test_read_image_supports_chinese_path(self) -> None:
        image = np.zeros((6, 8, 3), dtype=np.uint8)
        image[:, :, 2] = 255
        ok, encoded = cv2.imencode(".png", image)
        self.assertTrue(ok)

        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "中文图片.png"
            path.write_bytes(encoded.tobytes())
            loaded = read_image_unicode(path)

        self.assertEqual(loaded.shape, (6, 8, 3))
        rgb = convert_image_to_rgb(loaded)
        self.assertTrue(np.all(rgb[:, :, 0] == 255))

    def test_normalize_zero_one_mask(self) -> None:
        mask = np.array([[0, 1], [1, 0]], dtype=np.uint8)
        normalized = normalize_mask(mask)
        np.testing.assert_array_equal(
            normalized,
            np.array([[0, 255], [255, 0]], dtype=np.uint8),
        )

    def test_normalize_color_probability_mask(self) -> None:
        mask = np.zeros((2, 2, 3), dtype=np.uint8)
        mask[0, 1] = 200
        normalized = normalize_mask(mask)
        self.assertEqual(normalized.dtype, np.uint8)
        self.assertEqual(set(np.unique(normalized).tolist()), {0, 255})


if __name__ == "__main__":
    unittest.main()
