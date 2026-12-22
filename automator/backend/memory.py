"""In-memory backend so image logic and the loop can run off Windows."""

from __future__ import annotations

import time
from typing import Any

import numpy as np

from automator.image import AutomatorImage, image_from_rgb


class MemoryBackend:
    def __init__(self) -> None:
        self.last_window_origin = (1, 1)
        self.window_images: dict[str, AutomatorImage] = {}
        self.screen_images: dict[str, AutomatorImage] = {}
        self.default_window: AutomatorImage | None = None
        self.default_screen: AutomatorImage | None = None
        self.events: list[tuple] = []
        self.cursor = (1, 1)
        self.mouse_buttons_down: set[str] = set()
        self.keys_down: set[str] = set()
        self.slept_ms: list[float] = []
        self.instant_sleep = True

    def set_window_image(self, image: AutomatorImage, windowdata: Any = None) -> None:
        key = _identity(windowdata)
        if key is None:
            self.default_window = image
        else:
            self.window_images[key] = image
        origin = (1, 1)
        if isinstance(windowdata, dict):
            origin = (int(windowdata.get("screenx", 1)), int(windowdata.get("screeny", 1)))
        self.last_window_origin = origin

    def set_screen_image(self, image: AutomatorImage, screendata: Any = None) -> None:
        key = _identity(screendata)
        if key is None:
            self.default_screen = image
        else:
            self.screen_images[key] = image

    def capture_window(self, windowdata: Any) -> AutomatorImage:
        image = self._lookup(self.window_images, self.default_window, windowdata, "window")
        if isinstance(windowdata, dict):
            self.last_window_origin = (
                int(windowdata.get("screenx", self.last_window_origin[0])),
                int(windowdata.get("screeny", self.last_window_origin[1])),
            )
        return _clone(image, "window")

    def capture_screen(self, screendata: Any) -> AutomatorImage:
        image = self._lookup(self.screen_images, self.default_screen, screendata, "screen")
        return _clone(image, "screen")

    def _lookup(
        self,
        table: dict[str, AutomatorImage],
        default: AutomatorImage | None,
        identity: Any,
        kind: str,
    ) -> AutomatorImage:
        key = _identity(identity)
        if key is not None and key in table:
            image = table[key]
        elif default is not None:
            image = default
        else:
            raise RuntimeError(
                f"memory backend has no {kind} image; inject one with set_{kind}_image"
            )
        image.ensure_live()
        return image

    def window_to_screen(self, x: int, y: int) -> tuple[int, int]:
        ox, oy = self.last_window_origin
        return (ox + x - 1, oy + y - 1)

    def move_mouse_screen(self, x: int, y: int) -> None:
        self.cursor = (int(x), int(y))
        self.events.append(("move", int(x), int(y)))

    def mouse_button(self, button: str, down: bool) -> None:
        name = button.lower()
        if down:
            self.mouse_buttons_down.add(name)
        else:
            self.mouse_buttons_down.discard(name)
        self.events.append(("mouse", name, "down" if down else "up", self.cursor))

    def key_event(self, key: str, down: bool) -> None:
        name = key.lower()
        if down:
            self.keys_down.add(name)
        else:
            self.keys_down.discard(name)
        self.events.append(("key", name, "down" if down else "up"))

    def cursor_position(self) -> tuple[int, int]:
        return self.cursor

    def sleep_ms(self, milliseconds: float) -> None:
        self.slept_ms.append(float(milliseconds))
        if not self.instant_sleep and milliseconds > 0:
            time.sleep(milliseconds / 1000.0)


def _identity(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, dict):
        for key in ("id", "title", "name", "monitor", "hwnd"):
            if key in value and value[key] is not None:
                return str(value[key])
        return None
    return str(value)


def _clone(image: AutomatorImage, source: str) -> AutomatorImage:
    data = np.array(image.data, copy=True)
    clone = image_from_rgb(image.width, image.height, data, source=source)
    clone.info = dict(image.info)
    return clone


def solid_image(width: int, height: int, color: tuple[int, int, int]) -> AutomatorImage:
    data = np.zeros((height, width, 3), dtype=np.uint8)
    data[:, :] = color
    return image_from_rgb(width, height, data)
