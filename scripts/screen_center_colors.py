"""Standalone screen crop color script. Does not import automator.py.

Capture the primary screen, crop the centered half, and show the RGB of the
crop's first pixel (1, 1) and last pixel (width, height).

Crop math, 1-based:
- startx = width//4 + 1, starty = height//4 + 1
- sizex = width//2, sizey = height//2
"""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes
from typing import Any

import numpy as np

SRCCOPY = 0x00CC0020
DIB_RGB_COLORS = 0
BI_RGB = 0


class ScreenImage:
    """RGB image. Pixel (1, 1) is the top-left pixel."""

    def __init__(self, width: int, height: int, data: np.ndarray):
        array = np.ascontiguousarray(data, dtype=np.uint8)
        if array.shape != (height, width, 3):
            raise ValueError("RGB data shape does not match the image size")
        self.width = int(width)
        self.height = int(height)
        self.data = array
        self.discarded = False

    def ensure_live(self) -> None:
        if self.discarded or self.data is None:
            raise RuntimeError("image has been discarded")

    def release(self) -> None:
        self.data = None
        self.discarded = True


def imagegetwidth(image: ScreenImage) -> int:
    image.ensure_live()
    return image.width


def imagegetheight(image: ScreenImage) -> int:
    image.ensure_live()
    return image.height


def getpixel(image: ScreenImage, x: int, y: int) -> str:
    image.ensure_live()
    if x < 1 or y < 1 or x > image.width or y > image.height:
        raise IndexError(f"pixel ({x}, {y}) is outside the image")
    r, g, b = image.data[y - 1, x - 1]
    return f"{int(r)},{int(g)},{int(b)}"


def cropimage(image: ScreenImage, startx: int, starty: int, sizex: int, sizey: int) -> ScreenImage:
    image.ensure_live()
    if sizex < 1 or sizey < 1:
        raise ValueError("crop size must be at least 1x1")
    x0 = max(1, int(startx))
    y0 = max(1, int(starty))
    if x0 > image.width or y0 > image.height:
        raise ValueError("crop start is outside the image")
    x1 = min(image.width, x0 + int(sizex) - 1)
    y1 = min(image.height, y0 + int(sizey) - 1)
    cropped = image.data[y0 - 1 : y1, x0 - 1 : x1].copy()
    return ScreenImage(cropped.shape[1], cropped.shape[0], cropped)


def discardimage(image: ScreenImage | None) -> None:
    if image is None:
        return
    image.release()


def center_crop_box(width: int, height: int) -> tuple[int, int, int, int]:
    """Return 1-based startx, starty and crop size after cutting 25% off each side."""
    if width < 2 or height < 2:
        raise ValueError("screen image is too small to crop 25% from each side")
    return width // 4 + 1, height // 4 + 1, max(1, width // 2), max(1, height // 2)


def getscreenimage() -> ScreenImage:
    """Capture the primary screen into memory. Windows only."""
    if sys.platform != "win32":
        raise RuntimeError("getscreenimage requires Windows")
    _enable_dpi_awareness()
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
    left, top, width, height = _primary_monitor(user32)
    return _capture_rect(user32, gdi32, left, top, width, height)


def show_message(text: str) -> None:
    if sys.platform != "win32":
        print(text)
        print("Windows message box was not shown; this is not Windows.")
        return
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
        discardimage(crop)
        discardimage(screen)
    return 0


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


class MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD),
    ]


def _enable_dpi_awareness() -> None:
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
        return
    except Exception:
        pass
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def _primary_monitor(user32: Any) -> tuple[int, int, int, int]:
    monitors: list[tuple[int, int, int, int]] = []
    callback_type = getattr(ctypes, "WINFUNCTYPE", ctypes.CFUNCTYPE)
    monitor_enum = callback_type(
        wintypes.BOOL,
        wintypes.HMONITOR,
        wintypes.HDC,
        ctypes.POINTER(wintypes.RECT),
        wintypes.LPARAM,
    )

    @monitor_enum
    def callback(hmonitor, _hdc, _rect, _lparam):
        info = MONITORINFO()
        info.cbSize = ctypes.sizeof(MONITORINFO)
        user32.GetMonitorInfoW(hmonitor, ctypes.byref(info))
        rect = info.rcMonitor
        monitors.append(
            (int(rect.left), int(rect.top), int(rect.right - rect.left), int(rect.bottom - rect.top))
        )
        return True

    user32.EnumDisplayMonitors(0, 0, callback, 0)
    if monitors:
        return monitors[0]
    return 0, 0, int(user32.GetSystemMetrics(0)), int(user32.GetSystemMetrics(1))


def _capture_rect(user32: Any, gdi32: Any, left: int, top: int, width: int, height: int) -> ScreenImage:
    if width < 1 or height < 1:
        raise RuntimeError("screen capture rectangle is empty")
    screen_dc = user32.GetDC(0)
    mem_dc = gdi32.CreateCompatibleDC(screen_dc)
    bitmap = gdi32.CreateCompatibleBitmap(screen_dc, width, height)
    old = gdi32.SelectObject(mem_dc, bitmap)
    try:
        if not gdi32.BitBlt(mem_dc, 0, 0, width, height, screen_dc, left, top, SRCCOPY):
            raise RuntimeError("BitBlt screen capture failed")
        gdi32.SelectObject(mem_dc, old)
        old = None
        info = BITMAPINFO()
        info.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        info.bmiHeader.biWidth = width
        info.bmiHeader.biHeight = -height
        info.bmiHeader.biPlanes = 1
        info.bmiHeader.biBitCount = 32
        info.bmiHeader.biCompression = BI_RGB
        buf = (ctypes.c_ubyte * (width * height * 4))()
        got = gdi32.GetDIBits(mem_dc, bitmap, 0, height, buf, ctypes.byref(info), DIB_RGB_COLORS)
        if got == 0:
            raise RuntimeError("GetDIBits failed")
        bgra = np.frombuffer(buf, dtype=np.uint8).reshape((height, width, 4))
        rgb = np.empty((height, width, 3), dtype=np.uint8)
        rgb[:, :, 0] = bgra[:, :, 2]
        rgb[:, :, 1] = bgra[:, :, 1]
        rgb[:, :, 2] = bgra[:, :, 0]
        return ScreenImage(width, height, rgb)
    finally:
        if old is not None:
            gdi32.SelectObject(mem_dc, old)
        gdi32.DeleteObject(bitmap)
        gdi32.DeleteDC(mem_dc)
        user32.ReleaseDC(0, screen_dc)


if __name__ == "__main__":
    raise SystemExit(main())
