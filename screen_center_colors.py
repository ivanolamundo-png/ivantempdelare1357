"""Copy this one file. It contains every automator function and the screen program.

The file is ordered as BEGINNING, MAIN LOOP, then FUNCTIONS.
Running this file captures the screen, crops the centered half (25% off each
side), shows a message box with the RGB of the crop's first pixel (1, 1) and
last pixel, then discards the images. It does not import automator or any
other local file.

Pixel coordinates are 1-based. (1, 1) is the top-left pixel.
"""

from __future__ import annotations

import ctypes
import json
import math
import random
import sys
import time
from ctypes import wintypes
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable, Optional, Protocol, Sequence, Union

try:
    import numpy as np
    from PIL import Image as PILImage
except Exception as _import_error:
    if sys.platform == "win32":
        ctypes.windll.user32.MessageBoxW(
            None,
            "Screen center colors failed:\n"
            + type(_import_error).__name__
            + ": "
            + str(_import_error),
            "Screen center colors",
            0x00000010 | 0x00001000 | 0x00010000 | 0x00040000,
        )
    raise

SCRIPT_VERSION = "1.0.0"

# Values filled in by BEGINNING and available to the main loop.
BEGINNING_FIRST_PIXEL = ""
BEGINNING_LAST_PIXEL = ""

################################################################################
#                                                                              #
#                                 1. BEGINNING                                 #
#                                                                              #
################################################################################

# Code that runs once, before the main loop.
# Reminder: load the configuration file. No configuration file exists yet.
# Reminder: load images. No saved images exist yet.
# This block captures the screen, crops the centered half, shows the first and
# last crop pixel colors, then discards the images.
# beginning() is called from the start block at the end, after FUNCTIONS exist.

# function version: 1.0.0. Capture the screen, crop the center, show the pixel colors, and discard the images.
def beginning() -> None:
    """Run once: capture the screen, crop the center, show pixel colors, discard images."""
    # Reminder: load the configuration file. No configuration file exists yet.
    # Reminder: load images. No saved images exist yet.
    screen = None
    crop = None
    try:
        screen = getscreenimage()
        width = imagegetwidth(screen)
        height = imagegetheight(screen)
        startx, starty, sizex, sizey = center_crop_box(width, height)
        crop = cropimage(screen, startx, starty, sizex, sizey)
        crop_width = imagegetwidth(crop)
        crop_height = imagegetheight(crop)
        first = getpixel(crop, 1, 1)
        last = getpixel(crop, crop_width, crop_height)
        # Values found here can be used by the main loop.
        global BEGINNING_FIRST_PIXEL, BEGINNING_LAST_PIXEL
        BEGINNING_FIRST_PIXEL = first
        BEGINNING_LAST_PIXEL = last
        show_message_box(
            "Crop first pixel (1,1): "
            + first
            + "\nCrop last pixel ("
            + str(crop_width)
            + ","
            + str(crop_height)
            + "): "
            + last
        )
    finally:
        discardimage(crop)
        discardimage(screen)




################################################################################
#                                                                              #
#                                 2. MAIN LOOP                                 #
#                                                                              #
################################################################################

# Runs after BEGINNING.
# Uses the functions, the values found in BEGINNING, and settings that will
# come from config files. No config files exist yet, so this is only a loop
# skeleton. main_loop() is called after beginning(), once FUNCTIONS exist.

# function version: 1.0.0. Run after BEGINNING using its values and later config settings.
def main_loop() -> None:
    """Run after BEGINNING. Uses functions, BEGINNING values, and later config settings."""
    # No config files exist yet, so this skeleton does not repeat any checks.
    # When settings exist, place the repeating actions in this loop.
    # BEGINNING_FIRST_PIXEL and BEGINNING_LAST_PIXEL are available here.
    while True:
        break




################################################################################
#                                                                              #
#                                 3. FUNCTIONS                                 #
#                                                                              #
################################################################################


# --- colors ---
ColorLike = Union[str, Sequence[int]]


# function version: 1.0.0. Turn a color string or RGB sequence into an (R, G, B) tuple.
def parse_color(value: ColorLike) -> tuple[int, int, int]:
    if isinstance(value, str):
        text = value.strip()
        if text.startswith("#"):
            text = text[1:]
        if "," in text:
            parts = [p.strip() for p in text.split(",")]
            if len(parts) != 3:
                raise ValueError(f"color string must be R,G,B: {value!r}")
            rgb = tuple(int(p) for p in parts)
        elif len(text) == 6 and all(c in "0123456789abcdefABCDEF" for c in text):
            rgb = (int(text[0:2], 16), int(text[2:4], 16), int(text[4:6], 16))
        else:
            raise ValueError(f"unrecognized color string: {value!r}")
    else:
        if len(value) != 3:
            raise ValueError(f"color sequence must have 3 channels: {value!r}")
        rgb = (int(value[0]), int(value[1]), int(value[2]))
    for channel in rgb:
        if channel < 0 or channel > 255:
            raise ValueError(f"color channel out of range 0..255: {value!r}")
    return rgb  # type: ignore[return-value]


# function version: 1.0.0. Format an RGB value as the string R,G,B.
def format_color(rgb: Sequence[int]) -> str:
    return f"{int(rgb[0])},{int(rgb[1])},{int(rgb[2])}"


# function version: 1.0.0. Collect one color or a table of colors into a set.
def parse_color_table(value: ColorLike | Iterable[ColorLike] | None) -> set[tuple[int, int, int]]:
    """Accept one color string or a table of colors. None/empty means no colors."""
    if value is None or value == "":
        return set()
    if isinstance(value, str):
        return {parse_color(value)}
    if isinstance(value, (tuple, list)) and len(value) == 3 and all(
        isinstance(c, (int, float)) for c in value
    ):
        return {parse_color(value)}  # type: ignore[arg-type]
    colors: set[tuple[int, int, int]] = set()
    for item in value:  # type: ignore[union-attr]
        colors.add(parse_color(item))
    return colors


# --- images ---
from pathlib import Path

from PIL import Image as PILImage



class AutomatorImage:
    """RGB image stored as a height x width x 3 uint8 array.

    Pixel (1, 1) is data[0, 0]. After discardimage(), the buffer is released.
    """

    # function version: 1.0.0. Store an RGB image and mark it as live.
    def __init__(self, width: int, height: int, data: np.ndarray, source: str = "memory"):
        if width < 1 or height < 1:
            raise ValueError("image width and height must be at least 1")
        array = np.asarray(data, dtype=np.uint8)
        if array.shape != (height, width, 3):
            raise ValueError(
                f"RGB data shape {array.shape} does not match {height}x{width}x3"
            )
        self.width = int(width)
        self.height = int(height)
        self.data = np.ascontiguousarray(array)
        self.source = source
        self.discarded = False
        self.info: dict[str, Any] = {}

    # function version: 1.0.0. Raise if this image has already been discarded.
    def ensure_live(self) -> None:
        if self.discarded or self.data is None:
            raise RuntimeError("image has been discarded")

    # function version: 1.0.0. Drop the pixel buffer and mark the image discarded.
    def release(self) -> None:
        self.data = None
        self.discarded = True


# function version: 1.0.0. Build an image from a pixel list or an HxWx3 array.
def image_from_rgb(width: int, height: int, pixels: list[tuple[int, int, int]] | np.ndarray, source: str = "memory") -> AutomatorImage:
    """Build an image from a flat pixel list (row-major) or an HxWx3 array."""
    if isinstance(pixels, np.ndarray):
        data = pixels
    else:
        if len(pixels) != width * height:
            raise ValueError("pixel list length must equal width * height")
        data = np.array(pixels, dtype=np.uint8).reshape((height, width, 3))
    return AutomatorImage(width, height, data, source=source)


# function version: 1.0.0. Check that a value is a live automator image.
def _as_image(image: Any) -> AutomatorImage:
    if not isinstance(image, AutomatorImage):
        raise TypeError("expected an automator image")
    image.ensure_live()
    return image


# function version: 1.0.0. Release memory held by a captured, cropped, or loaded image.
def discardimage(image: Any) -> None:
    """Release memory from getwindowimage, getscreenimage, cropimage, and loads."""
    if image is None:
        return
    if not isinstance(image, AutomatorImage):
        raise TypeError("expected an automator image")
    image.release()


# function version: 1.0.0. Return the image width in pixels.
def imagegetwidth(image: Any) -> int:
    return _as_image(image).width


