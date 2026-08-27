# -*- mode: python ; coding: utf-8 -*-

import os
from pathlib import Path

from PyInstaller.utils.hooks import collect_dynamic_libs


PROJECT_ROOT = Path(SPECPATH)
DEBUG_BUILD = os.environ.get("MASK_CORRECTION_DEBUG") == "1"
TARGET_NAME = "MaskCorrectionTool_Debug" if DEBUG_BUILD else "MaskCorrectionTool"

datas = []
for resource_name in ("assets", "config", "styles", "templates", "help"):
    resource_path = PROJECT_ROOT / resource_name
    if resource_path.is_dir():
        datas.append((str(resource_path), resource_name))

binaries = collect_dynamic_libs("cv2")
hiddenimports = [
    "PySide6.QtCore",
    "PySide6.QtGui",
    "PySide6.QtWidgets",
    "cv2",
    "numpy",
]
excludes = [
    "matplotlib",
    "pandas",
    "scipy",
    "tkinter",
]

icon_path = PROJECT_ROOT / "assets" / "icons" / "app.ico"
app_icon = str(icon_path) if icon_path.is_file() else None

a = Analysis(
    [str(PROJECT_ROOT / "main.py")],
    pathex=[str(PROJECT_ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=TARGET_NAME,
    debug=DEBUG_BUILD,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=DEBUG_BUILD,
    disable_windowed_traceback=False,
    icon=app_icon,
    version=str(PROJECT_ROOT / "version_info.txt"),
    uac_admin=False,
    uac_uiaccess=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name=TARGET_NAME,
)

