from __future__ import annotations

import unittest

import numpy as np

from core.mask_postprocess import (
    fill_small_holes,
    morphology,
    remove_small_components,
)


class MaskPostprocessTests(unittest.TestCase):
    def test_remove_small_components_preserves_large_region(self) -> None:
        mask = np.zeros((20, 20), dtype=np.uint8)
        mask[2:4, 2:4] = 255
        mask[8:16, 8:16] = 255
        result = remove_small_components(mask, min_area=10)

        self.assertEqual(int(result[2, 2]), 0)
        self.assertEqual(int(result[10, 10]), 255)
        self.assertEqual(set(np.unique(result).tolist()), {0, 255})

    def test_fill_small_holes_skips_border_background(self) -> None:
        mask = np.full((20, 20), 255, dtype=np.uint8)
        mask[0:3, 0:3] = 0
        mask[8:10, 8:10] = 0
        result = fill_small_holes(mask, max_area=10)

        self.assertEqual(int(result[0, 0]), 0)
        self.assertEqual(int(result[8, 8]), 255)
        self.assertEqual(set(np.unique(result).tolist()), {0, 255})

    def test_open_and_close_remain_binary(self) -> None:
        mask = np.zeros((15, 15), dtype=np.uint8)
        mask[4:11, 4:11] = 255
        mask[7, 7] = 0
        mask[1, 1] = 255

        opened = morphology(mask, "open", 3)
        closed = morphology(mask, "close", 3)

        self.assertEqual(int(opened[1, 1]), 0)
        self.assertEqual(int(closed[7, 7]), 255)
        self.assertLessEqual(set(np.unique(opened).tolist()), {0, 255})
        self.assertLessEqual(set(np.unique(closed).tolist()), {0, 255})


if __name__ == "__main__":
    unittest.main()
