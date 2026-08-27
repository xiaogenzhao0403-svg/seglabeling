from __future__ import annotations

import re
from typing import Protocol

from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
)

from app.theme import APP_STYLESHEET


DEFAULT_THEME_KEY = "midnight"
THEME_PROPERTY_NAME = "maskCorrectionTheme"
THEME_OPTIONS = (
    ("midnight", "深色·海蓝", "#2f6bff"),
    ("emerald", "深色·翡翠", "#20a97a"),
    ("violet", "深色·星云紫", "#7c5cff"),
    ("amber", "深色·石墨橙", "#d98a37"),
    ("light_blue", "浅色·云蓝", "#0b57d0"),
    ("light_cyan", "浅色·湖青", "#00796b"),
    ("light_green", "浅色·青柠", "#2e7d32"),
    ("light_orange", "浅色·暖橙", "#b85c0f"),
    ("light_pink", "浅色·樱粉", "#b03a63"),
    ("light_violet", "浅色·柔紫", "#6f42c1"),
)

_LIGHT_BASE_OVERRIDES = {
    "#080d14": "#e8edf3",
    "#0a1018": "#eef2f7",
    "#0b111b": "#f7f9fc",
    "#0f1723": "#f4f7fb",
    "#101923": "#ffffff",
    "#111a26": "#edf1f6",
    "#111a27": "#ffffff",
    "#131b27": "#eef1f5",
    "#131e2b": "#f8fafc",
    "#142034": "#dfe6ef",
    "#151f2d": "#ffffff",
    "#172231": "#f4f6f9",
    "#173d33": "#e2f4ee",
    "#1c2939": "#e7edf5",
    "#1d2a3b": "#e7edf5",
    "#202c3c": "#edf1f6",
    "#202e40": "#e8edf4",
    "#203047": "#e5ebf3",
    "#223044": "#d8e0ea",
    "#253246": "#d1dae6",
    "#253347": "#dce3ec",
    "#263346": "#d5dce5",
    "#263448": "#d5dde8",
    "#2b3a4e": "#ccd5e1",
    "#2b3a4f": "#cfd8e4",
    "#304057": "#c6d0dd",
    "#304158": "#c9d3df",
    "#344258": "#c6cfdb",
    "#34445b": "#c9d3df",
    "#34455d": "#c3cedb",
    "#35465e": "#c2ccd8",
    "#3a4c65": "#bac6d3",
    "#3b4d65": "#b8c3d0",
    "#426083": "#9aabc0",
    "#527199": "#8da3ba",
    "#55749b": "#8da3ba",
    "#56677e": "#94a2b2",
    "#58708f": "#8e9faf",
    "#5e6c7f": "#9aa5b2",
    "#718198": "#65758a",
    "#73dfbd": "#176b54",
    "#798ba4": "#66778b",
    "#8495ac": "#617288",
    "#91a2b9": "#5d6f84",
    "#92a3ba": "#5d6e82",
    "#a7b7ca": "#46596f",
    "#a8b7ca": "#506176",
    "#aebdd0": "#44566c",
    "#b9c8da": "#3f5268",
    "#b9c8db": "#3f5268",
    "#bdcada": "#34495f",
    "#c6d2e1": "#2f4359",
    "#cbd7e6": "#293e55",
    "#cdd8e6": "#2b4055",
    "#cfdced": "#2b3f54",
    "#d8e6f7": "#ffffff",
    "#dce6f3": "#263a50",
    "#e3ebf5": "#21364c",
    "#f0f5fb": "#172b41",
    "#f3f7fc": "#12263b",
    "#f5f8fc": "#10243a",
}


def _light_palette(
    primary: str,
    hover: str,
    dark: str,
    tint: str,
) -> dict[str, str]:
    return {
        **_LIGHT_BASE_OVERRIDES,
        "#2f6bff": primary,
        "#5b8cff": hover,
        "#5c8dff": hover,
        "#427aff": hover,
        "#90b9ff": dark,
        "#bcd3ff": dark,
        "#7fb0ff": dark,
        "#183758": tint,
        "#20365b": tint,
        "#132b4d": tint,
        "#214679": primary,
        "#5b92e8": hover,
    }


