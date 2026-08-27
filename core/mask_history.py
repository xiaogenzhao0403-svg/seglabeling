from __future__ import annotations

import numpy as np


class MaskHistory:
    """Store full binary-mask snapshots for one image."""

    def __init__(self, mask: np.ndarray, *, max_edits: int = 40) -> None:
        if max_edits < 1:
            raise ValueError("历史记录数量必须至少为 1")
        self._max_states = max_edits + 1
        self._states: list[np.ndarray] = [self._binary_copy(mask)]
        self._index = 0

    @staticmethod
    def _binary_copy(mask: np.ndarray) -> np.ndarray:
        if mask.ndim != 2:
            raise ValueError("历史记录只接受单通道掩码")
        return np.where(mask >= 128, 255, 0).astype(np.uint8)

    @property
    def can_undo(self) -> bool:
        return self._index > 0

    @property
    def can_redo(self) -> bool:
        return self._index < len(self._states) - 1

    def current(self) -> np.ndarray:
        return self._states[self._index].copy()

    def push(self, mask: np.ndarray) -> bool:
        state = self._binary_copy(mask)
        if np.array_equal(state, self._states[self._index]):
            return False

        del self._states[self._index + 1 :]
        self._states.append(state)
        if len(self._states) > self._max_states:
            del self._states[0]
        else:
            self._index += 1
        return True

    def undo(self) -> np.ndarray | None:
        if not self.can_undo:
            return None
        self._index -= 1
        return self.current()

    def redo(self) -> np.ndarray | None:
        if not self.can_redo:
            return None
        self._index += 1
        return self.current()
