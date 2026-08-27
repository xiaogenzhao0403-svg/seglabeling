from __future__ import annotations

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication


APP_STYLESHEET = """
QMainWindow,
QWidget#workbenchRoot {
    background: #0b111b;
}

QWidget {
    color: #dce6f3;
}

QFrame#workbenchHeader {
    background: #111a27;
    border-bottom: 1px solid #263448;
}

QLabel#brandMark {
    background: #2f6bff;
    border-radius: 9px;
    color: #ffffff;
    font-size: 15px;
    font-weight: 800;
    min-height: 38px;
    min-width: 38px;
    max-height: 38px;
    max-width: 38px;
}

QLabel#workbenchTitle {
    color: #f5f8fc;
    font-size: 15px;
    font-weight: 700;
}

QLabel#workbenchSubtitle {
    color: #718198;
    font-size: 8px;
    font-weight: 600;
    letter-spacing: 1px;
}

QLabel#taskStatusBadge {
    background: #202c3c;
    border: 1px solid #34445b;
    border-radius: 11px;
    color: #a8b7ca;
    font-weight: 600;
    padding: 4px 11px;
}

QLabel#taskStatusBadge[state="active"] {
    background: #183758;
    border-color: #2f6bff;
    color: #90b9ff;
}

QLabel#taskStatusBadge[state="done"] {
    background: #173d33;
    border-color: #2d8c70;
    color: #73dfbd;
}

QToolButton#panelToggle {
    background: #172231;
    border: 1px solid #2b3a4e;
    border-radius: 6px;
    color: #aebdd0;
    min-height: 28px;
    padding: 0 10px;
}

QToolButton#panelToggle:hover {
    background: #202e40;
    border-color: #426083;
    color: #f3f7fc;
}

QToolButton#panelToggle:checked {
    background: #20365b;
    border-color: #2f6bff;
    color: #bcd3ff;
}

QFrame#projectBar {
    background: #0f1723;
    border-bottom: 1px solid #223044;
}

QFrame#projectBody {
    background: transparent;
}

QLabel#sectionTitle,
QLabel#panelTitle {
    color: #f0f5fb;
    font-size: 12px;
    font-weight: 700;
}

QLabel#mutedLabel,
QLabel#legendLabel,
QLabel#canvasHint {
    color: #798ba4;
    font-size: 9px;
}

QLabel#panelCounter {
    background: #1c2939;
    border-radius: 8px;
    color: #92a3ba;
    font-size: 9px;
    padding: 3px 7px;
}

QFrame#taskPanel,
QFrame#toolsPanel {
    background: #101923;
}

QFrame#taskPanel {
    border-right: 1px solid #253347;
}

QFrame#toolsPanel {
    border-left: 1px solid #253347;
}

QFrame#canvasFrame {
    background: #080d14;
    border: 1px solid #263448;
}

QFrame#canvasToolbar {
    background: #101923;
    border-bottom: 1px solid #263448;
}

QLabel#toolbarLabel {
    color: #8495ac;
    font-size: 9px;
    font-weight: 600;
}

QLabel#activeToolLabel {
    background: #132b4d;
    border-radius: 7px;
    color: #7fb0ff;
    font-size: 9px;
    padding: 3px 8px;
}

QToolButton#modeButton,
QToolButton#viewButton {
    background: #172231;
    border: 1px solid #304057;
    border-radius: 6px;
    color: #c6d2e1;
    min-height: 28px;
    padding: 0 10px;
}

QToolButton#modeButton:hover,
QToolButton#viewButton:hover {
    background: #203047;
    border-color: #527199;
}

QToolButton#modeButton:checked {
    background: #2f6bff;
    border-color: #5b8cff;
    color: #ffffff;
    font-weight: 700;
}

QFrame#navigationBar {
    background: #0f1723;
    border-top: 1px solid #263448;
}

QLabel#positionBadge {
    background: #1d2a3b;
    border: 1px solid #304158;
    border-radius: 8px;
    color: #b9c8db;
    font-weight: 700;
    padding: 4px 10px;
}

QLabel#imageInfoLabel {
    color: #91a2b9;
}

QSplitter#workspaceSplitter::handle {
    background: #263448;
    width: 1px;
}

QMenuBar {
    background: #111a27;
    border-bottom: 1px solid #263448;
    color: #cbd7e6;
    padding: 2px 8px;
    spacing: 4px;
}

QMenuBar::item {
    background: transparent;
    border-radius: 5px;
    padding: 6px 11px;
}

QMenuBar::item:selected {
    background: #203047;
    color: #ffffff;
}

QMenu {
    background: #172231;
    border: 1px solid #35465e;
    border-radius: 7px;
    color: #dce6f3;
    padding: 6px;
}

QMenu::item {
    border-radius: 5px;
    padding: 7px 30px 7px 12px;
}

QMenu::item:selected {
    background: #2f6bff;
    color: #ffffff;
}

QMenu::separator {
    background: #344258;
    height: 1px;
    margin: 5px 8px;
}

QGroupBox {
    background: #131e2b;
    border: 1px solid #2b3a4f;
    border-radius: 8px;
    font-weight: 600;
    margin-top: 13px;
    padding: 20px 8px 8px 8px;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    color: #b9c8da;
    left: 10px;
    padding: 0 5px;
}

QLabel {
    color: #bdcada;
}

QLineEdit,
QComboBox,
QSpinBox {
    background: #151f2d;
    border: 1px solid #34455d;
    border-radius: 6px;
    color: #e3ebf5;
    min-height: 28px;
    padding: 0 8px;
    selection-background-color: #2f6bff;
}

QLineEdit:focus,
QComboBox:focus,
QSpinBox:focus {
    border: 1px solid #2f6bff;
}

QLineEdit:read-only {
    background: #111a26;
    color: #a7b7ca;
}

QComboBox::drop-down,
QSpinBox::up-button,
QSpinBox::down-button {
    border: 0;
    width: 22px;
}

QComboBox QAbstractItemView {
    background: #172231;
    border: 1px solid #3a4c65;
    color: #dce6f3;
    selection-background-color: #2f6bff;
    selection-color: #ffffff;
    padding: 4px;
}

QPushButton {
    background: #172231;
    border: 1px solid #34455d;
    border-radius: 6px;
    color: #cdd8e6;
    min-height: 30px;
    padding: 0 12px;
}

QPushButton:hover {
    background: #203047;
    border-color: #55749b;
    color: #ffffff;
}

QPushButton:pressed {
    background: #142034;
}

QPushButton:checked,
QPushButton#primaryButton {
    background: #2f6bff;
    border-color: #5c8dff;
    color: #ffffff;
    font-weight: 700;
}

QPushButton#primaryButton:hover {
    background: #427aff;
}

QPushButton:disabled {
    background: #131b27;
    border-color: #263346;
    color: #5e6c7f;
}

QCheckBox {
    spacing: 8px;
    min-height: 24px;
}

QCheckBox::indicator {
    background: #111a26;
    border: 1px solid #56677e;
    border-radius: 4px;
    height: 16px;
    width: 16px;
}

QCheckBox::indicator:hover {
    border-color: #2f6bff;
}

QCheckBox::indicator:checked {
    background: #2f6bff;
    border-color: #2f6bff;
    image: url(:/qt-project.org/styles/commonstyle/images/standardbutton-apply-16.png);
}

QSlider::groove:horizontal {
    background: #2b3a4f;
    border-radius: 3px;
    height: 6px;
}

QSlider::sub-page:horizontal {
    background: #2f6bff;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #d8e6f7;
    border: 2px solid #2f6bff;
    border-radius: 8px;
    height: 16px;
    margin: -6px 0;
    width: 16px;
}

QListWidget {
    background: #0f1723;
    border: 1px solid #2b3a4f;
    border-radius: 7px;
    color: #dce6f3;
    outline: none;
    padding: 4px;
}

QListWidget::item {
    border: 1px solid transparent;
    border-radius: 5px;
}

QListWidget::item:selected {
    background: #214679;
    border: 1px solid #5b92e8;
    color: #ffffff;
}

QScrollArea {
    background: transparent;
    border: 0;
}

QScrollArea > QWidget > QWidget {
    background: #101923;
}

QScrollBar:vertical {
    background: transparent;
    margin: 3px;
    width: 10px;
}

QScrollBar::handle:vertical {
    background: #3b4d65;
    border-radius: 4px;
    min-height: 30px;
}

QScrollBar::handle:vertical:hover {
    background: #58708f;
}

QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical,
QScrollBar::sub-page:vertical {
    background: transparent;
    border: 0;
    height: 0;
}

QStatusBar {
    background: #0a1018;
    color: #b9c8da;
    border-top: 1px solid #253246;
}

QStatusBar QLabel {
    color: #b9c8da;
    padding: 2px 7px;
}

QProgressDialog,
QMessageBox {
    background: #111a27;
}

QProgressBar {
    background: #253347;
    border: 0;
    border-radius: 5px;
    color: #cfdced;
    font-size: 8px;
    height: 11px;
    text-align: center;
}

QProgressBar::chunk {
    background: #2f6bff;
    border-radius: 5px;
}

QToolTip {
    background: #1b2737;
    border: 1px solid #49617f;
    color: #ffffff;
    padding: 5px 7px;
}
"""


def configure_application_style(app: QApplication) -> None:
    app.setStyle("Fusion")
    font = QFont("Microsoft YaHei UI", 9)
    font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    app.setFont(font)
    app.setStyleSheet(APP_STYLESHEET)

