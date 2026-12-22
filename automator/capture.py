"""Window and screen capture entry points."""

from __future__ import annotations

from typing import Any

from automator.backend import get_backend
from automator.image import AutomatorImage


def getwindowimage(windowdata: Any = None) -> AutomatorImage:
    """Capture a specific window into memory.

    windowdata may be a title string, an hwnd, or a dict with title, hwnd,
    title_contains, or id. Coordinates in the returned image are 1-based
    client-area pixels.
    """
    return get_backend().capture_window(windowdata)


def getscreenimage(windowdata: Any = None) -> AutomatorImage:
    """Capture a screen into memory.

    The spec names the argument windowdata; this function treats it as a
    screen identity: None or \"primary\" for the primary monitor, an integer
    monitor index, or a dict with monitor, id, or left/top/width/height.
    """
    return get_backend().capture_screen(windowdata)
