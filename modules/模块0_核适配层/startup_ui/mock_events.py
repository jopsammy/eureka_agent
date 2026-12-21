"""Deterministic MOCK bringup event streams.

These are **explicitly mocked** demo/test streams: ``run.producer_kind = "mock"``
and the ``run started`` detail is prefixed ``[MOCK]``.  They are for visual
demos and tests only and MUST NOT be mistaken for a real startup timeline.
"""

from __future__ import annotations

from typing import Any, Callable

from . import phases

RUN_ID = "mock-0@20261202T000000+0800-1"
TAG = "mock-0"


class _Builder:
    def __init__(self, run_id: str = RUN_ID, tag: str = TAG) -> None:
        self.run_id = run_id
        self.tag = tag
        self.events: list[dict[str, Any]] = []
        self._seq = 0
        self._elapsed = 0

    def _next(self, span_ms: int) -> tuple[int, int]:
        self._seq += 1
        self._elapsed += span_ms
        return self._seq, self._elapsed

    def add(
        self,
        phase_id: str,
        status: str,
        detail: str,
        evidence: list[str],
        *,
        error_code: str | None = None,
        fatal: bool | None = None,
        degraded: bool | None = None,
        degraded_reasons: list[str] | None = None,
        terminal: bool = False,
        run_obj: dict[str, Any] | None = None,
        span_ms: int = 120,
    ) -> dict[str, Any]:
        seq, elapsed = self._next(span_ms)
        obj: dict[str, Any] = {
            "schema": "eureka-bringup-event/v0.1",
            "run_id": self.run_id,
            "seq": seq,
            "ts": f"2026-12-02T00:00:{elapsed // 1000:02d}.{elapsed % 1000:03d}+08:00",
            "elapsed_ms": elapsed,
            "phase_id": phase_id,
            "status": status,
            "detail": detail,
            "evidence_ref": evidence,
            "error_code": error_code,
            "terminal": terminal,
            "attempt": 1,
        }
        if fatal is not None:
            obj["fatal"] = fatal
        if degraded is not None:
            obj["degraded"] = bool(degraded)
        if degraded_reasons:
            obj["degraded_reasons"] = list(degraded_reasons)
        if run_obj is not None:
            obj["run"] = run_obj
        self.events.append(obj)
        return obj


_START_DETAIL = {
    "boot": "解析参数/隔离/日志落点",
    "config_seed": "播种 llm 配置（首启）",
    "preflight": "检查 provider 凭据",
    "disk_gate": "评估磁盘余量",
    "kernel": "确保 prokaryon 内核就绪",
    "bridge": "ensure 独立桥守护 + attach/spawn",
    "dev_spawn": "拉起 electron-vite dev",
    "vite": "等待渲染层 dev server 端口",
    "api": "等待 API Server 就绪",
    "runtime_ports": "对齐运行端口投影",
    "hsg": "确保星轨启动",
    "ports_ready": "三端口全链路贯通",
    "renderer_interactive": "等待 module-top 首屏可交互",
}
_OK_DETAIL = {
    "boot": "进程已起 pid=40001",
    "config_seed": "若无 seed 需要则跳过；配置就绪",
    "preflight": "provider=present（不打印凭据）",
    "disk_gate": "free_mb=52000 warn_mb=12000 hard_mb=6000",
    "kernel": "prokaryon 核已就绪 port=23336 pid=40002 owned=false reused=true",
    "bridge": "attach 共享桥 port=8770 pid=40003 mode=shared-standalone-attach",
    "dev_spawn": "dev 已拉起 pid=40004",
    "vite": "vite LISTENING port=5173 owner=child",
    "api": "api LISTENING port=23333 owner=child",
    "runtime_ports": "runtime_ports_mock-0.json 已写",
    "hsg": "星轨 attach/启动 ok",
    "ports_ready": "vite+api+bridge 三端口 LISTENING",
    "renderer_interactive": "module-top 已出现，首屏可交互",
}
_EVIDENCE = {
    "boot": ["state.pid=40001", "state.startedAt=2026-12-02T00:00:00+08:00"],
    "config_seed": ["state.configSeed=ok"],
    "preflight": ["state.provider.status=present"],
    "disk_gate": ["state.disk.free_mb=52000"],
    "kernel": ["state.kernel.status=ready", "GET http://127.0.0.1:23336/healthz -> 200"],
    "bridge": ["state.bridge.port=8770", "GET http://127.0.0.1:8770/healthz -> 200"],
    "dev_spawn": ["state.dev.pid=40004"],
    "vite": ["TCP 127.0.0.1:5173 LISTENING owner=child"],
    "api": ["TCP 127.0.0.1:23333 LISTENING owner=child"],
    "runtime_ports": ["file:runtime/runtime_ports_mock-0.json"],
    "hsg": ["state.hsg.status=ok"],
    "ports_ready": ["TCP vite/api/bridge LISTENING"],
    "renderer_interactive": ["probe:cdp:module-top present"],
}


