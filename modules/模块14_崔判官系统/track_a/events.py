"""Event ingest: normalize signals, dedup by ``signal_id``, advance watermarks."""

from __future__ import annotations

import math
from typing import Any, Mapping

from cui_contract import CuiError

from .journal import Journal
from .scope import scope_filter
from .util import now_iso

KINDS = ("intent", "settle", "observed")
SOURCES = ("sse", "db_replay", "watcher")
COVERAGE = ("complete", "partial", "undecidable")


def _norm_ts(value: Any) -> str:
    if value is None:
        return now_iso()
    return str(value)


def dedup_key(
    kind: str,
    session_id: str | None,
    action_id: str | None,
    input_digest: str | None,
    source: str | None,
    payload: Mapping[str, Any],
    ts: str,
) -> str:
    if kind == "intent":
        return f"intent:{session_id or '-'}:{action_id}:{input_digest}"
    if kind == "settle":
        return f"settle:{session_id or '-'}:{action_id}"
    path = str(payload.get("path", ""))
    op = str(payload.get("op", ""))
    marker = payload.get("hash") if payload.get("hash") is not None else payload.get("size")
    try:
        floor_s = int(math.floor(float(ts) / 1000.0)) if isinstance(ts, (int, float)) else None
    except (TypeError, ValueError):
        floor_s = None
    return f"obs:{source}:{path}:{op}:{marker}:{floor_s}"


def normalize_signal(sig: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(sig, Mapping):
        raise CuiError("CUI-E-100", "signal must be an object", field="signal")
    kind = str(sig.get("kind", ""))
    if kind not in KINDS:
        raise CuiError("CUI-E-100", "invalid signal kind", field="kind", details={"kind": kind})
    source = str(sig.get("source", ""))
    if source not in SOURCES:
        raise CuiError("CUI-E-100", "invalid signal source", field="source", details={"source": source})
    if sig.get("source_seq") is None:
        raise CuiError("CUI-E-100", "source_seq required", field="source_seq")
    payload = sig.get("payload")
    if not isinstance(payload, Mapping):
        raise CuiError("CUI-E-100", "payload must be an object", field="payload")
    ts = _norm_ts(sig.get("ts"))
    session_id = sig.get("session_id")
    action_id = sig.get("action_id")
    input_digest = payload.get("input_digest")
    signal_id = sig.get("signal_id") or dedup_key(
        kind,
        None if session_id is None else str(session_id),
        None if action_id is None else str(action_id),
        None if input_digest is None else str(input_digest),
        source,
        payload,
        ts,
    )
    return {
        "v": str(sig.get("v", "cui.trackA/1.0.0")),
        "signal_id": str(signal_id),
        "kind": kind,
        "source": source,
        "source_seq": int(sig["source_seq"]),
        "session_id": None if session_id is None else str(session_id),
        "action_id": None if action_id is None else str(action_id),
        "ts": ts,
        "payload": dict(payload),
    }


def classify_coverage(
    q_event: int,
    q_write: int,
    q_effect: int,
    window_end: int,
    dirty: set[str] | frozenset[str],
    changed: set[str] | frozenset[str],
    bash_present: bool = False,
    scope_breach: bool = False,
    missing_settle: bool = False,
    unattributed_write: bool = False,
    unsafe_path: bool = False,
) -> str:
    if scope_breach or unattributed_write or unsafe_path:
        return "undecidable"
    if int(q_event) < int(window_end) or missing_settle or bash_present:
        return "partial"
    if int(q_write) < int(q_effect):
        return "partial"
    if set(dirty) - set(changed):
        return "partial"
    return "complete"


class EventIngest:
    def __init__(self, journal: Journal, worktree: str | None = None) -> None:
        self.journal = journal
        self.worktree = worktree

    def ingest(self, sig: Mapping[str, Any], sync: bool = False) -> dict[str, Any]:
        norm = normalize_signal(sig)
        if self.journal.has_key(norm["signal_id"]):
            return {
                "accepted": True,
                "dedup": True,
                "signal_id": norm["signal_id"],
                "q_event": self.journal.q_event(),
                "code": None,
            }

        if norm["kind"] == "observed":
            decision = scope_filter(norm["payload"].get("path", ""), self.worktree)
            if not decision.in_scope:
                self.journal.append(
                    {
                        "v": norm["v"],
                        "kind": "error",
                        "ts": norm["ts"],
                        "source": norm["source"],
                        "source_seq": norm["source_seq"],
                        "reason": decision.reason,
                        "paths": [str(norm["payload"].get("path", ""))],
                    },
                    sync=sync,
                )
                return {
                    "accepted": False,
                    "dedup": False,
                    "signal_id": norm["signal_id"],
                    "q_event": self.journal.q_event(),
                    "code": decision.code or "CUI-E-403",
                }

        record = {
            "v": norm["v"],
            "kind": norm["kind"],
            "signal_id": norm["signal_id"],
            "source": norm["source"],
            "source_seq": norm["source_seq"],
            "session_id": norm["session_id"],
            "action_id": norm["action_id"],
            "ts": norm["ts"],
            "payload": norm["payload"],
        }
        if not self.journal.advance_watermark(norm["source"], norm["source_seq"], norm["ts"]):
            return {
                "accepted": False,
                "dedup": False,
                "signal_id": norm["signal_id"],
                "q_event": self.journal.q_event(),
                "code": "CUI-E-307",
            }
        offset = self.journal.append(record, sync=sync)
        if sync:
            self.journal.flush(force=True)
        return {
            "accepted": True,
            "dedup": False,
            "signal_id": norm["signal_id"],
            "q_event": self.journal.q_event(),
            "offset": offset,
            "code": None,
        }
