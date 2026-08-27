from __future__ import annotations

import logging
import tempfile
import unittest
from pathlib import Path

from utils.logging_setup import configure_logging


class LoggingSetupTests(unittest.TestCase):
    def test_log_file_is_created_and_accepts_chinese(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            log_path = configure_logging(root)
            logging.getLogger("qa").info("中文日志测试")
            root_logger = logging.getLogger()
            handlers = list(root_logger.handlers)
            for handler in handlers:
                handler.flush()
            content = log_path.read_text(encoding="utf-8")
            for handler in handlers:
                handler.close()
                root_logger.removeHandler(handler)

        self.assertEqual(log_path.name, "app.log")
        self.assertIn("中文日志测试", content)


if __name__ == "__main__":
    unittest.main()
