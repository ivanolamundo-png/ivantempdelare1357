"""Keyboard, mouse, drag, randomized delays, and Bezier mouse paths."""

from __future__ import annotations

import math
import random
from typing import Iterable, Sequence

from automator.backend import get_backend


def _screen_point(x: int, y: int, coordspace: str) -> tuple[int, int]:
    space = (coordspace or "screen").lower()
    if space == "window":
        return get_backend().window_to_screen(int(x), int(y))
    if space == "screen":
        return int(x), int(y)
    raise ValueError("coordspace must be 'screen' or 'window'")


def randomdelay(min_ms: float, max_ms: float | None = None) -> float:
    """Sleep a random duration in milliseconds. Returns the chosen delay."""
    low = float(min_ms)
    high = low if max_ms is None else float(max_ms)
    if high < low:
        low, high = high, low
    chosen = low if high == low else random.uniform(low, high)
    get_backend().sleep_ms(chosen)
    return chosen


def presskey(key: str, hold_ms: float | None = None) -> None:
    keydown(key)
    if hold_ms is None:
        randomdelay(20, 60)
    else:
        get_backend().sleep_ms(float(hold_ms))
    keyup(key)


def keydown(key: str) -> None:
    get_backend().key_event(key, True)


def keyup(key: str) -> None:
    get_backend().key_event(key, False)


def chord(keys: Sequence[str], hold_ms: float | None = None) -> None:
    for key in keys:
        keydown(key)
    if hold_ms is None:
        randomdelay(20, 50)
    else:
        get_backend().sleep_ms(float(hold_ms))
    for key in reversed(list(keys)):
        keyup(key)


def movemouse(x: int, y: int, coordspace: str = "screen") -> None:
    sx, sy = _screen_point(x, y, coordspace)
    get_backend().move_mouse_screen(sx, sy)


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


def mousedown(button: str = "left") -> None:
    get_backend().mouse_button(button, True)


def mouseup(button: str = "left") -> None:
    get_backend().mouse_button(button, False)


def _cubic(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    u = 1.0 - t
    return (u ** 3) * p0 + 3 * (u ** 2) * t * p1 + 3 * u * (t ** 2) * p2 + (t ** 3) * p3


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


def typetext(text: str, delay_min_ms: float = 20, delay_max_ms: float = 70) -> None:
    for char in text:
        if char == " ":
            presskey("space")
        elif char == "\n":
            presskey("enter")
        else:
            presskey(char)
        randomdelay(delay_min_ms, delay_max_ms)


def presskeys(keys: Iterable[str]) -> None:
    for key in keys:
        presskey(key)
        randomdelay(20, 50)
