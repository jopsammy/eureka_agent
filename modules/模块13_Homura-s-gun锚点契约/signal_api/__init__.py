"""H-09 · signal_api package (push / pull / permissions / service).

The package body is lazy (see ``views/__init__.py``) so submodule imports cannot
form a cycle with the ``views`` projections.  Common usage:

    from signal_api.push import push
    from signal_api.pull import anchor_view
    from signal_api.service import SignalService
    from signal_api.permissions import SignalPermissions
"""

from __future__ import annotations

__all__ = [
    "SignalError",
    "VIEW_KINDS",
    "DEPTHS",
    "BOUNDARIES",
    "push",
    "anchor_view",
    "from_anchor_records",
    "SignalPermissions",
    "SignalService",
]


def __getattr__(name: str):
    if name == "SignalError":
        from .common import SignalError

        return SignalError
    if name == "VIEW_KINDS":
        from .common import VIEW_KINDS

        return VIEW_KINDS
    if name == "DEPTHS":
        from .common import DEPTHS

        return DEPTHS
    if name == "BOUNDARIES":
        from .common import BOUNDARIES

        return BOUNDARIES
    if name == "push":
        from .push import push

        return push
    if name == "anchor_view":
        from .pull import anchor_view

        return anchor_view
    if name == "from_anchor_records":
        from .leaves import from_anchor_records

        return from_anchor_records
    if name == "SignalPermissions":
        from .permissions import SignalPermissions

        return SignalPermissions
    if name == "SignalService":
        from .service import SignalService

        return SignalService
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
