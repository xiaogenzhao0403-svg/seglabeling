from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QCloseEvent, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressDialog,
    QPushButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from app.canvas_widget import CanvasTool, ImageCanvas
from app.file_list_widget import FileListWidget
from config import (
    APP_NAME,
    APP_NAME_EN,
    DEFAULT_BRUSH_SIZE,
    DEFAULT_OVERLAY_COLOR,
    DEFAULT_OVERLAY_OPACITY,
    MAX_BRUSH_SIZE,
    MIN_BRUSH_SIZE,
)
from core.batch_exporter import BatchExportSummary, export_all_masks
from core.image_loader import MaskSizeMismatchError, load_image_mask_item
from core.mask_editor import BrushShape
from core.mask_exporter import MaskExportError, export_binary_mask
from core.mask_history import MaskHistory
from core.mask_matcher import match_image_mask_items
from core.mask_postprocess import (
    binary_mask,
    fill_small_holes,
    morphology,
    remove_small_components,
)
from core.models import ImageMaskItem, MatchStatus
from core.project_state import (
    ProjectState,
    ProjectStateError,
    load_project_state,
    save_project_state,
)
from utils.image_utils import normalize_mask, read_image_unicode
from utils.path_utils import paths_refer_to_same_location


LOGGER = logging.getLogger(__name__)

MASK_COLORS: tuple[tuple[str, tuple[int, int, int]], ...] = (
    ("绿色", (0, 255, 0)),
    ("红色", (255, 0, 0)),
    ("蓝色", (0, 128, 255)),
    ("黄色", (255, 220, 0)),
)