_THEME_COLOR_OVERRIDES = {
    "emerald": {
        "#0b111b": "#08140f",
        "#111a27": "#0e1d18",
        "#0f1723": "#0b1914",
        "#101923": "#0d1b16",
        "#080d14": "#07100d",
        "#172231": "#12271f",
        "#131e2b": "#10221c",
        "#151f2d": "#11251e",
        "#2f6bff": "#20a97a",
        "#5b8cff": "#4dc99f",
        "#5c8dff": "#4dc99f",
        "#427aff": "#2fbc8c",
        "#90b9ff": "#82dcbc",
        "#bcd3ff": "#b8efda",
        "#7fb0ff": "#77d8b5",
        "#183758": "#123a2d",
        "#20365b": "#164233",
        "#132b4d": "#123a2d",
        "#214679": "#1a5a45",
        "#5b92e8": "#5acfa7",
    },
    "violet": {
        "#0b111b": "#100d18",
        "#111a27": "#171323",
        "#0f1723": "#15111f",
        "#101923": "#161220",
        "#080d14": "#0b0912",
        "#172231": "#211b31",
        "#131e2b": "#1b1628",
        "#151f2d": "#1d172b",
        "#2f6bff": "#7c5cff",
        "#5b8cff": "#9b86ff",
        "#5c8dff": "#9b86ff",
        "#427aff": "#8d71ff",
        "#90b9ff": "#b6a7ff",
        "#bcd3ff": "#d8d0ff",
        "#7fb0ff": "#ad9cff",
        "#183758": "#302454",
        "#20365b": "#392b63",
        "#132b4d": "#2d224e",
        "#214679": "#4b3980",
        "#5b92e8": "#aa99ff",
    },
    "amber": {
        "#0b111b": "#101214",
        "#111a27": "#191c20",
        "#0f1723": "#15181c",
        "#101923": "#171a1e",
        "#080d14": "#0c0e10",
        "#172231": "#22262b",
        "#131e2b": "#1d2024",
        "#151f2d": "#202328",
        "#2f6bff": "#d98a37",
        "#5b8cff": "#efa95c",
        "#5c8dff": "#efa95c",
        "#427aff": "#e69a49",
        "#90b9ff": "#f1bd82",
        "#bcd3ff": "#f7d7b2",
        "#7fb0ff": "#edb570",
        "#183758": "#4a301b",
        "#20365b": "#573a20",
        "#132b4d": "#422b18",
        "#214679": "#674322",
        "#5b92e8": "#f0b46d",
    },
    "light_blue": _light_palette("#0b57d0", "#3c78dc", "#174ea6", "#dbe8ff"),
    "light_cyan": _light_palette("#00796b", "#1a9b8b", "#00695c", "#d5f3ee"),
    "light_green": _light_palette("#2e7d32", "#4f9d52", "#1b5e20", "#def2df"),
    "light_orange": _light_palette("#b85c0f", "#d97825", "#8f4308", "#fae4d2"),
    "light_pink": _light_palette("#b03a63", "#cf5b83", "#8e294e", "#f8dce6"),
    "light_violet": _light_palette("#6f42c1", "#8b63d2", "#55319a", "#eadff8"),
}


class ThemeSelectorHost(Protocol):
    theme_combo: QComboBox

    def findChild(
        self,
        child_type: type[QFrame],
        name: str,
    ) -> QFrame | None: ...


def stylesheet_for_theme(theme_key: str) -> str:
    overrides = _THEME_COLOR_OVERRIDES.get(theme_key, {})
    if not overrides:
        return APP_STYLESHEET
    pattern = re.compile("|".join(re.escape(color) for color in overrides))
    return pattern.sub(lambda match: overrides[match.group(0)], APP_STYLESHEET)


def apply_application_theme(app: QApplication, theme_key: str) -> str:
    available_keys = {key for key, _label, _accent in THEME_OPTIONS}
    active_key = theme_key if theme_key in available_keys else DEFAULT_THEME_KEY
    app.setProperty(THEME_PROPERTY_NAME, active_key)
    app.setStyleSheet(stylesheet_for_theme(active_key))
    return active_key


def install_theme_selector(window: ThemeSelectorHost) -> None:
    toolbar = window.findChild(QFrame, "canvasToolbar")
    if toolbar is None:
        raise RuntimeError("找不到画布工具栏")
    layout = toolbar.layout()
    if not isinstance(layout, QHBoxLayout):
        raise RuntimeError("画布工具栏布局类型不正确")

    label = QLabel("界面主题", toolbar)
    label.setObjectName("toolbarLabel")
    combo = QComboBox(toolbar)
    combo.setObjectName("themeSelector")
    combo.setMinimumWidth(106)
    combo.setMaximumWidth(128)
    combo.setToolTip("切换工作台深色或浅色配色主题")
    for theme_key, display_name, accent in THEME_OPTIONS:
        swatch = QPixmap(12, 12)
        swatch.fill(QColor(accent))
        combo.addItem(QIcon(swatch), display_name, theme_key)

    application = QApplication.instance()
    active_theme = (
        application.property(THEME_PROPERTY_NAME)
        if application is not None
        else DEFAULT_THEME_KEY
    )
    active_index = combo.findData(active_theme)
    combo.setCurrentIndex(max(active_index, 0))
    combo.currentIndexChanged.connect(
        lambda index: _apply_combo_theme(application, combo, index)
    )

    insert_index = layout.count()
    for index in range(layout.count()):
        widget = layout.itemAt(index).widget()
        if widget is not None and widget.objectName() == "viewButton":
            insert_index = index
            break
    layout.insertWidget(insert_index, label)
    layout.insertWidget(insert_index + 1, combo)

    window.theme_combo = combo


def _apply_combo_theme(
    application: QApplication | None,
    combo: QComboBox,
    index: int,
) -> None:
    theme_key = combo.itemData(index)
    if application is not None and theme_key:
        apply_application_theme(application, theme_key)

