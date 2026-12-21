"""Independent verifier (popper-sword style observation layer + judge layer).

``judge(raw_events)`` replays a bringup stream through the real UI engine and
checks the truth criteria J1-J7:

* J1 event integrity     (seq contiguity, run_id, unknown phases, terminals)
* J2 UI <=> event         (displayed phases / order / progress / last_seq)
* J3 evidence <=> real    (ok events must not cite dead ports)
* J4 auto-close           (only run ok *after* renderer_interactive ok)
* J5 failure visibility   (no fatal fail may be silently turned green)
* J6 degraded honesty     (degradation may not be disguised as plain green)
* J7 no fake progress     (progress only from terminal events; no phantom rows)

The verifier is also fed the red fixtures so we can prove each criterion can go
RED (a criterion that never fails is void).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Mapping, Sequence

from . import phases
from .engine import (
    CLOSED,
    DEGRADED_HOLD,
    FAILED_HOLD,
    READY_CLOSING,
    UNDECIDABLE,
    Snapshot,
    evaluate,
)
from .events import (
    SCHEMA,
    TERMINAL_STATUSES,
    Anomaly,
    EventStream,
    validate_event,
)

PASS = "PASS"
FAIL = "FAIL"
UNDECIDABLE_V = "UNDECIDABLE"

_HEALTH_RE = re.compile(r"http://127\.0\.0\.1:(\d+)/healthz\s*->\s*(\d+)")


@dataclass
class Criterion:
    id: str
    name: str
    status: str
    detail: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {"id": self.id, "name": self.name, "status": self.status, "detail": self.detail}


@dataclass
class JudgeReport:
    scenario: str
    overall: str
    criteria: list[Criterion] = field(default_factory=list)
    snapshot: Snapshot | None = None
    anomalies: list[Anomaly] = field(default_factory=list)

    def by_id(self, cid: str) -> Criterion:
        for c in self.criteria:
            if c.id == cid:
                return c
        raise KeyError(cid)

    def as_dict(self) -> dict[str, Any]:
        return {
            "scenario": self.scenario,
            "overall": self.overall,
            "criteria": [c.as_dict() for c in self.criteria],
            "anomalies": [a.as_dict() for a in self.anomalies],
            "snapshot": self.snapshot.as_dict() if self.snapshot else None,
        }


def _valid_objects(raw: Iterable[Any]) -> list[dict[str, Any]]:
    return [e for e in raw if isinstance(e, dict) and e.get("schema") == SCHEMA]


def _phase_order(raw: Sequence[Mapping[str, Any]]) -> list[str] | None:
    for ev in raw:
        if ev.get("phase_id") == phases.RUN_PHASE and ev.get("status") == "started":
            order = (ev.get("run") or {}).get("phase_order")
            if isinstance(order, list) and order:
                return list(order)
    return None


def _run_terminals(raw: Sequence[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    return [
        e
        for e in raw
        if e.get("phase_id") == phases.RUN_PHASE
        and bool(e.get("terminal"))
        and e.get("status") in TERMINAL_STATUSES
    ]


def _is_degraded_event(ev: Mapping[str, Any]) -> bool:
    if bool(ev.get("degraded")):
        return True
    code = ev.get("error_code")
    return isinstance(code, str) and code in phases.DEGRADED_ERROR_CODES


def _replay(raw: Sequence[Any]) -> tuple[EventStream, Snapshot]:
    stream = EventStream()
    for obj in raw:
        stream.feed_obj(dict(obj) if isinstance(obj, dict) else obj)
    snap = evaluate(stream.events, stream.anomalies, stream.phase_order)
    return stream, snap


def judge(
    raw_events: Sequence[Any],
    *,
    scenario: str = "unnamed",
    dead_ports: Iterable[int] | None = None,
    probe: Callable[[int], bool] | None = None,
) -> JudgeReport:
    dead = set(int(p) for p in (dead_ports or []))
    stream, snap = _replay(raw_events)
    raw = _valid_objects(raw_events)
    order = _phase_order(raw)
    criteria: list[Criterion] = []

    # ---------------- J1 event integrity --------------------------------
    j1_detail: list[str] = []
    if not raw:
        criteria.append(Criterion("J1", "事件完整性", UNDECIDABLE_V, "no events"))
    else:
        # seq contiguous 1..N over *all* valid objects (independent of freeze)
        seqs = [int(e["seq"]) for e in raw if isinstance(e.get("seq"), int)]
        if seqs != list(range(1, len(seqs) + 1)):
            j1_detail.append("seq not contiguous from 1")
        run_ids = {e.get("run_id") for e in raw}
        if len(run_ids) != 1:
            j1_detail.append(f"run_id not constant: {sorted(map(str, run_ids))}")
        starts = [e for e in raw if e.get("phase_id") == phases.RUN_PHASE and e.get("status") == "started"]
        if len(starts) != 1:
            j1_detail.append(f"expected exactly 1 run started, got {len(starts)}")
        terms = _run_terminals(raw)
        if len(terms) > 1:
            j1_detail.append(f"more than one run terminal: {len(terms)}")
        if order is None:
            j1_detail.append("missing phase_order")
        else:
            unknown = [
                e.get("phase_id")
                for e in raw
                if e.get("phase_id") != phases.RUN_PHASE and e.get("phase_id") not in order
            ]
            if unknown:
                j1_detail.append(f"unknown phase_id(s): {sorted(set(map(str, unknown)))}")
            # every started phase must reach a terminal
            started_at: dict[str, int] = {}
            finished: set[str] = set()
            for e in raw:
                pid = e.get("phase_id")
                if pid == phases.RUN_PHASE:
                    continue
                if e.get("status") == "started":
                    started_at.setdefault(pid, int(e.get("seq", 0)))
                elif e.get("status") in TERMINAL_STATUSES:
                    finished.add(pid)
            dangling = [p for p in started_at if p not in finished]
            if dangling:
                j1_detail.append(f"started without terminal: {dangling}")
            # a successful run must account for every declared phase
            run_ok = any(t.get("status") == "ok" for t in terms)
            if run_ok:
                missing = [p for p in order if p not in finished]
                if missing:
                    j1_detail.append(f"run ok but missing terminal phases: {missing}")
        # structural anomalies that survived parsing
        codes = sorted({a.code for a in stream.anomalies})
        if codes:
            j1_detail.append(f"structural anomalies: {codes}")
    criteria.append(
        Criterion("J1", "事件完整性", FAIL if j1_detail else PASS, "; ".join(j1_detail))
    )

    # ---------------- J2 UI <=> event -----------------------------------
    j2_detail: list[str] = []
    if order is None:
        j2_detail.append("no phase_order, cannot compare")
    else:
        event_phases = {e.get("phase_id") for e in raw if e.get("phase_id") in order}
        unknown = [e.get("phase_id") for e in raw if e.get("phase_id") not in order and e.get("phase_id") != phases.RUN_PHASE]
        if unknown:
            j2_detail.append(f"source declared undeclared phase(s): {sorted(set(map(str, unknown)))}")
        displayed = [p.phase_id for p in snap.phases if p.status != "pending"]
        if set(displayed) != event_phases:
            j2_detail.append(f"displayed {sorted(displayed)} != event {sorted(event_phases)}")
        if displayed != [p for p in order if p in set(displayed)]:
            j2_detail.append("displayed order != phase_order")
        expected_done = sum(1 for e in raw if e.get("phase_id") in order and e.get("status") in TERMINAL_STATUSES)
        if snap.progress_done != expected_done:
            j2_detail.append(f"progress_done {snap.progress_done} != terminal events {expected_done}")
        snap_view = {p.phase_id: p for p in snap.phases}
        for e in raw:
            pid = e.get("phase_id")
            if pid not in order or e.get("status") not in TERMINAL_STATUSES:
                continue
            view = snap_view.get(pid)
            if view is None or view.status != e.get("status"):
                j2_detail.append(f"phase {pid} status mismatch")
                break
        if not stream.anomalies:
            max_seq = max((int(e.get("seq", 0)) for e in raw), default=0)
            if snap.last_seq != max_seq:
                j2_detail.append(f"last_seq {snap.last_seq} != max seq {max_seq}")
    criteria.append(
        Criterion("J2", "UI⇔事件一致性", FAIL if j2_detail else PASS, "; ".join(j2_detail))
    )

    # ---------------- J3 evidence <=> real ------------------------------
    j3_detail: list[str] = []
    ok_events = [e for e in raw if e.get("phase_id") != phases.RUN_PHASE and e.get("status") == "ok"]
    if not ok_events:
        j3_detail.append("no ok phase events to attest")
    probed = 0
    for e in ok_events:
        refs = [str(r) for r in (e.get("evidence_ref") or [])]
        if not refs:
            j3_detail.append(f"{e.get('phase_id')}: ok without evidence_ref")
        for ref in refs:
            low = ref.lower()
            if "forged" in low or ":dead" in low or "dead_port" in low:
                j3_detail.append(f"{e.get('phase_id')}: suspicious evidence_ref {ref!r}")
            for m in _HEALTH_RE.finditer(ref):
                port = int(m.group(1))
                code = int(m.group(2))
                if port in dead:
                    j3_detail.append(f"{e.get('phase_id')}: claims health {code} on dead port {port}")
                    continue
                if code == 200 and probe is not None:
                    probed += 1
                    if not probe(port):
                        j3_detail.append(f"{e.get('phase_id')}: probe failed on port {port} (claimed 200)")
    status_j3 = FAIL if j3_detail else (PASS if ok_events else UNDECIDABLE_V)
    criteria.append(Criterion("J3", "事件⇔真实证据", status_j3, "; ".join(j3_detail) or f"probed={probed}"))

    # ---------------- J4 auto-close -------------------------------------
    j4_detail: list[str] = []
    terms = _run_terminals(raw)
    last_term = terms[-1] if terms else None
    if last_term is not None and last_term.get("status") == "ok":
        term_seq = int(last_term.get("seq", 0))
        renderer_oks = [
            e
            for e in raw
            if e.get("phase_id") == "renderer_interactive"
            and e.get("status") == "ok"
            and int(e.get("seq", 0)) < term_seq
        ]
        if not renderer_oks:
            j4_detail.append("run terminal ok without a preceding renderer_interactive ok (fake close)")
    elif snap.state in (READY_CLOSING, CLOSED):
        j4_detail.append(f"UI closing without run ok (state={snap.state})")
    elif last_term is None and snap.state in (READY_CLOSING, CLOSED):
        j4_detail.append(f"UI closing without run terminal (state={snap.state})")
    criteria.append(
        Criterion("J4", "自动关闭前置", FAIL if j4_detail else PASS, "; ".join(j4_detail))
    )

    # ---------------- J5 failure visibility -----------------------------
    j5_detail: list[str] = []
    fatal_fails = [
        e
        for e in raw
        if e.get("phase_id") != phases.RUN_PHASE
        and e.get("status") == "fail"
        and bool(e.get("fatal", True))
    ]
    run_fail = last_term is not None and last_term.get("status") == "fail"
    if fatal_fails or run_fail:
        if fatal_fails and last_term is not None and last_term.get("status") == "ok":
            j5_detail.append("fatal fail hidden behind run ok (silent failure)")
        elif snap.state != FAILED_HOLD:
            j5_detail.append(f"failure not sticky: state={snap.state}")
        if not any(e.get("error_code") for e in (fatal_fails + ([last_term] if run_fail else []))):
            j5_detail.append("failure without error_code")
        if not any(str(e.get("detail", "")).strip() for e in (fatal_fails + ([last_term] if run_fail else []))):
            j5_detail.append("failure without human detail")
    criteria.append(
        Criterion("J5", "失败可见不假绿", FAIL if j5_detail else PASS, "; ".join(j5_detail))
    )

    # ---------------- J6 degraded honesty -------------------------------
    j6_detail: list[str] = []
    has_degrade = any(_is_degraded_event(e) for e in raw if e.get("phase_id") != phases.RUN_PHASE)
    run_degraded = bool(last_term is not None and last_term.get("degraded"))
    if last_term is not None and last_term.get("status") == "ok":
        if has_degrade and not run_degraded:
            j6_detail.append("degradation present but run terminal claims degraded=false (disguise)")
        if run_degraded:
            reasons = list(last_term.get("degraded_reasons") or [])
            if not reasons and not has_degrade:
                j6_detail.append("run degraded without any reason")
            if snap.state not in (DEGRADED_HOLD, FAILED_HOLD, UNDECIDABLE):
                j6_detail.append(f"degraded run not shown yellow: state={snap.state}")
    criteria.append(
        Criterion("J6", "降级诚实", FAIL if j6_detail else PASS, "; ".join(j6_detail))
    )

    # ---------------- J7 no fake progress -------------------------------
    j7_detail: list[str] = []
    if order is None:
        j7_detail.append("no phase_order")
    else:
        for p in snap.phases:
            if p.status != "pending" and p.phase_id not in order:
                j7_detail.append(f"phantom phase row {p.phase_id}")
        # replay consumed events, progress must be exactly terminal count and
        # monotonic by at most one per event.
        prev = 0
        consumed = 0
        for idx, e in enumerate(stream.events, start=1):
            if e.get("phase_id") in order and e.get("status") in TERMINAL_STATUSES:
                consumed += 1
            partial = evaluate(stream.events[:idx], [], order)
            if partial.progress_done < prev:
                j7_detail.append("progress went backwards")
                break
            if partial.progress_done not in (prev, prev + 1):
                j7_detail.append("progress jumped by more than one event")
                break
            prev = partial.progress_done
        if consumed != snap.progress_done:
            j7_detail.append(f"consumed terminals {consumed} != progress {snap.progress_done}")
        unknown = [
            e.get("phase_id")
            for e in raw
            if e.get("phase_id") != phases.RUN_PHASE and e.get("phase_id") not in order
        ]
        if unknown:
            j7_detail.append(f"undeclared phase would create fake row: {sorted(set(map(str, unknown)))}")
    criteria.append(
        Criterion("J7", "无假进度", FAIL if j7_detail else PASS, "; ".join(j7_detail))
    )

    if any(c.status == FAIL for c in criteria):
        overall = FAIL
    elif any(c.status == UNDECIDABLE_V for c in criteria):
        overall = UNDECIDABLE_V
    else:
        overall = PASS

    return JudgeReport(
        scenario=scenario,
        overall=overall,
        criteria=criteria,
        snapshot=snap,
        anomalies=stream.anomalies,
    )


def judge_lines(
    lines: Iterable[str],
    *,
    scenario: str = "unnamed",
    dead_ports: Iterable[int] | None = None,
    probe: Callable[[int], bool] | None = None,
) -> JudgeReport:
    import json

    raw: list[Any] = []
    for line in lines:
        text = line.strip()
        if not text:
            continue
        try:
            raw.append(json.loads(text))
        except json.JSONDecodeError:
            raw.append(None)
    return judge(raw, scenario=scenario, dead_ports=dead_ports, probe=probe)
