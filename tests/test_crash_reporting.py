from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from utils.crash_reporting import write_crash_report


class CrashReportingTests(unittest.TestCase):
    def test_report_contains_runtime_and_traceback_details(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            try:
                raise ValueError("中文异常测试")
            except ValueError as exc:
                report_path = write_crash_report(
                    type(exc),
                    exc,
                    exc.__traceback__,
                    app_data_dir=Path(temporary),
                )

            content = report_path.read_text(encoding="utf-8")

        self.assertEqual(report_path.parent.name, "crash_reports")
        self.assertIn("版本：1.0.0", content)
        self.assertIn("Python：", content)
        self.assertIn("系统：", content)
        self.assertIn("异常类型：ValueError", content)
        self.assertIn("中文异常测试", content)
        self.assertIn("完整 traceback", content)


if __name__ == "__main__":
    unittest.main()
