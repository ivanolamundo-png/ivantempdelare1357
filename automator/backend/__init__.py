"""Capture and input backends. Windows uses Win32; other platforms use memory."""

from __future__ import annotations

import sys
from typing import Optional

from automator.backend.base import Backend
from automator.backend.memory import MemoryBackend

_backend: Optional[Backend] = None


def default_backend() -> Backend:
    if sys.platform == "win32":
        from automator.backend.windows import WindowsBackend

        return WindowsBackend()
    return MemoryBackend()


def get_backend() -> Backend:
    global _backend
    if _backend is None:
        _backend = default_backend()
    return _backend


def set_backend(backend: Optional[Backend]) -> None:
    """Replace the active backend. Pass None to restore the platform default."""
    global _backend
    _backend = backend
