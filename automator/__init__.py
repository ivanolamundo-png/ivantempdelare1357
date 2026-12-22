"""Windows click-and-keypress automator.

Public image and input functions keep the names from the project spec.
Pixel coordinates are 1-based; (1, 1) is the top-left pixel.
"""

from automator.backend import get_backend, set_backend
from automator.capture import getscreenimage, getwindowimage
from automator.delays import DelayQueue
from automator.image import (
    cropimage,
    discardimage,
    getpixel,
    image_from_rgb,
    imagegetheight,
    imagegetwidth,
    loadimage,
    loadsavedimages,
    saveimage,
    saveimageinfo,
    loadimageinfo,
)
from automator.inputctl import (
    dragdrop,
    keydown,
    keyup,
    mouseclick,
    mousedown,
    mouseup,
    movemouse,
    movemousebezier,
    presskey,
    randomdelay,
)
from automator.loop import run_loop
from automator.search import imagesearch, imagesearchfindmostsimilar

__all__ = [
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
    "keydown",
    "keyup",
    "loadimage",
    "loadimageinfo",
    "loadsavedimages",
    "mouseclick",
    "mousedown",
    "mouseup",
    "movemouse",
    "movemousebezier",
    "presskey",
    "randomdelay",
    "run_loop",
    "saveimage",
    "saveimageinfo",
    "set_backend",
    "DelayQueue",
]
