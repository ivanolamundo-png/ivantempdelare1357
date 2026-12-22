"""Image search with 1-based coordinates, transparency, and partial match."""

from __future__ import annotations

from typing import Any

import numpy as np

from automator.colors import parse_color_table
from automator.image import AutomatorImage, _as_image

# Primary axis, secondary axis. Default: left-to-right, then next row down.
_DIRECTIONS = {
    None: ("x+", "y+"),
    "": ("x+", "y+"),
    "topleft": ("x+", "y+"),
    "topleft-ltr-down": ("x+", "y+"),
    "leftright-topdown": ("x+", "y+"),
    "topright": ("x-", "y+"),
    "topright-rtl-down": ("x-", "y+"),
    "rightleft-topdown": ("x-", "y+"),
    "bottomleft": ("x+", "y-"),
    "bottomleft-ltr-up": ("x+", "y-"),
    "leftright-bottomup": ("x+", "y-"),
    "bottomright": ("x-", "y-"),
    "bottomright-rtl-up": ("x-", "y-"),
    "rightleft-bottomup": ("x-", "y-"),
    "topleft-ttb-right": ("y+", "x+"),
    "topdown-leftright": ("y+", "x+"),
    "topright-ttb-left": ("y+", "x-"),
    "topdown-rightleft": ("y+", "x-"),
    "bottomleft-btt-right": ("y-", "x+"),
    "bottomup-leftright": ("y-", "x+"),
    "bottomright-btt-left": ("y-", "x-"),
    "bottomup-rightleft": ("y-", "x-"),
}


def _parse_direction(searchdirection: Any) -> tuple[str, str]:
    if isinstance(searchdirection, str):
        key = searchdirection.strip().lower()
    else:
        key = searchdirection
    if key not in _DIRECTIONS:
        known = ", ".join(sorted(k for k in _DIRECTIONS if k))
        raise ValueError(f"unknown searchdirection {searchdirection!r}; use one of: {known}")
    return _DIRECTIONS[key]


def _clamp_area(
    width: int,
    height: int,
    startx: int | None,
    starty: int | None,
    endx: int | None,
    endy: int | None,
) -> tuple[int, int, int, int]:
    sx = 1 if startx is None else int(startx)
    sy = 1 if starty is None else int(starty)
    ex = width if endx is None else int(endx)
    ey = height if endy is None else int(endy)
    sx = min(max(sx, 1), width)
    sy = min(max(sy, 1), height)
    ex = min(max(ex, 1), width)
    ey = min(max(ey, 1), height)
    return sx, sy, ex, ey


def _origin_ranges(
    big: AutomatorImage,
    small: AutomatorImage,
    startx: int | None,
    starty: int | None,
    endx: int | None,
    endy: int | None,
) -> tuple[int, int, int, int] | None:
    """Inclusive 1-based needle top-left ranges so the needle stays in the area."""
    sx, sy, ex, ey = _clamp_area(big.width, big.height, startx, starty, endx, endy)
    if ex < sx or ey < sy:
        return None
    min_ox = sx
    min_oy = sy
    max_ox = ex - small.width + 1
    max_oy = ey - small.height + 1
    max_ox = min(max_ox, big.width - small.width + 1)
    max_oy = min(max_oy, big.height - small.height + 1)
    if max_ox < min_ox or max_oy < min_oy:
        return None
    return min_ox, max_ox, min_oy, max_oy


def _axis_values(start: int, end: int, direction: str) -> range:
    if direction.endswith("+"):
        return range(start, end + 1)
    return range(end, start - 1, -1)


def _iter_origins(
    ranges: tuple[int, int, int, int],
    searchdirection: Any,
):
    min_ox, max_ox, min_oy, max_oy = ranges
    primary, secondary = _parse_direction(searchdirection)
    if primary.startswith("x"):
        for y in _axis_values(min_oy, max_oy, secondary):
            for x in _axis_values(min_ox, max_ox, primary):
                yield x, y
    else:
        for x in _axis_values(min_ox, max_ox, secondary):
            for y in _axis_values(min_oy, max_oy, primary):
                yield x, y


