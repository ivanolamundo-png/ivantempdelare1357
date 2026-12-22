"""Load JSON configuration that drives compare/act cases."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_config(path: str) -> dict[str, Any]:
    """Load one JSON file, or every JSON file in a directory (sorted, merged)."""
    target = Path(path)
    if not target.exists():
        raise FileNotFoundError(f"configuration path not found: {path}")
    if target.is_dir():
        merged: dict[str, Any] = {"cases": [], "steps": [], "images": {}}
        files = sorted(p for p in target.iterdir() if p.suffix.lower() == ".json")
        if not files:
            raise FileNotFoundError(f"no JSON configuration files in {path}")
        for file in files:
            merged = merge_config(merged, _normalize(_read_json(file)))
        merged["_config_paths"] = [str(p) for p in files]
        merged["_mtime"] = max(p.stat().st_mtime for p in files)
        return merged
    config = _normalize(_read_json(target))
    config["_config_paths"] = [str(target)]
    config["_mtime"] = target.stat().st_mtime
    return config


def config_mtime(path: str) -> float:
    target = Path(path)
    if target.is_dir():
        files = [p for p in target.iterdir() if p.suffix.lower() == ".json"]
        return max((p.stat().st_mtime for p in files), default=0.0)
    return target.stat().st_mtime


def merge_config(base: dict[str, Any], extra: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for key, value in extra.items():
        if key in ("cases", "steps") and isinstance(value, list):
            out[key] = list(out.get(key) or []) + value
        elif key == "images" and isinstance(value, dict):
            images = dict(out.get("images") or {})
            images.update(value)
            out["images"] = images
        else:
            out[key] = value
    return out


def _normalize(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError("configuration root must be a JSON object")
    config = dict(raw)
    config.setdefault("saved_images_dir", "saved_images")
    config.setdefault("reload_while_running", True)
    config.setdefault("dry_run", False)
    config.setdefault("cases", [])
    config.setdefault("steps", [])
    config.setdefault("images", {})
    capture = dict(config.get("capture") or {})
    capture.setdefault("mode", "window")
    capture.setdefault("target", None)
    config["capture"] = capture
    loop = dict(config.get("loop") or {})
    loop.setdefault("interval_ms", 200)
    loop.setdefault("max_iterations", 0)
    config["loop"] = loop
    if not isinstance(config["cases"], list) or not isinstance(config["steps"], list):
        raise ValueError("cases and steps must be lists")
    return config
