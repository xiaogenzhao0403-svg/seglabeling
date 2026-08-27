from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path


class MatchStatus(str, Enum):
    MATCHED = "已匹配"
    MISSING_MASK = "缺少掩码"
    SIZE_MISMATCH = "尺寸不匹配"
    READ_FAILED = "读取失败"


@dataclass
class ImageMaskItem:
    image_path: Path
    mask_path: Path | None
    output_path: Path | None
    file_stem: str
    match_status: MatchStatus
    image_size: tuple[int, int] | None = None
    mask_size: tuple[int, int] | None = None
    is_modified: bool = False
    is_saved: bool = False
    error_message: str = ""
