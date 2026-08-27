from __future__ import annotations

from enum import Enum

import cv2
import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QImage,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPen,
    QPolygonF,
    QResizeEvent,
    QWheelEvent,
)
from PySide6.QtWidgets import QWidget

from config import (
    DEFAULT_BRUSH_SIZE,
    DEFAULT_OVERLAY_COLOR,
    DEFAULT_OVERLAY_OPACITY,
    MAX_BRUSH_SIZE,
    MIN_BRUSH_SIZE,
)
from core.mask_editor import BrushShape, apply_brush_segment


class CanvasTool(str, Enum):
    ADD = "add"
    ERASE = "erase"
    PAN = "pan"


class BrushStrokeMode(str, Enum):
    FREEHAND = "freehand"
    LINE = "line"


class ImageCanvas(QWidget):
    """Draw a binary mask at source resolution and manage its view transform."""

    maskChanged = Signal()
    zoomChanged = Signal(float)
    cursorInfoChanged = Signal(int, int, int)
    brushSizeChanged = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._base_image: QImage | None = None
        self._overlay_image: QImage | None = None
        self._overlay_rgba: np.ndarray | None = None
        self._boundary_image: QImage | None = None
        self._boundary_rgba: np.ndarray | None = None
        self._mask: np.ndarray | None = None
        self._message = "请选择文件夹并加载项目"
        self._show_original = True
        self._show_mask = True
        self._show_boundary = False
        self._overlay_color = DEFAULT_OVERLAY_COLOR
        self._overlay_opacity = DEFAULT_OVERLAY_OPACITY

        self._tool = CanvasTool.ADD
        self._brush_shape = BrushShape.CIRCLE
        self._brush_size = DEFAULT_BRUSH_SIZE
        self._brush_stroke_mode = BrushStrokeMode.FREEHAND
        self._editing_enabled = True

        self._scale = 1.0
        self._pan = QPointF(0.0, 0.0)
        self._fit_mode = True
        self._drawing = False
        self._panning = False
        self._space_pressed = False
        self._stroke_changed = False
        self._last_image_point: tuple[int, int] | None = None
        self._stroke_start_point: tuple[int, int] | None = None
        self._stroke_start_mask: np.ndarray | None = None
        self._last_pan_position = QPointF()
        self._cursor_image_point: tuple[int, int] | None = None

        self.setMinimumSize(560, 420)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAutoFillBackground(False)
        self._update_cursor_shape()

    @property
    def tool(self) -> CanvasTool:
        return self._tool

    @property
    def brush_size(self) -> int:
        return self._brush_size

    @property
    def zoom_percent(self) -> float:
        return self._scale * 100.0

    def has_content(self) -> bool:
        return self._base_image is not None and self._mask is not None

    def set_content(
        self,
        image_rgb: np.ndarray,
        mask: np.ndarray,
        overlay_color: tuple[int, int, int] = DEFAULT_OVERLAY_COLOR,
        opacity: int = DEFAULT_OVERLAY_OPACITY,
        *,
        editable: bool = True,
    ) -> None:
        if image_rgb.ndim != 3 or image_rgb.shape[2] != 3:
            raise ValueError("画布原图必须是 RGB 三通道")
        if mask.ndim != 2 or mask.shape != image_rgb.shape[:2]:
            raise ValueError("画布掩码必须是与原图同尺寸的单通道数据")

        image_rgb = np.ascontiguousarray(image_rgb, dtype=np.uint8)
        self._mask = np.where(mask >= 128, 255, 0).astype(np.uint8)
        height, width = image_rgb.shape[:2]
        self._base_image = QImage(
            image_rgb.data,
            width,
            height,
            int(image_rgb.strides[0]),
            QImage.Format.Format_RGB888,
        ).copy()

        self._overlay_color = tuple(overlay_color)
        self._overlay_opacity = max(0, min(100, int(opacity)))
        self._overlay_rgba = np.zeros((height, width, 4), dtype=np.uint8)
        self._overlay_rgba[:, :, 0] = self._overlay_color[0]
        self._overlay_rgba[:, :, 1] = self._overlay_color[1]
        self._overlay_rgba[:, :, 2] = self._overlay_color[2]
        self._refresh_overlay()
        self._overlay_image = QImage(
            self._overlay_rgba.data,
            width,
            height,
            int(self._overlay_rgba.strides[0]),
            QImage.Format.Format_RGBA8888,
        )

        self._boundary_rgba = np.zeros((height, width, 4), dtype=np.uint8)
        self._refresh_boundary()
        self._boundary_image = QImage(
            self._boundary_rgba.data,
            width,
            height,
            int(self._boundary_rgba.strides[0]),
            QImage.Format.Format_RGBA8888,
        )

        self._editing_enabled = editable
        self._message = ""
        self._cursor_image_point = None
        self._reset_stroke_state()
        self.fit_to_window()
        self.update()

    def replace_mask(self, mask: np.ndarray) -> None:
        if self._mask is None or mask.shape != self._mask.shape:
            raise ValueError("替换掩码尺寸与当前画布不一致")
        self._mask[:, :] = np.where(mask >= 128, 255, 0).astype(np.uint8)
        self._refresh_overlay()
        self._refresh_boundary()
        self.update()

    def mask_copy(self) -> np.ndarray | None:
        return None if self._mask is None else self._mask.copy()

    def set_message(self, message: str) -> None:
        self._base_image = None
        self._overlay_image = None
        self._overlay_rgba = None
        self._boundary_image = None
        self._boundary_rgba = None
        self._mask = None
        self._message = message
        self._cursor_image_point = None
        self._reset_stroke_state()
        self.cursorInfoChanged.emit(-1, -1, -1)
        self.update()

    def set_original_visible(self, visible: bool) -> None:
        self._show_original = visible
        self.update()

    def set_mask_visible(self, visible: bool) -> None:
        self._show_mask = visible
        self.update()

    def set_boundary_visible(self, visible: bool) -> None:
        self._show_boundary = visible
        self.update()

    def set_overlay_opacity(self, opacity: int) -> None:
        self._overlay_opacity = max(0, min(100, int(opacity)))
        self._refresh_overlay()
        self.update()

    def set_overlay_color(self, color: tuple[int, int, int]) -> None:
        if len(color) != 3:
            raise ValueError("掩码颜色必须包含三个 RGB 分量")
        self._overlay_color = tuple(
            max(0, min(255, int(value))) for value in color
        )
        if self._overlay_rgba is not None:
            self._overlay_rgba[:, :, 0] = self._overlay_color[0]
            self._overlay_rgba[:, :, 1] = self._overlay_color[1]
            self._overlay_rgba[:, :, 2] = self._overlay_color[2]
        self.update()

    def set_tool(self, tool: CanvasTool | str) -> None:
        self._restore_line_preview()
        self._tool = tool if isinstance(tool, CanvasTool) else CanvasTool(tool)
        self._reset_stroke_state()
        self._panning = False
        self._update_cursor_shape()
        self.update()

    def set_brush_size(self, size: int) -> None:
        bounded = max(MIN_BRUSH_SIZE, min(MAX_BRUSH_SIZE, int(size)))
        if bounded == self._brush_size:
            return
        self._brush_size = bounded
        self.brushSizeChanged.emit(bounded)
        self.update()

    def set_brush_shape(self, shape: BrushShape | str) -> None:
        self._brush_shape = (
            shape if isinstance(shape, BrushShape) else BrushShape(shape)
        )
        self.update()

    def set_brush_stroke_mode(
        self,
        mode: BrushStrokeMode | str,
    ) -> None:
        self._restore_line_preview()
        self._brush_stroke_mode = (
            mode if isinstance(mode, BrushStrokeMode) else BrushStrokeMode(mode)
        )
        self._reset_stroke_state()
        self.update()

    def fit_to_window(self) -> None:
        if self._base_image is None:
            return
        self._fit_mode = True
        self._pan = QPointF(0.0, 0.0)
        self._scale = self._fit_scale()
        self.zoomChanged.emit(self.zoom_percent)
        self.update()

    def one_to_one(self) -> None:
        if self._base_image is None:
            return
        self._fit_mode = False
        self._pan = QPointF(0.0, 0.0)
        self._scale = 1.0
        self.zoomChanged.emit(self.zoom_percent)
        self.update()

    def zoom_in(self) -> None:
        self.zoom_by(1.2)

    def zoom_out(self) -> None:
        self.zoom_by(1 / 1.2)

    def zoom_by(self, factor: float, anchor: QPointF | None = None) -> None:
        if self._base_image is None:
            return
        anchor = anchor or QPointF(self.width() / 2, self.height() / 2)
        old_rect = self.image_rect()
        if old_rect.width() <= 0 or old_rect.height() <= 0:
            return

        image_x = (anchor.x() - old_rect.left()) / self._scale
        image_y = (anchor.y() - old_rect.top()) / self._scale
        new_scale = max(0.02, min(32.0, self._scale * factor))
        if abs(new_scale - self._scale) < 1e-12:
            return

        image_width = self._base_image.width()
        image_height = self._base_image.height()
        self._scale = new_scale
        self._fit_mode = False
        self._pan = QPointF(
            anchor.x() - self.width() / 2 + image_width * new_scale / 2
            - image_x * new_scale,
            anchor.y() - self.height() / 2 + image_height * new_scale / 2
            - image_y * new_scale,
        )
        self.zoomChanged.emit(self.zoom_percent)
        self.update()

    def image_rect(self) -> QRectF:
        if self._base_image is None:
            return QRectF()
        draw_width = self._base_image.width() * self._scale
        draw_height = self._base_image.height() * self._scale
        return QRectF(
            (self.width() - draw_width) / 2 + self._pan.x(),
            (self.height() - draw_height) / 2 + self._pan.y(),
            draw_width,
            draw_height,
        )

    def map_widget_to_image(self, position: QPointF) -> tuple[int, int] | None:
        if self._base_image is None:
            return None
        target = self.image_rect()
        image_x = (position.x() - target.left()) / self._scale
        image_y = (position.y() - target.top()) / self._scale
        if not (
            0 <= image_x < self._base_image.width()
            and 0 <= image_y < self._base_image.height()
        ):
            return None
        return (
            int(np.floor(image_x + 1e-9)),
            int(np.floor(image_y + 1e-9)),
        )

    def map_image_to_widget(self, position: tuple[float, float]) -> QPointF:
        target = self.image_rect()
        return QPointF(
            target.left() + position[0] * self._scale,
            target.top() + position[1] * self._scale,
        )

    def _fit_scale(self) -> float:
        if self._base_image is None:
            return 1.0
        return max(
            0.02,
            min(
                self.width() / self._base_image.width(),
                self.height() / self._base_image.height(),
            ),
        )

    def _refresh_overlay(
        self,
        roi: tuple[int, int, int, int] | None = None,
    ) -> None:
        if self._mask is None or self._overlay_rgba is None:
            return
        alpha = round(255 * self._overlay_opacity / 100)
        if roi is None:
            self._overlay_rgba[:, :, 3] = np.where(
                self._mask > 0,
                alpha,
                0,
            ).astype(np.uint8)
            return
        x0, y0, x1, y1 = roi
        self._overlay_rgba[y0:y1, x0:x1, 3] = np.where(
            self._mask[y0:y1, x0:x1] > 0,
            alpha,
            0,
        ).astype(np.uint8)

    def _refresh_boundary(self) -> None:
        if self._mask is None or self._boundary_rgba is None:
            return
        self._boundary_rgba.fill(0)
        contours, _ = cv2.findContours(
            self._mask.copy(),
            cv2.RETR_LIST,
            cv2.CHAIN_APPROX_SIMPLE,
        )
        if not contours:
            return
        boundary = np.zeros(self._mask.shape, dtype=np.uint8)
        cv2.drawContours(boundary, contours, -1, 255, 1, lineType=cv2.LINE_8)
        active = boundary > 0
        self._boundary_rgba[active, 0] = 255
        self._boundary_rgba[active, 1] = 64
        self._boundary_rgba[active, 2] = 64
        self._boundary_rgba[active, 3] = 255

    def _apply_brush(
        self,
        start: tuple[int, int],
        end: tuple[int, int],
    ) -> None:
        if self._mask is None:
            return
        value = 255 if self._tool is CanvasTool.ADD else 0
        result = apply_brush_segment(
            self._mask,
            start,
            end,
            brush_size=self._brush_size,
            shape=self._brush_shape,
            value=value,
        )
        if result.changed:
            self._stroke_changed = True
            self._refresh_overlay(result.roi)
            self._refresh_boundary()
            self.update()

    def _restore_line_preview(self) -> None:
        if (
            self._drawing
            and self._brush_stroke_mode is BrushStrokeMode.LINE
            and self._stroke_start_mask is not None
            and self._mask is not None
        ):
            self._mask[:, :] = self._stroke_start_mask
            self._refresh_overlay()
            self._refresh_boundary()
            self.update()

    def _reset_stroke_state(self) -> None:
        self._drawing = False
        self._stroke_changed = False
        self._last_image_point = None
        self._stroke_start_point = None
        self._stroke_start_mask = None

    def _preview_straight_line(self, point: tuple[int, int]) -> None:
        if (
            self._mask is None
            or self._stroke_start_point is None
            or self._stroke_start_mask is None
        ):
            return
        self._mask[:, :] = self._stroke_start_mask
        self._refresh_overlay()
        self._refresh_boundary()
        self._stroke_changed = False
        self._apply_brush(self._stroke_start_point, point)

    def _emit_cursor_info(self, position: QPointF) -> None:
        point = self.map_widget_to_image(position)
        self._cursor_image_point = point
        if point is None or self._mask is None:
            self.cursorInfoChanged.emit(-1, -1, -1)
        else:
            self.cursorInfoChanged.emit(
                point[0],
                point[1],
                int(self._mask[point[1], point[0]]),
            )

    def _update_cursor_shape(self) -> None:
        if self._panning:
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
        elif self._tool is CanvasTool.PAN or self._space_pressed:
            self.setCursor(Qt.CursorShape.OpenHandCursor)
        else:
            self.setCursor(Qt.CursorShape.CrossCursor)

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(31, 35, 41))

        if self._base_image is None:
            painter.setPen(QColor(210, 214, 220))
            painter.drawText(
                self.rect(),
                Qt.AlignmentFlag.AlignCenter,
                self._message,
            )
            return

        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        target = self.image_rect()
        if self._show_original:
            painter.drawImage(target, self._base_image)
        if self._show_mask and self._overlay_image is not None:
            painter.drawImage(target, self._overlay_image)
        if self._show_boundary and self._boundary_image is not None:
            painter.drawImage(target, self._boundary_image)

        if (
            self._cursor_image_point is not None
            and self._tool in (CanvasTool.ADD, CanvasTool.ERASE)
            and self._editing_enabled
        ):
            center = self.map_image_to_widget(
                (
                    self._cursor_image_point[0] + 0.5,
                    self._cursor_image_point[1] + 0.5,
                )
            )
            screen_size = max(1.0, self._brush_size * self._scale)
            color = (
                QColor(255, 255, 255)
                if self._tool is CanvasTool.ADD
                else QColor(255, 80, 80)
            )
            painter.setPen(QPen(color, 1.2))
            if self._brush_shape is BrushShape.CIRCLE:
                outline = QRectF(
                    center.x() - screen_size / 2,
                    center.y() - screen_size / 2,
                    screen_size,
                    screen_size,
                )
                painter.drawEllipse(outline)
            elif self._brush_shape is BrushShape.DIAMOND:
                half = screen_size / 2
                painter.drawPolygon(
                    QPolygonF(
                        [
                            QPointF(center.x(), center.y() - half),
                            QPointF(center.x() + half, center.y()),
                            QPointF(center.x(), center.y() + half),
                            QPointF(center.x() - half, center.y()),
                        ]
                    )
                )
            else:
                width = screen_size
                height = screen_size
                if self._brush_shape is BrushShape.HORIZONTAL:
                    width *= 2
                elif self._brush_shape is BrushShape.VERTICAL:
                    height *= 2
                outline = QRectF(
                    center.x() - width / 2,
                    center.y() - height / 2,
                    width,
                    height,
                )
                painter.drawRect(outline)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        if self._fit_mode and self._base_image is not None:
            self._scale = self._fit_scale()
            self.zoomChanged.emit(self.zoom_percent)

    def wheelEvent(self, event: QWheelEvent) -> None:
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            step = 2 if event.angleDelta().y() > 0 else -2
            self.set_brush_size(self._brush_size + step)
        else:
            factor = 1.15 if event.angleDelta().y() > 0 else 1 / 1.15
            self.zoom_by(factor, event.position())
        event.accept()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        self.setFocus()
        is_pan = (
            event.button() is Qt.MouseButton.MiddleButton
            or (
                event.button() is Qt.MouseButton.LeftButton
                and (self._space_pressed or self._tool is CanvasTool.PAN)
            )
        )
        if is_pan and self._base_image is not None:
            self._panning = True
            self._last_pan_position = event.position()
            self._update_cursor_shape()
            event.accept()
            return

        if (
            event.button() is Qt.MouseButton.LeftButton
            and self._tool in (CanvasTool.ADD, CanvasTool.ERASE)
            and self._editing_enabled
        ):
            point = self.map_widget_to_image(event.position())
            if point is not None:
                self._drawing = True
                self._stroke_changed = False
                self._last_image_point = point
                self._stroke_start_point = point
                self._stroke_start_mask = (
                    self._mask.copy()
                    if self._brush_stroke_mode is BrushStrokeMode.LINE
                    and self._mask is not None
                    else None
                )
                self._apply_brush(point, point)
                self._emit_cursor_info(event.position())
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._panning:
            delta = event.position() - self._last_pan_position
            self._pan += delta
            self._last_pan_position = event.position()
            self._fit_mode = False
            self.update()
        elif self._drawing and self._last_image_point is not None:
            point = self.map_widget_to_image(event.position())
            if point is not None:
                if self._brush_stroke_mode is BrushStrokeMode.LINE:
                    self._preview_straight_line(point)
                else:
                    self._apply_brush(self._last_image_point, point)
                self._last_image_point = point

        self._emit_cursor_info(event.position())
        self.update()
        event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._panning and event.button() in (
            Qt.MouseButton.LeftButton,
            Qt.MouseButton.MiddleButton,
        ):
            self._panning = False
            self._update_cursor_shape()
            event.accept()
            return
        if self._drawing and event.button() is Qt.MouseButton.LeftButton:
            point = self.map_widget_to_image(event.position())
            if self._brush_stroke_mode is BrushStrokeMode.LINE:
                final_point = point or self._last_image_point
                if final_point is not None:
                    self._preview_straight_line(final_point)
            elif point is not None and self._last_image_point is not None:
                self._apply_brush(self._last_image_point, point)
            changed = self._stroke_changed
            self._reset_stroke_state()
            if changed:
                self.maskChanged.emit()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def leaveEvent(self, event: object) -> None:
        del event
        self._cursor_image_point = None
        self.cursorInfoChanged.emit(-1, -1, -1)
        self.update()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Space and not event.isAutoRepeat():
            self._space_pressed = True
            self._update_cursor_shape()
            event.accept()
            return
        if event.key() == Qt.Key.Key_Escape:
            line_cancelled = (
                self._drawing
                and self._brush_stroke_mode is BrushStrokeMode.LINE
                and self._stroke_start_mask is not None
            )
            was_changed = self._drawing and self._stroke_changed
            if line_cancelled:
                self._restore_line_preview()
                was_changed = False
            self._reset_stroke_state()
            self._panning = False
            self._update_cursor_shape()
            if was_changed:
                self.maskChanged.emit()
            event.accept()
            return
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Space and not event.isAutoRepeat():
            self._space_pressed = False
            self._update_cursor_shape()
            event.accept()
            return
        super().keyReleaseEvent(event)
