from __future__ import annotations

from typing import Protocol

from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QScrollArea,
    QVBoxLayout,
)

from app.canvas_widget import BrushStrokeMode, ImageCanvas
from app.theme_presets import install_theme_selector
from core.mask_editor import BrushShape


class BrushOptionsHost(Protocol):
    canvas: ImageCanvas
    shape_combo: QComboBox
    brush_slider: object

    def findChild(self, child_type: type[QScrollArea]) -> QScrollArea | None: ...


def install_brush_options(window: BrushOptionsHost) -> None:
    existing_shapes = {
        window.shape_combo.itemData(index)
        for index in range(window.shape_combo.count())
    }
    for name, shape in (
        ("菱形硬边", BrushShape.DIAMOND),
        ("横向扁平刷", BrushShape.HORIZONTAL),
        ("纵向扁平刷", BrushShape.VERTICAL),
    ):
        if shape.value not in existing_shapes:
            window.shape_combo.addItem(name, shape.value)

    panel = QGroupBox("画笔增强")
    layout = QVBoxLayout(panel)
    form = QFormLayout()

    stroke_combo = QComboBox()
    stroke_combo.addItem("自由连续笔划", BrushStrokeMode.FREEHAND.value)
    stroke_combo.addItem("直线笔划", BrushStrokeMode.LINE.value)
    stroke_combo.currentIndexChanged.connect(
        lambda: window.canvas.set_brush_stroke_mode(stroke_combo.currentData())
    )
    form.addRow("笔划模式", stroke_combo)

    size_combo = QComboBox()
    for name, size in (
        ("精细 5 px", 5),
        ("小号 10 px", 10),
        ("标准 20 px", 20),
        ("大号 40 px", 40),
        ("特大 80 px", 80),
    ):
        size_combo.addItem(name, size)
    custom_index = size_combo.count()
    size_combo.addItem("自定义", None)

    def apply_size_preset() -> None:
        selected = size_combo.currentData()
        if selected is not None:
            window.brush_slider.setValue(int(selected))

    def sync_size_preset(size: int) -> None:
        target_index = custom_index
        for index in range(custom_index):
            if int(size_combo.itemData(index)) == size:
                target_index = index
                break
        size_combo.blockSignals(True)
        size_combo.setCurrentIndex(target_index)
        size_combo.blockSignals(False)

    size_combo.currentIndexChanged.connect(apply_size_preset)
    window.brush_slider.valueChanged.connect(sync_size_preset)
    sync_size_preset(window.brush_slider.value())
    form.addRow("尺寸预设", size_combo)
    layout.addLayout(form)

    hint = QLabel("直线模式：按下确定起点，拖动预览，松开后提交一次历史。")
    hint.setWordWrap(True)
    hint.setStyleSheet("color: #66758c;")
    layout.addWidget(hint)

    scroll = window.findChild(QScrollArea)
    if scroll is None or scroll.widget() is None:
        raise RuntimeError("找不到右侧工具面板")
    tool_layout = scroll.widget().layout()
    if not isinstance(tool_layout, QVBoxLayout):
        raise RuntimeError("右侧工具面板布局类型不正确")
    tool_layout.insertWidget(1, panel)

    window.stroke_mode_combo = stroke_combo
    window.brush_size_preset_combo = size_combo
    window.brush_enhancement_panel = panel
    install_theme_selector(window)

