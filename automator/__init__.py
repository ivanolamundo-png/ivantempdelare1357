"""Windows click-and-keypress automator library.

Import these functions from a script you write. Pixel coordinates are 1-based;
(1, 1) is the top-left pixel.
"""

from automator.backend import get_backend, set_backend
from automator.capture import getscreenimage, getwindowimage
from automator.config import loadsettings
from automator.delays import DelayQueue
from automator.image import (
    cropimage,
    discardimage,
    getpixel,
    image_from_rgb,
    imagegetheight,
    imagegetwidth,
    loadimage,
    loadimageinfo,
    loadsavedimages,
    saveimage,
    saveimageinfo,
)
from automator.inputctl import (
    chord,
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
    typetext,
)
from automator.search import imagesearch, imagesearchfindmostsimilar

__all__ = [
    "DelayQueue",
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
]
