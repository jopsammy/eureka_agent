"""Deterministic ``eureka-runtime-event/v0.1`` fixtures for tests / red-first.

These mirror the real main-process emission order (EurekaRuntimeManager.ts):
run -> chatbox_ready -> prewarm_started -> prewarm_step(kernel..agent)
-> prewarm_done -> eureka_engage_started -> eureka_step(activation|governance)
-> eureka_ready -> eureka_hydrated.
"""

from __future__ import annotations

from typing import Any

SCHEMA = "eureka-runtime-event/v0.1"
RUN_ID = "dev-0@20261203T000000Z-1"


def ev(
    seq: int,
    event: str,
    phase_id: str,
    status: str,
    detail: str,
    *,
    terminal: bool = False,
    **extra: Any,
) -> dict[str, Any]:
    record: dict[str, Any] = {
        "schema": SCHEMA,
        "run_id": RUN_ID,
        "seq": seq,
        "ts": "2026-12-03T00:00:00.000Z",
        "elapsed_ms": seq * 100,
        "event": event,
        "phase_id": phase_id,
        "status": status,
        "detail": detail,
        "evidence_ref": [f"runtime:{event}"],
        "terminal": terminal,
    }
    record.update(extra)
    return record


def _prewarm_steps(start_seq: int) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    seq = start_seq
    for name in ("kernel", "bridge", "api", "models", "agent"):
        out.append(
            ev(seq, "prewarm_step", name, "ok", f"{name} ok", step=name, duration_ms=100)
        )
        seq += 1
    return out


def build_ok_runtime() -> list[dict[str, Any]]:
    """Full happy path ending in eureka_ready."""
    events = [
        ev(1, "run", "run", "started", "run started tag=dev-0"),
        ev(2, "chatbox_ready", "chatbox", "ok", "chatbox 首屏可交互"),
        ev(3, "prewarm_started", "prewarm", "started", "prewarm started avail=16000MB"),
    ]
    events += _prewarm_steps(4)
    events += [
        ev(9, "prewarm_done", "prewarm", "ok", "prewarm done"),
        ev(10, "eureka_engage_started", "engage", "started", "engage started"),
        ev(11, "eureka_step", "activation", "ok", "activation ok", step="activation", duration_ms=100),
        ev(12, "eureka_step", "governance", "ok", "governance ok", step="governance", duration_ms=100),
        ev(13, "eureka_ready", "governance", "ok", "eureka ready"),
        ev(14, "eureka_hydrated", "hydrate", "ok", "hydrated"),
    ]
    return events


def build_prewarm_only() -> list[dict[str, Any]]:
    """chatbox ready + prewarm done, no engage / no eureka_ready."""
    events = [
        ev(1, "run", "run", "started", "run started tag=dev-0"),
        ev(2, "chatbox_ready", "chatbox", "ok", "chatbox 首屏可交互"),
        ev(3, "prewarm_started", "prewarm", "started", "prewarm started"),
    ]
    events += _prewarm_steps(4)
    events.append(ev(9, "prewarm_done", "prewarm", "ok", "prewarm done"))
    return events


def build_chatbox_only() -> list[dict[str, Any]]:
    return [
        ev(1, "run", "run", "started", "run started tag=dev-0"),
        ev(2, "chatbox_ready", "chatbox", "ok", "chatbox 首屏可交互"),
    ]


def build_nonready_signals() -> list[dict[str, Any]]:
    """Detail strings that must NEVER be read as ready on their own."""
    events = build_prewarm_only()
    for record in events:
        if record["event"] == "prewarm_step":
            record["detail"] = (
                record["detail"]
                + " | port LISTENING | API listening | RC=0 | phase=idle"
            )
    return events


def build_eureka_error() -> list[dict[str, Any]]:
    events = [
        ev(1, "run", "run", "started", "run started tag=dev-0"),
        ev(2, "chatbox_ready", "chatbox", "ok", "chatbox 首屏可交互"),
        ev(3, "prewarm_started", "prewarm", "started", "prewarm started"),
    ]
    events += _prewarm_steps(4)
    events += [
        ev(9, "prewarm_done", "prewarm", "ok", "prewarm done"),
        ev(10, "eureka_engage_started", "engage", "started", "engage started"),
        ev(11, "eureka_step", "activation", "ok", "activation ok", step="activation"),
        ev(
            12,
            "eureka_error",
            "engage",
            "fail",
            "governance handshake failed",
            error_code="governance_incomplete",
        ),
    ]
    return events


def build_cancelled() -> list[dict[str, Any]]:
    events = build_chatbox_only()
    events.append(ev(3, "eureka_cancelled", "runtime", "skip", "operation cancelled"))
    return events


def build_prewarm_degraded() -> list[dict[str, Any]]:
    events = [
        ev(1, "run", "run", "started", "run started tag=dev-0"),
        ev(2, "chatbox_ready", "chatbox", "ok", "chatbox 首屏可交互"),
        ev(3, "prewarm_started", "prewarm", "started", "prewarm started"),
        ev(4, "prewarm_step", "kernel", "ok", "kernel ok", step="kernel"),
        ev(
            5,
            "prewarm_step",
            "models",
            "degraded",
            "model config empty",
            step="models",
            degraded=True,
        ),
        ev(
            6,
            "prewarm_degraded",
            "prewarm",
            "degraded",
            "prewarm completed with degradation",
            degraded=True,
            degraded_reasons=["model config empty"],
        ),
    ]
    return events


def build_prewarm_skipped() -> list[dict[str, Any]]:
    events = build_chatbox_only()
    events.append(
        ev(
            3,
            "prewarm_skipped",
            "prewarm",
            "fail",
            "available memory 4000MB < 6144MB",
            error_code="resource_gate",
        )
    )
    return events


def build_seq_gap() -> list[dict[str, Any]]:
    """Drop the ``models`` seq line (6) -> 5 -> 7 gap, no renumber."""
    events = build_ok_runtime()
    return [e for e in events if e["seq"] != 6]


def build_duplicate_seq() -> list[dict[str, Any]]:
    events = build_ok_runtime()
    dup = dict(events[4])  # seq 5, bridge
    events = events[:5] + [dup] + events[5:]
    return events


def build_unknown_schema() -> list[dict[str, Any]]:
    events = build_ok_runtime()
    events[1] = dict(events[1])
    events[1]["schema"] = "eureka-runtime-event/v9.9"
    return events


def build_unknown_event() -> list[dict[str, Any]]:
    events = build_ok_runtime()
    bogus = ev(15, "mystery_event", "runtime", "ok", "forged")
    return events + [bogus]
