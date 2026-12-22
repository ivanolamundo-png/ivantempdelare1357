"""Load minor JSON settings. Compare/act cases belong in the caller's script."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

# Settings the library and example script understand. The caller writes the loop.
SETTING_KEYS = {
    "saved_images_dir",
    "dry_run",
    "coordspace",
    "window_title",
    "delay_min_ms",
    "delay_max_ms",
    "loop_interval_ms",
    "maxbadpixels",
    "variationR",
    "variationG",
    "variationB",
    "maxvariationedpixels",
    "minimalsimilaritytoinstantmatchPCT",
}

FORBIDDEN_KEYS = {
    "cases",
    "steps",
    "actions",
    "when",
    "then",
    "compare",
    "act",
    "loop",
}


def default_settings() -> dict[str, Any]:
    return {
        "saved_images_dir": "saved_images",
        "dry_run": False,
        "coordspace": "window",
        "window_title": None,
        "delay_min_ms": 40,
        "delay_max_ms": 120,
        "loop_interval_ms": 200,
        "maxbadpixels": 0,
        "variationR": 0,
        "variationG": 0,
        "variationB": 0,
        "maxvariationedpixels": None,
        "minimalsimilaritytoinstantmatchPCT": None,
    }


def loadsettings(path: str) -> dict[str, Any]:
    """Load one JSON settings file, or merge every JSON file in a directory.

    Files may only contain minor settings such as delays, tolerances, dry run,
    and the saved-image folder. Compare/act cases and loop definitions are rejected.
    """
    target = Path(path)
    if not target.exists():
        raise FileNotFoundError(f"settings path not found: {path}")
    settings = default_settings()
    if target.is_dir():
        files = sorted(p for p in target.iterdir() if p.suffix.lower() == ".json")
        if not files:
            raise FileNotFoundError(f"no JSON settings files in {path}")
        for file in files:
            settings.update(_read_settings(file))
        settings["_settings_paths"] = [str(p) for p in files]
        return settings
    settings.update(_read_settings(target))
    settings["_settings_paths"] = [str(target)]
    return settings


def _read_settings(path: Path) -> dict[str, Any]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"settings root must be a JSON object: {path}")
    forbidden = sorted(key for key in raw if key in FORBIDDEN_KEYS)
    if forbidden:
        raise ValueError(
            "settings files cannot define compare/act cases or the main loop; "
            f"remove {', '.join(forbidden)} from {path}"
        )
    unknown = sorted(key for key in raw if key not in SETTING_KEYS)
    if unknown:
        raise ValueError(f"unknown settings in {path}: {', '.join(unknown)}")
    return dict(raw)