# function version: 1.0.0. Return the image height in pixels.
def imagegetheight(image: Any) -> int:
    return _as_image(image).height


# function version: 1.0.0. Return the 1-based pixel color as R,G,B.
def getpixel(image: Any, x: int | None = None, y: int | None = None) -> str:
    """Return the RGB pixel string at 1-based (x, y). Omitted x and y use (1, 1)."""
    img = _as_image(image)
    if x is None and y is None:
        x, y = 1, 1
    elif x is None or y is None:
        raise ValueError("pass both x and y, or omit both to read pixel (1, 1)")
    if x < 1 or y < 1 or x > img.width or y > img.height:
        raise IndexError(f"pixel ({x}, {y}) is outside 1..{img.width}, 1..{img.height}")
    r, g, b = img.data[y - 1, x - 1]
    return format_color((int(r), int(g), int(b)))


# function version: 1.0.0. Copy a 1-based rectangle out of an image.
def cropimage(image: Any, startx: int, starty: int, sizex: int, sizey: int) -> AutomatorImage:
    """Copy a region. startx/starty are 1-based; sizex/sizey are pixel counts.

    The region is clamped so it stays inside the source image.
    """
    img = _as_image(image)
    if sizex < 1 or sizey < 1:
        raise ValueError("crop size must be at least 1x1")
    x0 = max(1, int(startx))
    y0 = max(1, int(starty))
    if x0 > img.width or y0 > img.height:
        raise ValueError("crop start is outside the image")
    x1 = min(img.width, x0 + int(sizex) - 1)
    y1 = min(img.height, y0 + int(sizey) - 1)
    cropped = img.data[y0 - 1 : y1, x0 - 1 : x1].copy()
    height, width = cropped.shape[0], cropped.shape[1]
    out = AutomatorImage(width, height, cropped, source="crop")
    out.info = {
        "crop_startx": x0,
        "crop_starty": y0,
        "crop_sizex": width,
        "crop_sizey": height,
    }
    return out


# function version: 1.0.0. Save an image to a file and return the path.
def saveimage(image: Any, filepath: str) -> str:
    img = _as_image(image)
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)
    PILImage.fromarray(img.data, mode="RGB").save(path)
    return str(path)


# function version: 1.0.0. Load an image file into memory.
def loadimage(filepath: str) -> AutomatorImage:
    path = Path(filepath)
    with PILImage.open(path) as pil:
        rgb = pil.convert("RGB")
        data = np.array(rgb, dtype=np.uint8)
    height, width = data.shape[0], data.shape[1]
    image = AutomatorImage(width, height, data, source=str(path))
    sidecar = path.with_suffix(path.suffix + ".json")
    if sidecar.is_file():
        image.info = json.loads(sidecar.read_text(encoding="utf-8"))
    return image


# function version: 1.0.0. Write image info to a JSON sidecar file.
def saveimageinfo(filepath: str, info: dict[str, Any]) -> str:
    """Write related info next to an image as ``<image>.json``."""
    path = Path(filepath)
    sidecar = path if path.suffix == ".json" else path.with_suffix(path.suffix + ".json")
    sidecar.parent.mkdir(parents=True, exist_ok=True)
    sidecar.write_text(json.dumps(info, indent=2), encoding="utf-8")
    return str(sidecar)


# function version: 1.0.0. Read image info from a JSON sidecar, or return an empty dict.
def loadimageinfo(filepath: str) -> dict[str, Any]:
    path = Path(filepath)
    sidecar = path if path.suffix == ".json" else path.with_suffix(path.suffix + ".json")
    if not sidecar.is_file():
        return {}
    return json.loads(sidecar.read_text(encoding="utf-8"))


# function version: 1.0.0. Load every image in a folder, keyed by file stem.
def loadsavedimages(directory: str) -> dict[str, AutomatorImage]:
    """Load every image file in a directory into memory, keyed by stem name."""
    folder = Path(directory)
    loaded: dict[str, AutomatorImage] = {}
    if not folder.is_dir():
        return loaded
    suffixes = {".png", ".bmp", ".jpg", ".jpeg", ".gif", ".webp"}
    for path in sorted(folder.iterdir()):
        if path.is_file() and path.suffix.lower() in suffixes:
            loaded[path.stem] = loadimage(str(path))
    return loaded


# function version: 1.0.0. Return whether a 1-based pixel matches a color within tolerance.
def comparepixels(
    image: Any,
    x: int,
    y: int,
    color: Any,
    variationR: int = 0,
    variationG: int = 0,
    variationB: int = 0,
) -> bool:
    """True when the pixel at (x, y) is within per-channel tolerance of color."""
    actual = parse_color(getpixel(image, x, y))
    expected = parse_color(color)
    return (
        abs(actual[0] - expected[0]) <= int(variationR)
        and abs(actual[1] - expected[1]) <= int(variationG)
        and abs(actual[2] - expected[2]) <= int(variationB)
    )


# --- delays ---
from dataclasses import dataclass, field


# function version: 1.0.0. Return a monotonic clock reading in milliseconds.
def monotonic_ms() -> float:
    return time.monotonic() * 1000.0


@dataclass
class DelayedAction:
    due_ms: float
    payload: Any
    created_ms: float = field(default_factory=monotonic_ms)


class DelayQueue:
    """Schedule payloads; pop those whose time counter has expired."""

    # function version: 1.0.0. Create a delay queue with an optional clock.
    def __init__(self, clock: Callable[[], float] | None = None) -> None:
        self._clock = clock or monotonic_ms
        self._items: list[DelayedAction] = []

    # function version: 1.0.0. Queue a payload to become due after a delay.
    def schedule(self, delay_ms: float, payload: Any) -> DelayedAction:
        now = self._clock()
        item = DelayedAction(due_ms=now + float(delay_ms), payload=payload, created_ms=now)
        self._items.append(item)
        return item

    # function version: 1.0.0. Return how many delayed payloads are still queued.
    def pending(self) -> int:
        return len(self._items)

    # function version: 1.0.0. Remove and return payloads whose delay has expired.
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

    # function version: 1.0.0. Drop every queued delayed payload.
    def clear(self) -> None:
        self._items.clear()


# --- settings ---
from pathlib import Path

# Settings the library and example script understand. The caller writes the loop.
SETTING_KEYS = {
    "saved_images_dir",
    "dry_run",
    "coordspace",
    "window_title",
    "delay_min_ms",
    "delay_max_ms",
    "loop_interval_ms",
    "maxbadpixels",
    "variationR",
    "variationG",
    "variationB",
    "maxvariationedpixels",
    "minimalsimilaritytoinstantmatchPCT",
}

FORBIDDEN_KEYS = {
    "cases",
    "steps",
    "actions",
    "when",
    "then",
    "compare",
    "act",
    "loop",
}


# function version: 1.0.0. Return the default minor settings.
def default_settings() -> dict[str, Any]:
    return {
        "saved_images_dir": "saved_images",
        "dry_run": False,
        "coordspace": "window",
        "window_title": None,
        "delay_min_ms": 40,
        "delay_max_ms": 120,
        "loop_interval_ms": 200,
        "maxbadpixels": 0,
        "variationR": 0,
        "variationG": 0,
        "variationB": 0,
        "maxvariationedpixels": None,
        "minimalsimilaritytoinstantmatchPCT": None,
    }


# function version: 1.0.0. Load one settings file or merge every JSON file in a folder.
def loadsettings(path: str) -> dict[str, Any]:
    """Load one JSON settings file, or merge every JSON file in a directory.

    Files may only contain minor settings such as delays, tolerances, dry run,
    and the saved-image folder. Compare/act cases and loop definitions are rejected.
    """
    target = Path(path)
    if not target.exists():
        raise FileNotFoundError(f"settings path not found: {path}")
    settings = default_settings()
    if target.is_dir():
        files = sorted(p for p in target.iterdir() if p.suffix.lower() == ".json")
        if not files:
            raise FileNotFoundError(f"no JSON settings files in {path}")
        for file in files:
            settings.update(_read_settings(file))
        settings["_settings_paths"] = [str(p) for p in files]
        return settings
    settings.update(_read_settings(target))
    settings["_settings_paths"] = [str(target)]
    return settings


