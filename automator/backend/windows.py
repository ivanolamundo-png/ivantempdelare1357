"""Win32 capture and SendInput backend. Imported only on Windows."""

from __future__ import annotations

import ctypes
import time
from ctypes import wintypes
from typing import Any

import numpy as np

from automator.image import AutomatorImage, image_from_rgb

user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)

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


WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
MONITORENUMPROC = ctypes.WINFUNCTYPE(
    wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM
)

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


def _find_window_contains(fragment: str) -> int | None:
    needle = fragment.lower()
    found: list[int] = []

    @WNDENUMPROC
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


def _bitmap_to_image(hdc: int, hbmp: int, width: int, height: int, source: str) -> AutomatorImage:
    # GetDIBits requires the bitmap not to be selected into a DC.
    info = BITMAPINFO()
    info.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    info.bmiHeader.biWidth = width
    info.bmiHeader.biHeight = -height  # top-down
    info.bmiHeader.biPlanes = 1
    info.bmiHeader.biBitCount = 32
    info.bmiHeader.biCompression = BI_RGB
    buf = (ctypes.c_ubyte * (width * height * 4))()
    got = gdi32.GetDIBits(hdc, hbmp, 0, height, buf, ctypes.byref(info), DIB_RGB_COLORS)
    if got == 0:
        raise RuntimeError("GetDIBits failed")
    bgra = np.frombuffer(buf, dtype=np.uint8).reshape((height, width, 4))
    rgb = np.empty((height, width, 3), dtype=np.uint8)
    rgb[:, :, 0] = bgra[:, :, 2]
    rgb[:, :, 1] = bgra[:, :, 1]
    rgb[:, :, 2] = bgra[:, :, 0]
    return image_from_rgb(width, height, rgb, source=source)


def _capture_rect(left: int, top: int, width: int, height: int, source: str) -> AutomatorImage:
    if width < 1 or height < 1:
        raise RuntimeError("capture rectangle is empty")
    screen_dc = user32.GetDC(0)
    mem_dc = gdi32.CreateCompatibleDC(screen_dc)
    bitmap = gdi32.CreateCompatibleBitmap(screen_dc, width, height)
    old = gdi32.SelectObject(mem_dc, bitmap)
    try:
        if not gdi32.BitBlt(mem_dc, 0, 0, width, height, screen_dc, left, top, SRCCOPY):
            raise RuntimeError("BitBlt screen capture failed")
        gdi32.SelectObject(mem_dc, old)
        old = None
        return _bitmap_to_image(mem_dc, bitmap, width, height, source)
    finally:
        if old is not None:
            gdi32.SelectObject(mem_dc, old)
        gdi32.DeleteObject(bitmap)
        gdi32.DeleteDC(mem_dc)
        user32.ReleaseDC(0, screen_dc)


def _monitors() -> list[tuple[int, int, int, int]]:
    found: list[tuple[int, int, int, int]] = []

    @MONITORENUMPROC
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
    def __init__(self) -> None:
        _enable_dpi_awareness()
        self.last_window_origin = (1, 1)
        self._last_hwnd = 0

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

    def capture_screen(self, screendata: Any) -> AutomatorImage:
        left, top, width, height = self._screen_rect(screendata)
        image = _capture_rect(left, top, width, height, "screen")
        image.info = {"left": left, "top": top, "width": width, "height": height}
        # Screen captures use 1-based coordinates local to the captured rectangle.
        self.last_window_origin = (left + 1, top + 1)
        return image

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

    def window_to_screen(self, x: int, y: int) -> tuple[int, int]:
        ox, oy = self.last_window_origin
        return (ox + int(x) - 1, oy + int(y) - 1)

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

    def mouse_button(self, button: str, down: bool) -> None:
        name = button.lower()
        table = _MOUSE_DOWN if down else _MOUSE_UP
        if name not in table:
            raise ValueError(f"unknown mouse button {button!r}")
        self._send_mouse(0, 0, table[name])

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

    def cursor_position(self) -> tuple[int, int]:
        point = wintypes.POINT()
        if not user32.GetCursorPos(ctypes.byref(point)):
            raise RuntimeError("GetCursorPos failed")
        return (int(point.x) + 1, int(point.y) + 1)

    def sleep_ms(self, milliseconds: float) -> None:
        if milliseconds > 0:
            time.sleep(milliseconds / 1000.0)

    def _send_mouse(self, dx: int, dy: int, flags: int) -> None:
        inp = INPUT()
        inp.type = INPUT_MOUSE
        inp.union.mi = MOUSEINPUT(dx, dy, 0, flags, 0, None)
        sent = user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
        if sent != 1:
            raise RuntimeError("SendInput mouse failed")
