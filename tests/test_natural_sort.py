from __future__ import annotations

import unittest

from utils.natural_sort import natural_sort_key


class NaturalSortTests(unittest.TestCase):
    def test_numbers_are_sorted_naturally(self) -> None:
        names = ["image_10.jpg", "image_2.jpg", "image_1.jpg"]
        self.assertEqual(
            sorted(names, key=natural_sort_key),
            ["image_1.jpg", "image_2.jpg", "image_10.jpg"],
        )


if __name__ == "__main__":
    unittest.main()
