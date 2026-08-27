from __future__ import annotations

import unittest

import numpy as np

from core.mask_editor import BrushShape, apply_brush_segment


class MaskEditorTests(unittest.TestCase):
    def test_fast_add_stroke_has_no_gaps_and_stays_binary(self) -> None:
        mask = np.zeros((40, 120), dtype=np.uint8)
        result = apply_brush_segment(
            mask,
            (10, 20),
            (110, 20),
            brush_size=9,
            shape=BrushShape.CIRCLE,
            value=255,
        )
        self.assertTrue(result.changed)
        self.assertTrue(np.all(mask[20, 10:111] == 255))
        self.assertEqual(set(np.unique(mask).tolist()), {0, 255})

    def test_erase_stroke_sets_background(self) -> None:
        mask = np.full((30, 30), 255, dtype=np.uint8)
        apply_brush_segment(
            mask,
            (5, 5),
            (24, 24),
            brush_size=5,
            shape=BrushShape.SQUARE,
            value=0,
        )
        self.assertEqual(int(mask[15, 15]), 0)
        self.assertEqual(set(np.unique(mask).tolist()), {0, 255})


if __name__ == "__main__":
    unittest.main()
