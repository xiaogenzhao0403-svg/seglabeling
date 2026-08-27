from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QSplitter,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from app.brush_options import install_brush_options
from app.canvas_widget import CanvasTool, ImageCanvas
from app.file_list_widget import FileListWidget
from app.main_window import MainWindow as BaseMainWindow


class MainWindow(BaseMainWindow):
    """Professional workbench shell around the existing mask editor."""

    def __init__(self) -> None:
        self._workspace_mode_buttons: dict[CanvasTool, QToolButton] = {}
        self._ui_shortcuts: list[QShortcut] = []
        super().__init__()
        install_brush_options(self)
        self._sync_workspace_status()

    def _build_ui(self) -> None:
        central = QWidget(self)
        central.setObjectName("workbenchRoot")
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QFrame()
        header.setObjectName("workbenchHeader")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(18, 10, 14, 10)
        header_layout.setSpacing(12)

        brand = QLabel("MC")
        brand.setObjectName("brandMark")
        brand.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header_layout.addWidget(brand)

        title_stack = QVBoxLayout()
        title_stack.setSpacing(0)
        title = QLabel("掩码修正专业工作台")
        title.setObjectName("workbenchTitle")
        subtitle = QLabel("MASK CORRECTION  /  REVIEW  /  EXPORT")
        subtitle.setObjectName("workbenchSubtitle")
        title_stack.addWidget(title)
        title_stack.addWidget(subtitle)
        header_layout.addLayout(title_stack)
        header_layout.addStretch(1)

        self.task_status_badge = QLabel("未加载任务")
        self.task_status_badge.setObjectName("taskStatusBadge")
        self.task_status_badge.setProperty("state", "idle")
        header_layout.addWidget(self.task_status_badge)

        self.data_panel_toggle = self._make_header_toggle("数据栏", "Ctrl+Shift+D")
        self.task_panel_toggle = self._make_header_toggle(
            "任务队列",
            "Ctrl+Shift+L",
        )
        self.tools_panel_toggle = self._make_header_toggle(
            "工具属性",
            "Ctrl+Shift+R",
        )
        header_layout.addWidget(self.data_panel_toggle)
        header_layout.addWidget(self.task_panel_toggle)
        header_layout.addWidget(self.tools_panel_toggle)
        root.addWidget(header)

        project_bar = QFrame()
        project_bar.setObjectName("projectBar")
        project_layout = QVBoxLayout(project_bar)
        project_layout.setContentsMargins(14, 8, 14, 9)
        project_layout.setSpacing(7)

        project_header = QHBoxLayout()
        project_title = QLabel("数据源与输出")
        project_title.setObjectName("sectionTitle")
        project_header.addWidget(project_title)
        project_header.addStretch(1)
        project_hint = QLabel("输入只读 · 输出独立 · 支持中文路径")
        project_hint.setObjectName("mutedLabel")
        project_header.addWidget(project_hint)
        project_layout.addLayout(project_header)

        self.project_body = QFrame()
        self.project_body.setObjectName("projectBody")
        paths_grid = QGridLayout(self.project_body)
        paths_grid.setContentsMargins(0, 0, 0, 0)
        paths_grid.setHorizontalSpacing(9)
        paths_grid.setVerticalSpacing(6)

        self.images_edit = self._add_path_row(
            paths_grid,
            0,
            "原图",
            "选择原图文件夹",
        )
        self.masks_edit = self._add_path_row(
            paths_grid,
            1,
            "预测掩码",
            "选择预测掩码文件夹",
        )
        self.output_edit = self._add_path_row(
            paths_grid,
            2,
            "修正输出",
            "选择修正掩码输出文件夹",
        )
        paths_grid.addWidget(QLabel("匹配后缀"), 3, 0)
        self.suffix_edit = QLineEdit()
        self.suffix_edit.setPlaceholderText("可选，例如 _result")
        paths_grid.addWidget(self.suffix_edit, 3, 1)
        self.load_button = QPushButton("加载标注任务")
        self.load_button.setObjectName("primaryButton")
        self.load_button.clicked.connect(self.load_project)
        paths_grid.addWidget(self.load_button, 3, 2)
        project_layout.addWidget(self.project_body)
        root.addWidget(project_bar)

        self.workspace_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.workspace_splitter.setObjectName("workspaceSplitter")
        self.workspace_splitter.setChildrenCollapsible(False)

        self.task_panel = QFrame()
        self.task_panel.setObjectName("taskPanel")
        task_layout = QVBoxLayout(self.task_panel)
        task_layout.setContentsMargins(10, 10, 10, 10)
        task_layout.setSpacing(8)
        task_header = QHBoxLayout()
        task_title = QLabel("任务队列")
        task_title.setObjectName("panelTitle")
        self.task_summary_label = QLabel("0 张")
        self.task_summary_label.setObjectName("panelCounter")
        task_header.addWidget(task_title)
        task_header.addStretch(1)
        task_header.addWidget(self.task_summary_label)
        task_layout.addLayout(task_header)

        self.task_progress_bar = QProgressBar()
        self.task_progress_bar.setRange(0, 1000)
        self.task_progress_bar.setValue(0)
        self.task_progress_bar.setFormat("完成度 0.0%")
        task_layout.addWidget(self.task_progress_bar)

        legend = QLabel(
            "<span style='color:#41c995'>●</span> 已保存　"
            "<span style='color:#54a3ff'>●</span> 已修改　"
            "<span style='color:#f2c94c'>●</span> 缺少掩码"
        )
        legend.setObjectName("legendLabel")
        legend.setWordWrap(True)
        task_layout.addWidget(legend)

        self.file_list = FileListWidget()
        self.file_list.setFixedWidth(286)
        self.file_list.indexSelected.connect(self._switch_to_index)
        task_layout.addWidget(self.file_list, 1)
        self.workspace_splitter.addWidget(self.task_panel)

        self.canvas_frame = QFrame()
        self.canvas_frame.setObjectName("canvasFrame")
        canvas_layout = QVBoxLayout(self.canvas_frame)
        canvas_layout.setContentsMargins(1, 1, 1, 1)
        canvas_layout.setSpacing(0)

        self.canvas = ImageCanvas()
        canvas_toolbar = QFrame()
        canvas_toolbar.setObjectName("canvasToolbar")
        canvas_toolbar_layout = QHBoxLayout(canvas_toolbar)
        canvas_toolbar_layout.setContentsMargins(10, 7, 10, 7)
        canvas_toolbar_layout.setSpacing(7)

        mode_label = QLabel("工具模式")
        mode_label.setObjectName("toolbarLabel")
        canvas_toolbar_layout.addWidget(mode_label)
        self.workspace_mode_group = QButtonGroup(self)
        self.workspace_mode_group.setExclusive(True)
        for text, shortcut, tool in (
            ("补充", "B", CanvasTool.ADD),
            ("擦除", "E", CanvasTool.ERASE),
            ("平移", "H", CanvasTool.PAN),
        ):
            button = QToolButton()
            button.setObjectName("modeButton")
            button.setText(f"{text}  {shortcut}")
            button.setCheckable(True)
            button.setToolTip(f"{text}工具（{shortcut}）")
            button.clicked.connect(
                lambda checked=False, selected=tool: self._select_tool(selected)
            )
            self.workspace_mode_group.addButton(button)
            self._workspace_mode_buttons[tool] = button
            canvas_toolbar_layout.addWidget(button)

        self.active_tool_label = QLabel("补充掩码")
        self.active_tool_label.setObjectName("activeToolLabel")
        canvas_toolbar_layout.addWidget(self.active_tool_label)
        canvas_toolbar_layout.addStretch(1)

        fit_button = QToolButton()
        fit_button.setObjectName("viewButton")
        fit_button.setText("适应  F")
        fit_button.clicked.connect(self.canvas.fit_to_window)
        canvas_toolbar_layout.addWidget(fit_button)
        one_button = QToolButton()
        one_button.setObjectName("viewButton")
        one_button.setText("1:1")
        one_button.clicked.connect(self.canvas.one_to_one)
        canvas_toolbar_layout.addWidget(one_button)

        self.canvas_hint_label = QLabel("滚轮缩放 · 中键/Space 平移 · Ctrl+滚轮调画笔")
        self.canvas_hint_label.setObjectName("canvasHint")
        canvas_toolbar_layout.addWidget(self.canvas_hint_label)
        canvas_layout.addWidget(canvas_toolbar)
        canvas_layout.addWidget(self.canvas, 1)
        self.workspace_splitter.addWidget(self.canvas_frame)

        self.tools_panel = QFrame()
        self.tools_panel.setObjectName("toolsPanel")
        tools_layout = QVBoxLayout(self.tools_panel)
        tools_layout.setContentsMargins(8, 10, 8, 8)
        tools_layout.setSpacing(7)
        tools_header = QHBoxLayout()
        tools_title = QLabel("工具属性")
        tools_title.setObjectName("panelTitle")
        tools_hint = QLabel("实时生效")
        tools_hint.setObjectName("panelCounter")
        tools_header.addWidget(tools_title)
        tools_header.addStretch(1)
        tools_header.addWidget(tools_hint)
        tools_layout.addLayout(tools_header)

        tool_scroll = self._build_tool_panel()
        tool_scroll.setFixedWidth(318)
        tool_scroll.setObjectName("toolScroll")
        tools_layout.addWidget(tool_scroll, 1)
        self.workspace_splitter.addWidget(self.tools_panel)

        self.workspace_splitter.setStretchFactor(0, 0)
        self.workspace_splitter.setStretchFactor(1, 1)
        self.workspace_splitter.setStretchFactor(2, 0)
        self.workspace_splitter.setSizes([306, 1090, 334])
        root.addWidget(self.workspace_splitter, 1)

        navigation = QFrame()
        navigation.setObjectName("navigationBar")
        navigation_layout = QHBoxLayout(navigation)
        navigation_layout.setContentsMargins(12, 7, 12, 7)
        navigation_layout.setSpacing(8)

        self.previous_button = QPushButton("‹  上一张")
        self.previous_button.clicked.connect(self.show_previous)
        navigation_layout.addWidget(self.previous_button)
        self.next_button = QPushButton("下一张  ›")
        self.next_button.clicked.connect(self.show_next)
        navigation_layout.addWidget(self.next_button)
        self.position_label = QLabel("0 / 0")
        self.position_label.setObjectName("positionBadge")
        navigation_layout.addWidget(self.position_label)
        navigation_layout.addSpacing(8)
        navigation_layout.addWidget(QLabel("跳转"))
        self.jump_spin = QSpinBox()
        self.jump_spin.setRange(1, 1)
        self.jump_spin.setEnabled(False)
        navigation_layout.addWidget(self.jump_spin)
        self.jump_button = QPushButton("定位")
        self.jump_button.clicked.connect(self._jump_to_selected)
        navigation_layout.addWidget(self.jump_button)
        navigation_layout.addStretch(1)
        self.info_label = QLabel("尚未加载任务")
        self.info_label.setObjectName("imageInfoLabel")
        navigation_layout.addWidget(self.info_label)
        root.addWidget(navigation)

        self.setCentralWidget(central)
        self.tool_status_label = QLabel("工具：补充掩码")
        self.coordinate_status_label = QLabel("坐标：-")
        self.zoom_status_label = QLabel("缩放：-")
        self.statusBar().addPermanentWidget(self.tool_status_label)
        self.statusBar().addPermanentWidget(self.coordinate_status_label)
        self.statusBar().addPermanentWidget(self.zoom_status_label)

        self.data_panel_toggle.toggled.connect(project_bar.setVisible)
        self.task_panel_toggle.toggled.connect(self.task_panel.setVisible)
        self.tools_panel_toggle.toggled.connect(self.tools_panel.setVisible)
        for toggle in (
            self.data_panel_toggle,
            self.task_panel_toggle,
            self.tools_panel_toggle,
        ):
            toggle.setChecked(True)

    def _make_header_toggle(self, text: str, shortcut: str) -> QToolButton:
        button = QToolButton()
        button.setObjectName("panelToggle")
        button.setText(text)
        button.setCheckable(True)
        button.setToolTip(f"{text}（{shortcut}）")
        shortcut_object = QShortcut(QKeySequence(shortcut), self)
        shortcut_object.setContext(Qt.ShortcutContext.ApplicationShortcut)
        shortcut_object.activated.connect(button.toggle)
        self._ui_shortcuts.append(shortcut_object)
        return button

    def _select_tool(self, tool: CanvasTool) -> None:
        super()._select_tool(tool)
        if tool in self._workspace_mode_buttons:
            self._workspace_mode_buttons[tool].setChecked(True)
        names = {
            CanvasTool.ADD: "补充掩码",
            CanvasTool.ERASE: "删除掩码",
            CanvasTool.PAN: "平移画布",
        }
        if hasattr(self, "active_tool_label"):
            self.active_tool_label.setText(names[tool])

    def _update_navigation(self) -> None:
        super()._update_navigation()
        self._sync_workspace_status()

    def _sync_workspace_status(self) -> None:
        if not hasattr(self, "task_status_badge"):
            return
        total = len(self.items)
        saved = sum(item.is_saved for item in self.items)
        modified = sum(item.is_modified for item in self.items)
        if not total:
            state = "idle"
            status_text = "未加载任务"
            summary = "0 张"
            progress = 0
        else:
            finished = saved == total
            state = "done" if finished else "active"
            status_text = "全部完成" if finished else "标注进行中"
            summary = f"{total} 张 · {saved} 完成 · {modified} 待保存"
            progress = round(saved / total * 1000)
        self.task_status_badge.setText(status_text)
        self.task_status_badge.setProperty("state", state)
        self.task_status_badge.style().unpolish(self.task_status_badge)
        self.task_status_badge.style().polish(self.task_status_badge)
        self.task_summary_label.setText(summary)
        self.task_progress_bar.setValue(progress)
        self.task_progress_bar.setFormat(f"完成度 {progress / 10:.1f}%")

