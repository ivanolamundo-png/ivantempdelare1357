"""RGB color-string helpers. Canonical pixel strings are \"R,G,B\"."""

from __future__ import annotations

from typing import Iterable, Sequence, Union

ColorLike = Union[str, Sequence[int]]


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


def format_color(rgb: Sequence[int]) -> str:
    return f"{int(rgb[0])},{int(rgb[1])},{int(rgb[2])}"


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
