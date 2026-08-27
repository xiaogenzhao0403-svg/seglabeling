from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from core.image_loader import load_image_mask_item
from core.mask_exporter import export_binary_mask
from core.models import ImageMaskItem
from utils.image_utils import (
    convert_image_to_rgb,
    normalize_mask,
    read_image_unicode,
)
from utils.path_utils import paths_refer_to_same_location


class BatchExportError(ValueError):
    pass


@dataclass(frozen=True)
class BatchItemFailure:
    index: int
    image_path: Path
    error: str


@dataclass
class BatchExportSummary:
    total: int
    success: int = 0
    failed: int = 0
    skipped: int = 0
    cancelled: bool = False
    failures: list[BatchItemFailure] = field(default_factory=list)


ProgressCallback = Callable[[int, int, ImageMaskItem], None]
CancelCheck = Callable[[], bool]


def _load_saved_mask(item: ImageMaskItem) -> tuple[np.ndarray, tuple[int, int]]:
    if item.output_path is None or not item.output_path.is_file():
        raise BatchExportError("项目记录的已保存掩码不存在")
    image_rgb = convert_image_to_rgb(read_image_unicode(item.image_path))
    height, width = image_rgb.shape[:2]
    mask = normalize_mask(read_image_unicode(item.output_path))
    if mask.shape != (height, width):
        raise BatchExportError(
            f"已保存掩码尺寸 {mask.shape[::-1]} 与原图尺寸 {(width, height)} 不一致"
        )
    return mask, (width, height)


def export_all_masks(
    items: list[ImageMaskItem],
    mask_cache: Mapping[Path, np.ndarray],
    output_dir: Path,
    *,
    progress_callback: ProgressCallback | None = None,
    cancel_check: CancelCheck | None = None,
) -> BatchExportSummary:
    """Export sequentially so high-resolution datasets stay memory bounded."""
    if not output_dir.is_dir():
        raise BatchExportError(f"输出文件夹不存在：{output_dir}")

    summary = BatchExportSummary(total=len(items))
    for position, item in enumerate(items, start=1):
        if cancel_check is not None and cancel_check():
            summary.cancelled = True
            summary.skipped = len(items) - position + 1
            break

        try:
            cached_mask = mask_cache.get(item.image_path)
            if cached_mask is not None:
                mask = cached_mask
                if item.image_size is None:
                    loaded = load_image_mask_item(item)
                    item.image_size = loaded.image_size
                    item.mask_size = loaded.mask_size
            elif item.is_saved and item.output_path is not None:
                mask, item.image_size = _load_saved_mask(item)
                item.mask_size = item.image_size
            else:
                loaded = load_image_mask_item(item)
                mask = loaded.mask
                item.image_size = loaded.image_size
                item.mask_size = loaded.mask_size

            if item.image_size is None:
                raise BatchExportError("无法确定原图尺寸")
            output_path = output_dir / f"{item.file_stem}.png"
            protected_paths = [item.image_path]
            if item.mask_path is not None:
                protected_paths.append(item.mask_path)
            if any(
                paths_refer_to_same_location(output_path, protected)
                for protected in protected_paths
            ):
                raise BatchExportError("输出路径会覆盖原图或原预测掩码")

            export_binary_mask(
                mask,
                output_path,
                expected_size=item.image_size,
            )
            item.output_path = output_path
            item.is_saved = True
            item.error_message = ""
            summary.success += 1
        except (OSError, ValueError) as exc:
            item.is_saved = False
            item.error_message = str(exc)
            summary.failed += 1
            summary.failures.append(
                BatchItemFailure(
                    index=position - 1,
                    image_path=item.image_path,
                    error=str(exc),
                )
            )
        finally:
            if progress_callback is not None:
                progress_callback(position, len(items), item)

    return summary