# function version: 1.0.0. Read one settings object and reject unsupported keys.
def _read_settings(path: Path) -> dict[str, Any]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"settings root must be a JSON object: {path}")
    forbidden = sorted(key for key in raw if key in FORBIDDEN_KEYS)
    if forbidden:
        raise ValueError(
            "settings files cannot define compare/act cases or the main loop; "
            f"remove {', '.join(forbidden)} from {path}"
        )
    unknown = sorted(key for key in raw if key not in SETTING_KEYS)
    if unknown:
        raise ValueError(f"unknown settings in {path}: {', '.join(unknown)}")
    return dict(raw)


# --- memory backend ---
class MemoryBackend:
    # function version: 1.0.0. Create an in-memory backend for tests and non-Windows runs.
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

    # function version: 1.0.0. Store the window image this backend will return.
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

    # function version: 1.0.0. Store the screen image this backend will return.
    def set_screen_image(self, image: AutomatorImage, screendata: Any = None) -> None:
        key = _identity(screendata)
        if key is None:
            self.default_screen = image
        else:
            self.screen_images[key] = image

    # function version: 1.0.0. Return a copy of the stored window image.
    def capture_window(self, windowdata: Any) -> AutomatorImage:
        image = self._lookup(self.window_images, self.default_window, windowdata, "window")
        if isinstance(windowdata, dict):
            self.last_window_origin = (
                int(windowdata.get("screenx", self.last_window_origin[0])),
                int(windowdata.get("screeny", self.last_window_origin[1])),
            )
        return _clone(image, "window")

    # function version: 1.0.0. Return a copy of the stored screen image.
    def capture_screen(self, screendata: Any) -> AutomatorImage:
        image = self._lookup(self.screen_images, self.default_screen, screendata, "screen")
        return _clone(image, "screen")

    # function version: 1.0.0. Find a stored window or screen image, or raise if none was injected.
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

    # function version: 1.0.0. Convert a 1-based window pixel to a screen pixel.
    def window_to_screen(self, x: int, y: int) -> tuple[int, int]:
        ox, oy = self.last_window_origin
        return (ox + x - 1, oy + y - 1)

    # function version: 1.0.0. Record a mouse move to a 1-based screen pixel.
    def move_mouse_screen(self, x: int, y: int) -> None:
        self.cursor = (int(x), int(y))
        self.events.append(("move", int(x), int(y)))

    # function version: 1.0.0. Record a mouse button press or release.
    def mouse_button(self, button: str, down: bool) -> None:
        name = button.lower()
        if down:
            self.mouse_buttons_down.add(name)
        else:
            self.mouse_buttons_down.discard(name)
        self.events.append(("mouse", name, "down" if down else "up", self.cursor))

    # function version: 1.0.0. Record a key press or release.
    def key_event(self, key: str, down: bool) -> None:
        name = key.lower()
        if down:
            self.keys_down.add(name)
        else:
            self.keys_down.discard(name)
        self.events.append(("key", name, "down" if down else "up"))

    # function version: 1.0.0. Return the recorded 1-based cursor position.
    def cursor_position(self) -> tuple[int, int]:
        return self.cursor

    # function version: 1.0.0. Record a delay, and sleep only when instant sleep is off.
    def sleep_ms(self, milliseconds: float) -> None:
        self.slept_ms.append(float(milliseconds))
        if not self.instant_sleep and milliseconds > 0:
            time.sleep(milliseconds / 1000.0)


# function version: 1.0.0. Turn a window or screen selector into a lookup key.
def _identity(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, dict):
        for key in ("id", "title", "name", "monitor", "hwnd"):
            if key in value and value[key] is not None:
                return str(value[key])
        return None
    return str(value)


# function version: 1.0.0. Copy an image so the caller can discard the copy.
def _clone(image: AutomatorImage, source: str) -> AutomatorImage:
    data = np.array(image.data, copy=True)
    clone = image_from_rgb(image.width, image.height, data, source=source)
    clone.info = dict(image.info)
    return clone


# function version: 1.0.0. Build a solid-color image.
def solid_image(width: int, height: int, color: tuple[int, int, int]) -> AutomatorImage:
    data = np.zeros((height, width, 3), dtype=np.uint8)
    data[:, :] = color
    return image_from_rgb(width, height, data)


# --- windows backend ---
user32 = None
gdi32 = None

# function version: 1.0.0. Load the Win32 DLLs used for capture and input.
def _ensure_winapi() -> None:
    """Load Win32 DLLs on first Windows capture or input call."""
    global user32, gdi32
    if user32 is not None:
        return
    if sys.platform != "win32":
        raise RuntimeError("Win32 capture and input require Windows")
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
    _bind_winapi()

SRCCOPY = 0x00CC0020
PW_CLIENTONLY = 0x00000001
PW_RENDERFULLCONTENT = 0x00000002
DIB_RGB_COLORS = 0
BI_RGB = 0
SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79
INPUT_MOUSE = 0
INPUT_KEYBOARD = 1
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_MIDDLEDOWN = 0x0020
MOUSEEVENTF_MIDDLEUP = 0x0040
MOUSEEVENTF_ABSOLUTE = 0x8000
MOUSEEVENTF_VIRTUALDESK = 0x4000
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_EXTENDEDKEY = 0x0001

# Virtual-key codes for common names used in configs.
_VK = {
    "backspace": 0x08,
    "tab": 0x09,
    "enter": 0x0D,
    "return": 0x0D,
    "shift": 0x10,
    "ctrl": 0x11,
    "control": 0x11,
    "alt": 0x12,
    "pause": 0x13,
    "capslock": 0x14,
    "esc": 0x1B,
    "escape": 0x1B,
    "space": 0x20,
    "pageup": 0x21,
    "pagedown": 0x22,
    "end": 0x23,
    "home": 0x24,
    "left": 0x25,
    "up": 0x26,
    "right": 0x27,
    "down": 0x28,
    "insert": 0x2D,
    "delete": 0x2E,
    "win": 0x5B,
    "lwin": 0x5B,
    "rwin": 0x5C,
    "num0": 0x60,
    "num1": 0x61,
    "num2": 0x62,
    "num3": 0x63,
    "num4": 0x64,
    "num5": 0x65,
    "num6": 0x66,
    "num7": 0x67,
    "num8": 0x68,
    "num9": 0x69,
    "f1": 0x70,
    "f2": 0x71,
    "f3": 0x72,
    "f4": 0x73,
    "f5": 0x74,
    "f6": 0x75,
    "f7": 0x76,
    "f8": 0x77,
    "f9": 0x78,
    "f10": 0x79,
    "f11": 0x7A,
    "f12": 0x7B,
    "lshift": 0xA0,
    "rshift": 0xA1,
    "lctrl": 0xA2,
    "rctrl": 0xA3,
    "lalt": 0xA4,
    "ralt": 0xA5,
}

_EXTENDED = {
    "left",
    "up",
    "right",
    "down",
    "insert",
    "delete",
    "home",
    "end",
    "pageup",
    "pagedown",
    "rctrl",
    "ralt",
}

_MOUSE_DOWN = {
    "left": MOUSEEVENTF_LEFTDOWN,
    "right": MOUSEEVENTF_RIGHTDOWN,
    "middle": MOUSEEVENTF_MIDDLEDOWN,
}
_MOUSE_UP = {
    "left": MOUSEEVENTF_LEFTUP,
    "right": MOUSEEVENTF_RIGHTUP,
    "middle": MOUSEEVENTF_MIDDLEUP,
}


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class INPUTUNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("union", INPUTUNION)]


class MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD),
    ]


# WINFUNCTYPE is Windows-only. The fallback lets this file import off Windows.
_WINFUNCTYPE = getattr(ctypes, "WINFUNCTYPE", ctypes.CFUNCTYPE)
WNDENUMPROC = _WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
MONITORENUMPROC = _WINFUNCTYPE(
    wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM
)




