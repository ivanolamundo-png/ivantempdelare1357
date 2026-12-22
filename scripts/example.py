"""Short example: import the library, capture, search, and make one input call.

Write your own loop and cases in a script like this. Settings in configs/example.json
only hold delays, tolerances, dry run, and the image folder.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from automator import (
    discardimage,
    getwindowimage,
    imagesearch,
    loadsavedimages,
    loadsettings,
    mouseclick,
    randomdelay,
)


def main() -> int:
    settings = loadsettings(str(ROOT / "configs" / "example.json"))
    saved = loadsavedimages(str(ROOT / settings["saved_images_dir"]))
    frame = getwindowimage(settings.get("window_title"))
    try:
        needle = saved.get("ok_button")
        if needle is None:
            print("save a needle first: saved_images/ok_button.png")
            print(f"captured {frame.width}x{frame.height}")
            return 0
        matches = imagesearch(
            frame,
            needle,
            maxbadpixels=settings["maxbadpixels"],
            variationR=settings["variationR"],
            variationG=settings["variationG"],
            variationB=settings["variationB"],
            maxvariationedpixels=settings["maxvariationedpixels"],
            maxfindingstobreak=1,
        )
        print("matches", matches)
        if matches and not settings["dry_run"]:
            x_str, y_str = matches[1].split(",")
            mouseclick(
                "left",
                int(x_str),
                int(y_str),
                coordspace=settings["coordspace"],
            )
            randomdelay(settings["delay_min_ms"], settings["delay_max_ms"])
        elif matches:
            print("dry_run is true; skipped mouseclick")
    finally:
        discardimage(frame)
        for image in saved.values():
            discardimage(image)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
