from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from utils.image_utils import read_image_unicode, write_image_unicode


class MaskExportError(ValueError):
    pass


@dataclass(frozen=True)
class MaskExportResult:
    output_path: Path
    image_size: tuple[int, int]
    foreground_pixels: int


def export_binary_mask(
    mask: np.ndarray,
    output_path: Path,
    *,
    expected_size: tuple[int, int],
) -> MaskExportResult:
    """保存并重新读取验证单通道 0/255 PNG。"""
    if mask.ndim != 2:
        raise MaskExportError("待保存掩码必须是单通道")

    expected_width, expected_height = expected_size
    if mask.shape != (expected_height, expected_width):
        raise MaskExportError(
            f"掩码尺寸 {mask.shape[1]}x{mask.shape[0]} 与原图尺寸 "
            f"{expected_width}x{expected_height} 不一致"
        )
    if output_path.suffix.lower() != ".png":
        raise MaskExportError("掩码只能保存为 PNG")
    if not output_path.parent.is_dir():
        raise MaskExportError(f"输出文件夹不存在：{output_path.parent}")

    binary = np.where(mask >= 128, 255, 0).astype(np.uint8)
    try:
        write_image_unicode(output_path, binary)
        verified = read_image_unicode(output_path, cv2.IMREAD_UNCHANGED)
    except (OSError, ValueError) as exc:
        raise MaskExportError(str(exc)) from exc

    if verified.ndim != 2:
        raise MaskExportError("保存后的掩码不是单通道")
    if verified.dtype != np.uint8:
        raise MaskExportError("保存后的掩码不是 uint8")
    if verified.shape != binary.shape:
        raise MaskExportError("保存后的掩码尺寸发生变化")
    if not set(np.unique(verified).tolist()).issubset({0, 255}):
        raise MaskExportError("保存后的掩码包含 0 和 255 之外的像素值")

    return MaskExportResult(
        output_path=output_path,
        image_size=expected_size,
        foreground_pixels=int(np.count_nonzero(verified)),
    )
