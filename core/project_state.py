from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path


class ProjectStateError(ValueError):
    pass


@dataclass(frozen=True)
class ProjectState:
    images_dir: str
    masks_dir: str
    output_dir: str
    current_index: int
    saved_images: list[str]
    modified_images: list[str]
    mask_suffix: str = ""
    mask_color: tuple[int, int, int] = (0, 255, 0)
    mask_opacity: int = 45
    brush_size: int = 20
    auto_save: bool = False
    version: int = 1

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["mask_color"] = list(self.mask_color)
        return data


def save_project_state(path: Path, state: ProjectState) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    try:
        temporary.write_text(
            json.dumps(state.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temporary.replace(path)
    except OSError as exc:
        raise ProjectStateError(f"无法保存项目文件：{exc}") from exc


def load_project_state(path: Path) -> ProjectState:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ProjectStateError(f"无法读取项目文件：{exc}") from exc
    if not isinstance(data, dict):
        raise ProjectStateError("项目文件根节点必须是 JSON 对象")

    required = {"images_dir", "masks_dir", "output_dir", "current_index"}
    missing = sorted(required.difference(data))
    if missing:
        raise ProjectStateError(f"项目文件缺少字段：{', '.join(missing)}")

    try:
        color_values = data.get("mask_color", [0, 255, 0])
        if not isinstance(color_values, list) or len(color_values) != 3:
            raise ValueError("掩码颜色格式无效")
        color = tuple(max(0, min(255, int(value))) for value in color_values)
        return ProjectState(
            images_dir=str(data["images_dir"]),
            masks_dir=str(data["masks_dir"]),
            output_dir=str(data["output_dir"]),
            current_index=max(0, int(data["current_index"])),
            saved_images=[str(value) for value in data.get("saved_images", [])],
            modified_images=[
                str(value) for value in data.get("modified_images", [])
            ],
            mask_suffix=str(data.get("mask_suffix", "")),
            mask_color=color,
            mask_opacity=max(0, min(100, int(data.get("mask_opacity", 45)))),
            brush_size=max(1, min(200, int(data.get("brush_size", 20)))),
            auto_save=bool(data.get("auto_save", False)),
            version=int(data.get("version", 1)),
        )
    except (TypeError, ValueError) as exc:
        raise ProjectStateError(f"项目文件字段格式错误：{exc}") from exc
