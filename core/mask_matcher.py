from __future__ import annotations

from pathlib import Path

from config import DEFAULT_MASK_SUFFIXES, SUPPORTED_IMAGE_EXTENSIONS
from core.models import ImageMaskItem, MatchStatus
from utils.natural_sort import natural_sort_key


def _supported_files(folder: Path) -> list[Path]:
    return [
        path
        for path in folder.iterdir()
        if path.is_file() and path.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS
    ]


def _ordered_masks(mask_dir: Path) -> list[Path]:
    extension_priority = {".png": 0}
    return sorted(
        _supported_files(mask_dir),
        key=lambda path: (
            extension_priority.get(path.suffix.lower(), 1),
            natural_sort_key(path.name),
        ),
    )


def match_image_mask_items(
    images_dir: Path,
    masks_dir: Path,
    *,
    output_dir: Path | None = None,
    custom_suffix: str = "",
) -> list[ImageMaskItem]:
    """按主文件名和常见预测后缀匹配，不依赖扩展名。"""
    images = sorted(
        _supported_files(images_dir),
        key=lambda path: natural_sort_key(path.name),
    )
    mask_index: dict[str, Path] = {}
    for mask_path in _ordered_masks(masks_dir):
        mask_index.setdefault(mask_path.stem.casefold(), mask_path)

    suffixes = list(DEFAULT_MASK_SUFFIXES)
    if custom_suffix and custom_suffix not in suffixes:
        suffixes.append(custom_suffix)

    items: list[ImageMaskItem] = []
    for image_path in images:
        image_stem = image_path.stem
        mask_path = next(
            (
                mask_index.get(f"{image_stem}{suffix}".casefold())
                for suffix in suffixes
                if f"{image_stem}{suffix}".casefold() in mask_index
            ),
            None,
        )
        output_path = (
            output_dir / f"{image_stem}.png" if output_dir is not None else None
        )
        items.append(
            ImageMaskItem(
                image_path=image_path,
                mask_path=mask_path,
                output_path=output_path,
                file_stem=image_stem,
                match_status=(
                    MatchStatus.MATCHED
                    if mask_path is not None
                    else MatchStatus.MISSING_MASK
                ),
            )
        )
    return items
