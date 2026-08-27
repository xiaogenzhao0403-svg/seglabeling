from __future__ import annotations

import platform
import sys
import tempfile
import traceback
from datetime import datetime
from pathlib import Path
from types import TracebackType

from utils.resource_path import get_app_data_dir
from version import APP_DISPLAY_NAME, APP_NAME, APP_VERSION


def write_crash_report(
    exception_type: type[BaseException],
    exception: BaseException,
    traceback_object: TracebackType | None,
    *,
    app_data_dir: Path | None = None,
) -> Path:
    """写入未处理异常报告，主目录不可写时回退到系统临时目录。"""
    report_text = "".join(
        [
            f"软件：{APP_DISPLAY_NAME}\n",
            f"版本：{APP_VERSION}\n",
            f"Python：{sys.version}\n",
            f"系统：{platform.platform()}\n",
            f"异常类型：{exception_type.__name__}\n",
            f"异常信息：{exception}\n\n",
            "完整 traceback：\n",
            "".join(
                traceback.format_exception(
                    exception_type,
                    exception,
                    traceback_object,
                )
            ),
        ]
    )
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    primary_root = app_data_dir or get_app_data_dir()
    roots = [primary_root, Path(tempfile.gettempdir()) / APP_NAME]
    last_error: OSError | None = None

    for root in roots:
        report_dir = root / "crash_reports"
        report_path = report_dir / f"crash_{timestamp}.log"
        try:
            report_dir.mkdir(parents=True, exist_ok=True)
            report_path.write_text(report_text, encoding="utf-8")
            return report_path
        except OSError as exc:
            last_error = exc

    raise OSError("无法写入崩溃报告") from last_error

