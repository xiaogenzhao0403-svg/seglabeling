from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from core.mask_exporter import MaskExportError, export_binary_mask
from utils.image_utils import read_image_unicode


class MaskExporterTests(unittest.TestCase):
    def test_export_chinese_path_is_binary_single_channel_png(self) -> None:
        mask = np.array(
            [[0, 20, 127, 128], [129, 200, 254, 255], [0, 0, 255, 255]],
            dtype=np.uint8,
        )
        with tempfile.TemporaryDirectory() as temporary:
            output_dir = Path(temporary) / "修正掩码"
            output_dir.mkdir()
            output_path = output_dir / "田块_1.png"
            result = export_binary_mask(
                mask,
                output_path,
                expected_size=(4, 3),
            )
            loaded = read_image_unicode(output_path, cv2.IMREAD_UNCHANGED)

        self.assertEqual(result.image_size, (4, 3))
        self.assertEqual(loaded.shape, (3, 4))
        self.assertEqual(loaded.dtype, np.uint8)
        self.assertEqual(set(np.unique(loaded).tolist()), {0, 255})

    def test_export_rejects_wrong_size(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output_path = Path(temporary) / "mask.png"
            with self.assertRaises(MaskExportError):
                export_binary_mask(
                    np.zeros((3, 4), dtype=np.uint8),
                    output_path,
                    expected_size=(5, 3),
                )


if __name__ == "__main__":
    unittest.main()
