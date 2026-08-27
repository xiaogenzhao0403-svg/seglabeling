from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from core.batch_exporter import export_all_masks
from core.models import ImageMaskItem, MatchStatus
from utils.image_utils import read_image_unicode


def _write_png(path: Path, image: np.ndarray) -> None:
    ok, encoded = cv2.imencode(".png", image)
    if not ok:
        raise AssertionError("测试图像编码失败")
    path.write_bytes(encoded.tobytes())


class Stage4BatchResumeTests(unittest.TestCase):
    def test_saved_output_is_source_after_project_resume(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            image_path = root / "原图.png"
            prediction_path = root / "预测.png"
            saved_path = root / "已保存.png"
            output_dir = root / "再次导出"
            output_dir.mkdir()
            _write_png(image_path, np.zeros((20, 30, 3), dtype=np.uint8))
            _write_png(prediction_path, np.zeros((20, 30), dtype=np.uint8))
            corrected = np.zeros((20, 30), dtype=np.uint8)
            corrected[5:12, 7:16] = 255
            _write_png(saved_path, corrected)

            item = ImageMaskItem(
                image_path=image_path,
                mask_path=prediction_path,
                output_path=saved_path,
                file_stem="原图",
                match_status=MatchStatus.MATCHED,
                is_modified=True,
                is_saved=True,
            )
            summary = export_all_masks([item], {}, output_dir)
            exported = read_image_unicode(output_dir / "原图.png")

        self.assertEqual(summary.success, 1)
        self.assertTrue(np.array_equal(exported, corrected))


if __name__ == "__main__":
    unittest.main()
