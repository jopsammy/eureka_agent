"""Pure ``eureka-runtime-event/v0.1`` projection (no GUI, no file I/O).

Projects the validated runtime event stream into a two-step bring-up snapshot:

    chatbox_ready -> prewarm_started -> prewarm_step(kernel..agent)
    -> prewarm_done -> eureka_engage_started -> eureka_step(activation|governance)
    -> eureka_ready

Frozen rules (group contract §五 / EXECUTION_GUIDE §8, §11):

* ``eureka_ready`` (event=``eureka_ready``, status=``ok``) is the **only**
  "entered eureka" signal.  ``prewarm_done`` / ``chatbox_ready`` / animation /
  port listening / API listening / RC=0 / ``phase=idle`` can never produce
  ``READY`` (see :func:`runtime_events.is_ready_signal`);
* ``prewarm_done`` means preheat completed (chatbox usable + resources ready),
  and must surface as ``PREWARMED`` (never ``READY``);
* structural anomalies -> ``UNDECIDABLE`` (freeze, never fill green);
* failure / degradation never auto-greens.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

from . import runtime_events
from . import engine as bringup_engine
from .events import Anomaly

# UI states (frozen vocabulary, a superset of the group-required six).
WAITING = "WAITING"
RUNNING = "RUNNING"
PREWARMED = "PREWARMED"
READY = "READY"
DEGRADED = "DEGRADED"
FAILED_HOLD = "FAILED_HOLD"
CANCELLED = "CANCELLED"
UNDECIDABLE = "UNDECIDABLE"

STATES = (
    WAITING,
    RUNNING,
    PREWARMED,
    READY,
    DEGRADED,
    FAILED_HOLD,
    CANCELLED,
    UNDECIDABLE,
)

_STEP_LABELS: dict[str, str] = {
    "prebuilt_build": "准备预构建界面",
    "chatbox": "首屏可用",
    "kernel": "唤醒内核",
    "bridge": "接通事件桥",
    "api": "启动 API",
    "models": "加载模型",
    "agent": "Agent 就绪",
    "prewarm_done": "预热完成",
    "activation": "激活 Agent",
    "governance": "治理握手",
    "eureka_ready": "eureka 就绪",
}

# Human single-line action for the current stage (no meta pollution).
_STEP_ACTION: dict[str, str] = {
    "prebuilt_build": "准备预构建界面",
    "chatbox": "正在加载首屏",
    "kernel": "唤醒内核",
    "bridge": "接通事件桥",
    "api": "启动 API 服务",
    "models": "加载模型配置",
    "agent": "Agent 就绪",
    "prewarm_done": "收尾预热",
    "activation": "激活 Agent",
    "governance": "治理握手",
    "eureka_ready": "启动完成",
}

# Canonical runtime display order (only phases that actually occur on the
# chatbox/prewarm path).  ``run`` / ``prewarm_started`` are meta (not rows).
PREWARM_DONE_STEP = "prewarm_done"


@dataclass
class StepView:
    phase_id: str
    label: str
    status: str = "pending"  # pending | started | ok | fail | skip | degraded
    detail: str = ""
    duration_ms: int | None = None
    seq: int | None = None
    error_code: str | None = None
    degraded: bool = False

    @property
    def is_terminal(self) -> bool:
        return self.status in ("ok", "fail", "skip", "degraded")

    def as_dict(self) -> dict[str, Any]:
        return {
            "phase_id": self.phase_id,
            "label": self.label,
            "status": self.status,
            "detail": self.detail,
            "duration_ms": self.duration_ms,
            "seq": self.seq,
            "error_code": self.error_code,
            "degraded": self.degraded,
        }


@dataclass
class RuntimeSnapshot:
    state: str = WAITING
    run_id: str | None = None
    last_seq: int = 0
    elapsed_ms: int = 0
    chatbox_ready: bool = False
    chatbox_ready_seq: int | None = None
    window_visible: bool = False
    prewarm_state: str = "idle"  # idle | started | done | degraded | skipped
    prewarm: list[StepView] = field(default_factory=list)
    eureka: list[StepView] = field(default_factory=list)
    prebuilt_build: StepView | None = None
    ready: bool = False
    ready_seq: int | None = None
    hydrated: bool = False
    degraded: bool = False
    degraded_reasons: list[str] = field(default_factory=list)
    error_code: str | None = None
    error_detail: str = ""
    hold_reason: str = ""
    cancelled: bool = False
    fatal_error: bool = False
    anomaly: Anomaly | None = None
    anomalies: list[Anomaly] = field(default_factory=list)
    say: str = ""
    run_terminal_seq: int | None = None
    run_terminal_status: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "state": self.state,
            "run_id": self.run_id,
            "last_seq": self.last_seq,
            "elapsed_ms": self.elapsed_ms,
            "chatbox_ready": self.chatbox_ready,
            "chatbox_ready_seq": self.chatbox_ready_seq,
            "window_visible": self.window_visible,
            "prewarm_state": self.prewarm_state,
            "prewarm": [p.as_dict() for p in self.prewarm],
            "eureka": [p.as_dict() for p in self.eureka],
            "prebuilt_build": self.prebuilt_build.as_dict() if self.prebuilt_build else None,
            "ready": self.ready,
            "ready_seq": self.ready_seq,
            "hydrated": self.hydrated,
            "degraded": self.degraded,
            "degraded_reasons": list(self.degraded_reasons),
            "error_code": self.error_code,
            "error_detail": self.error_detail,
            "hold_reason": self.hold_reason,
            "cancelled": self.cancelled,
            "fatal_error": self.fatal_error,
            "anomaly": self.anomaly.as_dict() if self.anomaly else None,
            "anomalies": [a.as_dict() for a in self.anomalies],
            "say": self.say,
            "run_terminal_seq": self.run_terminal_seq,
            "run_terminal_status": self.run_terminal_status,
        }


def _add_reason(reasons: list[str], reason: Any) -> None:
    if isinstance(reason, str) and reason and reason not in reasons:
        reasons.append(reason)


def evaluate(
    events: Iterable[dict[str, Any]],
    anomalies: Iterable[Anomaly] | None = None,
) -> RuntimeSnapshot:
    """Build a :class:`RuntimeSnapshot` from validated events + anomalies."""
    events = list(events)
    anomaly_list = list(anomalies or [])

    snap = RuntimeSnapshot(
        prewarm=[StepView(pid, _STEP_LABELS[pid]) for pid in runtime_events.PREWARM_STEP_IDS],
        eureka=[StepView(pid, _STEP_LABELS[pid]) for pid in runtime_events.EUREKA_STEP_IDS],
        anomalies=anomaly_list,
    )
    snap.anomaly = anomaly_list[0] if anomaly_list else None

    prewarm_by_id = {v.phase_id: v for v in snap.prewarm}
    eureka_by_id = {v.phase_id: v for v in snap.eureka}

    engage_started = False
    engage_degraded = False
    last_say = ""

    for ev in events:
        seq = int(ev.get("seq", 0))
        snap.last_seq = max(snap.last_seq, seq)
        if isinstance(ev.get("elapsed_ms"), int):
            snap.elapsed_ms = max(snap.elapsed_ms, int(ev["elapsed_ms"]))
        if snap.run_id is None:
            snap.run_id = ev.get("run_id")

        event = ev.get("event")
        phase_id = str(ev.get("phase_id", ""))
        status = str(ev.get("status", ""))
        detail = str(ev.get("detail", ""))
        last_say = detail
        if isinstance(ev.get("degraded"), bool) and ev["degraded"]:
            snap.degraded = True
        for reason in ev.get("degraded_reasons") or []:
            _add_reason(snap.degraded_reasons, reason)

        if event == "run":
            if status == "started":
                continue
            if ev.get("terminal") or status in ("ok", "fail", "skip"):
                snap.run_terminal_seq = seq
                snap.run_terminal_status = status
            continue

        if event == "chatbox_ready" and status == "ok":
            snap.chatbox_ready = True
            snap.chatbox_ready_seq = seq
        elif event == "window_visible" and status == "ok":
            snap.window_visible = True
        elif event == "prewarm_started":
            snap.prewarm_state = "started"
        elif event == "prewarm_done" and status == "ok":
            snap.prewarm_state = "done"
        elif event == "prewarm_degraded":
            snap.prewarm_state = "degraded"
            snap.degraded = True
            _add_reason(snap.degraded_reasons, detail)
            snap.error_code = ev.get("error_code") or snap.error_code
        elif event == "prewarm_skipped":
            snap.prewarm_state = "skipped"
            snap.degraded = True
            _add_reason(snap.degraded_reasons, detail)
            snap.error_code = ev.get("error_code") or snap.error_code
        elif event == "prewarm_step" and phase_id == "prebuilt_build":
            if snap.prebuilt_build is None:
                snap.prebuilt_build = StepView(
                    "prebuilt_build", _STEP_LABELS["prebuilt_build"]
                )
            _apply_step(snap.prebuilt_build, ev, seq, status, detail)
        elif event == "prewarm_step" and phase_id in prewarm_by_id:
            _apply_step(prewarm_by_id[phase_id], ev, seq, status, detail)
        elif event == "eureka_engage_started":
            engage_started = True
        elif event == "eureka_step" and phase_id in eureka_by_id:
            _apply_step(eureka_by_id[phase_id], ev, seq, status, detail)
        elif runtime_events.is_ready_signal(ev):
            # The ONLY place ready flips true.
            snap.ready = True
            snap.ready_seq = seq
        elif event == "eureka_hydrated" and status == "ok":
            snap.hydrated = True
        elif event == "eureka_error":
            if status == "fail":
                snap.fatal_error = True
                snap.error_code = ev.get("error_code") or snap.error_code
                snap.error_detail = detail
            else:  # degraded
                engage_degraded = True
                snap.degraded = True
                _add_reason(snap.degraded_reasons, detail)
                snap.error_code = ev.get("error_code") or snap.error_code
                snap.error_detail = detail
        elif event == "eureka_cancelled":
            snap.cancelled = True

    snap.say = last_say
    if isinstance(snap.ready_seq, int):
        # Deterministic guard: READY is only ever backed by a real ready seq.
        assert snap.ready is True

    # ---- state decision (single ordered precedence) --------------------
    if anomaly_list:
        snap.state = UNDECIDABLE
        snap.hold_reason = f"事件异常：{anomaly_list[0].code}"
        if not snap.error_detail:
            snap.error_detail = anomaly_list[0].message
    elif snap.ready and snap.fatal_error:
        snap.state = UNDECIDABLE
        snap.hold_reason = "出现致命 eureka_error，却又收到 eureka_ready（矛盾）"
    elif snap.ready:
        snap.state = READY
    elif snap.cancelled:
        snap.state = CANCELLED
        snap.hold_reason = "eureka_cancelled（用户/abort 取消）"
    elif snap.fatal_error:
        snap.state = FAILED_HOLD
        snap.hold_reason = snap.error_detail or "eureka_error"
    elif snap.prewarm_state == "skipped":
        # A skipped prewarm is a *definite failure*, not a soft degradation.
        snap.state = FAILED_HOLD
        shown = ", ".join(snap.degraded_reasons) or snap.error_detail or "预热被跳过"
        snap.hold_reason = f"预热失败：{shown}"
        if not snap.error_detail:
            snap.error_detail = shown
    elif snap.prewarm_state == "degraded":
        snap.state = DEGRADED
        shown = ", ".join(snap.degraded_reasons) or snap.prewarm_state
        snap.hold_reason = f"预热降级：{shown}"
        if not snap.error_detail:
            snap.error_detail = shown
    elif engage_degraded:
        snap.state = DEGRADED
        snap.hold_reason = snap.error_detail or "激活降级"
    elif snap.prewarm_state == "done":
        snap.state = PREWARMED
        snap.hold_reason = "预热完成，尚未 eureka_ready"
    elif events:
        snap.state = RUNNING
    else:
        snap.state = WAITING

    return snap


DEGRADED_LABELS = {"degraded": "降级", "skipped": "被跳过"}


def _apply_step(
    view: StepView,
    ev: Mapping[str, Any],
    seq: int,
    status: str,
    detail: str,
) -> None:
    view.status = status
    view.detail = detail
    view.seq = seq
    view.error_code = ev.get("error_code")
    view.degraded = status == "degraded" or bool(ev.get("degraded"))
    if isinstance(ev.get("duration_ms"), int):
        view.duration_ms = int(ev["duration_ms"])


def with_undecidable(snap: RuntimeSnapshot, reason: str) -> RuntimeSnapshot:
    """Return a copy forced to ``UNDECIDABLE`` (producer death / max wait)."""
    from copy import deepcopy

    out = deepcopy(snap)
    out.state = UNDECIDABLE
    out.hold_reason = reason
    if not out.error_detail:
        out.error_detail = reason
    return out


# ---------------------------------------------------------------------------
# Display adapter (window mode only) — projects a RuntimeSnapshot into the
# existing bringup engine.Snapshot so the Tk renderer can draw it.
#
# The visible stage table is the *real* chatbox+prewarm path only:
#   [prebuilt_build] -> chatbox -> kernel -> bridge -> api -> models -> agent
#   -> prewarm_done -> [activation -> governance -> eureka_ready]
# ``run`` / ``prewarm_started`` are meta and never occupy a row / denominator.
# ---------------------------------------------------------------------------
_DISPLAY_STATE: dict[str, str] = {
    WAITING: bringup_engine.WAITING,
    RUNNING: bringup_engine.RUNNING,
    PREWARMED: bringup_engine.READY_CLOSING,  # chatbox+prewarm_done -> auto close
    READY: bringup_engine.READY_CLOSING,
    DEGRADED: bringup_engine.DEGRADED_HOLD,
    FAILED_HOLD: bringup_engine.FAILED_HOLD,
    CANCELLED: bringup_engine.FAILED_HOLD,
    UNDECIDABLE: bringup_engine.UNDECIDABLE,
}

_DISPLAY_STEP_STATUS = {
    "pending": "pending",
    "started": "started",
    "ok": "ok",
    "skip": "skip",
    "fail": "fail",
    "degraded": "ok",
}


def _chatbox_phase(rt: RuntimeSnapshot) -> bringup_engine.PhaseView:
    if rt.chatbox_ready:
        status = "ok"
    elif rt.last_seq > 0:
        status = "started"
    else:
        status = "pending"
    return bringup_engine.PhaseView(
        phase_id="chatbox",
        label=_STEP_LABELS["chatbox"],
        status=status,
        detail="首屏可交互" if rt.chatbox_ready else "",
        terminal_seq=rt.chatbox_ready_seq,
    )


def _prewarm_done_phase(rt: RuntimeSnapshot) -> bringup_engine.PhaseView:
    st = rt.prewarm_state
    if st == "done":
        status, degraded = "ok", False
    elif st == "degraded":
        status, degraded = "ok", True
    elif st == "skipped":
        status, degraded = "fail", False
    else:
        status, degraded = "pending", False
    return bringup_engine.PhaseView(
        phase_id=PREWARM_DONE_STEP,
        label=_STEP_LABELS[PREWARM_DONE_STEP],
        status=status,
        degraded=degraded,
        detail="预热完成" if st == "done" else "",
        error_code=rt.error_code if status == "fail" else None,
    )


def _current_action(rt: RuntimeSnapshot, phases: list[bringup_engine.PhaseView]) -> str:
    if rt.anomalies or rt.state == UNDECIDABLE:
        return rt.error_detail or rt.hold_reason or "无法确认启动状态"
    if rt.ready:
        return "启动完成，即将关闭"
    if rt.fatal_error or rt.prewarm_state == "skipped":
        reason = rt.error_detail or rt.hold_reason or "请查看详情"
        return f"启动失败：{reason}"
    if rt.cancelled:
        return "启动已取消"
    if rt.prewarm_state == "degraded":
        reason = ", ".join(rt.degraded_reasons) or rt.error_detail or "部分能力降级"
        return f"预热降级：{reason}（chatbox 可用）"
    if rt.prewarm_state == "done":
        return "启动就绪，即将关闭"
    if (
        rt.chatbox_ready
        and rt.run_terminal_status == "ok"
        and rt.prewarm_state == "idle"
    ):
        return "首屏就绪，即将关闭"
    current = None
    for view in phases:
        if view.status == "started":
            current = view.phase_id
    if current is None:
        pending = [v for v in phases if v.status == "pending"]
        current = pending[0].phase_id if pending else None
    if current is None:
        return "等待启动器…" if rt.last_seq == 0 else "启动中"
    return _STEP_ACTION.get(current, "启动中")


def _display_state(rt: RuntimeSnapshot) -> str:
    if rt.anomalies or rt.state == UNDECIDABLE:
        return bringup_engine.UNDECIDABLE
    if rt.state == CANCELLED:
        return bringup_engine.FAILED_HOLD
    if rt.ready:
        return bringup_engine.READY_CLOSING
    if rt.fatal_error or rt.cancelled:
        return bringup_engine.FAILED_HOLD
    # f43 A+：splash 的唯一真实终点是 ``chatbox_ready``。预热在 chatbox 之后由
    # renderer 呼吸灯承载，预热降级/失败/跳过不得把 splash 拖住或改写为 hold。
    if rt.chatbox_ready:
        return bringup_engine.READY_CLOSING
    # Defensive hold branches for a splash that never reached chatbox_ready.
    if rt.prewarm_state == "skipped":
        return bringup_engine.FAILED_HOLD
    if rt.prewarm_state == "degraded" or rt.state == DEGRADED:
        return bringup_engine.DEGRADED_HOLD
    if rt.state == WAITING and rt.last_seq == 0:
        return bringup_engine.WAITING
    return bringup_engine.RUNNING


def to_display_snapshot(
    rt: RuntimeSnapshot, *, prewarm_expected: bool = False
) -> bringup_engine.Snapshot:
    """Project a runtime snapshot into the renderer's Snapshot shape.

    ``prewarm_expected`` keeps the stage denominator stable from the first frame
    on a lazy-runtime run (7 rows) instead of jumping when ``prewarm_started``
    arrives.
    """
    prewarm_seen = rt.prewarm_state != "idle" or any(
        v.status != "pending" for v in rt.prewarm
    )
    engage_seen = rt.ready or any(v.status != "pending" for v in rt.eureka)
    prewarm_mode = prewarm_seen or engage_seen or prewarm_expected

    phases: list[bringup_engine.PhaseView] = []
    if prewarm_mode:
        if rt.prebuilt_build is not None and rt.prebuilt_build.status != "pending":
            phases.append(_to_phase(rt.prebuilt_build))
        phases.append(_chatbox_phase(rt))
        for view in rt.prewarm:
            phases.append(_to_phase(view))
        phases.append(_prewarm_done_phase(rt))
        for view in rt.eureka:
            if view.status != "pending":
                phases.append(_to_phase(view))
        if rt.ready:
            phases.append(
                bringup_engine.PhaseView(
                    phase_id="eureka_ready",
                    label=_STEP_LABELS["eureka_ready"],
                    status="ok",
                    detail="eureka ready",
                    terminal_seq=rt.ready_seq,
                )
            )
    else:
        phases.append(_chatbox_phase(rt))

    done = sum(1 for p in phases if p.is_terminal)
    total = len(phases)
    state = _display_state(rt)
    snap = bringup_engine.Snapshot(
        state=state,
        run_id=rt.run_id,
        phase_order=[p.phase_id for p in phases],
        phases=phases,
        last_seq=rt.last_seq,
        elapsed_ms=rt.elapsed_ms,
        degraded=rt.degraded,
        degraded_reasons=list(rt.degraded_reasons),
        error_code=rt.error_code,
        error_detail=rt.error_detail,
        error_hint=rt.hold_reason,
        anomaly=rt.anomaly,
        anomalies=list(rt.anomalies),
        close_permitted=state == bringup_engine.READY_CLOSING,
        close_block_reason=rt.hold_reason,
        run_terminal_seq=rt.run_terminal_seq,
        run_terminal_status=rt.run_terminal_status,
        fatal_fail=rt.fatal_error,
        say=_current_action(rt, phases),
    )
    snap.progress_total = total
    snap.progress_done = done
    snap.progress_ratio = (done / total) if total else 0.0
    return snap


def _to_phase(view: StepView) -> bringup_engine.PhaseView:
    return bringup_engine.PhaseView(
        phase_id=view.phase_id,
        label=view.label,
        status=_DISPLAY_STEP_STATUS.get(view.status, "pending"),
        detail=view.detail,
        error_code=view.error_code,
        degraded=view.degraded,
        terminal_seq=view.seq,
        elapsed_ms=view.duration_ms,
    )
