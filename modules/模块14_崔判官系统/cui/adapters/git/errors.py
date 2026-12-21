"""Error helpers for the optional ``cui.adapters.git`` adapter.

The adapter never raises bare exceptions across its public surface.  Codes
914/915/916 are reserved by ``_contract §15.8``; 504/506 reuse the unified
runtime table.  This module only maps situations to those codes; the canonical
code table lives in :mod:`cui.errors`.
"""

from __future__ import annotations

from typing import Any, Mapping

from ...errors import CuiError

GIT_ERROR_CODES = {
    "CUI-E-504": "deadline_exceeded",
    "CUI-E-506": "service_unavailable",
    "CUI-E-914": "git_export_unsupported",
    "CUI-E-915": "git_tree_root_undecidable",
    "CUI-E-916": "git_export_hardening_abort",
}


def _details(details: Mapping[str, Any] | None) -> dict[str, Any]:
    return dict(details or {})


def git_unavailable(message: str = "git binary is not available", details: Mapping[str, Any] | None = None) -> CuiError:
    """The optional adapter cannot run because no usable git binary exists."""

    return CuiError("CUI-E-506", message, details=_details(details))


def unsupported(feature: str, details: Mapping[str, Any] | None = None) -> CuiError:
    """A requested object format / repository feature is not supported."""

    merged = {"feature": feature}
    merged.update(_details(details))
    return CuiError("CUI-E-914", f"git export unsupported: {feature}", details=merged)


def tree_root_undecidable(message: str = "git tree OID cannot be used as global_root_hash") -> CuiError:
    return CuiError("CUI-E-915", message)


def hardening_abort(message: str, details: Mapping[str, Any] | None = None) -> CuiError:
    return CuiError("CUI-E-916", message, details=_details(details))


def deadline_exceeded(message: str = "git export deadline exceeded", details: Mapping[str, Any] | None = None) -> CuiError:
    return CuiError("CUI-E-504", message, details=_details(details))


def wrap_unexpected(exc: BaseException) -> CuiError:
    """Map a non-CUI exception to a typed error without leaking host paths."""

    return CuiError(
        "CUI-E-506",
        "git export adapter failed unexpectedly",
        details={"error": type(exc).__name__},
    )


__all__ = [
    "GIT_ERROR_CODES",
    "deadline_exceeded",
    "git_unavailable",
    "hardening_abort",
    "tree_root_undecidable",
    "unsupported",
    "wrap_unexpected",
]
