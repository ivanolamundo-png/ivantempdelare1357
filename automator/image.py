"""In-memory images with 1-based pixel coordinates."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image as PILImage

from automator.colors import format_color, parse_color


class AutomatorImage:
    """RGB image stored as a height x width x 3 uint8 array.

    Pixel (1, 1) is data[0, 0]. After discardimage(), the buffer is released.
    """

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

    def ensure_live(self) -> None:
        if self.discarded or self.data is None:
            raise RuntimeError("image has been discarded")

    def release(self) -> None:
        self.data = None
        self.discarded = True


def image_from_rgb(width: int, height: int, pixels: list[tuple[int, int, int]] | np.ndarray, source: str = "memory") -> AutomatorImage:
    """Build an image from a flat pixel list (row-major) or an HxWx3 array."""
    if isinstance(pixels, np.ndarray):
        data = pixels
    else:
        if len(pixels) != width * height:
            raise ValueError("pixel list length must equal width * height")
        data = np.array(pixels, dtype=np.uint8).reshape((height, width, 3))
    return AutomatorImage(width, height, data, source=source)


def _as_image(image: Any) -> AutomatorImage:
    if not isinstance(image, AutomatorImage):
        raise TypeError("expected an automator image")
    image.ensure_live()
    return image


def discardimage(image: Any) -> None:
    """Release memory from getwindowimage, getscreenimage, cropimage, and loads."""
    if image is None:
        return
    if not isinstance(image, AutomatorImage):
        raise TypeError("expected an automator image")
    image.release()


def imagegetwidth(image: Any) -> int:
    return _as_image(image).width


def imagegetheight(image: Any) -> int:
    return _as_image(image).height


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


def saveimage(image: Any, filepath: str) -> str:
    img = _as_image(image)
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)
    PILImage.fromarray(img.data, mode="RGB").save(path)
    return str(path)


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


def saveimageinfo(filepath: str, info: dict[str, Any]) -> str:
    """Write related info next to an image as ``<image>.json``."""
    path = Path(filepath)
    sidecar = path if path.suffix == ".json" else path.with_suffix(path.suffix + ".json")
    sidecar.parent.mkdir(parents=True, exist_ok=True)
    sidecar.write_text(json.dumps(info, indent=2), encoding="utf-8")
    return str(sidecar)


def loadimageinfo(filepath: str) -> dict[str, Any]:
    path = Path(filepath)
    sidecar = path if path.suffix == ".json" else path.with_suffix(path.suffix + ".json")
    if not sidecar.is_file():
        return {}
    return json.loads(sidecar.read_text(encoding="utf-8"))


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