def _color_mask(data: np.ndarray, colors: set[tuple[int, int, int]]) -> np.ndarray:
    mask = np.zeros(data.shape[:2], dtype=bool)
    if not colors:
        return mask
    for r, g, b in colors:
        mask |= (data[:, :, 0] == r) & (data[:, :, 1] == g) & (data[:, :, 2] == b)
    return mask


def _score_placement(
    region: np.ndarray,
    needle: np.ndarray,
    transbig: set[tuple[int, int, int]],
    transsmall: set[tuple[int, int, int]],
    variationR: int,
    variationG: int,
    variationB: int,
    maxvariationedpixels: int,
    ignore_transparent: bool,
) -> tuple[int, int, int]:
    """Return (bad_pixels, matched_pixels, compared_pixels).

    Transparent pixels match any opposite color. When ignore_transparent is
    true they count as neither similarity nor mismatch.
    """
    small_trans = _color_mask(needle, transsmall)
    big_trans = _color_mask(region, transbig)
    transparent = small_trans | big_trans

    diff = np.abs(region.astype(np.int16) - needle.astype(np.int16))
    exact = (
        (diff[:, :, 0] == 0) & (diff[:, :, 1] == 0) & (diff[:, :, 2] == 0)
    )
    within = (
        (diff[:, :, 0] <= variationR)
        & (diff[:, :, 1] <= variationG)
        & (diff[:, :, 2] <= variationB)
    )
    used_variation = within & ~exact & ~transparent
    variation_count = int(np.count_nonzero(used_variation))
    overflow = max(0, variation_count - maxvariationedpixels)

    mismatch = ~transparent & ~within
    bad = int(np.count_nonzero(mismatch)) + overflow

    considered = ~transparent if ignore_transparent else np.ones(needle.shape[:2], dtype=bool)
    compared = int(np.count_nonzero(considered))
    matched = compared - bad if ignore_transparent else int(needle.shape[0] * needle.shape[1]) - bad
    if matched < 0:
        matched = 0
    return bad, matched, compared


def _variation_budget(
    needle_pixels: int,
    variationR: int,
    variationG: int,
    variationB: int,
    maxvariationedpixels: int | None,
) -> int:
    if maxvariationedpixels is not None:
        return max(0, int(maxvariationedpixels))
    if variationR or variationG or variationB:
        return needle_pixels
    return 0


def _format_matches(points: list[tuple[int, int]]) -> dict[int, str]:
    return {index: f"{x},{y}" for index, (x, y) in enumerate(points, start=1)}


def imagesearch(
    bigimage: Any,
    smallimage: Any,
    searchdirection: Any = None,
    transbig: Any = None,
    transsmall: Any = None,
    maxbadpixels: int | None = 0,
    variationR: int | None = 0,
    variationG: int | None = 0,
    variationB: int | None = 0,
    maxvariationedpixels: int | None = None,
    bigimagesearchareastartx: int | None = None,
    bigimagesearchareastarty: int | None = None,
    bigimagesearchareaendx: int | None = None,
    bigimagesearchareaendy: int | None = None,
    maxfindingstobreak: int | None = None,
) -> dict[int, str]:
    """Find needle placements in haystack. Returns {1: \"x,y\", 2: \"x,y\", ...}."""
    big = _as_image(bigimage)
    small = _as_image(smallimage)
    ranges = _origin_ranges(
        big,
        small,
        bigimagesearchareastartx,
        bigimagesearchareastarty,
        bigimagesearchareaendx,
        bigimagesearchareaendy,
    )
    if ranges is None:
        return {}

    trans_big = parse_color_table(transbig)
    trans_small = parse_color_table(transsmall)
    allowed_bad = 0 if maxbadpixels is None else max(0, int(maxbadpixels))
    var_r = 0 if variationR is None else max(0, int(variationR))
    var_g = 0 if variationG is None else max(0, int(variationG))
    var_b = 0 if variationB is None else max(0, int(variationB))
    budget = _variation_budget(small.width * small.height, var_r, var_g, var_b, maxvariationedpixels)
    limit = None if maxfindingstobreak is None else int(maxfindingstobreak)

    found: list[tuple[int, int]] = []
    needle = small.data
    for ox, oy in _iter_origins(ranges, searchdirection):
        region = big.data[oy - 1 : oy - 1 + small.height, ox - 1 : ox - 1 + small.width]
        bad, _matched, _compared = _score_placement(
            region,
            needle,
            trans_big,
            trans_small,
            var_r,
            var_g,
            var_b,
            budget,
            ignore_transparent=False,
        )
        if bad <= allowed_bad:
            found.append((ox, oy))
            if limit is not None and limit >= 0 and len(found) >= limit:
                break
    return _format_matches(found)