class MainWindow(QMainWindow):
    """Complete mask correction workflow."""

    def __init__(self) -> None:
        super().__init__()
        self.items: list[ImageMaskItem] = []
        self.current_index = -1
        self._current_loaded_path: Path | None = None
        self._project_path: Path | None = None
        self._mask_cache: dict[Path, np.ndarray] = {}
        self._initial_masks: dict[Path, np.ndarray] = {}
        self._saved_masks: dict[Path, np.ndarray] = {}
        self._histories: dict[Path, MaskHistory] = {}

        self.setWindowTitle(f"{APP_NAME} - {APP_NAME_EN}")
        self.resize(1540, 900)
        self._build_ui()
        self._build_menus()
        self._connect_canvas()
        self._select_tool(CanvasTool.ADD)
        self._update_navigation()
        self.statusBar().showMessage("请选择原图和预测掩码文件夹")
        LOGGER.info("主窗口初始化完成")

    def _build_ui(self) -> None:
        central = QWidget(self)
        root = QVBoxLayout(central)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(8)

        paths_box = QGroupBox("项目文件夹")
        paths_grid = QGridLayout(paths_box)
        self.images_edit = self._add_path_row(
            paths_grid,
            0,
            "原图文件夹",
            "选择原图文件夹",
        )
        self.masks_edit = self._add_path_row(
            paths_grid,
            1,
            "预测掩码文件夹",
            "选择预测掩码文件夹",
        )
        self.output_edit = self._add_path_row(
            paths_grid,
            2,
            "输出文件夹",
            "选择修正掩码输出文件夹",
        )

        paths_grid.addWidget(QLabel("自定义掩码后缀"), 3, 0)
        self.suffix_edit = QLineEdit()
        self.suffix_edit.setPlaceholderText("可选，例如 _result")
        paths_grid.addWidget(self.suffix_edit, 3, 1)
        self.load_button = QPushButton("加载项目")
        self.load_button.clicked.connect(self.load_project)
        paths_grid.addWidget(self.load_button, 3, 2)
        root.addWidget(paths_box)

        content = QHBoxLayout()
        self.file_list = FileListWidget()
        self.file_list.indexSelected.connect(self._switch_to_index)
        content.addWidget(self.file_list)
        self.canvas = ImageCanvas()
        content.addWidget(self.canvas, 1)
        content.addWidget(self._build_tool_panel())
        root.addLayout(content, 1)

        navigation = QHBoxLayout()
        self.previous_button = QPushButton("上一张")
        self.previous_button.clicked.connect(self.show_previous)
        navigation.addWidget(self.previous_button)
        self.next_button = QPushButton("下一张")
        self.next_button.clicked.connect(self.show_next)
        navigation.addWidget(self.next_button)
        self.position_label = QLabel("0 / 0")
        navigation.addWidget(self.position_label)
        navigation.addSpacing(12)
        navigation.addWidget(QLabel("跳转到"))
        self.jump_spin = QSpinBox()
        self.jump_spin.setRange(1, 1)
        self.jump_spin.setEnabled(False)
        navigation.addWidget(self.jump_spin)
        jump_button = QPushButton("跳转")
        jump_button.clicked.connect(self._jump_to_selected)
        navigation.addWidget(jump_button)
        navigation.addStretch(1)
        self.info_label = QLabel("未加载图片")
        navigation.addWidget(self.info_label)
        root.addLayout(navigation)

        self.setCentralWidget(central)
        self.tool_status_label = QLabel("工具：补充掩码")
        self.coordinate_status_label = QLabel("坐标：-")
        self.zoom_status_label = QLabel("缩放：-")
        self.statusBar().addPermanentWidget(self.tool_status_label)
        self.statusBar().addPermanentWidget(self.coordinate_status_label)
        self.statusBar().addPermanentWidget(self.zoom_status_label)

    def _build_tool_panel(self) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFixedWidth(290)
        body = QWidget()
        layout = QVBoxLayout(body)

        editor_box = QGroupBox("编辑工具")
        editor_layout = QVBoxLayout(editor_box)
        tool_grid = QGridLayout()
        self.add_button = QPushButton("补充掩码 (B)")
        self.erase_button = QPushButton("删除掩码 (E)")
        self.pan_button = QPushButton("平移工具 (H)")
        for button in (self.add_button, self.erase_button, self.pan_button):
            button.setCheckable(True)
        self.tool_group = QButtonGroup(self)
        self.tool_group.setExclusive(True)
        self.tool_group.addButton(self.add_button)
        self.tool_group.addButton(self.erase_button)
        self.tool_group.addButton(self.pan_button)
        self.add_button.clicked.connect(lambda: self._select_tool(CanvasTool.ADD))
        self.erase_button.clicked.connect(lambda: self._select_tool(CanvasTool.ERASE))
        self.pan_button.clicked.connect(lambda: self._select_tool(CanvasTool.PAN))
        tool_grid.addWidget(self.add_button, 0, 0)
        tool_grid.addWidget(self.erase_button, 0, 1)
        tool_grid.addWidget(self.pan_button, 1, 0, 1, 2)
        editor_layout.addLayout(tool_grid)

        brush_form = QFormLayout()
        self.brush_slider = QSlider(Qt.Orientation.Horizontal)
        self.brush_slider.setRange(MIN_BRUSH_SIZE, MAX_BRUSH_SIZE)
        self.brush_slider.setValue(DEFAULT_BRUSH_SIZE)
        self.brush_spin = QSpinBox()
        self.brush_spin.setRange(MIN_BRUSH_SIZE, MAX_BRUSH_SIZE)
        self.brush_spin.setValue(DEFAULT_BRUSH_SIZE)
        self.brush_slider.valueChanged.connect(self.brush_spin.setValue)
        self.brush_spin.valueChanged.connect(self.brush_slider.setValue)
        self.brush_slider.valueChanged.connect(self.canvas.set_brush_size)
        brush_form.addRow("画笔大小", self.brush_slider)
        brush_form.addRow("像素", self.brush_spin)
        self.shape_combo = QComboBox()
        self.shape_combo.addItem("圆形硬边", BrushShape.CIRCLE.value)
        self.shape_combo.addItem("方形硬边", BrushShape.SQUARE.value)
        self.shape_combo.currentIndexChanged.connect(self._set_brush_shape)
        brush_form.addRow("画笔形状", self.shape_combo)
        editor_layout.addLayout(brush_form)
        layout.addWidget(editor_box)

        history_box = QGroupBox("历史与基础操作")
        history_grid = QGridLayout(history_box)
        self.undo_button = QPushButton("撤销 (Ctrl+Z)")
        self.undo_button.clicked.connect(self.undo_mask)
        self.redo_button = QPushButton("重做 (Ctrl+Y)")
        self.redo_button.clicked.connect(self.redo_mask)
        history_grid.addWidget(self.undo_button, 0, 0)
        history_grid.addWidget(self.redo_button, 0, 1)
        restore_button = QPushButton("恢复初始")
        restore_button.clicked.connect(self.restore_initial_mask)
        clear_button = QPushButton("全部背景")
        clear_button.clicked.connect(self.clear_mask)
        foreground_button = QPushButton("全部前景")
        foreground_button.clicked.connect(self.set_all_foreground)
        invert_button = QPushButton("掩码取反")
        invert_button.clicked.connect(self.invert_mask)
        history_grid.addWidget(restore_button, 1, 0)
        history_grid.addWidget(clear_button, 1, 1)
        history_grid.addWidget(foreground_button, 2, 0)
        history_grid.addWidget(invert_button, 2, 1)
        layout.addWidget(history_box)

        display_box = QGroupBox("显示设置")
        display_layout = QFormLayout(display_box)
        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(0, 100)
        self.opacity_slider.setValue(DEFAULT_OVERLAY_OPACITY)
        self.opacity_slider.valueChanged.connect(self._set_overlay_opacity)
        display_layout.addRow("掩码透明度", self.opacity_slider)
        self.mask_color_combo = QComboBox()
        for name, color in MASK_COLORS:
            self.mask_color_combo.addItem(name, color)
        self.mask_color_combo.currentIndexChanged.connect(self._set_overlay_color)
        display_layout.addRow("掩码颜色", self.mask_color_combo)
        self.show_original_checkbox = QCheckBox("显示原图 (O)")
        self.show_original_checkbox.setChecked(True)
        self.show_original_checkbox.toggled.connect(self.canvas.set_original_visible)
        self.show_mask_checkbox = QCheckBox("显示掩码 (M)")
        self.show_mask_checkbox.setChecked(True)
        self.show_mask_checkbox.toggled.connect(self.canvas.set_mask_visible)
        self.show_boundary_checkbox = QCheckBox("显示边界 (C)")
        self.show_boundary_checkbox.toggled.connect(self.canvas.set_boundary_visible)
        display_layout.addRow(self.show_original_checkbox)
        display_layout.addRow(self.show_mask_checkbox)
        display_layout.addRow(self.show_boundary_checkbox)
        layout.addWidget(display_box)

        view_box = QGroupBox("视图")
        view_layout = QGridLayout(view_box)
        fit_button = QPushButton("适应窗口 (F)")
        fit_button.clicked.connect(self.canvas.fit_to_window)
        one_button = QPushButton("1:1 显示 (1)")
        one_button.clicked.connect(self.canvas.one_to_one)
        zoom_in_button = QPushButton("放大")
        zoom_in_button.clicked.connect(self.canvas.zoom_in)
        zoom_out_button = QPushButton("缩小")
        zoom_out_button.clicked.connect(self.canvas.zoom_out)
        self.zoom_label = QLabel("缩放：-")
        view_layout.addWidget(fit_button, 0, 0, 1, 2)
        view_layout.addWidget(one_button, 1, 0, 1, 2)
        view_layout.addWidget(zoom_in_button, 2, 0)
        view_layout.addWidget(zoom_out_button, 2, 1)
        view_layout.addWidget(self.zoom_label, 3, 0, 1, 2)
        layout.addWidget(view_box)

        process_box = QGroupBox("后处理（主动执行）")
        process_layout = QGridLayout(process_box)
        self.small_area_spin = QSpinBox()
        self.small_area_spin.setRange(1, 10_000_000)
        self.small_area_spin.setValue(50)
        remove_button = QPushButton("删除小区域")
        remove_button.clicked.connect(self.remove_small_regions)
        process_layout.addWidget(QLabel("最小面积"), 0, 0)
        process_layout.addWidget(self.small_area_spin, 0, 1)
        process_layout.addWidget(remove_button, 1, 0, 1, 2)

        self.hole_area_spin = QSpinBox()
        self.hole_area_spin.setRange(1, 10_000_000)
        self.hole_area_spin.setValue(100)
        fill_button = QPushButton("填充小孔洞")
        fill_button.clicked.connect(self.fill_holes)
        process_layout.addWidget(QLabel("最大孔洞"), 2, 0)
        process_layout.addWidget(self.hole_area_spin, 2, 1)
        process_layout.addWidget(fill_button, 3, 0, 1, 2)

        self.kernel_combo = QComboBox()
        for size in (3, 5, 7):
            self.kernel_combo.addItem(f"{size} × {size}", size)
        open_button = QPushButton("开运算")
        open_button.clicked.connect(self.open_mask)
        close_button = QPushButton("闭运算")
        close_button.clicked.connect(self.close_mask)
        process_layout.addWidget(QLabel("形态学核"), 4, 0)
        process_layout.addWidget(self.kernel_combo, 4, 1)
        process_layout.addWidget(open_button, 5, 0)
        process_layout.addWidget(close_button, 5, 1)
        binary_button = QPushButton("二值化当前掩码")
        binary_button.clicked.connect(self.binarize_current_mask)
        process_layout.addWidget(binary_button, 6, 0, 1, 2)
        layout.addWidget(process_box)

        statistics_box = QGroupBox("当前掩码统计")
        statistics_layout = QVBoxLayout(statistics_box)
        self.foreground_label = QLabel("前景像素：-")
        self.background_label = QLabel("背景像素：-")
        self.foreground_ratio_label = QLabel("前景比例：-")
        statistics_layout.addWidget(self.foreground_label)
        statistics_layout.addWidget(self.background_label)
        statistics_layout.addWidget(self.foreground_ratio_label)
        layout.addWidget(statistics_box)

        save_box = QGroupBox("保存")
        save_layout = QVBoxLayout(save_box)
        self.auto_save_checkbox = QCheckBox("切换或退出时自动保存")
        save_layout.addWidget(self.auto_save_checkbox)
        self.save_button = QPushButton("保存当前掩码 (Ctrl+S)")
        self.save_button.clicked.connect(self.save_current_mask)
        save_layout.addWidget(self.save_button)
        self.batch_save_button = QPushButton("批量导出全部 (Ctrl+Shift+S)")
        self.batch_save_button.clicked.connect(self.batch_export_masks)
        save_layout.addWidget(self.batch_save_button)
        layout.addWidget(save_box)
        layout.addStretch(1)

        scroll.setWidget(body)
        return scroll

    def _add_path_row(
        self,
        layout: QGridLayout,
        row: int,
        label: str,
        dialog_title: str,
    ) -> QLineEdit:
        layout.addWidget(QLabel(label), row, 0)
        line_edit = QLineEdit()
        line_edit.setReadOnly(True)
        layout.addWidget(line_edit, row, 1)
        button = QPushButton("选择")
        button.clicked.connect(
            lambda checked=False, edit=line_edit, title=dialog_title: (
                self._choose_directory(edit, title)
            )
        )
        layout.addWidget(button, row, 2)
        return line_edit

    def _build_menus(self) -> None:
        file_menu = self.menuBar().addMenu("文件")
        open_project_action = QAction("打开项目文件", self)
        open_project_action.setShortcut(QKeySequence.StandardKey.Open)
        open_project_action.triggered.connect(self.open_project_file)
        file_menu.addAction(open_project_action)
        save_project_action = QAction("保存项目文件", self)
        save_project_action.triggered.connect(self.save_project_file)
        file_menu.addAction(save_project_action)
        save_project_as_action = QAction("项目另存为", self)
        save_project_as_action.triggered.connect(
            lambda: self.save_project_file(save_as=True)
        )
        file_menu.addAction(save_project_as_action)
        file_menu.addSeparator()

        select_images = QAction("选择原图文件夹", self)
        select_images.triggered.connect(
            lambda: self._choose_directory(self.images_edit, "选择原图文件夹")
        )
        file_menu.addAction(select_images)
        select_masks = QAction("选择预测掩码文件夹", self)
        select_masks.triggered.connect(
            lambda: self._choose_directory(self.masks_edit, "选择预测掩码文件夹")
        )
        file_menu.addAction(select_masks)
        select_output = QAction("选择输出文件夹", self)
        select_output.triggered.connect(
            lambda: self._choose_directory(self.output_edit, "选择修正掩码输出文件夹")
        )
        file_menu.addAction(select_output)
        file_menu.addAction("加载项目", self.load_project)
        file_menu.addSeparator()

        save_action = QAction("保存当前掩码", self)
        save_action.setShortcut(QKeySequence.StandardKey.Save)
        save_action.triggered.connect(self.save_current_mask)
        file_menu.addAction(save_action)
        batch_action = QAction("批量导出全部掩码", self)
        batch_action.setShortcut("Ctrl+Shift+S")
        batch_action.triggered.connect(self.batch_export_masks)
        file_menu.addAction(batch_action)
        file_menu.addSeparator()
        file_menu.addAction("退出", self.close)

        edit_menu = self.menuBar().addMenu("编辑")
        self.undo_action = QAction("撤销", self)
        self.undo_action.setShortcut(QKeySequence.StandardKey.Undo)
        self.undo_action.triggered.connect(self.undo_mask)
        edit_menu.addAction(self.undo_action)
        self.redo_action = QAction("重做", self)
        self.redo_action.setShortcut("Ctrl+Y")
        self.redo_action.triggered.connect(self.redo_mask)
        edit_menu.addAction(self.redo_action)
        edit_menu.addSeparator()
        edit_menu.addAction("恢复初始预测掩码", self.restore_initial_mask)
        edit_menu.addAction("全部设置为背景", self.clear_mask)
        edit_menu.addAction("全部设置为前景", self.set_all_foreground)
        edit_menu.addAction("掩码取反", self.invert_mask)

        view_menu = self.menuBar().addMenu("视图")
        view_menu.addAction("放大", self.canvas.zoom_in, QKeySequence.StandardKey.ZoomIn)
        view_menu.addAction("缩小", self.canvas.zoom_out, QKeySequence.StandardKey.ZoomOut)
        fit_action = QAction("适应窗口", self)
        fit_action.setShortcut("F")
        fit_action.triggered.connect(self.canvas.fit_to_window)
        view_menu.addAction(fit_action)
        one_action = QAction("1:1 显示", self)
        one_action.setShortcut("1")
        one_action.triggered.connect(self.canvas.one_to_one)
        view_menu.addAction(one_action)
        self.original_action = QAction("显示原图", self)
        self.original_action.setShortcut("O")
        self.original_action.setCheckable(True)
        self.original_action.setChecked(True)
        self.original_action.toggled.connect(self.show_original_checkbox.setChecked)
        self.show_original_checkbox.toggled.connect(self.original_action.setChecked)
        view_menu.addAction(self.original_action)
        self.mask_action = QAction("显示掩码", self)
        self.mask_action.setShortcut("M")
        self.mask_action.setCheckable(True)
        self.mask_action.setChecked(True)
        self.mask_action.toggled.connect(self.show_mask_checkbox.setChecked)
        self.show_mask_checkbox.toggled.connect(self.mask_action.setChecked)
        view_menu.addAction(self.mask_action)
        self.boundary_action = QAction("显示边界轮廓", self)
        self.boundary_action.setShortcut("C")
        self.boundary_action.setCheckable(True)
        self.boundary_action.toggled.connect(self.show_boundary_checkbox.setChecked)
        self.show_boundary_checkbox.toggled.connect(self.boundary_action.setChecked)
        view_menu.addAction(self.boundary_action)

        tools_menu = self.menuBar().addMenu("工具")
        for text, shortcut, tool in (
            ("补充掩码", "B", CanvasTool.ADD),
            ("删除掩码", "E", CanvasTool.ERASE),
            ("平移工具", "H", CanvasTool.PAN),
        ):
            action = QAction(text, self)
            action.setShortcut(shortcut)
            action.triggered.connect(
                lambda checked=False, selected=tool: self._select_tool(selected)
            )
            tools_menu.addAction(action)
        tools_menu.addSeparator()
        tools_menu.addAction("二值化当前掩码", self.binarize_current_mask)
        tools_menu.addAction("删除小连通区域", self.remove_small_regions)
        tools_menu.addAction("填充小孔洞", self.fill_holes)
        tools_menu.addAction("开运算", self.open_mask)
        tools_menu.addAction("闭运算", self.close_mask)

        decrease_brush = QAction("减小画笔", self)
        decrease_brush.setShortcut("[")
        decrease_brush.triggered.connect(lambda: self._adjust_brush(-1))
        self.addAction(decrease_brush)
        increase_brush = QAction("增大画笔", self)
        increase_brush.setShortcut("]")
        increase_brush.triggered.connect(lambda: self._adjust_brush(1))
        self.addAction(increase_brush)
        previous_action = QAction("上一张", self)
        previous_action.setShortcuts(["A", "PgUp"])
        previous_action.triggered.connect(self.show_previous)
        self.addAction(previous_action)
        next_action = QAction("下一张", self)
        next_action.setShortcuts(["D", "PgDown"])
        next_action.triggered.connect(self.show_next)
        self.addAction(next_action)

        help_menu = self.menuBar().addMenu("帮助")
        help_menu.addAction("快捷键说明", self._show_shortcuts)
        help_menu.addAction("软件使用说明", self._show_user_guide)
        help_menu.addAction("关于软件", self._show_about)

    def _connect_canvas(self) -> None:
        self.canvas.maskChanged.connect(self._on_mask_changed)
        self.canvas.zoomChanged.connect(self._on_zoom_changed)
        self.canvas.cursorInfoChanged.connect(self._on_cursor_info)
        self.canvas.brushSizeChanged.connect(self.brush_slider.setValue)

    def _choose_directory(self, line_edit: QLineEdit, title: str) -> None:
        selected = QFileDialog.getExistingDirectory(self, title, line_edit.text())
        if selected:
            line_edit.setText(selected)

    def load_project(
        self,
        *,
        current_index: int = 0,
        saved_names: set[str] | None = None,
        modified_names: set[str] | None = None,
        skip_leave_check: bool = False,
    ) -> bool:
        if self.items and not skip_leave_check:
            if not self._can_leave_current("重新加载项目"):
                return False

        images_dir = Path(self.images_edit.text().strip())
        masks_dir = Path(self.masks_edit.text().strip())
        output_text = self.output_edit.text().strip()
        output_dir = Path(output_text) if output_text else None
        if not images_dir.is_dir():
            self._show_error("原图文件夹不存在，请重新选择。")
            return False
        if not masks_dir.is_dir():
            self._show_error("预测掩码文件夹不存在，请重新选择。")
            return False

        try:
            items = match_image_mask_items(
                images_dir,
                masks_dir,
                output_dir=output_dir,
                custom_suffix=self.suffix_edit.text().strip(),
            )
        except OSError as exc:
            LOGGER.exception("扫描项目文件夹失败")
            self._show_error(f"扫描文件夹失败：{exc}")
            return False
        if not items:
            self._show_error("原图文件夹中没有支持的图片。")
            return False

        saved_names = saved_names or set()
        modified_names = modified_names or set()
        if output_dir is not None:
            for item in items:
                output_path = output_dir / f"{item.file_stem}.png"
                if output_path.is_file():
                    item.output_path = output_path
                item.is_saved = (
                    item.image_path.name in saved_names and output_path.is_file()
                )
                item.is_modified = item.image_path.name in modified_names

        self.items = items
        self.current_index = min(max(0, current_index), len(items) - 1)
        self._current_loaded_path = None
        self._mask_cache.clear()
        self._initial_masks.clear()
        self._saved_masks.clear()
        self._histories.clear()
        self.jump_spin.setRange(1, len(items))
        self.jump_spin.setEnabled(True)
        self.file_list.set_items(self.items, self.current_index)
        self._show_current()
        matched = sum(item.mask_path is not None for item in items)
        self.statusBar().showMessage(
            f"已加载 {len(items)} 张图片，匹配到 {matched} 张掩码"
        )
        LOGGER.info(
            "项目加载完成 images=%s masks=%s output=%s total=%d matched=%d",
            images_dir,
            masks_dir,
            output_dir,
            len(items),
            matched,
        )
        return True

    def show_previous(self) -> None:
        self._switch_to_index(self.current_index - 1)

    def show_next(self) -> None:
        self._switch_to_index(self.current_index + 1)

    def _jump_to_selected(self) -> None:
        self._switch_to_index(self.jump_spin.value() - 1)

    def _switch_to_index(self, target_index: int) -> None:
        if not (0 <= target_index < len(self.items)):
            return
        if target_index == self.current_index:
            self.file_list.refresh(self.current_index)
            return
        if not self._can_leave_current("切换图片"):
            self.file_list.refresh(self.current_index)
            return
        self._cache_current_mask()
        self.current_index = target_index
        self._show_current()

    def _can_leave_current(self, action_name: str) -> bool:
        if not (0 <= self.current_index < len(self.items)):
            return True
        item = self.items[self.current_index]
        if not item.is_modified or item.is_saved:
            return True
        if self.auto_save_checkbox.isChecked():
            return self.save_current_mask(show_success=False)

        box = QMessageBox(self)
        box.setWindowTitle("当前掩码尚未保存")
        box.setIcon(QMessageBox.Icon.Warning)
        box.setText(f"当前图片已修改但尚未保存，是否在{action_name}前保存？")
        save_button = box.addButton("保存并继续", QMessageBox.ButtonRole.AcceptRole)
        continue_button = box.addButton(
            "不保存直接继续",
            QMessageBox.ButtonRole.DestructiveRole,
        )
        cancel_button = box.addButton("取消", QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(save_button)
        box.exec()
        clicked = box.clickedButton()
        if clicked is save_button:
            return self.save_current_mask(show_success=False)
        if clicked is continue_button:
            return True
        if clicked is cancel_button:
            return False
        return False

    def _cache_current_mask(self) -> None:
        if self._current_loaded_path is None:
            return
        mask = self.canvas.mask_copy()
        if mask is not None:
            self._mask_cache[self._current_loaded_path] = mask

    def _load_saved_output(
        self,
        item: ImageMaskItem,
        expected_shape: tuple[int, int],
    ) -> np.ndarray | None:
        if not item.is_saved or item.output_path is None:
            return None
        try:
            mask = normalize_mask(read_image_unicode(item.output_path))
            if mask.shape != expected_shape:
                raise ValueError(
                    f"已保存掩码尺寸 {mask.shape[::-1]} 与原图尺寸 "
                    f"{expected_shape[::-1]} 不一致"
                )
            return mask
        except (OSError, ValueError):
            LOGGER.exception("读取已保存掩码失败：%s", item.output_path)
            item.is_saved = False
            return None

    def _show_current(self) -> None:
        self._current_loaded_path = None
        if not (0 <= self.current_index < len(self.items)):
            self.canvas.set_message("没有可显示的图片")
            self._update_navigation()
            return

        item = self.items[self.current_index]
        try:
            loaded = load_image_mask_item(item)
        except MaskSizeMismatchError as exc:
            item.image_size = exc.image_size
            item.mask_size = exc.mask_size
            item.match_status = MatchStatus.SIZE_MISMATCH
            answer = QMessageBox.question(
                self,
                "掩码尺寸不一致",
                (
                    f"原图尺寸：{exc.image_size[0]} × {exc.image_size[1]}\n"
                    f"掩码尺寸：{exc.mask_size[0]} × {exc.mask_size[1]}\n\n"
                    "是否使用最近邻插值将掩码缩放到原图尺寸？"
                ),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                blank_mask = np.zeros(exc.image_rgb.shape[:2], dtype=np.uint8)
                self.canvas.set_content(
                    exc.image_rgb,
                    blank_mask,
                    self._selected_mask_color(),
                    self.opacity_slider.value(),
                    editable=False,
                )
                self._update_current_labels(item, "尺寸不匹配（未缩放，不可编辑）")
                self._update_mask_statistics(blank_mask)
                self._refresh_project_views()
                LOGGER.warning("用户拒绝缩放尺寸不匹配掩码：%s", item.image_path)
                return
            loaded = load_image_mask_item(item, resize_mismatch=True)
        except (OSError, ValueError) as exc:
            item.match_status = MatchStatus.READ_FAILED
            item.error_message = str(exc)
            self.canvas.set_message(f"读取失败\n{item.image_path.name}")
            self._update_current_labels(item, f"读取失败：{exc}")
            self._refresh_project_views()
            LOGGER.exception("图片或掩码读取失败：%s", item.image_path)
            return

        item.image_size = loaded.image_size
        item.mask_size = loaded.mask_size
        self._initial_masks.setdefault(item.image_path, loaded.mask.copy())
        display_mask = self._mask_cache.get(item.image_path)
        if display_mask is None:
            saved_mask = self._load_saved_output(item, loaded.mask.shape)
            if saved_mask is not None:
                display_mask = saved_mask
                self._saved_masks[item.image_path] = saved_mask.copy()
            else:
                display_mask = loaded.mask

        self._mask_cache[item.image_path] = display_mask.copy()
        self._histories.setdefault(item.image_path, MaskHistory(display_mask))
        self.canvas.set_content(
            loaded.image_rgb,
            display_mask,
            self._selected_mask_color(),
            self.opacity_slider.value(),
        )
        self._current_loaded_path = item.image_path
        self._update_item_state(item, display_mask)
        status = self._item_status(item)
        if loaded.was_resized and not item.is_modified:
            status = "尺寸不匹配（已最近邻缩放）"
        self._update_current_labels(item, status)
        self._update_mask_statistics(display_mask)
        self._refresh_project_views()
        LOGGER.info("当前图片读取完成：%s", item.image_path)

    def _item_status(self, item: ImageMaskItem) -> str:
        if item.is_saved:
            return "已保存"
        if item.is_modified:
            return "已修改"
        return item.match_status.value

    def _update_item_state(self, item: ImageMaskItem, mask: np.ndarray) -> None:
        initial = self._initial_masks.get(item.image_path)
        saved = self._saved_masks.get(item.image_path)
        item.is_modified = initial is not None and not np.array_equal(mask, initial)
        item.is_saved = saved is not None and np.array_equal(mask, saved)

    def _record_current_mask(self, mask: np.ndarray, message: str) -> None:
        if not (0 <= self.current_index < len(self.items)):
            return
        item = self.items[self.current_index]
        if self._current_loaded_path != item.image_path:
            return
        binary = binary_mask(mask)
        self._mask_cache[item.image_path] = binary
        self._update_item_state(item, binary)
        self._update_current_labels(item, self._item_status(item))
        self._update_mask_statistics(binary)
        self._refresh_project_views()
        self.statusBar().showMessage(message)

    def _on_mask_changed(self) -> None:
        if not (0 <= self.current_index < len(self.items)):
            return
        item = self.items[self.current_index]
        mask = self.canvas.mask_copy()
        if mask is None or self._current_loaded_path != item.image_path:
            return
        history = self._histories.setdefault(item.image_path, MaskHistory(mask))
        history.push(mask)
        self._record_current_mask(mask, "当前掩码已修改，尚未保存")

    def _apply_mask_operation(
        self,
        operation_name: str,
        operation: Callable[[np.ndarray], np.ndarray],
    ) -> bool:
        if not (0 <= self.current_index < len(self.items)):
            self._show_error("当前没有可编辑的掩码。")
            return False
        item = self.items[self.current_index]
        if self._current_loaded_path != item.image_path:
            self._show_error("当前图片未成功加载，不能执行该操作。")
            return False
        current = self.canvas.mask_copy()
        if current is None:
            return False
        try:
            result = binary_mask(operation(current.copy()))
        except ValueError as exc:
            self._show_error(f"{operation_name}失败：{exc}")
            return False
        history = self._histories.setdefault(item.image_path, MaskHistory(current))
        if not history.push(result):
            self.statusBar().showMessage(f"{operation_name}未改变当前掩码")
            return False
        self.canvas.replace_mask(result)
        self._record_current_mask(result, f"{operation_name}完成，可撤销")
        LOGGER.info("%s：%s", operation_name, item.image_path)
        return True

    def _confirm_operation(
        self,
        title: str,
        text: str,
        operation: Callable[[np.ndarray], np.ndarray],
    ) -> bool:
        answer = QMessageBox.question(
            self,
            title,
            text,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return False
        return self._apply_mask_operation(title, operation)

    def undo_mask(self) -> None:
        history = self._current_history()
        if history is None:
            return
        mask = history.undo()
        if mask is None:
            self.statusBar().showMessage("没有可撤销的操作")
            return
        self.canvas.replace_mask(mask)
        self._record_current_mask(mask, "已撤销上一次操作")

    def redo_mask(self) -> None:
        history = self._current_history()
        if history is None:
            return
        mask = history.redo()
        if mask is None:
            self.statusBar().showMessage("没有可重做的操作")
            return
        self.canvas.replace_mask(mask)
        self._record_current_mask(mask, "已重做上一次操作")

    def _current_history(self) -> MaskHistory | None:
        if not (0 <= self.current_index < len(self.items)):
            return None
        return self._histories.get(self.items[self.current_index].image_path)

    def restore_initial_mask(self) -> bool:
        if not (0 <= self.current_index < len(self.items)):
            return False
        initial = self._initial_masks.get(self.items[self.current_index].image_path)
        if initial is None:
            self._show_error("当前图片尚未成功加载。")
            return False
        return self._confirm_operation(
            "恢复初始预测掩码",
            "确定放弃当前结果并恢复到初始预测掩码吗？该操作可以撤销。",
            lambda mask: initial.copy(),
        )

    def clear_mask(self) -> bool:
        return self._confirm_operation(
            "全部设置为背景",
            "确定将当前掩码全部设置为背景（0）吗？该操作可以撤销。",
            lambda mask: np.zeros_like(mask),
        )

    def set_all_foreground(self) -> bool:
        return self._confirm_operation(
            "全部设置为前景",
            "确定将当前掩码全部设置为前景（255）吗？该操作可以撤销。",
            lambda mask: np.full_like(mask, 255),
        )

    def invert_mask(self) -> bool:
        return self._confirm_operation(
            "掩码取反",
            "确定对当前二值掩码取反吗？该操作可以撤销。",
            lambda mask: 255 - binary_mask(mask),
        )

    def binarize_current_mask(self) -> bool:
        return self._apply_mask_operation("二值化当前掩码", binary_mask)

    def remove_small_regions(self) -> bool:
        threshold = self.small_area_spin.value()
        return self._apply_mask_operation(
            "删除小连通区域",
            lambda mask: remove_small_components(mask, threshold),
        )

    def fill_holes(self) -> bool:
        threshold = self.hole_area_spin.value()
        return self._apply_mask_operation(
            "填充小孔洞",
            lambda mask: fill_small_holes(mask, threshold),
        )

    def open_mask(self) -> bool:
        kernel = int(self.kernel_combo.currentData())
        return self._apply_mask_operation(
            "开运算",
            lambda mask: morphology(mask, "open", kernel),
        )

    def close_mask(self) -> bool:
        kernel = int(self.kernel_combo.currentData())
        return self._apply_mask_operation(
            "闭运算",
            lambda mask: morphology(mask, "close", kernel),
        )

    def save_current_mask(self, *, show_success: bool = True) -> bool:
        del show_success
        if not (0 <= self.current_index < len(self.items)):
            self._show_error("当前没有可保存的图片。")
            return False
        item = self.items[self.current_index]
        if self._current_loaded_path != item.image_path or item.image_size is None:
            self._show_error("当前图片未成功加载，不能保存掩码。")
            return False

        output_text = self.output_edit.text().strip()
        if not output_text:
            self._show_error("请先选择输出文件夹。")
            return False
        output_dir = Path(output_text)
        if not output_dir.is_dir():
            self._show_error("输出文件夹不存在，请先选择可写入的输出文件夹。")
            return False
        mask = self.canvas.mask_copy()
        if mask is None:
            self._show_error("当前没有可保存的掩码。")
            return False

        output_path = output_dir / f"{item.file_stem}.png"
        protected_paths = [item.image_path]
        if item.mask_path is not None:
            protected_paths.append(item.mask_path)
        if any(
            paths_refer_to_same_location(output_path, protected)
            for protected in protected_paths
        ):
            self._show_error("输出路径不能覆盖原图或原预测掩码，请更换输出文件夹。")
            return False

        try:
            result = export_binary_mask(
                mask,
                output_path,
                expected_size=item.image_size,
            )
        except MaskExportError as exc:
            item.is_saved = False
            self._show_error(f"保存掩码失败：{exc}")
            self._refresh_project_views()
            LOGGER.exception("保存掩码失败：%s", output_path)
            return False

        binary = binary_mask(mask)
        self._mask_cache[item.image_path] = binary
        self._saved_masks[item.image_path] = binary.copy()
        self.canvas.replace_mask(binary)
        item.output_path = output_path
        self._update_item_state(item, binary)
        self._update_current_labels(item, "已保存")
        self._update_mask_statistics(binary)
        self._refresh_project_views()
        message = f"保存成功：{result.output_path}，前景像素 {result.foreground_pixels}"
        self.statusBar().showMessage(message)
        LOGGER.info("掩码保存成功：%s", result.output_path)
        return True

    def batch_export_masks(self) -> BatchExportSummary | None:
        if not self.items:
            self._show_error("当前没有可导出的项目。")
            return None
        output_text = self.output_edit.text().strip()
        if not output_text:
            self._show_error("请先选择输出文件夹。")
            return None
        output_dir = Path(output_text)
        if not output_dir.is_dir():
            self._show_error("输出文件夹不存在，请重新选择。")
            return None

        self._cache_current_mask()
        modified = sum(item.is_modified for item in self.items)
        missing = sum(item.mask_path is None for item in self.items)
        confirmation = QMessageBox.question(
            self,
            "确认批量导出",
            (
                f"总文件数：{len(self.items)}\n"
                f"已修改：{modified}\n"
                f"未修改：{len(self.items) - modified}\n"
                f"缺少原始掩码：{missing}\n"
                f"输出目录：{output_dir}\n\n"
                "是否开始批量导出？"
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if confirmation != QMessageBox.StandardButton.Yes:
            return None

        progress = QProgressDialog(
            "正在导出掩码...",
            "取消",
            0,
            len(self.items),
            self,
        )
        progress.setWindowTitle("批量导出")
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(0)
        progress.setValue(0)

        def update_progress(
            current: int,
            total: int,
            item: ImageMaskItem,
        ) -> None:
            progress.setLabelText(
                f"正在处理 {current}/{total}：{item.image_path.name}"
            )
            progress.setValue(current)
            QApplication.processEvents()

        summary = export_all_masks(
            self.items,
            self._mask_cache,
            output_dir,
            progress_callback=update_progress,
            cancel_check=progress.wasCanceled,
        )
        progress.close()
        if 0 <= self.current_index < len(self.items):
            current_item = self.items[self.current_index]
            current_mask = self.canvas.mask_copy()
            if current_mask is not None and current_item.is_saved:
                self._saved_masks[current_item.image_path] = current_mask.copy()
                self._update_item_state(current_item, current_mask)
            self._update_current_labels(current_item, self._item_status(current_item))
        self._refresh_project_views()

        details = ""
        if summary.failures:
            preview = "\n".join(
                f"- {failure.image_path.name}: {failure.error}"
                for failure in summary.failures[:5]
            )
            details = f"\n\n失败示例：\n{preview}"
        message = (
            f"成功：{summary.success}\n"
            f"失败：{summary.failed}\n"
            f"跳过：{summary.skipped}\n"
            f"输出目录：{output_dir}"
            f"{details}"
        )
        if summary.failed:
            QMessageBox.warning(self, "批量导出完成（存在失败）", message)
            LOGGER.warning(
                "批量导出完成 success=%d failed=%d skipped=%d",
                summary.success,
                summary.failed,
                summary.skipped,
            )
        else:
            QMessageBox.information(self, "批量导出完成", message)
            LOGGER.info(
                "批量导出完成 success=%d skipped=%d",
                summary.success,
                summary.skipped,
            )
        self.statusBar().showMessage(
            f"批量导出完成：成功 {summary.success}，失败 {summary.failed}，"
            f"跳过 {summary.skipped}"
        )
        return summary

    def _make_project_state(self) -> ProjectState:
        return ProjectState(
            images_dir=self.images_edit.text().strip(),
            masks_dir=self.masks_edit.text().strip(),
            output_dir=self.output_edit.text().strip(),
            current_index=max(0, self.current_index),
            saved_images=[
                item.image_path.name for item in self.items if item.is_saved
            ],
            modified_images=[
                item.image_path.name for item in self.items if item.is_modified
            ],
            mask_suffix=self.suffix_edit.text().strip(),
            mask_color=self._selected_mask_color(),
            mask_opacity=self.opacity_slider.value(),
            brush_size=self.brush_slider.value(),
            auto_save=self.auto_save_checkbox.isChecked(),
        )

    def save_project_file(self, *, save_as: bool = False) -> bool:
        if not self.items:
            self._show_error("请先加载项目。")
            return False
        unsaved = [
            item.image_path.name
            for item in self.items
            if item.is_modified and not item.is_saved
        ]
        if unsaved:
            self._show_error(
                "项目 JSON 不包含掩码图像数据。请先保存当前掩码或批量导出全部，"
                "再保存项目文件。"
            )
            return False

        path = self._project_path
        if save_as or path is None:
            selected, _ = QFileDialog.getSaveFileName(
                self,
                "保存项目文件",
                str(path or Path(self.images_edit.text()).parent / "mask_project.json"),
                "掩码项目 (*.json)",
            )
            if not selected:
                return False
            path = Path(selected)
            if path.suffix.lower() != ".json":
                path = path.with_suffix(".json")
        try:
            save_project_state(path, self._make_project_state())
        except ProjectStateError as exc:
            self._show_error(str(exc))
            LOGGER.exception("项目文件保存失败：%s", path)
            return False
        self._project_path = path
        self.statusBar().showMessage(f"项目文件已保存：{path}")
        LOGGER.info("项目文件保存成功：%s", path)
        return True

    def open_project_file(self) -> bool:
        if self.items and not self._can_leave_current("打开其他项目"):
            return False
        selected, _ = QFileDialog.getOpenFileName(
            self,
            "打开项目文件",
            "",
            "掩码项目 (*.json);;所有文件 (*.*)",
        )
        if not selected:
            return False
        path = Path(selected)
        try:
            state = load_project_state(path)
        except ProjectStateError as exc:
            self._show_error(str(exc))
            LOGGER.exception("项目文件读取失败：%s", path)
            return False

        self.images_edit.setText(state.images_dir)
        self.masks_edit.setText(state.masks_dir)
        self.output_edit.setText(state.output_dir)
        self.suffix_edit.setText(state.mask_suffix)
        self.opacity_slider.setValue(state.mask_opacity)
        self.brush_slider.setValue(state.brush_size)
        self.auto_save_checkbox.setChecked(state.auto_save)
        self._select_mask_color(state.mask_color)
        loaded = self.load_project(
            current_index=state.current_index,
            saved_names=set(state.saved_images),
            modified_names=set(state.modified_images),
            skip_leave_check=True,
        )
        if loaded:
            self._project_path = path
            self.statusBar().showMessage(f"项目已恢复：{path}")
            LOGGER.info("项目文件恢复成功：%s", path)
        return loaded

    def _selected_mask_color(self) -> tuple[int, int, int]:
        data = self.mask_color_combo.currentData()
        return tuple(int(value) for value in data)

    def _select_mask_color(self, color: tuple[int, int, int]) -> None:
        for index in range(self.mask_color_combo.count()):
            data = tuple(int(value) for value in self.mask_color_combo.itemData(index))
            if data == tuple(color):
                self.mask_color_combo.setCurrentIndex(index)
                return

    def _set_overlay_opacity(self, value: int) -> None:
        self.canvas.set_overlay_opacity(value)
        self.statusBar().showMessage(f"掩码透明度：{value}%")

    def _set_overlay_color(self) -> None:
        self.canvas.set_overlay_color(self._selected_mask_color())

    def _select_tool(self, tool: CanvasTool) -> None:
        self.canvas.set_tool(tool)
        button_by_tool = {
            CanvasTool.ADD: self.add_button,
            CanvasTool.ERASE: self.erase_button,
            CanvasTool.PAN: self.pan_button,
        }
        button_by_tool[tool].setChecked(True)
        names = {
            CanvasTool.ADD: "补充掩码",
            CanvasTool.ERASE: "删除掩码",
            CanvasTool.PAN: "平移",
        }
        self.tool_status_label.setText(f"工具：{names[tool]}")

    def _adjust_brush(self, delta: int) -> None:
        self.brush_slider.setValue(self.brush_slider.value() + delta)

    def _set_brush_shape(self) -> None:
        self.canvas.set_brush_shape(self.shape_combo.currentData())

    def _on_zoom_changed(self, percent: float) -> None:
        text = f"缩放：{percent:.1f}%"
        self.zoom_label.setText(text)
        self.zoom_status_label.setText(text)

    def _on_cursor_info(self, x: int, y: int, value: int) -> None:
        if x < 0:
            self.coordinate_status_label.setText("坐标：-")
        else:
            self.coordinate_status_label.setText(
                f"坐标：({x}, {y}) 掩码：{value}"
            )

    def _update_mask_statistics(self, mask: np.ndarray | None) -> None:
        if mask is None:
            self.foreground_label.setText("前景像素：-")
            self.background_label.setText("背景像素：-")
            self.foreground_ratio_label.setText("前景比例：-")
            return
        foreground = int(np.count_nonzero(mask))
        total = int(mask.size)
        self.foreground_label.setText(f"前景像素：{foreground:,}")
        self.background_label.setText(f"背景像素：{total - foreground:,}")
        ratio = foreground / total * 100.0 if total else 0.0
        self.foreground_ratio_label.setText(f"前景比例：{ratio:.2f}%")

    def _update_current_labels(self, item: ImageMaskItem, status: str) -> None:
        image_size = (
            f"{item.image_size[0]}×{item.image_size[1]}"
            if item.image_size
            else "未知尺寸"
        )
        mask_name = item.mask_path.name if item.mask_path else "空白掩码"
        self.info_label.setText(
            f"{item.image_path.name} | {image_size} | {mask_name} | {status}"
        )
        self.position_label.setText(f"{self.current_index + 1} / {len(self.items)}")
        if self.items:
            self.jump_spin.setValue(self.current_index + 1)

    def _refresh_project_views(self) -> None:
        self.file_list.refresh(self.current_index)
        self._update_navigation()

    def _update_navigation(self) -> None:
        self.previous_button.setEnabled(self.current_index > 0)
        self.next_button.setEnabled(0 <= self.current_index < len(self.items) - 1)
        has_loaded = self._current_loaded_path is not None
        self.save_button.setEnabled(has_loaded)
        self.batch_save_button.setEnabled(bool(self.items))
        history = self._current_history()
        can_undo = history is not None and history.can_undo
        can_redo = history is not None and history.can_redo
        self.undo_button.setEnabled(can_undo)
        self.redo_button.setEnabled(can_redo)
        if hasattr(self, "undo_action"):
            self.undo_action.setEnabled(can_undo)
            self.redo_action.setEnabled(can_redo)
        if not self.items:
            self.position_label.setText("0 / 0")
            self._update_mask_statistics(None)

    def _show_error(self, message: str) -> None:
        QMessageBox.critical(self, "错误", message)
        self.statusBar().showMessage(message)
        LOGGER.error(message)

    def _show_shortcuts(self) -> None:
        QMessageBox.information(
            self,
            "快捷键说明",
            (
                "B：补充掩码    E：删除掩码    H：平移工具\n"
                "A / PageUp：上一张    D / PageDown：下一张\n"
                "Ctrl+S：保存当前    Ctrl+Shift+S：批量导出\n"
                "Ctrl+Z：撤销    Ctrl+Y：重做\n"
                "[ / ]：减小 / 增大画笔    Ctrl+滚轮：调整画笔\n"
                "F：适应窗口    1：1:1 显示\n"
                "M：显示/隐藏掩码    O：显示/隐藏原图\n"
                "C：显示/隐藏边界    Esc：取消当前绘制或平移"
            ),
        )

    def _show_user_guide(self) -> None:
        QMessageBox.information(
            self,
            "软件使用说明",
            (
                "1. 选择原图、预测掩码和输出文件夹，然后加载项目。\n"
                "2. 用 B/E 画笔补充或删除掩码，单次拖动可整体撤销。\n"
                "3. 后处理仅在主动点击后执行，所有结果均可撤销。\n"
                "4. Ctrl+S 保存当前，Ctrl+Shift+S 批量导出。\n"
                "5. 保存项目 JSON 前先保存掩码；JSON 仅记录路径和状态。\n\n"
                "输出始终是与原图同尺寸、值为 0/255 的单通道 PNG。"
            ),
        )

    def _show_about(self) -> None:
        QMessageBox.about(
            self,
            f"关于 {APP_NAME}",
            (
                "语义分割掩码辅助修正工具\n\n"
                "当前版本：1.0（开发阶段 4）\n"
                "全部处理在本地完成。"
            ),
        )

    def closeEvent(self, event: QCloseEvent) -> None:
        if not self.isVisible():
            event.accept()
            return
        if self._can_leave_current("退出程序"):
            LOGGER.info("程序窗口关闭")
            event.accept()
        else:
            event.ignore()
