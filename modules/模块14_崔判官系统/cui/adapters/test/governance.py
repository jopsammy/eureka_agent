"""Null GovernancePort: ALLOW everything, but keep an audit trail."""

from __future__ import annotations

from typing import Any, Sequence


class NullGovernance:
    def __init__(self) -> None:
        self.audit: list[dict[str, Any]] = []

    def on_checkpoint(self, ref: Any) -> None:
        self.audit.append({"kind": "checkpoint", "ref": ref})

    def authorize_rollback(self, req: Any) -> str:
        self.audit.append({"kind": "rollback", "request": req, "verdict": "ALLOW"})
        return "ALLOW"

    def on_degrade(self, state: str, reasons: Sequence[str]) -> None:
        self.audit.append({"kind": "degrade", "state": state, "reasons": list(reasons)})
