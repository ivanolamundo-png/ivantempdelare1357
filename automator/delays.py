"""Time-counter queue for actions that are not instant."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable


def monotonic_ms() -> float:
    return time.monotonic() * 1000.0


@dataclass
class DelayedAction:
    due_ms: float
    payload: Any
    created_ms: float = field(default_factory=monotonic_ms)


class DelayQueue:
    """Schedule payloads; pop those whose time counter has expired."""

    def __init__(self, clock: Callable[[], float] | None = None) -> None:
        self._clock = clock or monotonic_ms
        self._items: list[DelayedAction] = []

    def schedule(self, delay_ms: float, payload: Any) -> DelayedAction:
        now = self._clock()
        item = DelayedAction(due_ms=now + float(delay_ms), payload=payload, created_ms=now)
        self._items.append(item)
        return item

    def pending(self) -> int:
        return len(self._items)

    def pop_due(self, now_ms: float | None = None) -> list[Any]:
        now = self._clock() if now_ms is None else now_ms
        due: list[DelayedAction] = []
        keep: list[DelayedAction] = []
        for item in self._items:
            if item.due_ms <= now:
                due.append(item)
            else:
                keep.append(item)
        due.sort(key=lambda item: item.due_ms)
        self._items = keep
        return [item.payload for item in due]

    def clear(self) -> None:
        self._items.clear()