def _run_started(b: _Builder, detail_extra: str = "") -> None:
    detail = "[MOCK] 演示事件流，非真实启动；" + (detail_extra or "tag=mock-0 offset=0")
    b.add(
        phases.RUN_PHASE,
        "started",
        detail,
        ["mock:producer", "state.mock=true"],
        run_obj={
            "tag": TAG,
            "offset": 0,
            "producer_kind": "mock",
            "producer_pid": 40000,
            "isolation": "shared",
            "kernel_backend": "prokaryon",
            "phase_order": list(phases.PHASE_ORDER),
        },
        span_ms=0,
    )


def _run_terminal(b: _Builder, status: str, detail: str, *, degraded: bool, reasons: list[str] | None = None) -> None:
    b.add(
        phases.RUN_PHASE,
        status,
        detail,
        ["state.mock=true"],
        error_code=None if status == "ok" else "internal_error",
        degraded=degraded,
        degraded_reasons=reasons,
        terminal=True,
        run_obj={
            "tag": TAG,
            "offset": 0,
            "producer_kind": "mock",
            "producer_pid": 40000,
        },
        span_ms=300,
    )


def _full_ok(b: _Builder) -> None:
    _run_started(b)
    for pid in phases.PHASE_ORDER:
        b.add(pid, "started", _START_DETAIL[pid], ["mock:pending"])
        b.add(pid, "ok", _OK_DETAIL[pid], list(_EVIDENCE[pid]))
    _run_terminal(b, "ok", "启动完成：渲染层可交互（module-top 已出现）", degraded=False)


