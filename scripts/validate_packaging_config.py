from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

from PyInstaller.utils.win32.versioninfo import (
    load_version_info_from_text_file,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from version import APP_VERSION


class AnalysisStub:
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self.pure: list[Any] = []
        self.scripts: list[Any] = []
        self.binaries = kwargs["binaries"]
        self.datas = kwargs["datas"]
        self.hiddenimports = kwargs["hiddenimports"]


def validate_spec() -> tuple[int, int]:
    spec_path = PROJECT_ROOT / "MaskCorrectionTool.spec"
    source = spec_path.read_text(encoding="utf-8")
    exe_calls: list[dict[str, Any]] = []
    collect_calls: list[dict[str, Any]] = []

    def exe_stub(*args: Any, **kwargs: Any) -> object:
        exe_calls.append(kwargs)
        return object()

    def collect_stub(*args: Any, **kwargs: Any) -> object:
        collect_calls.append(kwargs)
        return object()

    namespace: dict[str, Any] = {
        "SPECPATH": str(PROJECT_ROOT),
        "Analysis": AnalysisStub,
        "PYZ": lambda *args, **kwargs: object(),
        "EXE": exe_stub,
        "COLLECT": collect_stub,
    }
    previous_debug = os.environ.pop("MASK_CORRECTION_DEBUG", None)
    try:
        exec(compile(source, str(spec_path), "exec"), namespace)
    finally:
        if previous_debug is not None:
            os.environ["MASK_CORRECTION_DEBUG"] = previous_debug

    analysis = namespace["a"]
    exe = exe_calls[0]
    collect = collect_calls[0]
    assert exe["name"] == "MaskCorrectionTool"
    assert exe["console"] is False
    assert exe["upx"] is False
    assert exe["uac_admin"] is False
    assert exe["uac_uiaccess"] is False
    assert collect["name"] == "MaskCorrectionTool"
    assert collect["upx"] is False
    assert set(analysis.hiddenimports) == {
        "PySide6.QtCore",
        "PySide6.QtGui",
        "PySide6.QtWidgets",
        "cv2",
        "numpy",
    }
    return len(analysis.binaries), len(analysis.datas)


def validate_release_files() -> None:
    required = [
        "requirements-build.txt",
        "version_info.txt",
        "VERSION.txt",
        "LICENSE.txt",
        "README-使用说明.txt",
        "build_release.ps1",
        "build_release.bat",
    ]
    for relative_path in required:
        assert (PROJECT_ROOT / relative_path).is_file(), relative_path

    version_text = (PROJECT_ROOT / "VERSION.txt").read_text(encoding="utf-8")
    readme_text = (PROJECT_ROOT / "README-使用说明.txt").read_text(
        encoding="utf-8"
    )
    assert f"版本：{APP_VERSION}" in version_text
    assert f"v{APP_VERSION}" in readme_text
    assert "不要只把 EXE 单独复制出去" in readme_text
    assert "%LOCALAPPDATA%\\MaskCorrectionTool" in readme_text
    assert "G:\\" not in readme_text
    assert "C:\\Users\\" not in readme_text

    requirements = (
        PROJECT_ROOT / "requirements-build.txt"
    ).read_text(encoding="utf-8")
    assert "-r requirements.txt" in requirements
    assert "pyinstaller" in requirements.casefold()

    build_script = (PROJECT_ROOT / "build_release.ps1").read_text(
        encoding="utf-8-sig"
    )
    assert "Assert-ProjectChildPath" in build_script
    assert "Remove-Item -LiteralPath $target -Recurse -Force" in build_script
    assert "& $PythonExe -m pip install" not in build_script


def main() -> None:
    binary_count, data_count = validate_spec()
    validate_release_files()
    version_info = load_version_info_from_text_file(
        str(PROJECT_ROOT / "version_info.txt")
    )
    assert version_info.ffi.fileVersionMS == 0x00010000
    assert version_info.ffi.fileVersionLS == 0
    print("packaging_config=OK")
    print(f"opencv_dynamic_binaries={binary_count}")
    print(f"project_resource_entries={data_count}")
    print(f"version={APP_VERSION}")


if __name__ == "__main__":
    main()

