"""Config-driven capture / compare / act loop."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from automator.backend import get_backend
from automator.capture import getscreenimage, getwindowimage
from automator.config import config_mtime, load_config
from automator.delays import DelayQueue
from automator.image import (
    AutomatorImage,
    comparepixels,
    cropimage,
    discardimage,
    loadimage,
    loadsavedimages,
    saveimage,
)
from automator.inputctl import (
    chord,
    dragdrop,
    keydown,
    keyup,
    mouseclick,
    movemouse,
    movemousebezier,
    presskey,
    randomdelay,
    typetext,
)
from automator.search import imagesearch, imagesearchfindmostsimilar_details


class LoopContext:
    def __init__(self) -> None:
        self.saved: dict[str, AutomatorImage] = {}
        self.frame: AutomatorImage | None = None
        self.temps: list[AutomatorImage] = []
        self.last_match: dict[str, Any] = {}
        self.iteration = 0
        self.stop = False
        self.dry_run = False
        self.log: list[str] = []

    def remember_temp(self, image: AutomatorImage) -> AutomatorImage:
        self.temps.append(image)
        return image

    def discard_temps(self) -> None:
        for image in self.temps:
            discardimage(image)
        self.temps.clear()


def run_loop(config_path: str, context: LoopContext | None = None) -> LoopContext:
    """Run the automator loop described by a JSON file or a directory of JSON files.

    1 pre-start: read previously saved images into memory
    2 pre-start: read configuration files
    3 loop: capture, compare, act, fire delayed actions
    4 discard the loop image
    5 end when max_iterations is reached, config stop is set, or KeyboardInterrupt
    """
    ctx = context or LoopContext()
    config = load_config(config_path)
    _load_saved_images(config, ctx)
    delays = DelayQueue()
    max_iterations = int(config["loop"].get("max_iterations") or 0)
    ctx.dry_run = bool(config.get("dry_run"))

    try:
        while not ctx.stop:
            if config.get("reload_while_running", True):
                try:
                    current_mtime = config_mtime(config_path)
                except OSError:
                    current_mtime = config.get("_mtime")
                if current_mtime != config.get("_mtime"):
                    config = load_config(config_path)
                    _load_saved_images(config, ctx, replace=True)
                    ctx.dry_run = bool(config.get("dry_run"))
                    max_iterations = int(config["loop"].get("max_iterations") or 0)

            if config.get("stop"):
                break

            ctx.iteration += 1
            ctx.frame = _capture(config)
            try:
                _run_compares_and_acts(config, ctx, delays)
                _fire_due_actions(delays, ctx, config)
            finally:
                if ctx.frame is not None:
                    discardimage(ctx.frame)
                    ctx.frame = None
                ctx.discard_temps()

            if max_iterations and ctx.iteration >= max_iterations:
                break
            interval = config["loop"].get("interval_ms", 200)
            if isinstance(interval, (list, tuple)) and len(interval) == 2:
                randomdelay(float(interval[0]), float(interval[1]))
            elif interval:
                get_backend().sleep_ms(float(interval))
    except KeyboardInterrupt:
        ctx.log.append("stopped by keyboard interrupt")
    return ctx


def _load_saved_images(config: dict[str, Any], ctx: LoopContext, replace: bool = False) -> None:
    if replace:
        for image in ctx.saved.values():
            discardimage(image)
        ctx.saved.clear()
    directory = config.get("saved_images_dir") or "saved_images"
    loaded = loadsavedimages(directory)
    ctx.saved.update(loaded)
    for name, spec in (config.get("images") or {}).items():
        path = spec if isinstance(spec, str) else spec.get("path")
        if path:
            ctx.saved[name] = loadimage(path)


def _capture(config: dict[str, Any]) -> AutomatorImage:
    capture = config.get("capture") or {}
    mode = str(capture.get("mode") or "window").lower()
    target = capture.get("target")
    if mode == "screen":
        return getscreenimage(target)
    return getwindowimage(target)


def _resolve_image(spec: Any, ctx: LoopContext, config: dict[str, Any]) -> AutomatorImage:
    if spec is None or spec == "frame" or spec == "window":
        if ctx.frame is None:
            raise RuntimeError("no loop image is available")
        return ctx.frame
    if isinstance(spec, str) and spec.startswith("saved:"):
        name = spec.split(":", 1)[1]
        if name not in ctx.saved:
            raise KeyError(f"saved image {name!r} is not loaded")
        return ctx.saved[name]
    if isinstance(spec, str) and spec in ctx.saved:
        return ctx.saved[spec]
    if isinstance(spec, str) and Path(spec).is_file():
        image = loadimage(spec)
        return ctx.remember_temp(image)
    if isinstance(spec, dict) and spec.get("crop"):
        source = _resolve_image(spec.get("from", "frame"), ctx, config)
        crop = spec["crop"]
        cropped = cropimage(
            source,
            int(crop["startx"]),
            int(crop["starty"]),
            int(crop["sizex"]),
            int(crop["sizey"]),
        )
        return ctx.remember_temp(cropped)
    raise ValueError(f"cannot resolve image spec {spec!r}")


def _parse_xy(text: str) -> tuple[int, int]:
    x_str, y_str = text.split(",", 1)
    return int(x_str), int(y_str)


def _compare(condition: dict[str, Any] | None, ctx: LoopContext, config: dict[str, Any]) -> bool:
    if not condition or condition.get("type") in (None, "always", True):
        return True
    kind = str(condition.get("type")).lower()
    if kind == "never":
        return False
    if kind == "pixel":
        image = _resolve_image(condition.get("image", "frame"), ctx, config)
        ok = comparepixels(
            image,
            int(condition["x"]),
            int(condition["y"]),
            condition["color"],
            int(condition.get("variationR", 0)),
            int(condition.get("variationG", 0)),
            int(condition.get("variationB", 0)),
        )
        if ok:
            ctx.last_match = {"x": int(condition["x"]), "y": int(condition["y"]), "kind": "pixel"}
        return ok
    if kind == "imagesearch":
        haystack = _resolve_image(condition.get("bigimage", "frame"), ctx, config)
        needle = _resolve_image(condition.get("smallimage") or condition.get("needle"), ctx, config)
        matches = imagesearch(
            haystack,
            needle,
            condition.get("searchdirection"),
            condition.get("transbig"),
            condition.get("transsmall"),
            condition.get("maxbadpixels", 0),
            condition.get("variationR", 0),
            condition.get("variationG", 0),
            condition.get("variationB", 0),
            condition.get("maxvariationedpixels"),
            condition.get("bigimagesearchareastartx"),
            condition.get("bigimagesearchareastarty"),
            condition.get("bigimagesearchareaendx"),
            condition.get("bigimagesearchareaendy"),
            condition.get("maxfindingstobreak", 1),
        )
        if matches:
            x, y = _parse_xy(matches[1])
            ctx.last_match = {"x": x, "y": y, "kind": "imagesearch", "matches": matches}
            return True
        return False
    if kind in ("imagesearchfindmostsimilar", "mostsimilar"):
        haystack = _resolve_image(condition.get("bigimage", "frame"), ctx, config)
        needle = _resolve_image(condition.get("smallimage") or condition.get("needle"), ctx, config)
        details = imagesearchfindmostsimilar_details(
            haystack,
            needle,
            condition.get("searchdirection"),
            condition.get("transbig"),
            condition.get("transsmall"),
            condition.get("minimalsimilaritytoinstantmatchPCT"),
            condition.get("bigimagesearchareastartx"),
            condition.get("bigimagesearchareastarty"),
            condition.get("bigimagesearchareaendx"),
            condition.get("bigimagesearchareaendy"),
            condition.get("maxfindingstobreak"),
        )
        min_pct = condition.get("min_similarity_pct")
        if details["x"] is None:
            return False
        if min_pct is not None and (details["similaritypct"] or 0) < float(min_pct):
            return False
        ctx.last_match = {
            "x": details["x"],
            "y": details["y"],
            "kind": "mostsimilar",
            "similaritypct": details["similaritypct"],
            "matches": details["matches"],
        }
        return True
    if kind == "all":
        return all(_compare(item, ctx, config) for item in condition.get("conditions") or [])
    if kind == "any":
        return any(_compare(item, ctx, config) for item in condition.get("conditions") or [])
    raise ValueError(f"unknown compare type {kind!r}")


def _run_compares_and_acts(config: dict[str, Any], ctx: LoopContext, delays: DelayQueue) -> None:
    for case in config.get("cases") or []:
        if case.get("enabled", True) is False:
            continue
        try:
            matched = _compare(case.get("when") or case.get("compare"), ctx, config)
        except (KeyError, FileNotFoundError, ValueError) as exc:
            ctx.log.append(f"case {case.get('name', '?')} skipped: {exc}")
            continue
        if matched:
            _run_actions(case.get("then") or case.get("act") or [], ctx, config, delays)
            if case.get("break", False):
                break
    for step in config.get("steps") or []:
        try:
            matched = _compare(step.get("compare") or step.get("when"), ctx, config)
        except (KeyError, FileNotFoundError, ValueError) as exc:
            ctx.log.append(f"step skipped: {exc}")
            continue
        if matched:
            _run_actions(step.get("act") or step.get("then") or [], ctx, config, delays)


def _fire_due_actions(delays: DelayQueue, ctx: LoopContext, config: dict[str, Any]) -> None:
    for payload in delays.pop_due():
        _run_actions(payload if isinstance(payload, list) else [payload], ctx, config, delays)


def _match_point(action: dict[str, Any], ctx: LoopContext) -> tuple[int, int]:
    if action.get("at") == "match" or action.get("use_match"):
        if "x" not in ctx.last_match:
            raise RuntimeError("action asked for the last match, but none is stored")
        dx = int(action.get("dx", 0))
        dy = int(action.get("dy", 0))
        return int(ctx.last_match["x"]) + dx, int(ctx.last_match["y"]) + dy
    return int(action["x"]), int(action["y"])


def _run_actions(
    actions: list[Any],
    ctx: LoopContext,
    config: dict[str, Any],
    delays: DelayQueue,
) -> None:
    for action in actions:
        if isinstance(action, str):
            action = {"action": action}
        _run_one(action, ctx, config, delays)


def _run_one(action: dict[str, Any], ctx: LoopContext, config: dict[str, Any], delays: DelayQueue) -> None:
    name = str(action.get("action") or action.get("type") or "").lower()
    if name in ("schedule", "delay_then"):
        delays.schedule(float(action.get("after_ms", 0)), action.get("then") or action.get("act") or [])
        return
    if name == "log":
        message = str(action.get("message", ""))
        ctx.log.append(message)
        return
    if name == "stop":
        ctx.stop = True
        return
    if name == "save":
        image = _resolve_image(action.get("image", "frame"), ctx, config)
        path = action["path"]
        if ctx.dry_run and action.get("allow_in_dry_run", True):
            saveimage(image, path)
        elif not ctx.dry_run:
            saveimage(image, path)
        return
    if name == "capture_save":
        image = _capture(config)
        try:
            saveimage(image, action["path"])
        finally:
            discardimage(image)
        return

    if ctx.dry_run and name not in ("randomdelay", "delay", "log", "stop", "schedule", "delay_then"):
        ctx.log.append(f"dry_run skipped {name}")
        return

    space = action.get("coordspace") or config.get("coordspace") or "window"
    if name in ("randomdelay", "delay"):
        if "min_ms" in action or "max_ms" in action:
            randomdelay(float(action.get("min_ms", 0)), float(action.get("max_ms", action.get("min_ms", 0))))
        else:
            get_backend().sleep_ms(float(action.get("ms", 0)))
        return
    if name == "key":
        presskey(str(action["key"]), action.get("hold_ms"))
        return
    if name == "keydown":
        keydown(str(action["key"]))
        return
    if name == "keyup":
        keyup(str(action["key"]))
        return
    if name == "chord":
        chord(list(action["keys"]), action.get("hold_ms"))
        return
    if name == "type":
        typetext(str(action.get("text", "")))
        return
    if name == "move":
        x, y = _match_point(action, ctx) if action.get("at") == "match" or "x" in action else (
            get_backend().cursor_position()
        )
        if action.get("bezier", True):
            movemousebezier(
                x,
                y,
                coordspace=space,
                duration_ms=action.get("duration_ms"),
                speed=action.get("speed"),
            )
        else:
            movemouse(x, y, coordspace=space)
        return
    if name == "click":
        button = str(action.get("button", "left"))
        if action.get("at") == "match" or "x" in action:
            x, y = _match_point(action, ctx)
            if action.get("bezier", True):
                movemousebezier(x, y, coordspace=space, duration_ms=action.get("duration_ms"), speed=action.get("speed"))
            mouseclick(button, x, y, coordspace=space, hold_ms=action.get("hold_ms"))
        else:
            mouseclick(button, hold_ms=action.get("hold_ms"))
        return
    if name == "drag":
        if action.get("at") == "match":
            sx, sy = _match_point(action, ctx)
        else:
            sx, sy = int(action["startx"]), int(action["starty"])
        dragdrop(
            sx,
            sy,
            int(action["endx"]),
            int(action["endy"]),
            button=str(action.get("button", "left")),
            coordspace=space,
            duration_ms=action.get("duration_ms"),
        )
        return
    raise ValueError(f"unknown action {name!r}")
