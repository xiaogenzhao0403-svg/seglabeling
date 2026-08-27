from __future__ import annotations

import unittest

import numpy as np

from core.mask_history import MaskHistory


class MaskHistoryTests(unittest.TestCase):
    def test_undo_redo_and_new_branch(self) -> None:
        initial = np.zeros((5, 6), dtype=np.uint8)
        first = initial.copy()
        first[1, 1] = 255
        second = first.copy()
        second[2, 2] = 255
        history = MaskHistory(initial)

        self.assertTrue(history.push(first))
        self.assertTrue(history.push(second))
        self.assertTrue(np.array_equal(history.undo(), first))
        self.assertTrue(np.array_equal(history.redo(), second))
        self.assertTrue(np.array_equal(history.undo(), first))

        branch = first.copy()
        branch[3, 3] = 255
        self.assertTrue(history.push(branch))
        self.assertFalse(history.can_redo)
        self.assertTrue(np.array_equal(history.current(), branch))

    def test_history_keeps_only_configured_edit_count(self) -> None:
        history = MaskHistory(np.zeros((1, 50), dtype=np.uint8), max_edits=3)
        for index in range(5):
            state = history.current()
            state[0, index] = 255
            history.push(state)

        undo_count = 0
        while history.undo() is not None:
            undo_count += 1
        self.assertEqual(undo_count, 3)


if __name__ == "__main__":
    unittest.main()
