from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from core.mask_matcher import match_image_mask_items
from core.models import MatchStatus


class MaskMatcherTests(unittest.TestCase):
    def test_exact_suffix_custom_missing_and_natural_order(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            images = root / "原图"
            masks = root / "预测掩码"
            output = root / "输出"
            images.mkdir()
            masks.mkdir()

            for name in ["image_10.jpg", "image_2.jpg", "image_1.png", "image_3.bmp"]:
                (images / name).write_bytes(b"test")
            for name in ["image_1.png", "image_2_mask.png", "image_3_result.png"]:
                (masks / name).write_bytes(b"test")

            items = match_image_mask_items(
                images,
                masks,
                output_dir=output,
                custom_suffix="_result",
            )

            self.assertEqual([item.file_stem for item in items], [
                "image_1",
                "image_2",
                "image_3",
                "image_10",
            ])
            self.assertEqual(items[0].mask_path, masks / "image_1.png")
            self.assertEqual(items[1].mask_path, masks / "image_2_mask.png")
            self.assertEqual(items[2].mask_path, masks / "image_3_result.png")
            self.assertIsNone(items[3].mask_path)
            self.assertEqual(items[3].match_status, MatchStatus.MISSING_MASK)
            self.assertEqual(items[0].output_path, output / "image_1.png")


if __name__ == "__main__":
    unittest.main()
