"""Per-tag single instance guard (Windows named mutex, stdlib only).

Multiple launches must not stack windows.  We intentionally use a mutex per tag
so two different tags (parallel dev instances) may each show their own window.
"""

from __future__ import annotations

import os
import time
from typing import Any

ERROR_ALREADY_EXISTS = 183

_handle: Any = None
_name: str | None = None


def _mutex_name(tag: str) -> str:
    # Named mutex name is process-global on Windows (Local\ namespace).
    safe = "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in tag)
    return f"Local\\EurekaBringupUI_{safe}"


def acquire(tag: str) -> bool:
    """Return True if this process owns the tag; False if another instance runs."""
    global _handle, _name
    if os.name != "nt":
        return True
    try:
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.windll.kernel32
        kernel32.CreateMutexW.restype = wintypes.HANDLE
        kernel32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
        name = _mutex_name(tag)
        handle = kernel32.CreateMutexW(None, False, name)
        last_error = kernel32.GetLastError()
        if not handle:
            return True
        if last_error == ERROR_ALREADY_EXISTS:
            kernel32.CloseHandle(handle)
            return False
        _handle = handle
        _name = name
        return True
    except Exception:
        # Never block startup because of the guard.
        return True


def release() -> None:
    global _handle, _name
    if os.name == "nt" and _handle is not None:
        try:
            import ctypes

            ctypes.windll.kernel32.CloseHandle(_handle)
        except Exception:
            pass
    _handle = None
    _name = None


def pid_file_acquire(path: str) -> bool:
    """Optional pid-file guard used in tests / debug (not required for Windows)."""
    if os.name == "nt":
        return True
    import json
    from pathlib import Path

    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            pid = int(data.get("pid", 0))
            os.kill(pid, 0)
            return False
        except Exception:
            pass
    p.write_text(json.dumps({"pid": os.getpid(), "ts": time.time()}), encoding="utf-8")
    return True
