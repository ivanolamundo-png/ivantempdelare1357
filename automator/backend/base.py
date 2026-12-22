"""Backend interface for window/screen capture and mouse/keyboard input."""

from __future__ import annotations

from typing import Any, Protocol

from automator.image import AutomatorImage


class Backend(Protocol):
    last_window_origin: tuple[int, int]

    def capture_window(self, windowdata: Any) -> AutomatorImage: ...

    def capture_screen(self, screendata: Any) -> AutomatorImage: ...

    def window_to_screen(self, x: int, y: int) -> tuple[int, int]: ...

    def move_mouse_screen(self, x: int, y: int) -> None: ...

    def mouse_button(self, button: str, down: bool) -> None: ...

    def key_event(self, key: str, down: bool) -> None: ...

    def cursor_position(self) -> tuple[int, int]: ...

    def sleep_ms(self, milliseconds: float) -> None: ...