def imagesearchfindmostsimilar_details(
    bigimage: Any,
    smallimage: Any,
    searchdirection: Any = None,
    transbig: Any = None,
    transsmall: Any = None,
    minimalsimilaritytoinstantmatchPCT: float | None = None,
    bigimagesearchareastartx: int | None = None,
    bigimagesearchareastarty: int | None = None,
    bigimagesearchareaendx: int | None = None,
    bigimagesearchareaendy: int | None = None,
    maxfindingstobreak: int | None = None,
) -> dict[str, Any]:
    """Best-match search with scoring details for the config loop."""
    big = _as_image(bigimage)
    small = _as_image(smallimage)
    ranges = _origin_ranges(
        big,
        small,
        bigimagesearchareastartx,
        bigimagesearchareastarty,
        bigimagesearchareaendx,
        bigimagesearchareaendy,
    )
    empty = {
        "matches": {},
        "x": None,
        "y": None,
        "badpixels": None,
        "matched": None,
        "compared": None,
        "similaritypct": None,
        "candidates": 0,
    }
    if ranges is None:
        return empty

    trans_big = parse_color_table(transbig)
    trans_small = parse_color_table(transsmall)
    instant = (
        None
        if minimalsimilaritytoinstantmatchPCT is None
        else float(minimalsimilaritytoinstantmatchPCT)
    )
    limit = None if maxfindingstobreak is None else int(maxfindingstobreak)

    best_bad: int | None = None
    best_xy: tuple[int, int] | None = None
    best_matched = 0
    best_compared = 0
    candidates = 0
    needle = small.data

    for ox, oy in _iter_origins(ranges, searchdirection):
        region = big.data[oy - 1 : oy - 1 + small.height, ox - 1 : ox - 1 + small.width]
        bad, matched, compared = _score_placement(
            region,
            needle,
            trans_big,
            trans_small,
            0,
            0,
            0,
            0,
            ignore_transparent=True,
        )
        candidates += 1
        if best_bad is None or bad < best_bad:
            best_bad = bad
            best_xy = (ox, oy)
            best_matched = matched
            best_compared = compared
        similarity = 0.0 if compared == 0 else (matched / compared) * 100.0
        stop_instant = instant is not None and similarity >= instant
        stop_limit = limit is not None and limit >= 0 and candidates >= limit
        if stop_instant or stop_limit:
            break

    if best_xy is None or best_bad is None:
        return empty
    similaritypct = 0.0 if best_compared == 0 else (best_matched / best_compared) * 100.0
    return {
        "matches": {1: f"{best_xy[0]},{best_xy[1]}"},
        "x": best_xy[0],
        "y": best_xy[1],
        "badpixels": best_bad,
        "matched": best_matched,
        "compared": best_compared,
        "similaritypct": similaritypct,
        "candidates": candidates,
    }


def imagesearchfindmostsimilar(
    bigimage: Any,
    smallimage: Any,
    searchdirection: Any = None,
    transbig: Any = None,
    transsmall: Any = None,
    minimalsimilaritytoinstantmatchPCT: float | None = None,
    bigimagesearchareastartx: int | None = None,
    bigimagesearchareastarty: int | None = None,
    bigimagesearchareaendx: int | None = None,
    bigimagesearchareaendy: int | None = None,
    maxfindingstobreak: int | None = None,
) -> dict[int, str]:
    """Return the single best match as {1: \"x,y\"}, or {} if none is possible."""
    details = imagesearchfindmostsimilar_details(
        bigimage,
        smallimage,
        searchdirection,
        transbig,
        transsmall,
        minimalsimilaritytoinstantmatchPCT,
        bigimagesearchareastartx,
        bigimagesearchareastarty,
        bigimagesearchareaendx,
        bigimagesearchareaendy,
        maxfindingstobreak,
    )
    return details["matches"]
