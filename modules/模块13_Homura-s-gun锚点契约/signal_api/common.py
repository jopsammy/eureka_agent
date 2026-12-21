"""H-09 · signal_api shared vocabulary (single source: ``views.common``).

Kept as a thin re-export so callers can either ``from signal_api.common import``
or ``from views.common import`` without a second definition drifting.
"""

from __future__ import annotations

try:  # package / flat import
    from ..views.common import (
        BOUNDARIES,
        DEPTHS,
        FIELD_LEGEND,
        VIEW_KINDS,
        SignalError,
        normalize_boundary,
        normalize_budget,
        normalize_depth,
        normalize_kind,
    )
except ImportError:  # pragma: no cover
    from views.common import (  # type: ignore
        BOUNDARIES,
        DEPTHS,
        FIELD_LEGEND,
        VIEW_KINDS,
        SignalError,
        normalize_boundary,
        normalize_budget,
        normalize_depth,
        normalize_kind,
    )


__all__ = [
    "VIEW_KINDS",
    "DEPTHS",
    "BOUNDARIES",
    "FIELD_LEGEND",
    "SignalError",
    "normalize_kind",
    "normalize_depth",
    "normalize_boundary",
    "normalize_budget",
]
