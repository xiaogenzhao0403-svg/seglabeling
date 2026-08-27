from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from core.batch_exporter import export_all_masks
from core.mask_matcher import match_image_mask_items
from utils.image_utils import read_image_unicode


def _write_png(path: Path, image: np.ndarray) -> None:
    ok, encoded = cv2.imencode(".png", image)
    if not ok:
        raise AssertionError("测试图像编码失败")
    path.write_bytes(encoded.tobytes())


class BatchExporterTests(unittest.TestCase):
    def test_exports_modified_unmodified_and_missing_masks(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            images = root / "images"
            masks = root / "masks"
            output = root / "output"
            images.mkdir()
            masks.mkdir()
            output.mkdir()
            for index in (1, 2, 3):
                _write_png(
                    images / f"image_{index}.png",
                    np.zeros((20, 30, 3), dtype=np.uint8),
                )
            _write_png(masks / "image_1.png", np.full((20, 30), 255, dtype=np.uint8))
            _write_png(masks / "image_2.png", np.zeros((20, 30), dtype=np.uint8))
            items = match_image_mask_items(images, masks, output_dir=output)
            edited = np.zeros((20, 30), dtype=np.uint8)
            edited[5:10, 8:15] = 255
            items[1].is_modified = True

            summary = export_all_masks(
                items,
                {items[1].image_path: edited},
                output,
            )

            self.assertEqual(summary.success, 3)
            self.assertEqual(summary.failed, 0)
            self.assertTrue(all(item.is_saved for item in items))
            saved_1 = read_image_unicode(output / "image_1.png", cv2.IMREAD_UNCHANGED)
            saved_2 = read_image_unicode(output / "image_2.png", cv2.IMREAD_UNCHANGED)
            saved_3 = read_image_unicode(output / "image_3.png", cv2.IMREAD_UNCHANGED)
            self.assertEqual(int(saved_1.min()), 255)
            self.assertEqual(int(saved_2[6, 9]), 255)
            self.assertEqual(int(saved_3.max()), 0)

    def test_cancel_marks_remaining_items_skipped(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            images = root / "images"
            masks = root / "masks"
            output = root / "output"
            images.mkdir()
            masks.mkdir()
            output.mkdir()
            for index in (1, 2, 3):
                _write_png(
                    images / f"{index}.png",
                    np.zeros((10, 12, 3), dtype=np.uint8),
                )
            items = match_image_mask_items(images, masks, output_dir=output)
            completed = 0

            def progress(current: int, total: int, item: object) -> None:
                del current, total, item
                nonlocal completed
                completed += 1

            summary = export_all_masks(
                items,
                {},
                output,
                progress_callback=progress,
                cancel_check=lambda: completed >= 1,
            )

            self.assertTrue(summary.cancelled)
            self.assertEqual(summary.success, 1)
            self.assertEqual(summary.skipped, 2)


if __name__ == "__main__":
    unittest.main()
