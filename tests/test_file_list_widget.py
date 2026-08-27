from __future__ import annotations

import os
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from app.file_list_widget import FileFilter, FileListWidget
from core.models import ImageMaskItem, MatchStatus


def _item(
    name: str,
    status: MatchStatus,
    *,
    modified: bool = False,
    saved: bool = False,
) -> ImageMaskItem:
    return ImageMaskItem(
        image_path=Path(name),
        mask_path=None,
        output_path=None,
        file_stem=Path(name).stem,
        match_status=status,
        is_modified=modified,
        is_saved=saved,
    )


class FileListWidgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_filters_and_progress_use_source_indices(self) -> None:
        widget = FileListWidget()
        items = [
            _item("one.png", MatchStatus.MATCHED, saved=True),
            _item("two.png", MatchStatus.MATCHED, modified=True),
            _item("three.png", MatchStatus.MISSING_MASK),
        ]
        widget.set_items(items, 1)
        self.assertEqual(widget.visible_source_indices(), [0, 1, 2])
        self.assertIn("已完成：1", widget.progress_label.text())

        modified_index = widget.filter_combo.findData(FileFilter.MODIFIED.value)
        widget.filter_combo.setCurrentIndex(modified_index)
        self.assertEqual(widget.visible_source_indices(), [1])

        missing_index = widget.filter_combo.findData(FileFilter.MISSING.value)
        widget.filter_combo.setCurrentIndex(missing_index)
        self.assertEqual(widget.visible_source_indices(), [2])


if __name__ == "__main__":
    unittest.main()
