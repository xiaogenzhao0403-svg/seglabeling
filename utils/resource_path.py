from __future__ import annotations

import os
import sys
from pathlib import Path

from version import APP_NAME


def get_resource_path(relative_path: str | Path) -> Path:
    """返回源码或 PyInstaller 运行环境中的只读资源路径。"""
    base_path = (
        Path(sys._MEIPASS)
        if hasattr(sys, "_MEIPASS")
        else Path(__file__).resolve().parents[1]
    )
    return base_path / Path(relative_path)


def get_app_data_dir() -> Path:
    """返回当前 Windows 用户可写的应用数据目录。"""
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        return Path(local_app_data) / APP_NAME
    return Path.home() / "AppData" / "Local" / APP_NAME