# function version: 1.0.0. Set argument and return types on the Win32 functions.
def _bind_winapi() -> None:
    user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    user32.FindWindowW.restype = wintypes.HWND
    user32.GetForegroundWindow.argtypes = []
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]
    user32.EnumWindows.restype = wintypes.BOOL
    user32.EnumDisplayMonitors.argtypes = [
        wintypes.HDC,
        ctypes.c_void_p,
        MONITORENUMPROC,
        wintypes.LPARAM,
    ]
    user32.EnumDisplayMonitors.restype = wintypes.BOOL
    user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(MONITORINFO)]
    user32.GetMonitorInfoW.restype = wintypes.BOOL
    user32.VkKeyScanW.argtypes = [wintypes.WCHAR]
    user32.VkKeyScanW.restype = ctypes.c_short
    user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user32.GetClientRect.restype = wintypes.BOOL
    user32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
    user32.ClientToScreen.restype = wintypes.BOOL
    user32.GetDC.argtypes = [wintypes.HWND]
    user32.GetDC.restype = wintypes.HDC
    user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
    user32.ReleaseDC.restype = ctypes.c_int
    user32.PrintWindow.argtypes = [wintypes.HWND, wintypes.HDC, wintypes.UINT]
    user32.PrintWindow.restype = wintypes.BOOL
    user32.GetSystemMetrics.argtypes = [ctypes.c_int]
    user32.GetSystemMetrics.restype = ctypes.c_int
    user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
    user32.SendInput.restype = wintypes.UINT
    user32.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
    user32.GetCursorPos.restype = wintypes.BOOL
    user32.IsWindow.argtypes = [wintypes.HWND]
    user32.IsWindow.restype = wintypes.BOOL
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetWindowTextW.restype = ctypes.c_int
    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetWindowTextLengthW.restype = ctypes.c_int
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsWindowVisible.restype = wintypes.BOOL
    gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
    gdi32.CreateCompatibleDC.restype = wintypes.HDC
    gdi32.CreateCompatibleBitmap.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
    gdi32.CreateCompatibleBitmap.restype = wintypes.HBITMAP
    gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
    gdi32.SelectObject.restype = wintypes.HGDIOBJ
    gdi32.BitBlt.argtypes = [
        wintypes.HDC,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        wintypes.HDC,
        ctypes.c_int,
        ctypes.c_int,
        wintypes.DWORD,
    ]
    gdi32.BitBlt.restype = wintypes.BOOL
    gdi32.GetDIBits.argtypes = [
        wintypes.HDC,
        wintypes.HBITMAP,
        wintypes.UINT,
        wintypes.UINT,
        ctypes.c_void_p,
        ctypes.POINTER(BITMAPINFO),
        wintypes.UINT,
    ]
    gdi32.GetDIBits.restype = ctypes.c_int
    gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
    gdi32.DeleteObject.restype = wintypes.BOOL
    gdi32.DeleteDC.argtypes = [wintypes.HDC]
    gdi32.DeleteDC.restype = wintypes.BOOL

# function version: 1.0.0. Ask Windows to report physical pixels.
def _enable_dpi_awareness() -> None:
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
        return
    except Exception:
        pass
    try:
        user32.SetProcessDPIAware()
    except Exception:
        pass


# function version: 1.0.0. Map a key name to a Windows virtual-key code.
def _vk_code(key: str) -> int:
    name = key.strip().lower()
    if name in _VK:
        return _VK[name]
    if len(name) == 1:
        char = name.upper()
        code = user32.VkKeyScanW(ord(char))
        if code == -1:
            raise ValueError(f"no virtual-key mapping for {key!r}")
        return code & 0xFF
    raise ValueError(f"unknown key name {key!r}")


# function version: 1.0.0. Find the window handle for a title, handle, or selector.
def _resolve_hwnd(windowdata: Any) -> int:
    if windowdata is None:
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            raise RuntimeError("no foreground window to capture")
        return int(hwnd)
    if isinstance(windowdata, int):
        if not user32.IsWindow(windowdata):
            raise RuntimeError(f"hwnd {windowdata} is not a window")
        return windowdata
    if isinstance(windowdata, str):
        hwnd = user32.FindWindowW(None, windowdata)
        if hwnd:
            return int(hwnd)
        found = _find_window_contains(windowdata)
        if found:
            return found
        raise RuntimeError(f"no window titled {windowdata!r}")
    if isinstance(windowdata, dict):
        if windowdata.get("hwnd") is not None:
            return _resolve_hwnd(int(windowdata["hwnd"]))
        if windowdata.get("title"):
            return _resolve_hwnd(str(windowdata["title"]))
        if windowdata.get("title_contains"):
            found = _find_window_contains(str(windowdata["title_contains"]))
            if found:
                return found
            raise RuntimeError(f"no window title containing {windowdata['title_contains']!r}")
        if windowdata.get("foreground"):
            return _resolve_hwnd(None)
    raise ValueError(f"unsupported windowdata: {windowdata!r}")


