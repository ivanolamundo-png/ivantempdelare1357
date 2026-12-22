"""Capture the current window or screen and save it under saved_images/."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from automator.capture import getscreenimage, getwindowimage
from automator.image import cropimage, discardimage, saveimage, saveimageinfo


def main() -> int:
    parser = argparse.ArgumentParser(description="Save a window or screen capture")
    parser.add_argument("--screen", action="store_true", help="capture a screen instead of a window")
    parser.add_argument("--title", default=None, help="window title or title fragment")
    parser.add_argument("--out", default="saved_images/capture.png")
    parser.add_argument("--crop", nargs=4, type=int, metavar=("STARTX", "STARTY", "SIZEX", "SIZEY"))
    args = parser.parse_args()

    image = getscreenimage("primary") if args.screen else getwindowimage(args.title)
    try:
        to_save = image
        if args.crop:
            to_save = cropimage(image, *args.crop)
        saveimage(to_save, args.out)
        saveimageinfo(args.out, {"source": image.source, "info": image.info})
        print(f"saved {args.out}")
        if to_save is not image:
            discardimage(to_save)
    finally:
        discardimage(image)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
