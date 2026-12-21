"""Filesystem backend retirement guard (WP-08).

``CUI_FS_RETIRED`` (env, default off) retires the filesystem storage/CAS
backend.  A retired backend fails closed: writable opens and every write raise
``CUI-E-506`` with an ``FS_RETIRED`` reason.  Read-only opens stay available so
an operator can still inspect / migrate existing data.  ``sqlite`` and
``memory`` backends are untouched.
"""

from __future__ import annotations

import os

from ...errors import CuiError

_TRUTHY = frozenset({"1", "true", "on", "yes", "retired"})


def fs_retired() -> bool:
    """True when ``CUI_FS_RETIRED`` explicitly retires the fs backend."""

    raw = os.environ.get("CUI_FS_RETIRED")
    if raw is None:
        return False
    return raw.strip().lower() in _TRUTHY


def retired_error(detail: str = "") -> CuiError:
    message = "FS_RETIRED: filesystem storage backend is retired"
    if detail:
        message = message + f" ({detail})"
    return CuiError("CUI-E-506", message, field="backend")


def guard_open(read_only: bool, kind: str) -> None:
    """Reject a writable open of a retired fs adapter."""

    if fs_retired() and not read_only:
        raise retired_error(f"{kind} writable open rejected; open read-only to inspect")


def guard_write(read_only: bool, kind: str) -> None:
    """Fail closed on writes once the fs backend is retired."""

    if read_only:
        raise CuiError("CUI-E-400", f"{kind} opened read-only")
    if fs_retired():
        raise retired_error(f"{kind} write rejected")
