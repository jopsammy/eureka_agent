"""Pure bringup state machine (no GUI, no file I/O).

Consumes validated events (plus structural anomalies) and produces a
``Snapshot`` that the renderer / observation writer / verifier all read.

Hard rules implemented here (see design §2 / §5):

* progress = terminal phases / ``phase_order`` length; nothing else can move it;
* auto-close is permitted **only** on ``run`` terminal ``ok`` that is *later*
  than a ``renderer_interactive`` ``ok``; ``ports_ready`` is never a close signal;
* any structural anomaly -> ``UNDECIDABLE`` and freeze (never fill green);
* a fatal ``fail`` is sticky -> ``FAILED_HOLD`` (window never auto-closes);
* ``degraded`` -> ``DEGRADED_HOLD`` (yellow, dwell then close);
* producer death / max-timeout is reported by the app via :func:`with_undecidable`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

from . import phases
from .events import Anomaly

# UI states (frozen vocabulary).
WAITING = "WAITING"
RUNNING = "RUNNING"
READY_CLOSING = "READY_CLOSING"
DEGRADED_HOLD = "DEGRADED_HOLD"
FAILED_HOLD = "FAILED_HOLD"
UNDECIDABLE = "UNDECIDABLE"
CLOSED = "CLOSED"

STATES = (WAITING, RUNNING, READY_CLOSING, DEGRADED_HOLD, FAILED_HOLD, UNDECIDABLE, CLOSED)


@dataclass
class PhaseView:
    phase_id: str
    label: str
    status: str = "pending"  # pending | started | ok | fail | skip
    detail: str = ""
    say: str = ""
    error_code: str | None = None
    degraded: bool = False
    fatal: bool = True
    started_seq: int | None = None
    terminal_seq: int | None = None
    elapsed_ms: int | None = None

    @property
    def is_terminal(self) -> bool:
        return self.status in ("ok", "fail", "skip")

    def as_dict(self, seq: int | None = None) -> dict[str, Any]:
        return {
            "phase_id": self.phase_id,
            "label": self.label,
            "status": self.status,
            "detail": self.detail,
            "error_code": self.error_code,
            "degraded": self.degraded,
            "started_seq": self.started_seq,
            "terminal_seq": self.terminal_seq,
            "elapsed_ms": self.elapsed_ms,
        }


@dataclass
class Snapshot:
    state: str = WAITING
    run_id: str | None = None
    phase_order: list[str] = field(default_factory=list)
    phases: list[PhaseView] = field(default_factory=list)
    current_phase_id: str | None = None
    progress_done: int = 0
    progress_total: int = 0
    progress_ratio: float = 0.0
    last_seq: int = 0
    elapsed_ms: int = 0
    degraded: bool = False
    degraded_reasons: list[str] = field(default_factory=list)
    error_code: str | None = None
    error_detail: str = ""
    error_hint: str = ""
    anomaly: Anomaly | None = None
    anomalies: list[Anomaly] = field(default_factory=list)
    close_permitted: bool = False
    close_block_reason: str = ""
    run_terminal_seq: int | None = None
    run_terminal_status: str | None = None
    renderer_ok_seq: int | None = None
    fatal_fail: bool = False
    say: str = ""

    @property
    def progress_percent(self) -> int:
        return int(round(self.progress_ratio * 100))

    def as_dict(self) -> dict[str, Any]:
        return {
            "state": self.state,
            "run_id": self.run_id,
            "current_phase_id": self.current_phase_id,
            "progress": {
                "done": self.progress_done,
                "total": self.progress_total,
                "ratio": round(self.progress_ratio, 6),
            },
            "last_seq": self.last_seq,
            "elapsed_ms": self.elapsed_ms,
            "degraded": self.degraded,
            "degraded_reasons": self.degraded_reasons,
            "error_code": self.error_code,
            "error_detail": self.error_detail,
            "error_hint": self.error_hint,
            "anomaly": self.anomaly.as_dict() if self.anomaly else None,
            "anomalies": [a.as_dict() for a in self.anomalies],
            "close_permitted": self.close_permitted,
            "close_block_reason": self.close_block_reason,
            "run_terminal_seq": self.run_terminal_seq,
            "run_terminal_status": self.run_terminal_status,
            "renderer_ok_seq": self.renderer_ok_seq,
            "fatal_fail": self.fatal_fail,
            "say": self.say,
            "phases": [p.as_dict() for p in self.phases],
        }


def _degraded_from_event(ev: Mapping[str, Any]) -> bool:
    if bool(ev.get("degraded")):
        return True
    code = ev.get("error_code")
    return isinstance(code, str) and code in phases.DEGRADED_ERROR_CODES


def evaluate(
    events: Iterable[dict[str, Any]],
    anomalies: Iterable[Anomaly] | None = None,
    phase_order: list[str] | None = None,
) -> Snapshot:
    """Build a snapshot from already-validated events + anomalies."""
    events = list(events)
    anomaly_list = list(anomalies or [])
    order = list(phase_order) if phase_order else list(phases.PHASE_ORDER)

    views: dict[str, PhaseView] = {
        pid: PhaseView(phase_id=pid, label=phases.phase_label(pid)) for pid in order
    }
    run_id: str | None = None
    run_started: dict[str, Any] | None = None
    run_terminal: dict[str, Any] | None = None
    fatal_fail = False
    degraded_reasons: list[str] = []
    last_seq = 0
    elapsed_ms = 0
    last_say = ""

    nodes: list[dict[str, Any]] = []
    for ev in events:
        seq = int(ev.get("seq", 0))
        last_seq = max(last_seq, seq)
        if isinstance(ev.get("elapsed_ms"), int):
            elapsed_ms = max(elapsed_ms, int(ev["elapsed_ms"]))
        run_id = run_id or ev.get("run_id")
        pid = ev.get("phase_id")
        status = ev.get("status")
        if pid == phases.RUN_PHASE:
            if status == "started":
                run_started = ev
            elif status in ("ok", "fail", "skip") and ev.get("terminal"):
                run_terminal = ev
            continue

        view = views.get(pid)
        if view is None:
            # Should not happen (stream rejects unknown phases); keep honest.
            nodes.append({"phase_id": pid, "status": status, "seq": seq})
            continue

        say = phases.say_for_event(ev)
        last_say = say
        if status == "started":
            view.status = "started"
            view.started_seq = seq
            view.detail = str(ev.get("detail", ""))
            view.say = say
            view.error_code = ev.get("error_code")
            view.degraded = _degraded_from_event(ev)
        else:  # terminal: ok / fail / skip
            view.status = str(status)
            view.terminal_seq = seq
            view.detail = str(ev.get("detail", ""))
            view.say = say
            view.error_code = ev.get("error_code")
            view.degraded = _degraded_from_event(ev)
            view.fatal = bool(ev.get("fatal", True))
            view.elapsed_ms = int(ev["elapsed_ms"]) if isinstance(ev.get("elapsed_ms"), int) else None
            if status == "fail" and view.fatal:
                fatal_fail = True
        for reason in ev.get("degraded_reasons") or []:
            if isinstance(reason, str) and reason not in degraded_reasons:
                degraded_reasons.append(reason)

    snap = Snapshot(
        run_id=run_id,
        phase_order=order,
        phases=[views[pid] for pid in order],
        last_seq=last_seq,
        elapsed_ms=elapsed_ms,
        anomalies=anomaly_list,
        say=last_say,
    )
    snap.anomaly = anomaly_list[0] if anomaly_list else None
    snap.fatal_fail = fatal_fail
    snap.degraded_reasons = degraded_reasons

    # progress: terminal phases only.
    snap.progress_total = len(order)
    snap.progress_done = sum(1 for p in snap.phases if p.is_terminal)
    snap.progress_ratio = (snap.progress_done / snap.progress_total) if snap.progress_total else 0.0

    # current phase: last started-not-terminal, else last non-pending.
    current: str | None = None
    for view in snap.phases:
        if view.status == "started":
            current = view.phase_id
    if current is None:
        for view in snap.phases:
            if view.status != "pending":
                current = view.phase_id
    snap.current_phase_id = current

    renderer = views.get("renderer_interactive")
    snap.renderer_ok_seq = (
        renderer.terminal_seq if renderer is not None and renderer.status == "ok" else None
    )
    if run_terminal is not None:
        snap.run_terminal_seq = int(run_terminal.get("seq", 0))
        snap.run_terminal_status = str(run_terminal.get("status"))
        for reason in run_terminal.get("degraded_reasons") or []:
            if isinstance(reason, str) and reason not in degraded_reasons:
                degraded_reasons.append(reason)

    has_event_degraded = any(_degraded_from_event(ev) for ev in events)
    run_degraded = bool(run_terminal is not None and run_terminal.get("degraded"))
    snap.degraded = run_degraded or has_event_degraded
    # run terminal fail is not "degraded"; keep it red.
    if run_terminal is not None and run_terminal.get("status") == "fail":
        snap.degraded = False

    # ---- state decision (single ordered precedence) --------------------
    if anomaly_list:
        snap.state = UNDECIDABLE
        snap.close_block_reason = f"事件异常：{anomaly_list[0].code}"
    elif fatal_fail and run_terminal is not None and run_terminal.get("status") == "ok":
        snap.state = UNDECIDABLE
        snap.close_block_reason = "存在致命失败事件，却收到 run ok（矛盾）"
    elif fatal_fail:
        snap.state = FAILED_HOLD
        snap.close_block_reason = "存在致命失败事件"
    elif run_terminal is not None and run_terminal.get("status") == "fail":
        snap.state = FAILED_HOLD
        snap.close_block_reason = "run terminal fail"
    elif run_terminal is not None and run_terminal.get("status") == "ok":
        if snap.renderer_ok_seq is None:
            snap.state = UNDECIDABLE
            snap.close_block_reason = "缺 renderer_interactive ok，禁止假关闭"
        elif snap.run_terminal_seq is not None and snap.renderer_ok_seq >= snap.run_terminal_seq:
            snap.state = UNDECIDABLE
            snap.close_block_reason = "renderer_interactive ok 不早于 run terminal ok（乱序）"
        elif snap.degraded or degraded_reasons:
            snap.degraded = True
            snap.state = DEGRADED_HOLD
            snap.close_permitted = True
        else:
            snap.state = READY_CLOSING
            snap.close_permitted = True
    elif events:
        snap.state = RUNNING
    else:
        snap.state = WAITING

    if snap.state in (FAILED_HOLD, UNDECIDABLE, WAITING, RUNNING):
        snap.close_permitted = False

    # ---- error projection (first fatal fail, else run fail) ------------
    err_ev: dict[str, Any] | None = None
    for ev in events:
        if ev.get("status") == "fail":
            err_ev = ev
            break
    if err_ev is not None:
        snap.error_code = err_ev.get("error_code")
        snap.error_detail = str(err_ev.get("detail", ""))
        snap.error_hint = phases.error_hint(snap.error_code)
    elif run_terminal is not None and run_terminal.get("status") == "fail":
        snap.error_code = run_terminal.get("error_code")
        snap.error_detail = str(run_terminal.get("detail", ""))
        snap.error_hint = phases.error_hint(snap.error_code)

    if snap.state == UNDECIDABLE and snap.anomaly is not None:
        snap.error_detail = snap.error_detail or snap.anomaly.message

    return snap


def with_undecidable(snap: Snapshot, reason: str) -> Snapshot:
    """Return a copy of ``snap`` forced to UNDECIDABLE (producer death/timeout)."""
    from copy import deepcopy

    out = deepcopy(snap)
    out.state = UNDECIDABLE
    out.close_permitted = False
    out.close_block_reason = reason
    if not out.error_detail:
        out.error_detail = reason
    return out
