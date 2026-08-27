from __future__ import annotations

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from app.brush_enhanced_window import MainWindow
from app.canvas_widget import CanvasTool


class WorkbenchUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_workbench_prioritizes_canvas_and_exposes_task_status(self) -> None:
        window = MainWindow()
        window.resize(1600, 900)
        window.show()
        self.app.processEvents()

        self.assertEqual(window.workspace_splitter.count(), 3)
        pane_sizes = window.workspace_splitter.sizes()
        self.assertGreater(pane_sizes[1], pane_sizes[0])
        self.assertGreater(pane_sizes[1], pane_sizes[2])
        self.assertEqual(window.canvas_frame.objectName(), "canvasFrame")
        self.assertEqual(window.task_status_badge.text(), "未加载任务")
        self.assertEqual(window.task_progress_bar.value(), 0)
        self.assertEqual(len(window._workspace_mode_buttons), 3)

        window.close()

    def test_panels_collapse_and_tool_modes_stay_in_sync(self) -> None:
        window = MainWindow()

        window.task_panel_toggle.setChecked(False)
        window.tools_panel_toggle.setChecked(False)
        window.data_panel_toggle.setChecked(False)
        self.assertTrue(window.task_panel.isHidden())
        self.assertTrue(window.tools_panel.isHidden())
        self.assertTrue(window.project_body.parentWidget().isHidden())

        window.task_panel_toggle.setChecked(True)
        window.tools_panel_toggle.setChecked(True)
        window.data_panel_toggle.setChecked(True)
        self.assertFalse(window.task_panel.isHidden())
        self.assertFalse(window.tools_panel.isHidden())

        window._select_tool(CanvasTool.ERASE)
        self.assertTrue(window._workspace_mode_buttons[CanvasTool.ERASE].isChecked())
        self.assertEqual(window.active_tool_label.text(), "删除掩码")
        self.assertIn("删除掩码", window.tool_status_label.text())

        window.close()


if __name__ == "__main__":
    unittest.main()
