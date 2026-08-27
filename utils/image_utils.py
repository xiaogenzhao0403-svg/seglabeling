from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from config import DEFAULT_MASK_THRESHOLD


def read_image_unicode(path: Path, flags: int = cv2.IMREAD_UNCHANGED) -> np.ndarray:
    """使用字节读取兼容 Windows 中文路径。"""
    try:
        encoded = np.fromfile(str(path), dtype=np.uint8)
    except OSError as exc:
        raise OSError(f"无法读取文件：{path}") from exc
    if encoded.size == 0:
        raise ValueError(f"文件为空：{path}")
    image = cv2.imdecode(encoded, flags)
    if image is None:
        raise ValueError(f"OpenCV 无法解码：{path}")
    return image


def write_image_unicode(path: Path, image: np.ndarray) -> None:
    """先在内存编码，再写入文件，兼容 Windows 中文路径。"""
    extension = path.suffix.lower() or ".png"
    ok, encoded = cv2.imencode(extension, image)
    if not ok:
        raise ValueError(f"OpenCV 无法编码：{path}")
    try:
        encoded.tofile(str(path))
    except OSError as exc:
        raise OSError(f"无法写入文件：{path}") from exc


def convert_image_to_rgb(image: np.ndarray) -> np.ndarray:
    if image.ndim == 2:
        return cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
    if image.ndim != 3:
        raise ValueError(f"不支持的原图维度：{image.shape}")
    if image.shape[2] == 3:
        return cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    if image.shape[2] == 4:
        return cv2.cvtColor(image, cv2.COLOR_BGRA2RGB)
    raise ValueError(f"不支持的原图通道数：{image.shape[2]}")


def normalize_mask(
    mask: np.ndarray,
    threshold: int = DEFAULT_MASK_THRESHOLD,
) -> np.ndarray:
    """把 0/1、灰度概率图或多通道黑白图统一为 0/255。"""
    if mask.ndim == 3:
        if mask.shape[2] == 3:
            mask = cv2.cvtColor(mask, cv2.COLOR_BGR2GRAY)
        elif mask.shape[2] == 4:
            mask = cv2.cvtColor(mask, cv2.COLOR_BGRA2GRAY)
        else:
            raise ValueError(f"不支持的掩码通道数：{mask.shape[2]}")
    elif mask.ndim != 2:
        raise ValueError(f"不支持的掩码维度：{mask.shape}")

    values = np.nan_to_num(mask.astype(np.float32), nan=0.0)
    if values.size and float(values.max()) <= 1.0:
        values *= 255.0
    return np.where(values > threshold, 255, 0).astype(np.uint8)
