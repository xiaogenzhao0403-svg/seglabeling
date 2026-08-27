from __future__ import annotations

import logging
import sys
import tempfile
from pathlib import Path

from utils.resource_path import get_app_data_dir
from version import APP_NAME


def configure_logging(app_data_dir: Path | None = None) -> Path:
    roots = [app_data_dir or get_app_data_dir()]
    if app_data_dir is None:
        roots.append(Path(tempfile.gettempdir()) / APP_NAME)

    last_error: OSError | None = None
    for root in roots:
        log_dir = root / "logs"
        log_path = log_dir / "app.log"
        try:
            log_dir.mkdir(parents=True, exist_ok=True)
            file_handler = logging.FileHandler(log_path, encoding="utf-8")
        except OSError as exc:
            last_error = exc
            continue

        handlers: list[logging.Handler] = [file_handler]
        if sys.stderr is not None:
            handlers.append(logging.StreamHandler())
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            handlers=handlers,
            force=True,
        )
        return log_path

    raise OSError("无法初始化日志文件") from last_error

