from __future__ import annotations

from enum import Enum

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QComboBox,
    QGroupBox,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.models import ImageMaskItem, MatchStatus


class FileFilter(str, Enum):
    ALL = "all"
    UNFINISHED = "unfinished"
    MISSING = "missing"
    MODIFIED = "modified"


class FileListWidget(QWidget):
    """显示项目项状态，并把可见行映射回原始项目索引。"""

    indexSelected = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._items: list[ImageMaskItem] = []
        self._current_index = -1
        self.setFixedWidth(275)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        group = QGroupBox("任务状态")
        group_layout = QVBoxLayout(group)

        self.filter_combo = QComboBox()
        self.filter_combo.addItem("全部图片", FileFilter.ALL.value)
        self.filter_combo.addItem("只显示未完成", FileFilter.UNFINISHED.value)
        self.filter_combo.addItem("只显示缺少掩码", FileFilter.MISSING.value)
        self.filter_combo.addItem("只显示已修改", FileFilter.MODIFIED.value)
        self.filter_combo.currentIndexChanged.connect(self._rebuild)
        group_layout.addWidget(self.filter_combo)

        self.list_widget = QListWidget()
        self.list_widget.setSpacing(4)
        self.list_widget.itemClicked.connect(self._on_item_clicked)
        group_layout.addWidget(self.list_widget, 1)

        self.count_label = QLabel("总数：0")
        self.progress_label = QLabel("已完成：0 | 未完成：0 | 0.0%")
        group_layout.addWidget(self.count_label)
        group_layout.addWidget(self.progress_label)
        root.addWidget(group)

    def set_items(
        self,
        items: list[ImageMaskItem],
        current_index: int,
    ) -> None:
        self._items = items
        self._current_index = current_index
        self._rebuild()

    def refresh(self, current_index: int | None = None) -> None:
        if current_index is not None:
            self._current_index = current_index
        self._rebuild()

    def visible_source_indices(self) -> list[int]:
        return [
            int(self.list_widget.item(row).data(Qt.ItemDataRole.UserRole))
            for row in range(self.list_widget.count())
        ]

    def _matches_filter(self, item: ImageMaskItem) -> bool:
        mode = FileFilter(self.filter_combo.currentData())
        if mode is FileFilter.UNFINISHED:
            return not item.is_saved
        if mode is FileFilter.MISSING:
            return item.match_status is MatchStatus.MISSING_MASK
        if mode is FileFilter.MODIFIED:
            return item.is_modified
        return True

    @staticmethod
    def _state_text(item: ImageMaskItem) -> str:
        if item.is_saved:
            return "已保存"
        if item.is_modified:
            return "已修改"
        return "未修改"

    @staticmethod
    def _background(item: ImageMaskItem) -> QColor:
        if item.match_status is MatchStatus.READ_FAILED:
            return QColor("#542431")
        if item.match_status is MatchStatus.SIZE_MISMATCH:
            return QColor("#50371f")
        if item.match_status is MatchStatus.MISSING_MASK:
            return QColor("#4b401f")
        if item.is_saved:
            return QColor("#173d33")
        if item.is_modified:
            return QColor("#193a5f")
        return QColor("#172231")

    def _rebuild(self) -> None:
        self.list_widget.blockSignals(True)
        self.list_widget.clear()
        selected_row = -1
        for source_index, item in enumerate(self._items):
            if not self._matches_filter(item):
                continue
            state = self._state_text(item)
            text = (
                f"{source_index + 1:04d}  {item.image_path.name}\n"
                f"{item.match_status.value} · {state}"
            )
            list_item = QListWidgetItem(text)
            list_item.setData(Qt.ItemDataRole.UserRole, source_index)
            list_item.setBackground(self._background(item))
            list_item.setForeground(QColor("#e6edf7"))
            list_item.setSizeHint(QSize(0, 50))
            list_item.setToolTip(
                f"{item.image_path.name}\n{item.match_status.value} · {state}"
            )
            self.list_widget.addItem(list_item)
            if source_index == self._current_index:
                selected_row = self.list_widget.count() - 1

        if selected_row >= 0:
            self.list_widget.setCurrentRow(selected_row)
            current_item = self.list_widget.item(selected_row)
            self.list_widget.scrollToItem(current_item)
        self.list_widget.blockSignals(False)

        total = len(self._items)
        completed = sum(item.is_saved for item in self._items)
        unfinished = total - completed
        percent = (completed / total * 100.0) if total else 0.0
        self.count_label.setText(
            f"总数：{total} | 当前：{self._current_index + 1 if total else 0}"
        )
        self.progress_label.setText(
            f"已完成：{completed} | 未完成：{unfinished} | {percent:.1f}%"
        )

    def _on_item_clicked(self, item: QListWidgetItem) -> None:
        source_index = int(item.data(Qt.ItemDataRole.UserRole))
        self.indexSelected.emit(source_index)

