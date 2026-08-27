from __future__ import annotations

APP_NAME = "语义分割掩码辅助修正工具"
APP_NAME_EN = "Mask Correction Tool"

SUPPORTED_IMAGE_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".bmp",
    ".tif",
    ".tiff",
}

DEFAULT_MASK_SUFFIXES = ("", "_mask", "_pred", "_prediction")
DEFAULT_MASK_THRESHOLD = 127
DEFAULT_OVERLAY_COLOR = (0, 255, 0)
DEFAULT_OVERLAY_OPACITY = 45
DEFAULT_BRUSH_SIZE = 20
MIN_BRUSH_SIZE = 1
MAX_BRUSH_SIZE = 200
