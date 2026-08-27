from __future__ import annotations

from pathlib import Path


def paths_refer_to_same_location(first: Path, second: Path) -> bool:
    """使用 Windows 不区分大小写的语义比较规范化路径。"""
    return str(first.resolve()).casefold() == str(second.resolve()).casefold()
