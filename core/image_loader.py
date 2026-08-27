from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from core.models import ImageMaskItem
from utils.image_utils import convert_image_to_rgb, normalize_mask, read_image_unicode


@dataclass(frozen=True)
class LoadedImageMask:
    image_rgb: np.ndarray
    mask: np.ndarray
    image_size: tuple[int, int]
    mask_size: tuple[int, int]
    was_resized: bool = False


class MaskSizeMismatchError(ValueError):
    def __init__(
        self,
        image_rgb: np.ndarray,
        image_size: tuple[int, int],
        mask_size: tuple[int, int],
    ) -> None:
        super().__init__(
            f"原图尺寸 {image_size[0]}x{image_size[1]} 与掩码尺寸 "
            f"{mask_size[0]}x{mask_size[1]} 不一致"
        )
        self.image_rgb = image_rgb
        self.image_size = image_size
        self.mask_size = mask_size


def load_image_mask_item(
    item: ImageMaskItem,
    *,
    resize_mismatch: bool = False,
) -> LoadedImageMask:
    """只加载当前项目项，避免一次性占用整个数据集内存。"""
    raw_image = read_image_unicode(item.image_path, cv2.IMREAD_UNCHANGED)
    image_rgb = convert_image_to_rgb(raw_image)
    height, width = image_rgb.shape[:2]
    image_size = (width, height)

    if item.mask_path is None:
        blank = np.zeros((height, width), dtype=np.uint8)
        return LoadedImageMask(image_rgb, blank, image_size, image_size)

    raw_mask = read_image_unicode(item.mask_path, cv2.IMREAD_UNCHANGED)
    mask = normalize_mask(raw_mask)
    mask_height, mask_width = mask.shape
    mask_size = (mask_width, mask_height)

    if mask.shape != (height, width):
        if not resize_mismatch:
            raise MaskSizeMismatchError(image_rgb, image_size, mask_size)
        mask = cv2.resize(mask, (width, height), interpolation=cv2.INTER_NEAREST)
        mask = normalize_mask(mask)
        return LoadedImageMask(
            image_rgb,
            mask,
            image_size,
            mask_size,
            was_resized=True,
        )

    return LoadedImageMask(image_rgb, mask, image_size, mask_size)
