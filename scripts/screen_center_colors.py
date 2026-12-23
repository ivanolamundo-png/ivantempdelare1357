"""Capture the screen, crop the centered half, and show two pixel colors.

Crop math, 1-based:
- remove width//4 pixels from the left and height//4 from the top
- startx = width//4 + 1, starty = height//4 + 1
- sizex = width//2, sizey = height//2
That is the centered region left after removing 25% from each side on even
sizes: half the width and half the height, one quarter of the area.
The crop's first pixel is (1, 1) and its last pixel is (crop width, crop height).
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for folder in (HERE, ROOT, Path.cwd()):
    text = str(folder)
    if text not in sys.path:
        sys.path.insert(0, text)

from automator import (  # noqa: E402
    cropimage,
    discardimage,
    getpixel,
    getscreenimage,
    imagegetheight,
    imagegetwidth,
)


def center_crop_box(width: int, height: int) -> tuple[int, int, int, int]:
    """Return 1-based startx, starty and crop size after cutting 25% off each side."""
    if width < 2 or height < 2:
        raise ValueError("screen image is too small to crop 25% from each side")
    startx = width // 4 + 1
    starty = height // 4 + 1
    sizex = max(1, width // 2)
    sizey = max(1, height // 2)
    return startx, starty, sizex, sizey


def show_message(text: str) -> None:
    if sys.platform != "win32":
        print(text)
        print("Windows message box was not shown; this is not Windows.")
        return
    import ctypes

    ctypes.windll.user32.MessageBoxW(None, text, "Screen center colors", 0)


def main() -> int:
    screen = getscreenimage()
    crop = None
    try:
        width = imagegetwidth(screen)
        height = imagegetheight(screen)
        startx, starty, sizex, sizey = center_crop_box(width, height)
        crop = cropimage(screen, startx, starty, sizex, sizey)
        crop_w = imagegetwidth(crop)
        crop_h = imagegetheight(crop)
        first = getpixel(crop, 1, 1)
        last = getpixel(crop, crop_w, crop_h)
        show_message(
            "Crop first pixel (1,1): "
            + first
            + "\nCrop last pixel ("
            + str(crop_w)
            + ","
            + str(crop_h)
            + "): "
            + last
        )
    finally:
        if crop is not None:
            discardimage(crop)
        discardimage(screen)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
