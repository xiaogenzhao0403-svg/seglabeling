from __future__ import annotations

import logging
import sys
import threading
from pathlib import Path
from types import TracebackType

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from app.brush_enhanced_window import MainWindow
from app.theme import configure_application_style
from utils.crash_reporting import write_crash_report
from utils.logging_setup import configure_logging
from utils.resource_path import get_resource_path
from version import APP_DISPLAY_NAME, APP_NAME, APP_VERSION


def _install_exception_handlers() -> None:
    default_hook = sys.excepthook

    def handle_exception(
        exception_type: type[BaseException],
        exception: BaseException,
        traceback_object: TracebackType | None,
        *,
        show_dialog: bool,
    ) -> None:
        if issubclass(exception_type, KeyboardInterrupt):
            default_hook(exception_type, exception, traceback_object)
            return

        report_path: Path | None = None
        try:
            report_path = write_crash_report(
                exception_type,
                exception,
                traceback_object,
            )
        except OSError:
            logging.getLogger("uncaught").exception("崩溃报告写入失败")

        logging.getLogger("uncaught").critical(
            "未处理异常",
            exc_info=(exception_type, exception, traceback_object),
        )
        if show_dialog and QApplication.instance() is not None:
            report_message = (
                f"\n\n错误报告已经保存到：\n{report_path}"
                if report_path is not None
                else "\n\n错误报告写入失败，请联系软件维护人员。"
            )
            QMessageBox.critical(
                None,
                "程序异常",
                f"软件运行过程中发生错误。{report_message}",
            )

    def handle_main_thread_exception(
        exception_type: type[BaseException],
        exception: BaseException,
        traceback_object: TracebackType | None,
    ) -> None:
        handle_exception(
            exception_type,
            exception,
            traceback_object,
            show_dialog=True,
        )

    def handle_worker_thread_exception(
        args: threading.ExceptHookArgs,
    ) -> None:
        handle_exception(
            args.exc_type,
            args.exc_value,
            args.exc_traceback,
            show_dialog=False,
        )

    sys.excepthook = handle_main_thread_exception
    threading.excepthook = handle_worker_thread_exception


def main() -> int:
    try:
        log_path = configure_logging()
    except OSError:
        logging.basicConfig(level=logging.INFO, force=True)
        log_path = None

    _install_exception_handlers()
    logging.getLogger(__name__).info("软件启动，日志文件：%s", log_path)

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_DISPLAY_NAME)
    app.setApplicationVersion(APP_VERSION)
    configure_application_style(app)

    icon_path = get_resource_path("assets/icons/app.ico")
    icon = QIcon(str(icon_path)) if icon_path.is_file() else QIcon()
    if not icon.isNull():
        app.setWindowIcon(icon)

    window = MainWindow()
    window.setWindowTitle(f"{APP_DISPLAY_NAME} v{APP_VERSION}")
    if not icon.isNull():
        window.setWindowIcon(icon)
    window.show()

    exit_code = app.exec()
    logging.getLogger(__name__).info("软件退出，代码：%d", exit_code)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())

