"""H-09 · Five graph-ready projections (constellation / task / evidence / time /
responsibility).

The package body is intentionally lazy: importing a submodule (e.g.
``views.common``) must not drag in every builder, and ``signal_api`` may import
``views.common`` without an import cycle.  Use ``views.registry.build_view`` or
``from views import build_view`` (lazy below).
"""

from __future__ import annotations

__all__ = ["build_view", "VIEW_KINDS"]


def __getattr__(name: str):
    if name == "build_view":
        from .registry import build_view

        return build_view
    if name == "VIEW_KINDS":
        from .common import VIEW_KINDS

        return VIEW_KINDS
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