def renumber(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Re-assign contiguous seq starting at 1 (keeps relative order)."""
    out: list[dict[str, Any]] = []
    for idx, ev in enumerate(events, start=1):
        item = dict(ev)
        item["seq"] = idx
        out.append(item)
    return out


def build(scenario: str = "ok") -> list[dict[str, Any]]:
    scenario = (scenario or "ok").lower()
    b = _Builder()

    if scenario == "ok":
        _full_ok(b)
        return b.events

    if scenario == "fail":
        _run_started(b)
        for pid in phases.PHASE_ORDER:
            if pid == "dev_spawn":
                b.add(pid, "started", _START_DETAIL[pid], ["mock:pending"])
                b.add(
                    pid,
                    "fail",
                    "dev 进程启动期退出 exit=1",
                    ["state.error=dev_bringup: dev exited during startup (exit=1)", "file:detached_child.err.log"],
                    error_code="dev_bringup",
                    fatal=True,
                )
                break
            b.add(pid, "started", _START_DETAIL[pid], ["mock:pending"])
            b.add(pid, "ok", _OK_DETAIL[pid], list(_EVIDENCE[pid]))
        _run_terminal(b, "fail", "启动失败：dev_bringup（dev 进程启动期退出 exit=1）", degraded=False)
        return b.events

    if scenario == "degraded":
        _run_started(b)
        for pid in phases.PHASE_ORDER:
            if pid == "hsg":
                b.add(
                    pid,
                    "skip",
                    "EUREKA_HSG_DISABLE=1，显式跳过星轨（dev 不受影响）",
                    ["env:EUREKA_HSG_DISABLE=1", "state.hsg.status=disabled"],
                    error_code="hsg_disabled",
                    degraded=True,
                    degraded_reasons=["hsg_disabled"],
                )
                continue
            b.add(pid, "started", _START_DETAIL[pid], ["mock:pending"])
            if pid == "kernel":
                b.add(
                    pid,
                    "ok",
                    _OK_DETAIL[pid] + "（provider=absent_by_opt_in）",
                    list(_EVIDENCE[pid]) + ["state.provider.status=absent_by_opt_in"],
                    degraded=True,
                    degraded_reasons=["provider_absent_by_opt_in"],
                )
            else:
                b.add(pid, "ok", _OK_DETAIL[pid], list(_EVIDENCE[pid]))
        _run_terminal(
            b,
            "ok",
            "已启动（降级）：provider opt-in + HSG 禁用",
            degraded=True,
            reasons=["provider_absent_by_opt_in", "hsg_disabled"],
        )
        return b.events

    if scenario == "gap":
        _full_ok(b)
        # Drop one middle event to create a seq gap (do NOT renumber).
        drop = next(i for i, e in enumerate(b.events) if e["phase_id"] == "vite" and e["status"] == "ok")
        return [e for i, e in enumerate(b.events) if i != drop]

    if scenario == "fake_phase":
        _full_ok(b)
        fake = {
            "schema": "eureka-bringup-event/v0.1",
            "run_id": RUN_ID,
            "seq": 0,
            "ts": "2026-12-02T00:00:00.000+08:00",
            "elapsed_ms": 1,
            "phase_id": "mystery_phase",
            "status": "ok",
            "detail": "伪造阶段：不在 phase_order 中",
            "evidence_ref": ["mock:forged"],
            "error_code": None,
            "terminal": False,
            "attempt": 1,
        }
        # Insert before the run terminal, then renumber so seq stays contiguous:
        # the defect is the undeclared phase, not a gap.
        out = list(b.events)
        run_idx = next(i for i, e in enumerate(out) if e["phase_id"] == phases.RUN_PHASE and e["terminal"])
        out.insert(run_idx, fake)
        return renumber(out)

    if scenario == "no_renderer":
        _full_ok(b)
        out = [e for e in b.events if e["phase_id"] != "renderer_interactive"]
        return renumber(out)

    if scenario == "dead_port":
        _full_ok(b)
        for ev in b.events:
            if ev["phase_id"] == "kernel" and ev["status"] == "ok":
                ev["detail"] = "prokaryon 核已就绪 port=65534 pid=40002 owned=false reused=true"
                ev["evidence_ref"] = ["state.kernel.status=ready", "GET http://127.0.0.1:65534/healthz -> 200"]
        return b.events

    if scenario == "degraded_disguised":
        _full_ok(b)
        # HSG silently marked skip+degraded, but run says ok/not-degraded.
        for ev in b.events:
            if ev["phase_id"] == "hsg" and ev["status"] == "ok":
                ev["status"] = "skip"
                ev["detail"] = "HSG 启动失败（降级）"
                ev["error_code"] = "hsg_unavailable"
                ev["degraded"] = True
                ev["degraded_reasons"] = ["hsg_unavailable"]
                ev["terminal"] = False
        # run terminal remains ok/degraded=False (the disguise).
        return b.events

    if scenario == "silent_fail":
        _run_started(b)
        for pid in phases.PHASE_ORDER:
            b.add(pid, "started", _START_DETAIL[pid], ["mock:pending"])
            if pid == "dev_spawn":
                b.add(
                    pid,
                    "fail",
                    "dev 进程启动期退出 exit=1（但 run 仍谎报 ok）",
                    ["state.error=dev_bringup"],
                    error_code="dev_bringup",
                    fatal=True,
                )
            else:
                b.add(pid, "ok", _OK_DETAIL[pid], list(_EVIDENCE[pid]))
        _run_terminal(b, "ok", "启动完成（伪造：掩盖 dev 致命失败）", degraded=False)
        return b.events

    raise ValueError(f"unknown mock scenario: {scenario!r}")


def is_mock_events(events: list[dict[str, Any]]) -> bool:
    """Detect a MOCK stream from the run-started event (producer_kind/detail)."""
    for ev in events:
        if ev.get("phase_id") == phases.RUN_PHASE and ev.get("status") == "started":
            run = ev.get("run") or {}
            if run.get("producer_kind") == "mock":
                return True
            return str(ev.get("detail", "")).startswith("[MOCK]")
    return False


SCENARIOS = (    "ok",
    "fail",
    "degraded",
    "gap",
    "fake_phase",
    "no_renderer",
    "dead_port",
    "degraded_disguised",
    "silent_fail",
)


def write_jsonl(events: list[dict[str, Any]], path: str) -> None:
    import json
    from pathlib import Path

    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8", newline="\n") as fh:
        for ev in events:
            fh.write(json.dumps(ev, ensure_ascii=False) + "\n")
