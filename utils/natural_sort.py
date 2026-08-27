from __future__ import annotations

import re

_NUMBER_PATTERN = re.compile(r"(\d+)")


def natural_sort_key(value: str) -> list[tuple[int, int | str]]:
    """让 image_2 排在 image_10 前。"""
    parts = _NUMBER_PATTERN.split(value.casefold())
    return [
        (0, int(part)) if part.isdigit() else (1, part)
        for part in parts
    ]
