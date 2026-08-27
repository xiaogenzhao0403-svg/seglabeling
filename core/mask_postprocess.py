from __future__ import annotations

import cv2
import numpy as np


def binary_mask(mask: np.ndarray) -> np.ndarray:
    if mask.ndim != 2:
        raise ValueError("后处理只接受单通道掩码")
    return np.where(mask >= 128, 255, 0).astype(np.uint8)


def remove_small_components(mask: np.ndarray, min_area: int) -> np.ndarray:
    if min_area < 1:
        raise ValueError("最小连通区域面积必须至少为 1")
    result = binary_mask(mask)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(
        result,
        connectivity=8,
    )
    for label in range(1, count):
        if int(stats[label, cv2.CC_STAT_AREA]) < min_area:
            result[labels == label] = 0
    return result


def fill_small_holes(mask: np.ndarray, max_area: int) -> np.ndarray:
    if max_area < 1:
        raise ValueError("最大孔洞面积必须至少为 1")
    result = binary_mask(mask)
    background = np.where(result == 0, 255, 0).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(
        background,
        connectivity=8,
    )
    height, width = result.shape
    for label in range(1, count):
        x = int(stats[label, cv2.CC_STAT_LEFT])
        y = int(stats[label, cv2.CC_STAT_TOP])
        component_width = int(stats[label, cv2.CC_STAT_WIDTH])
        component_height = int(stats[label, cv2.CC_STAT_HEIGHT])
        area = int(stats[label, cv2.CC_STAT_AREA])
        touches_border = (
            x == 0
            or y == 0
            or x + component_width == width
            or y + component_height == height
        )
        if area <= max_area and not touches_border:
            result[labels == label] = 255
    return result


def morphology(mask: np.ndarray, operation: str, kernel_size: int) -> np.ndarray:
    if operation not in {"open", "close"}:
        raise ValueError(f"不支持的形态学操作：{operation}")
    if kernel_size not in {3, 5, 7}:
        raise ValueError("形态学核大小只能是 3、5 或 7")
    source = binary_mask(mask)
    kernel = cv2.getStructuringElement(
        cv2.MORPH_ELLIPSE,
        (kernel_size, kernel_size),
    )
    code = cv2.MORPH_OPEN if operation == "open" else cv2.MORPH_CLOSE
    return binary_mask(cv2.morphologyEx(source, code, kernel))