# function version: 1.0.0. Find the first visible window whose title contains a fragment.
def _find_window_contains(fragment: str) -> int | None:
    needle = fragment.lower()
    found: list[int] = []

    @WNDENUMPROC
    # function version: 1.0.0. Check one window title while enumerating windows.
    def callback(hwnd, _lparam):
        if not user32.IsWindowVisible(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return True
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        if needle in buf.value.lower():
            found.append(int(hwnd))
            return False
        return True

    user32.EnumWindows(callback, 0)
    return found[0] if found else None


# function version: 1.0.0. Copy a bitmap into a top-down BGRA array.
def _read_bitmap_bgra(hdc: int, hbmp: int, width: int, height: int) -> np.ndarray:
    """Copy a deselected bitmap into a top-down BGRA array."""
    buf = (ctypes.c_ubyte * (width * height * 4))()

    # function version: 1.0.0. Read bitmap bits with the requested DIB height.
    def grab(bi_height: int) -> int:
        info = BITMAPINFO()
        info.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        info.bmiHeader.biWidth = width
        info.bmiHeader.biHeight = bi_height
        info.bmiHeader.biPlanes = 1
        info.bmiHeader.biBitCount = 32
        info.bmiHeader.biCompression = BI_RGB
        return int(gdi32.GetDIBits(hdc, hbmp, 0, height, buf, ctypes.byref(info), DIB_RGB_COLORS))

    # GetDIBits requires the bitmap not to be selected into a DC.
    got = grab(-height)
    bgra = np.frombuffer(buf, dtype=np.uint8).reshape((height, width, 4)).copy()
    if got == height:
        return bgra
    got = grab(height)
    if got != height:
        raise RuntimeError("GetDIBits failed")
    bgra = np.frombuffer(buf, dtype=np.uint8).reshape((height, width, 4)).copy()
    return np.flipud(bgra)


# function version: 1.0.0. Convert a captured bitmap into an RGB image.
def _bitmap_to_image(hdc: int, hbmp: int, width: int, height: int, source: str) -> AutomatorImage:
    bgra = _read_bitmap_bgra(hdc, hbmp, width, height)
    rgb = np.empty((height, width, 3), dtype=np.uint8)
    rgb[:, :, 0] = bgra[:, :, 2]
    rgb[:, :, 1] = bgra[:, :, 1]
    rgb[:, :, 2] = bgra[:, :, 0]
    return image_from_rgb(width, height, rgb, source=source)


# function version: 1.0.0. Capture a screen rectangle into an image.
def _capture_rect(left: int, top: int, width: int, height: int, source: str) -> AutomatorImage:
    if width < 1 or height < 1:
        raise RuntimeError("capture rectangle is empty")
    screen_dc = user32.GetDC(0)
    if not screen_dc:
        raise RuntimeError("GetDC failed for the screen")
    mem_dc = gdi32.CreateCompatibleDC(screen_dc)
    bitmap = gdi32.CreateCompatibleBitmap(screen_dc, width, height)
    old = None
    try:
        if not mem_dc:
            raise RuntimeError("CreateCompatibleDC failed")
        if not bitmap:
            raise RuntimeError("CreateCompatibleBitmap failed")
        old = gdi32.SelectObject(mem_dc, bitmap)
        if not gdi32.BitBlt(mem_dc, 0, 0, width, height, screen_dc, left, top, SRCCOPY):
            raise RuntimeError("BitBlt screen capture failed")
        gdi32.SelectObject(mem_dc, old)
        old = None
        return _bitmap_to_image(mem_dc, bitmap, width, height, source)
    finally:
        if old is not None and mem_dc:
            gdi32.SelectObject(mem_dc, old)
        if bitmap:
            gdi32.DeleteObject(bitmap)
        if mem_dc:
            gdi32.DeleteDC(mem_dc)
        user32.ReleaseDC(0, screen_dc)


# function version: 1.0.0. List monitor rectangles as left, top, width, and height.
def _monitors() -> list[tuple[int, int, int, int]]:
    found: list[tuple[int, int, int, int]] = []

    @MONITORENUMPROC
    # function version: 1.0.0. Record one monitor rectangle while enumerating displays.
    def callback(hmonitor, _hdc, _rect, _lparam):
        info = MONITORINFO()
        info.cbSize = ctypes.sizeof(MONITORINFO)
        user32.GetMonitorInfoW(hmonitor, ctypes.byref(info))
        r = info.rcMonitor
        found.append((int(r.left), int(r.top), int(r.right - r.left), int(r.bottom - r.top)))
        return True

    user32.EnumDisplayMonitors(0, 0, callback, 0)
    return found


class WindowsBackend:
    # function version: 1.0.0. Prepare Win32 capture and remember the last window origin.
    def __init__(self) -> None:
        _ensure_winapi()
        _enable_dpi_awareness()
        self.last_window_origin = (1, 1)
        self._last_hwnd = 0

    # function version: 1.0.0. Capture a window client area into an image.
    def capture_window(self, windowdata: Any) -> AutomatorImage:
        hwnd = _resolve_hwnd(windowdata)
        rect = wintypes.RECT()
        if not user32.GetClientRect(hwnd, ctypes.byref(rect)):
            raise RuntimeError("GetClientRect failed")
        width = int(rect.right - rect.left)
        height = int(rect.bottom - rect.top)
        if width < 1 or height < 1:
            raise RuntimeError("window client area is empty")

        origin = wintypes.POINT(0, 0)
        user32.ClientToScreen(hwnd, ctypes.byref(origin))
        # 1-based screen pixel of the window client origin.
        self.last_window_origin = (int(origin.x) + 1, int(origin.y) + 1)
        self._last_hwnd = hwnd

        window_dc = user32.GetDC(hwnd)
        mem_dc = gdi32.CreateCompatibleDC(window_dc)
        bitmap = gdi32.CreateCompatibleBitmap(window_dc, width, height)
        old = gdi32.SelectObject(mem_dc, bitmap)
        try:
            printed = user32.PrintWindow(hwnd, mem_dc, PW_CLIENTONLY | PW_RENDERFULLCONTENT)
            if not printed:
                if not gdi32.BitBlt(mem_dc, 0, 0, width, height, window_dc, 0, 0, SRCCOPY):
                    raise RuntimeError("window capture failed")
            gdi32.SelectObject(mem_dc, old)
            old = None
            image = _bitmap_to_image(mem_dc, bitmap, width, height, "window")
        finally:
            if old is not None:
                gdi32.SelectObject(mem_dc, old)
            gdi32.DeleteObject(bitmap)
            gdi32.DeleteDC(mem_dc)
            user32.ReleaseDC(hwnd, window_dc)
        image.info = {
            "hwnd": hwnd,
            "screenx": self.last_window_origin[0],
            "screeny": self.last_window_origin[1],
        }
        return image

    # function version: 1.0.0. Capture the selected screen rectangle into an image.
    def capture_screen(self, screendata: Any) -> AutomatorImage:
        left, top, width, height = self._screen_rect(screendata)
        image = _capture_rect(left, top, width, height, "screen")
        image.info = {"left": left, "top": top, "width": width, "height": height}
        # Screen captures use 1-based coordinates local to the captured rectangle.
        self.last_window_origin = (left + 1, top + 1)
        return image

    # function version: 1.0.0. Resolve a screen selector to left, top, width, and height.
    def _screen_rect(self, screendata: Any) -> tuple[int, int, int, int]:
        monitors = _monitors()
        if screendata is None or screendata == "primary" or screendata == 0:
            if monitors:
                return monitors[0]
            width = user32.GetSystemMetrics(0)
            height = user32.GetSystemMetrics(1)
            return 0, 0, width, height
        if isinstance(screendata, int):
            index = screendata - 1 if screendata >= 1 else screendata
            if index < 0 or index >= len(monitors):
                raise RuntimeError(f"monitor {screendata} is not available")
            return monitors[index]
        if isinstance(screendata, str) and screendata.isdigit():
            return self._screen_rect(int(screendata))
        if isinstance(screendata, dict):
            if all(k in screendata for k in ("left", "top", "width", "height")):
                return (
                    int(screendata["left"]),
                    int(screendata["top"]),
                    int(screendata["width"]),
                    int(screendata["height"]),
                )
            if "monitor" in screendata:
                return self._screen_rect(int(screendata["monitor"]))
            if screendata.get("virtual"):
                return (
                    user32.GetSystemMetrics(SM_XVIRTUALSCREEN),
                    user32.GetSystemMetrics(SM_YVIRTUALSCREEN),
                    user32.GetSystemMetrics(SM_CXVIRTUALSCREEN),
                    user32.GetSystemMetrics(SM_CYVIRTUALSCREEN),
                )
        raise ValueError(f"unsupported screendata: {screendata!r}")

    # function version: 1.0.0. Convert a 1-based window pixel to a screen pixel.
    def window_to_screen(self, x: int, y: int) -> tuple[int, int]:
        ox, oy = self.last_window_origin
        return (ox + int(x) - 1, oy + int(y) - 1)

    # function version: 1.0.0. Move the mouse to a 1-based screen pixel.
    def move_mouse_screen(self, x: int, y: int) -> None:
        # Input uses 1-based screen pixels; Win32 absolute coords are 0-based.
        px = int(x) - 1
        py = int(y) - 1
        vx = user32.GetSystemMetrics(SM_XVIRTUALSCREEN)
        vy = user32.GetSystemMetrics(SM_YVIRTUALSCREEN)
        vw = user32.GetSystemMetrics(SM_CXVIRTUALSCREEN)
        vh = user32.GetSystemMetrics(SM_CYVIRTUALSCREEN)
        if vw < 2:
            vw = 2
        if vh < 2:
            vh = 2
        abs_x = int(round((px - vx) * 65535 / (vw - 1)))
        abs_y = int(round((py - vy) * 65535 / (vh - 1)))
        abs_x = min(max(abs_x, 0), 65535)
        abs_y = min(max(abs_y, 0), 65535)
        self._send_mouse(abs_x, abs_y, MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK)

    # function version: 1.0.0. Press or release a mouse button.
    def mouse_button(self, button: str, down: bool) -> None:
        name = button.lower()
        table = _MOUSE_DOWN if down else _MOUSE_UP
        if name not in table:
            raise ValueError(f"unknown mouse button {button!r}")
        self._send_mouse(0, 0, table[name])

    # function version: 1.0.0. Press or release a key.
    def key_event(self, key: str, down: bool) -> None:
        vk = _vk_code(key)
        flags = 0 if down else KEYEVENTF_KEYUP
        if key.strip().lower() in _EXTENDED:
            flags |= KEYEVENTF_EXTENDEDKEY
        inp = INPUT()
        inp.type = INPUT_KEYBOARD
        inp.union.ki = KEYBDINPUT(vk, 0, flags, 0, None)
        sent = user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
        if sent != 1:
            raise RuntimeError(f"SendInput key failed for {key!r}")

    # function version: 1.0.0. Return the current 1-based cursor position.
    def cursor_position(self) -> tuple[int, int]:
        point = wintypes.POINT()
        if not user32.GetCursorPos(ctypes.byref(point)):
            raise RuntimeError("GetCursorPos failed")
        return (int(point.x) + 1, int(point.y) + 1)

    # function version: 1.0.0. Sleep for the requested number of milliseconds.
    def sleep_ms(self, milliseconds: float) -> None:
        if milliseconds > 0:
            time.sleep(milliseconds / 1000.0)

    # function version: 1.0.0. Send one mouse input event.
    def _send_mouse(self, dx: int, dy: int, flags: int) -> None:
        inp = INPUT()
        inp.type = INPUT_MOUSE
        inp.union.mi = MOUSEINPUT(dx, dy, 0, flags, 0, None)
        sent = user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
        if sent != 1:
            raise RuntimeError("SendInput mouse failed")

# --- backend selection ---
_backend: Optional[Any] = None


# function version: 1.0.0. Choose the Windows backend, or the memory backend off Windows.
def default_backend():
    if sys.platform == "win32":
        return WindowsBackend()
    return MemoryBackend()


# function version: 1.0.0. Return the active backend, creating the default if needed.
def get_backend():
    global _backend
    if _backend is None:
        _backend = default_backend()
    return _backend


# function version: 1.0.0. Replace the active backend, or restore the default with None.
def set_backend(backend: Optional[Any]) -> None:
    """Replace the active backend. Pass None to restore the platform default."""
    global _backend
    _backend = backend

# --- capture ---
# function version: 1.0.0. Capture a window into memory.
def getwindowimage(windowdata: Any = None) -> AutomatorImage:
    """Capture a specific window into memory.

    windowdata may be a title string, an hwnd, or a dict with title, hwnd,
    title_contains, or id. Coordinates in the returned image are 1-based
    client-area pixels.
    """
    return get_backend().capture_window(windowdata)


# function version: 1.0.0. Capture a screen into memory.
def getscreenimage(windowdata: Any = None) -> AutomatorImage:
    """Capture a screen into memory.

    The spec names the argument windowdata; this function treats it as a
    screen identity: None or \"primary\" for the primary monitor, an integer
    monitor index, or a dict with monitor, id, or left/top/width/height.
    """
    return get_backend().capture_screen(windowdata)

# --- search ---
# Primary axis, secondary axis. Default: left-to-right, then next row down.
_DIRECTIONS = {
    None: ("x+", "y+"),
    "": ("x+", "y+"),
    "topleft": ("x+", "y+"),
    "topleft-ltr-down": ("x+", "y+"),
    "leftright-topdown": ("x+", "y+"),
    "topright": ("x-", "y+"),
    "topright-rtl-down": ("x-", "y+"),
    "rightleft-topdown": ("x-", "y+"),
    "bottomleft": ("x+", "y-"),
    "bottomleft-ltr-up": ("x+", "y-"),
    "leftright-bottomup": ("x+", "y-"),
    "bottomright": ("x-", "y-"),
    "bottomright-rtl-up": ("x-", "y-"),
    "rightleft-bottomup": ("x-", "y-"),
    "topleft-ttb-right": ("y+", "x+"),
    "topdown-leftright": ("y+", "x+"),
    "topright-ttb-left": ("y+", "x-"),
    "topdown-rightleft": ("y+", "x-"),
    "bottomleft-btt-right": ("y-", "x+"),
    "bottomup-leftright": ("y-", "x+"),
    "bottomright-btt-left": ("y-", "x-"),
    "bottomup-rightleft": ("y-", "x-"),
}


# function version: 1.0.0. Turn a search-direction name into primary and secondary axes.
def _parse_direction(searchdirection: Any) -> tuple[str, str]:
    if isinstance(searchdirection, str):
        key = searchdirection.strip().lower()
    else:
        key = searchdirection
    if key not in _DIRECTIONS:
        known = ", ".join(sorted(k for k in _DIRECTIONS if k))
        raise ValueError(f"unknown searchdirection {searchdirection!r}; use one of: {known}")
    return _DIRECTIONS[key]


# function version: 1.0.0. Clamp a 1-based search area to the image.
def _clamp_area(
    width: int,
    height: int,
    startx: int | None,
    starty: int | None,
    endx: int | None,
    endy: int | None,
) -> tuple[int, int, int, int]:
    sx = 1 if startx is None else int(startx)
    sy = 1 if starty is None else int(starty)
    ex = width if endx is None else int(endx)
    ey = height if endy is None else int(endy)
    sx = min(max(sx, 1), width)
    sy = min(max(sy, 1), height)
    ex = min(max(ex, 1), width)
    ey = min(max(ey, 1), height)
    return sx, sy, ex, ey


# function version: 1.0.0. Return the needle origins that keep the needle inside the search area.
def _origin_ranges(
    big: AutomatorImage,
    small: AutomatorImage,
    startx: int | None,
    starty: int | None,
    endx: int | None,
    endy: int | None,
) -> tuple[int, int, int, int] | None:
    """Inclusive 1-based needle top-left ranges so the needle stays in the area."""
    sx, sy, ex, ey = _clamp_area(big.width, big.height, startx, starty, endx, endy)
    if ex < sx or ey < sy:
        return None
    min_ox = sx
    min_oy = sy
    max_ox = ex - small.width + 1
    max_oy = ey - small.height + 1
    max_ox = min(max_ox, big.width - small.width + 1)
    max_oy = min(max_oy, big.height - small.height + 1)
    if max_ox < min_ox or max_oy < min_oy:
        return None
    return min_ox, max_ox, min_oy, max_oy


# function version: 1.0.0. Return coordinates along one axis in the requested direction.
def _axis_values(start: int, end: int, direction: str) -> range:
    if direction.endswith("+"):
        return range(start, end + 1)
    return range(end, start - 1, -1)


# function version: 1.0.0. Yield needle origins in the requested search direction.
def _iter_origins(
    ranges: tuple[int, int, int, int],
    searchdirection: Any,
):
    min_ox, max_ox, min_oy, max_oy = ranges
    primary, secondary = _parse_direction(searchdirection)
    if primary.startswith("x"):
        for y in _axis_values(min_oy, max_oy, secondary):
            for x in _axis_values(min_ox, max_ox, primary):
                yield x, y
    else:
        for x in _axis_values(min_ox, max_ox, secondary):
            for y in _axis_values(min_oy, max_oy, primary):
                yield x, y


# function version: 1.0.0. Mark pixels that match any of the given colors.
def _color_mask(data: np.ndarray, colors: set[tuple[int, int, int]]) -> np.ndarray:
    mask = np.zeros(data.shape[:2], dtype=bool)
    if not colors:
        return mask
    for r, g, b in colors:
        mask |= (data[:, :, 0] == r) & (data[:, :, 1] == g) & (data[:, :, 2] == b)
    return mask


# function version: 1.0.0. Count bad, matched, and compared pixels for one needle placement.
def _score_placement(
    region: np.ndarray,
    needle: np.ndarray,
    small_trans: np.ndarray,
    big_trans: np.ndarray,
    variationR: int,
    variationG: int,
    variationB: int,
    maxvariationedpixels: int,
    ignore_transparent: bool,
) -> tuple[int, int, int]:
    """Return (bad_pixels, matched_pixels, compared_pixels).

    Transparent pixels match any opposite color. When ignore_transparent is
    true they count as neither similarity nor mismatch.
    small_trans is the needle mask; big_trans is the haystack mask sliced to
    the same window as region.
    """
    transparent = small_trans | big_trans

    diff = np.abs(region.astype(np.int16) - needle.astype(np.int16))
    exact = (
        (diff[:, :, 0] == 0) & (diff[:, :, 1] == 0) & (diff[:, :, 2] == 0)
    )
    within = (
        (diff[:, :, 0] <= variationR)
        & (diff[:, :, 1] <= variationG)
        & (diff[:, :, 2] <= variationB)
    )
    used_variation = within & ~exact & ~transparent
    variation_count = int(np.count_nonzero(used_variation))
    overflow = max(0, variation_count - maxvariationedpixels)

    mismatch = ~transparent & ~within
    bad = int(np.count_nonzero(mismatch)) + overflow

    considered = ~transparent if ignore_transparent else np.ones(needle.shape[:2], dtype=bool)
    compared = int(np.count_nonzero(considered))
    matched = compared - bad if ignore_transparent else int(needle.shape[0] * needle.shape[1]) - bad
    if matched < 0:
        matched = 0
    return bad, matched, compared


# function version: 1.0.0. Return how many varied pixels a match may contain.
def _variation_budget(
    needle_pixels: int,
    variationR: int,
    variationG: int,
    variationB: int,
    maxvariationedpixels: int | None,
) -> int:
    if maxvariationedpixels is not None:
        return max(0, int(maxvariationedpixels))
    if variationR or variationG or variationB:
        return needle_pixels
    return 0


# function version: 1.0.0. Format match points as a 1-based table of x,y strings.
def _format_matches(points: list[tuple[int, int]]) -> dict[int, str]:
    return {index: f"{x},{y}" for index, (x, y) in enumerate(points, start=1)}


# function version: 1.0.0. Find needle placements and return them as a 1-based match table.
def imagesearch(
    bigimage: Any,
    smallimage: Any,
    searchdirection: Any = None,
    transbig: Any = None,
    transsmall: Any = None,
    maxbadpixels: int | None = 0,
    variationR: int | None = 0,
    variationG: int | None = 0,
    variationB: int | None = 0,
    maxvariationedpixels: int | None = None,
    bigimagesearchareastartx: int | None = None,
    bigimagesearchareastarty: int | None = None,
    bigimagesearchareaendx: int | None = None,
    bigimagesearchareaendy: int | None = None,
    maxfindingstobreak: int | None = None,
) -> dict[int, str]:
    """Find needle placements in haystack. Returns {1: \"x,y\", 2: \"x,y\", ...}."""
    big = _as_image(bigimage)
    small = _as_image(smallimage)
    ranges = _origin_ranges(
        big,
        small,
        bigimagesearchareastartx,
        bigimagesearchareastarty,
        bigimagesearchareaendx,
        bigimagesearchareaendy,
    )
    if ranges is None:
        return {}

    trans_big = parse_color_table(transbig)
    trans_small = parse_color_table(transsmall)
    allowed_bad = 0 if maxbadpixels is None else max(0, int(maxbadpixels))
    var_r = 0 if variationR is None else max(0, int(variationR))
    var_g = 0 if variationG is None else max(0, int(variationG))
    var_b = 0 if variationB is None else max(0, int(variationB))
    budget = _variation_budget(small.width * small.height, var_r, var_g, var_b, maxvariationedpixels)
    limit = None if maxfindingstobreak is None else int(maxfindingstobreak)

    found: list[tuple[int, int]] = []
    needle = small.data
    small_trans = _color_mask(needle, trans_small)
    big_trans_full = _color_mask(big.data, trans_big)
    for ox, oy in _iter_origins(ranges, searchdirection):
        region = big.data[oy - 1 : oy - 1 + small.height, ox - 1 : ox - 1 + small.width]
        big_trans = big_trans_full[oy - 1 : oy - 1 + small.height, ox - 1 : ox - 1 + small.width]
        bad, _matched, _compared = _score_placement(
            region,
            needle,
            small_trans,
            big_trans,
            var_r,
            var_g,
            var_b,
            budget,
            ignore_transparent=False,
        )
        if bad <= allowed_bad:
            found.append((ox, oy))
            if limit is not None and limit >= 0 and len(found) >= limit:
                break
    return _format_matches(found)


# function version: 1.0.0. Find the closest needle match and return its score details.
def imagesearchfindmostsimilar_details(
    bigimage: Any,
    smallimage: Any,
    searchdirection: Any = None,
    transbig: Any = None,
    transsmall: Any = None,
    minimalsimilaritytoinstantmatchPCT: float | None = None,
    bigimagesearchareastartx: int | None = None,
    bigimagesearchareastarty: int | None = None,
    bigimagesearchareaendx: int | None = None,
    bigimagesearchareaendy: int | None = None,
    maxfindingstobreak: int | None = None,
) -> dict[str, Any]:
    """Best-match search with scoring details for a caller that wants the score."""
    big = _as_image(bigimage)
    small = _as_image(smallimage)
    ranges = _origin_ranges(
        big,
        small,
        bigimagesearchareastartx,
        bigimagesearchareastarty,
        bigimagesearchareaendx,
        bigimagesearchareaendy,
    )
    empty = {
        "matches": {},
        "x": None,
        "y": None,
        "badpixels": None,
        "matched": None,
        "compared": None,
        "similaritypct": None,
        "candidates": 0,
    }
    if ranges is None:
        return empty

    trans_big = parse_color_table(transbig)
    trans_small = parse_color_table(transsmall)
    instant = (
        None
        if minimalsimilaritytoinstantmatchPCT is None
        else float(minimalsimilaritytoinstantmatchPCT)
    )
    limit = None if maxfindingstobreak is None else int(maxfindingstobreak)

    best_bad: int | None = None
    best_xy: tuple[int, int] | None = None
    best_matched = 0
    best_compared = 0
    candidates = 0
    needle = small.data
    small_trans = _color_mask(needle, trans_small)
    big_trans_full = _color_mask(big.data, trans_big)

    for ox, oy in _iter_origins(ranges, searchdirection):
        region = big.data[oy - 1 : oy - 1 + small.height, ox - 1 : ox - 1 + small.width]
        big_trans = big_trans_full[oy - 1 : oy - 1 + small.height, ox - 1 : ox - 1 + small.width]
        bad, matched, compared = _score_placement(
            region,
            needle,
            small_trans,
            big_trans,
            0,
            0,
            0,
            0,
            ignore_transparent=True,
        )
        candidates += 1
        if best_bad is None or bad < best_bad:
            best_bad = bad
            best_xy = (ox, oy)
            best_matched = matched
            best_compared = compared
        similarity = 0.0 if compared == 0 else (matched / compared) * 100.0
        stop_instant = instant is not None and similarity >= instant
        stop_limit = limit is not None and limit >= 0 and candidates >= limit
        if stop_instant or stop_limit:
            break

    if best_xy is None or best_bad is None:
        return empty
    similaritypct = 0.0 if best_compared == 0 else (best_matched / best_compared) * 100.0
    return {
        "matches": {1: f"{best_xy[0]},{best_xy[1]}"},
        "x": best_xy[0],
        "y": best_xy[1],
        "badpixels": best_bad,
        "matched": best_matched,
        "compared": best_compared,
        "similaritypct": similaritypct,
        "candidates": candidates,
    }


# function version: 1.0.0. Return the single closest match, or an empty table.
def imagesearchfindmostsimilar(
    bigimage: Any,
    smallimage: Any,
    searchdirection: Any = None,
    transbig: Any = None,
    transsmall: Any = None,
    minimalsimilaritytoinstantmatchPCT: float | None = None,
    bigimagesearchareastartx: int | None = None,
    bigimagesearchareastarty: int | None = None,
    bigimagesearchareaendx: int | None = None,
    bigimagesearchareaendy: int | None = None,
    maxfindingstobreak: int | None = None,
) -> dict[int, str]:
    """Return the single best match as {1: \"x,y\"}, or {} if none is possible."""
    details = imagesearchfindmostsimilar_details(
        bigimage,
        smallimage,
        searchdirection,
        transbig,
        transsmall,
        minimalsimilaritytoinstantmatchPCT,
        bigimagesearchareastartx,
        bigimagesearchareastarty,
        bigimagesearchareaendx,
        bigimagesearchareaendy,
        maxfindingstobreak,
    )
    return details["matches"]

# --- input ---
# function version: 1.0.0. Convert a point from window or screen coordinates to the screen.
def _screen_point(x: int, y: int, coordspace: str) -> tuple[int, int]:
    space = (coordspace or "screen").lower()
    if space == "window":
        return get_backend().window_to_screen(int(x), int(y))
    if space == "screen":
        return int(x), int(y)
    raise ValueError("coordspace must be 'screen' or 'window'")


# function version: 1.0.0. Wait a random number of milliseconds and return the delay used.
def randomdelay(min_ms: float, max_ms: float | None = None) -> float:
    """Sleep a random duration in milliseconds. Returns the chosen delay."""
    low = float(min_ms)
    high = low if max_ms is None else float(max_ms)
    if high < low:
        low, high = high, low
    chosen = low if high == low else random.uniform(low, high)
    get_backend().sleep_ms(chosen)
    return chosen


# function version: 1.0.0. Press and release a key.
def presskey(key: str, hold_ms: float | None = None) -> None:
    keydown(key)
    if hold_ms is None:
        randomdelay(20, 60)
    else:
        get_backend().sleep_ms(float(hold_ms))
    keyup(key)


# function version: 1.0.0. Press a key and leave it down.
def keydown(key: str) -> None:
    get_backend().key_event(key, True)


# function version: 1.0.0. Release a key.
def keyup(key: str) -> None:
    get_backend().key_event(key, False)


# function version: 1.0.0. Hold several keys together, then release them.
def chord(keys: Sequence[str], hold_ms: float | None = None) -> None:
    for key in keys:
        keydown(key)
    if hold_ms is None:
        randomdelay(20, 50)
    else:
        get_backend().sleep_ms(float(hold_ms))
    for key in reversed(list(keys)):
        keyup(key)


# function version: 1.0.0. Move the mouse to a 1-based point.
def movemouse(x: int, y: int, coordspace: str = "screen") -> None:
    sx, sy = _screen_point(x, y, coordspace)
    get_backend().move_mouse_screen(sx, sy)


# function version: 1.0.0. Click a mouse button, optionally after moving to a point.
def mouseclick(
    button: str = "left",
    x: int | None = None,
    y: int | None = None,
    coordspace: str = "screen",
    hold_ms: float | None = None,
) -> None:
    if x is not None and y is not None:
        movemouse(x, y, coordspace)
    mousedown(button)
    if hold_ms is None:
        randomdelay(25, 70)
    else:
        get_backend().sleep_ms(float(hold_ms))
    mouseup(button)


# function version: 1.0.0. Press a mouse button.
def mousedown(button: str = "left") -> None:
    get_backend().mouse_button(button, True)


# function version: 1.0.0. Release a mouse button.
def mouseup(button: str = "left") -> None:
    get_backend().mouse_button(button, False)


# function version: 1.0.0. Evaluate one cubic Bezier coordinate.
def _cubic(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    u = 1.0 - t
    return (u ** 3) * p0 + 3 * (u ** 2) * t * p1 + 3 * u * (t ** 2) * p2 + (t ** 3) * p3


# function version: 1.0.0. Map linear time to path progress for a speed curve.
def _ease(t: float, mode: str) -> float:
    """Map linear time 0..1 to path progress with changing speed."""
    t = min(max(t, 0.0), 1.0)
    if mode == "linear":
        return t
    if mode == "easein":
        return t * t
    if mode == "easeout":
        return 1.0 - (1.0 - t) * (1.0 - t)
    # easeinout: slow start, faster middle, slow end
    if t < 0.5:
        return 2.0 * t * t
    return 1.0 - ((-2.0 * t + 2.0) ** 2) / 2.0


# function version: 1.0.0. Build the points of a Bezier mouse path.
def bezier_points(
    start: tuple[int, int],
    end: tuple[int, int],
    steps: int,
    arch: float | None = None,
    speed: str = "easeinout",
    jitter: float = 0.0,
) -> list[tuple[int, int]]:
    """Sample a cubic Bezier arch from start to end with varying speed."""
    steps = max(2, int(steps))
    x0, y0 = float(start[0]), float(start[1])
    x3, y3 = float(end[0]), float(end[1])
    dx, dy = x3 - x0, y3 - y0
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length, dx / length
    if arch is None:
        arch = random.uniform(0.12, 0.35) * length * random.choice((-1.0, 1.0))
    c1 = random.uniform(0.2, 0.4)
    c2 = random.uniform(0.6, 0.8)
    x1 = x0 + dx * c1 + nx * arch
    y1 = y0 + dy * c1 + ny * arch
    x2 = x0 + dx * c2 + nx * arch * random.uniform(0.4, 1.0)
    y2 = y0 + dy * c2 + ny * arch * random.uniform(0.4, 1.0)

    points: list[tuple[int, int]] = []
    for i in range(steps + 1):
        t = _ease(i / steps, speed)
        x = _cubic(x0, x1, x2, x3, t)
        y = _cubic(y0, y1, y2, y3, t)
        if jitter and 0 < i < steps:
            x += random.uniform(-jitter, jitter)
            y += random.uniform(-jitter, jitter)
        points.append((int(round(x)), int(round(y))))
    points[0] = (int(start[0]), int(start[1]))
    points[-1] = (int(end[0]), int(end[1]))
    return points


# function version: 1.0.0. Move the mouse along a Bezier path.
def movemousebezier(
    x: int,
    y: int,
    coordspace: str = "screen",
    duration_ms: float | None = None,
    speed: str | None = None,
    arch: float | None = None,
    steps: int | None = None,
    jitter: float = 0.6,
) -> list[tuple[int, int]]:
    """Move the mouse along a Bezier arch with speed that changes during the move."""
    backend = get_backend()
    start = backend.cursor_position()
    end = _screen_point(x, y, coordspace)
    distance = math.hypot(end[0] - start[0], end[1] - start[1])
    if duration_ms is None:
        duration_ms = random.uniform(180, 420) + distance * random.uniform(0.4, 1.1)
    if speed is None:
        speed = random.choice(("easeinout", "easein", "easeout", "linear"))
    if steps is None:
        steps = max(8, int(distance / random.uniform(6.0, 14.0)) + random.randint(4, 10))
    path = bezier_points(start, end, steps, arch=arch, speed=speed, jitter=jitter)

    # Per-step delays follow the ease curve so speed changes during the move.
    weights = []
    for i in range(1, len(path)):
        t0 = (i - 1) / (len(path) - 1)
        t1 = i / (len(path) - 1)
        travel = abs(_ease(t1, speed) - _ease(t0, speed))
        weights.append(max(travel, 0.0001) * random.uniform(0.85, 1.15))
    total_w = sum(weights) or 1.0
    for point, weight in zip(path[1:], weights):
        backend.move_mouse_screen(point[0], point[1])
        backend.sleep_ms(duration_ms * (weight / total_w))
    return path


# function version: 1.0.0. Drag from one point to another.
def dragdrop(
    startx: int,
    starty: int,
    endx: int,
    endy: int,
    button: str = "left",
    coordspace: str = "screen",
    duration_ms: float | None = None,
) -> None:
    movemousebezier(startx, starty, coordspace=coordspace, duration_ms=duration_ms)
    randomdelay(30, 80)
    mousedown(button)
    randomdelay(40, 90)
    movemousebezier(endx, endy, coordspace=coordspace, duration_ms=duration_ms)
    randomdelay(30, 70)
    mouseup(button)


# function version: 1.0.0. Type a string one key at a time.
def typetext(text: str, delay_min_ms: float = 20, delay_max_ms: float = 70) -> None:
    for char in text:
        if char == " ":
            presskey("space")
        elif char == "\n":
            presskey("enter")
        else:
            presskey(char)
        randomdelay(delay_min_ms, delay_max_ms)


# function version: 1.0.0. Press a sequence of keys.
def presskeys(keys: Iterable[str]) -> None:
    for key in keys:
        presskey(key)
        randomdelay(20, 50)


__all__ = [
    "DelayQueue",
    "MemoryBackend",
    "chord",
    "cropimage",
    "discardimage",
    "dragdrop",
    "get_backend",
    "getpixel",
    "getscreenimage",
    "getwindowimage",
    "image_from_rgb",
    "imagegetheight",
    "imagegetwidth",
    "imagesearch",
    "imagesearchfindmostsimilar",
    "imagesearchfindmostsimilar_details",
    "keydown",
    "keyup",
    "loadimage",
    "loadimageinfo",
    "loadsavedimages",
    "loadsettings",
    "mouseclick",
    "mousedown",
    "mouseup",
    "movemouse",
    "movemousebezier",
    "presskey",
    "randomdelay",
    "saveimage",
    "saveimageinfo",
    "set_backend",
    "typetext",
    "bezier_points",
]


# function version: 1.0.0. Return the 1-based crop that removes 25 percent from each side.
def center_crop_box(width: int, height: int) -> tuple[int, int, int, int]:
    """Return 1-based start and size after cutting 25% off each side."""
    if width < 2 or height < 2:
        raise ValueError("screen image is too small to crop 25% from each side")
    return width // 4 + 1, height // 4 + 1, max(1, width // 2), max(1, height // 2)


MB_OK = 0x00000000
MB_ICONERROR = 0x00000010
MB_ICONINFORMATION = 0x00000040
MB_SYSTEMMODAL = 0x00001000
MB_SETFOREGROUND = 0x00010000
MB_TOPMOST = 0x00040000


# function version: 1.0.0. Show a Windows message box in front of other windows.
def show_message_box(text: str, error: bool = False) -> None:
    """Show a Windows message box in front of other windows."""
    if sys.platform != "win32":
        raise RuntimeError("the screen center color message box requires Windows")
    box_user32 = ctypes.WinDLL("user32", use_last_error=True)
    box_user32.MessageBoxW.argtypes = [
        wintypes.HWND,
        wintypes.LPCWSTR,
        wintypes.LPCWSTR,
        wintypes.UINT,
    ]
    box_user32.MessageBoxW.restype = ctypes.c_int
    icon = MB_ICONERROR if error else MB_ICONINFORMATION
    flags = MB_OK | icon | MB_SYSTEMMODAL | MB_SETFOREGROUND | MB_TOPMOST
    result = box_user32.MessageBoxW(None, str(text), "Screen center colors", flags)
    if result == 0:
        raise ctypes.WinError(ctypes.get_last_error())

# function version: 1.0.0. Run BEGINNING, then the main loop, and show any failure.
def main() -> int:
    """Run BEGINNING once, then the main loop. Failures show a message box on Windows."""
    try:
        beginning()
        main_loop()
        return 0
    except Exception as exc:
        detail = type(exc).__name__ + ": " + str(exc)
        if sys.platform == "win32":
            show_message_box("Screen center colors failed:\n" + detail, error=True)
            return 1
        raise


if __name__ == "__main__":
    raise SystemExit(main())
