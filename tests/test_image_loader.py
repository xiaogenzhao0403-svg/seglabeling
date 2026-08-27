from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from core.image_loader import MaskSizeMismatchError, load_image_mask_item
from core.models import ImageMaskItem, MatchStatus


def _write_png(path: Path, image: np.ndarray) -> None:
    ok, encoded = cv2.imencode(".png", image)
    if not ok:
        raise AssertionError("测试图像编码失败")
    path.write_bytes(encoded.tobytes())


class ImageLoaderTests(unittest.TestCase):
    def test_missing_mask_creates_black_mask(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            image_path = Path(temporary) / "原图.png"
            _write_png(image_path, np.zeros((5, 7, 3), dtype=np.uint8))
            item = ImageMaskItem(
                image_path=image_path,
                mask_path=None,
                output_path=None,
                file_stem="原图",
                match_status=MatchStatus.MISSING_MASK,
            )

            loaded = load_image_mask_item(item)

        self.assertEqual(loaded.mask.shape, (5, 7))
        self.assertEqual(int(loaded.mask.max()), 0)

    def test_size_mismatch_requires_explicit_nearest_resize(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            image_path = root / "image.png"
            mask_path = root / "image_mask.png"
            _write_png(image_path, np.zeros((8, 10, 3), dtype=np.uint8))
            _write_png(mask_path, np.full((4, 5), 255, dtype=np.uint8))
            item = ImageMaskItem(
                image_path=image_path,
                mask_path=mask_path,
                output_path=None,
                file_stem="image",
                match_status=MatchStatus.MATCHED,
            )

            with self.assertRaises(MaskSizeMismatchError):
                load_image_mask_item(item)
            loaded = load_image_mask_item(item, resize_mismatch=True)

        self.assertEqual(loaded.mask.shape, (8, 10))
        self.assertTrue(loaded.was_resized)
        self.assertEqual(set(np.unique(loaded.mask).tolist()), {255})


if __name__ == "__main__":
    unittest.main()
