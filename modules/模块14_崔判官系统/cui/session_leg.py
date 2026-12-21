# -*- coding: utf-8 -*-
"""F38 session-leg executor port (URSL P2b-1).

The artifact leg is executed by ``cui.core.rollback``.  The session leg
(messages / parts / fork abandonment / tombstone restore / compact re-expand)
belongs to F28's capability surface and is **not wired** in F38 yet.

This module only declares the injection port and an honest default:

    ``SessionLegExecutor``         - protocol for an injected session executor
    ``UnwiredSessionLegExecutor``  - reports ``partial`` (never fake-complete)

F38 never imports module3 (URSL); the declared operations arrive in the
execution envelope as plain mappings (``session_ops``).
"""

from __future__ import annotations

from typing import Any, Mapping, Protocol, Sequence, runtime_checkable


@runtime_checkable
class SessionLegExecutor(Protocol):
    """Port for applying declared session-leg operations."""

    def apply(
        self,
        *,
        ops: Sequence[Mapping[str, Any]],
        paths: Sequence[str],
        plan: Mapping[str, Any],
        meta: Mapping[str, Any],
    ) -> Mapping[str, Any]:
        """Return ``{applied, conflict, skipped, status}`` for the session leg."""


class UnwiredSessionLegExecutor:
    """Honest default while the F28 session leg is not yet connected.

    ``status=partial`` whenever the plan actually asks for session work, so a
    dual-leg revert can never be reported ``complete`` by F38 alone.
    """

    reason = "session_leg_unwired"

    def apply(
        self,
        *,
        ops: Sequence[Mapping[str, Any]],
        paths: Sequence[str],
        plan: Mapping[str, Any],
        meta: Mapping[str, Any],
    ) -> Mapping[str, Any]:
        del plan, meta
        refs = list(dict.fromkeys(str(path) for path in paths))
        skipped: list[dict[str, Any]] = [
            {"path": ref, "reason": self.reason} for ref in refs
        ]
        for op in ops:
            ref = op.get("ref")
            if ref is not None and str(ref) not in refs:
                skipped.append(
                    {"path": str(ref), "op": op.get("op"), "reason": self.reason}
                )
        if not refs and not ops:
            return {"applied": [], "conflict": [], "skipped": [], "status": "ok"}
        return {
            "applied": [],
            "conflict": [],
            "skipped": skipped,
            "status": "partial",
        }


__all__ = ["SessionLegExecutor", "UnwiredSessionLegExecutor"]
