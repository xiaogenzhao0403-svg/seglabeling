from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from core.batch_exporter import export_all_masks
from core.mask_matcher import match_image_mask_items


def _write_png(path: Path, image: np.ndarray) -> None:
    ok, encoded = cv2.imencode(".png", image)
    if not ok:
        raise AssertionError("测试图像编码失败")
    path.write_bytes(encoded.tobytes())


class BatchExportFailureTests(unittest.TestCase):
    def test_size_mismatch_is_reported_without_auto_resize(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            images = root / "images"
            masks = root / "masks"
            output = root / "output"
            images.mkdir()
            masks.mkdir()
            output.mkdir()
            _write_png(images / "sample.png", np.zeros((20, 30, 3), dtype=np.uint8))
            _write_png(masks / "sample.png", np.zeros((10, 12), dtype=np.uint8))
            items = match_image_mask_items(images, masks, output_dir=output)

            summary = export_all_masks(items, {}, output)

            self.assertEqual(summary.success, 0)
            self.assertEqual(summary.failed, 1)
            self.assertIn("不一致", summary.failures[0].error)
            self.assertFalse((output / "sample.png").exists())


if __name__ == "__main__":
    unittest.main()
