from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from core.project_state import (
    ProjectState,
    ProjectStateError,
    load_project_state,
    save_project_state,
)


class ProjectStateTests(unittest.TestCase):
    def test_round_trip_preserves_chinese_paths_and_settings(self) -> None:
        state = ProjectState(
            images_dir=r"G:\数据\原图",
            masks_dir=r"G:\数据\预测掩码",
            output_dir=r"G:\数据\修正结果",
            current_index=12,
            saved_images=["田块_1.png"],
            modified_images=["田块_1.png", "田块_2.png"],
            mask_suffix="_prediction",
            mask_color=(255, 220, 0),
            mask_opacity=62,
            brush_size=37,
            auto_save=True,
        )
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "项目.json"
            save_project_state(path, state)
            loaded = load_project_state(path)

        self.assertEqual(loaded, state)

    def test_invalid_project_reports_missing_fields(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "invalid.json"
            path.write_text(json.dumps({"images_dir": "x"}), encoding="utf-8")
            with self.assertRaises(ProjectStateError):
                load_project_state(path)


if __name__ == "__main__":
    unittest.main()
