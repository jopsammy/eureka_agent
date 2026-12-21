"""eurekaagent ``GovernancePort`` adapter (U6 callback binding).

Default behaviour is deliberately safe: ``ABSTAIN`` is surfaced as ``ALLOW`` but
recorded in the audit trail, so a missing human decision never blocks the host
silently, yet the abstention remains visible.  Rollback verdicts (``ASK`` /
``DENY``) are configurable; unauthorized rollback requests can be forced to a
stricter verdict.
"""

from __future__ import annotations

from typing import Any, Callable, Mapping, Optional, Sequence

from ...errors import CuiError

_VERDICTS = ("ALLOW", "ASK", "DENY", "ABSTAIN")


def _normalize_verdict(value: Any, field: str) -> str:
    text = str(value).strip().upper()
    if text not in _VERDICTS:
        raise CuiError(
            "CUI-E-100",
            f"{field} must be one of {', '.join(_VERDICTS)}",
            field=field,
        )
    return text


class EurekaGovernance:
    """GovernancePort with an injectable U6 sink and an audit trail."""

    def __init__(
        self,
        *,
        u6: Optional[Any] = None,
        rollback_verdict: str = "ABSTAIN",
        unauthorized_verdict: str = "DENY",
        audit_sink: Optional[Callable[[Mapping[str, Any]], None]] = None,
    ) -> None:
        self._u6 = u6
        self._rollback_verdict = _normalize_verdict(rollback_verdict, "rollback_verdict")
        self._unauthorized_verdict = _normalize_verdict(
            unauthorized_verdict, "unauthorized_verdict"
        )
        self._audit_sink = audit_sink
        self.audit: list[dict[str, Any]] = []

    # -- U6 bridge ------------------------------------------------------
    def _emit_u6(self, kind: str, payload: Mapping[str, Any]) -> None:
        if self._u6 is None:
            return
        for name in (kind, f"on_{kind}", "on_governance_event"):
            handler = getattr(self._u6, name, None)
            if callable(handler):
                handler(dict(payload))
                return
        if callable(self._u6):
            self._u6(kind, dict(payload))

    def _record(self, kind: str, **fields: Any) -> None:
        record = {"kind": kind, **fields}
        self.audit.append(record)
        if self._audit_sink is not None:
            self._audit_sink(record)

    # -- GovernancePort -------------------------------------------------
    def on_checkpoint(self, ref: Any) -> None:
        self._record("checkpoint", ref=ref)
        self._emit_u6("checkpoint", {"ref": ref})

    def authorize_rollback(self, req: Any) -> str:
        authorized = True
        if isinstance(req, Mapping) and "authorized" in req:
            authorized = bool(req.get("authorized"))
        configured = self._rollback_verdict if authorized else self._unauthorized_verdict
        applied = "ALLOW" if configured == "ABSTAIN" else configured
        self._record(
            "rollback",
            request=req,
            authorized=authorized,
            configured=configured,
            verdict=applied,
        )
        self._emit_u6(
            "rollback",
            {
                "request": req,
                "authorized": authorized,
                "configured": configured,
                "verdict": applied,
            },
        )
        return applied

    def on_degrade(self, state: str, reasons: Sequence[str]) -> None:
        reason_list = [str(item) for item in reasons]
        self._record("degrade", state=str(state), reasons=reason_list)
        self._emit_u6("degrade", {"state": str(state), "reasons": reason_list})


__all__ = ["EurekaGovernance"]
