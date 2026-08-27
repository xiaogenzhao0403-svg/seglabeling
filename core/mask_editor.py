from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from math import ceil

import cv2
import numpy as np


class BrushShape(str, Enum):
    CIRCLE = "circle"
    SQUARE = "square"
    DIAMOND = "diamond"
    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"


@dataclass(frozen=True)
class BrushEditResult:
    roi: tuple[int, int, int, int]
    changed: bool


def _tip_extents(
    brush_size: int,
    shape: BrushShape,
) -> tuple[int, int]:
    half = max(0, brush_size // 2)
    if shape is BrushShape.HORIZONTAL:
        return max(1, brush_size), half
    if shape is BrushShape.VERTICAL:
        return half, max(1, brush_size)
    radius = max(1, (brush_size + 1) // 2)
    return radius, radius


def _brush_roi(
    mask: np.ndarray,
    start: tuple[int, int],
    end: tuple[int, int],
    brush_size: int,
    shape: BrushShape,
) -> tuple[int, int, int, int]:
    height, width = mask.shape
    x_extent, y_extent = _tip_extents(brush_size, shape)
    x0 = max(0, min(start[0], end[0]) - x_extent - 2)
    y0 = max(0, min(start[1], end[1]) - y_extent - 2)
    x1 = min(width, max(start[0], end[0]) + x_extent + 3)
    y1 = min(height, max(start[1], end[1]) + y_extent + 3)
    return x0, y0, x1, y1


def _sample_segment(
    start: tuple[int, int],
    end: tuple[int, int],
    spacing: int,
) -> list[tuple[int, int]]:
    distance = max(abs(end[0] - start[0]), abs(end[1] - start[1]))
    steps = max(1, ceil(distance / max(1, spacing)))
    return [
        (
            round(start[0] + (end[0] - start[0]) * step / steps),
            round(start[1] + (end[1] - start[1]) * step / steps),
        )
        for step in range(steps + 1)
    ]


def _draw_tip(
    mask: np.ndarray,
    point: tuple[int, int],
    brush_size: int,
    shape: BrushShape,
    value: int,
) -> None:
    x, y = point
    half = max(0, brush_size // 2)
    if shape is BrushShape.DIAMOND:
        if half == 0:
            mask[y, x] = value
            return
        vertices = np.array(
            [
                (x, y - half),
                (x + half, y),
                (x, y + half),
                (x - half, y),
            ],
            dtype=np.int32,
        )
        cv2.fillConvexPoly(mask, vertices, value, lineType=cv2.LINE_8)
        return
    if shape is BrushShape.HORIZONTAL:
        cv2.rectangle(
            mask,
            (x - brush_size, y - half),
            (x + brush_size, y + half),
            value,
            -1,
            lineType=cv2.LINE_8,
        )
        return
    if shape is BrushShape.VERTICAL:
        cv2.rectangle(
            mask,
            (x - half, y - brush_size),
            (x + half, y + brush_size),
            value,
            -1,
            lineType=cv2.LINE_8,
        )
        return
    raise ValueError(f"不支持的画笔形状：{shape}")


def apply_brush_segment(
    mask: np.ndarray,
    start: tuple[int, int],
    end: tuple[int, int],
    *,
    brush_size: int,
    shape: BrushShape,
    value: int,
) -> BrushEditResult:
    """在原始分辨率掩码上连续绘制一段硬边二值笔划。"""
    if mask.ndim != 2 or mask.dtype != np.uint8:
        raise ValueError("画笔只接受单通道 uint8 掩码")
    if brush_size < 1:
        raise ValueError("画笔大小必须至少为 1")
    if value not in (0, 255):
        raise ValueError("画笔值只能是 0 或 255")
    if not isinstance(shape, BrushShape):
        try:
            shape = BrushShape(shape)
        except ValueError as exc:
            raise ValueError(f"不支持的画笔形状：{shape}") from exc

    height, width = mask.shape
    clipped_start = (
        min(max(start[0], 0), width - 1),
        min(max(start[1], 0), height - 1),
    )
    clipped_end = (
        min(max(end[0], 0), width - 1),
        min(max(end[1], 0), height - 1),
    )
    roi = _brush_roi(
        mask,
        clipped_start,
        clipped_end,
        brush_size,
        shape,
    )
    x0, y0, x1, y1 = roi
    before = mask[y0:y1, x0:x1].copy()

    if shape in (BrushShape.CIRCLE, BrushShape.SQUARE):
        cv2.line(
            mask,
            clipped_start,
            clipped_end,
            value,
            thickness=brush_size,
            lineType=cv2.LINE_8,
        )
        if shape is BrushShape.CIRCLE:
            radius = max(0, brush_size // 2)
            cv2.circle(mask, clipped_start, radius, value, -1, lineType=cv2.LINE_8)
            cv2.circle(mask, clipped_end, radius, value, -1, lineType=cv2.LINE_8)
        else:
            half = brush_size // 2
            for x, y in (clipped_start, clipped_end):
                cv2.rectangle(
                    mask,
                    (x - half, y - half),
                    (x + half, y + half),
                    value,
                    -1,
                    lineType=cv2.LINE_8,
                )
    else:
        spacing = max(1, brush_size // 4)
        for point in _sample_segment(clipped_start, clipped_end, spacing):
            _draw_tip(mask, point, brush_size, shape, value)

    changed = not np.array_equal(before, mask[y0:y1, x0:x1])
    return BrushEditResult(roi=roi, changed=changed)
