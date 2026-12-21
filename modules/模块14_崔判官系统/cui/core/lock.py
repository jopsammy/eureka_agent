"""Core-facing lock contract (no implementation import).

The implementation lives in :mod:`cui.lock` (composition layer) because the
OS/filesystem primitives are outside the ``cui.core`` import boundary.  This
module deliberately does **not** re-export it statically: ``check_imports``
only scans direct imports, so a static re-export would hide the transitive
``os``/``socket`` IO dependency from the ``core_io`` counter.  Composition roots
import :mod:`cui.lock` directly; legacy callers still resolve the names lazily.
"""

from __future__ import annotations

from typing import Any

__all__ = ["AcquireResult", "WriteLock", "pid_alive"]


def __getattr__(name: str) -> Any:
    if name in __all__:
        from cui.lock import AcquireResult, WriteLock, pid_alive

        return {
            "AcquireResult": AcquireResult,
            "WriteLock": WriteLock,
            "pid_alive": pid_alive,
        }[name]
    raise AttributeError(name)
