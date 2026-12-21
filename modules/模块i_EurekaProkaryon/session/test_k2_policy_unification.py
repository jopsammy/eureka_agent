# -*- coding: utf-8 -*-
"""K2 红先证：执行器策略统一（module17 policy）/ 读面只观察 / 阈值单源 / 父接口。

判据（对应 anyaforger-full-wiring K2 brief）：
1. reclaim / V1 / V2 / V3 / lease 判死处置经 module17 `provider.decide`：
   - 无独立死亡证据的 lease 过期 → policy `fence`：不写终态、不接管、不 halt；仅 fenced/unknown；
   - 仅独立死亡证据 → policy `reclaim`：可接管并写 interrupted(resumable=true) + 入队；
   - V1/V2 → policy `mark_interrupted(resumable=true)` → interrupted(resumable=true) + 入队；
   - V3 → policy `proposed_terminal_lifecycle=failed` → failed(TX_UNAVAILABLE)，不入队。
2. P3 自动续跑：`enqueue_resume` 幂等、可续中断（reclaim / V1）自动续跑不重复/不丢失。
3. 读面只观察：`list_sessions` / `list_sessions_start` 默认不 reclaim；显式 EUREKA_RECLAIM_ON_READ
   或显式维护入口才回收。
4. 阈值单源：`config.py` / `execution.py` 默认阈值来自 module17 `get_thresholds()` /
   `threshold_version()`；env 覆盖可观测（threshold_source）。
5. 矛盾修复：stale 自愈 docstring 与实际行为一致；defer/reclaim 口径一致。
6. 父接口：`builtin_tools` task_status 消费 StateEnvelope、await_child_terminal 消费
   await_child_outcome（公开入口 + KernelClientPort 注入）；legacy interrupted null 保真。

时间墙：session/conftest.py（单案 ≤30s / 整轮 ≤120s，代码级）。
"""

from __future__ import annotations

import inspect
import json
import os
import sys
import time
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_REPO_ROOT = os.path.dirname(_MODULES_DIR)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
_M17_DIR = os.path.join(_REPO_ROOT, "modules", "模块17_anyaforger-system")
for _path in (_HERE, _AEP_DIR, _MODULES_DIR, _M17_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import anyaforger_public as pub  # noqa: E402
import builtin_tools  # noqa: E402
import config as config_mod  # noqa: E402
import execution as ex  # noqa: E402
from builtin_tools import dispatch_tool  # noqa: E402
from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from execution import ExecutionService, SessionState  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from ids import new_session_id  # noqa: E402
from model_runner import ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

_LEASE_TTL_MS = 30000
_DEATH_EV = {"independent": True, "reason": "process_exit"}


class _ClockPort(FakeEventPort):
    """FakeEventPort + 可控时钟（lease 过期用 fake clock 推进，不 sleep）。"""

    def __init__(self) -> None:
        super().__init__()
        self._now = int(time.time() * 1000)

    def now_ms(self) -> int:
        return int(self._now)

    def advance(self, delta_ms: int) -> None:
        self._now += int(delta_ms)


class _OkRunner:
    def status(self) -> dict:
        return {"mode": "scripted", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages, *, tools=None, cancel=None):
        return ModelResponse(text="k2-resumed-done", tool_calls=[],
                             usage={"prompt_tokens": 1}, latency_ms=1,
                             http_status=200, model="scripted")


def _make_service(port, *, runner=None, auto_resume=False, env=None, eid="k2"):
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(port, executor_id=eid, pool=pool,
                               lease_ttl_ms=_LEASE_TTL_MS)
    base = {
        "EUREKA_TURN_STEPS": "4",
        "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_INSTANCE_ID": f"k2-{eid}",
    }
    if env:
        base.update(env)
    cfg = ExecConfig.from_env(env=base)
    svc = ExecutionService(port=port, pool=pool, controller=controller,
                           config=cfg, runner=runner, auto_resume=auto_resume)
    return svc, pool, controller


def _create_busy(svc, sid=None, *, with_lease=True):
    sid = sid or new_session_id()
    status, frame = svc.create_session(
        {"agent": "eureka", "model": {"provider": "p", "model_id": "m"},
         "session_id": sid})
    assert status == 201, frame
    sess = svc._sessions[sid]
    with sess.lock:
        sess.state = ex._BUSY
    return sid, sess


def _terminal_rows(port, sid):
    return [r for r in port.events_for(sid) if r.get("type") == "session.terminal"]


def _wait(predicate, timeout=4.0, interval=0.02):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(interval)
    return predicate()


# ===========================================================================
# 1) 判死处置统一经 module17 policy
# ===========================================================================
def test_lease_expired_without_independent_evidence_fences_not_terminal():
    """RED（改前）：lease 过期即 reclaim 写 terminal(interrupted)；GREEN：policy=fence 不终态。"""
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port)
    try:
        sid, sess = _create_busy(svc)
        port.advance(_LEASE_TTL_MS + 1000)
        summary = svc.reclaim_expired_leases(session_ids=[sid])
        assert summary["reclaimed"] == 0, summary
        assert summary.get("fenced") == 1, summary
        outcome = (summary.get("fenced_sessions") or [{}])[0]
        assert outcome.get("policy_action") == "fence", outcome
        assert outcome.get("policy_threshold_version") == pub.DEFAULT_THRESHOLD_VERSION
        assert _terminal_rows(port, sid) == [], "lease_expired 只是 fencing，不得写终态"
        assert sess.state == ex._BUSY, sess.state
        assert sess.lease_fenced is True, "应标 fencing（写权限被挡）"
        assert sess.last_status_reason == ex.LEASE_UNKNOWN_REASON, sess.last_status_reason
        assert not sess.halt.is_set() and not sess.cancel_event.is_set(), "fencing 不得杀回合"
        assert sid not in svc._resume_queued
    finally:
        svc.shutdown()


def test_lease_expired_with_independent_death_evidence_can_reclaim_and_requeue():
    """GREEN：仅独立死亡证据 → module17 decide=reclaim(terminal=true) → 可 reclaim + 入队。"""
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port, runner=_OkRunner(), auto_resume=False)
    try:
        sid, sess = _create_busy(svc)
        port.advance(_LEASE_TTL_MS + 1000)
        summary = svc.reclaim_expired_leases(session_ids=[sid], death_evidence=_DEATH_EV)
        assert summary["reclaimed"] == 1, summary
        outcome = summary["sessions"][0]
        assert outcome.get("policy_action") == "reclaim", outcome
        terminals = _terminal_rows(port, sid)
        assert len(terminals) == 1, terminals
        data = terminals[0]["data"]
        assert data.get("reason") == "interrupted" and data.get("resumable") is True, data
        assert sess.state == ex._TERMINAL and sess.interrupted_resumable is True
        assert sid in svc._resume_queued, "可续中断 reclaim 必须入 P3 队列"
        # 非独立证据（independent=false）不得 reclaim。
        sid2, sess2 = _create_busy(svc)
        port.advance(_LEASE_TTL_MS + 1000)
        summary2 = svc.reclaim_expired_leases(
            session_ids=[sid2],
            death_evidence={"independent": False, "reason": "lease_expired"})
        assert summary2["reclaimed"] == 0 and _terminal_rows(port, sid2) == [], summary2
        assert sess2.state == ex._BUSY and sess2.lease_fenced is True
    finally:
        svc.shutdown()


def test_safety_valve_v1_uses_module17_policy_and_writes_resumable_interrupted():
    """GREEN：V1 无进展经 module17 decide=mark_interrupted(resumable=true) → interrupted(可续)。"""
    port = _ClockPort()
    svc, _pool, _controller = _make_service(
        port, runner=_OkRunner(), auto_resume=False,
        env={"EUREKA_SAFETY_PROGRESS_TIMEOUT_S": "0.5",
             "EUREKA_SAFETY_RUN_WALL_CLOCK_S": "0",
             "EUREKA_SAFETY_RSS_LIMIT_MB": "0",
             "EUREKA_SAFETY_AVAIL_FLOOR_MB": "0",
             "EUREKA_SAFETY_CHECK_INTERVAL_S": "0.05"})
    try:
        sid, sess = _create_busy(svc)
        msg = "msg-v1"
        with sess.lock:
            sess.active_message_id = msg
            sess.turn_started_mono = time.monotonic() - 1.0
            sess.last_progress_mono = time.monotonic() - 1.0
        stop = svc._start_safety_watchdog(sess, msg)
        try:
            assert _wait(lambda: sess.cancel_event.is_set()), "V1 未触发"
        finally:
            if stop is not None:
                stop.set()
        decision = sess.safety_policy
        assert isinstance(decision, dict), decision
        assert decision.get("action") == "mark_interrupted", decision
        assert decision.get("terminal") is True and decision.get("resumable") is True, decision
        assert decision.get("threshold_version") == pub.DEFAULT_THRESHOLD_VERSION, decision
        assert sess.safety_valve == ex.SAFETY_VALVE_NO_PROGRESS
        svc._ensure_turn_terminal(sess, msg)
        terminals = _terminal_rows(port, sid)
        assert len(terminals) == 1, terminals
        data = terminals[0]["data"]
        assert data.get("reason") == "interrupted" and data.get("resumable") is True, data
        assert data.get("error_code") is None, data
        assert sid in svc._resume_queued, "V1 可续中断应入 P3 队列"
    finally:
        svc.shutdown()


def test_safety_valve_v2_uses_module17_policy_and_writes_resumable_interrupted():
    """GREEN：V2 墙钟经 module17 decide=mark_interrupted(resumable=true) → interrupted(可续)。"""
    port = _ClockPort()
    svc, _pool, _controller = _make_service(
        port, runner=_OkRunner(), auto_resume=False,
        env={"EUREKA_SAFETY_PROGRESS_TIMEOUT_S": "0",
             "EUREKA_SAFETY_RUN_WALL_CLOCK_S": "0.5",
             "EUREKA_SAFETY_RSS_LIMIT_MB": "0",
             "EUREKA_SAFETY_AVAIL_FLOOR_MB": "0",
             "EUREKA_SAFETY_CHECK_INTERVAL_S": "0.05"})
    try:
        sid, sess = _create_busy(svc)
        msg = "msg-v2"
        with sess.lock:
            sess.active_message_id = msg
            sess.turn_started_mono = time.monotonic() - 1.0
            sess.last_progress_mono = time.monotonic()
        stop = svc._start_safety_watchdog(sess, msg)
        try:
            assert _wait(lambda: sess.cancel_event.is_set()), "V2 未触发"
        finally:
            if stop is not None:
                stop.set()
        decision = sess.safety_policy
        assert isinstance(decision, dict) and decision.get("action") == "mark_interrupted", decision
        assert decision.get("resumable") is True, decision
        assert sess.safety_valve == ex.SAFETY_VALVE_WALL_CLOCK
        svc._ensure_turn_terminal(sess, msg)
        terminals = _terminal_rows(port, sid)
        assert len(terminals) == 1, terminals
        data = terminals[0]["data"]
        assert data.get("reason") == "interrupted" and data.get("resumable") is True, data
        assert sid in svc._resume_queued
        assert svc.enqueue_resume(sid) is False
        out = svc.drain_resume_queue(max_items=1)
        assert out["drained"] == 1, out
        worker = sess.worker
        if worker is not None:
            worker.join(timeout=5.0)
        final = svc.state(sid)
        assert final["terminal_reason"] == "completed", final
        assert len(_terminal_rows(port, sid)) == 2
    finally:
        svc.shutdown()


def test_safety_valve_v3_uses_module17_policy_proposed_failed(monkeypatch):
    """GREEN：V3 资源阀按 policy 输出（proposed_terminal_lifecycle=failed）→ failed(TX_UNAVAILABLE)。"""
    port = _ClockPort()
    svc, _pool, _controller = _make_service(
        port, runner=_OkRunner(), auto_resume=False,
        env={"EUREKA_SAFETY_PROGRESS_TIMEOUT_S": "0",
             "EUREKA_SAFETY_RUN_WALL_CLOCK_S": "0",
             "EUREKA_SAFETY_RSS_LIMIT_MB": "1",
             "EUREKA_SAFETY_AVAIL_FLOOR_MB": "0",
             "EUREKA_SAFETY_CHECK_INTERVAL_S": "0.05"})
    monkeypatch.setattr(ex, "_read_resource_usage", lambda: (5000.0, 999999.0))
    try:
        sid, sess = _create_busy(svc)
        msg = "msg-v3"
        with sess.lock:
            sess.active_message_id = msg
            sess.turn_started_mono = time.monotonic()
            sess.last_progress_mono = time.monotonic()
        stop = svc._start_safety_watchdog(sess, msg)
        try:
            assert _wait(lambda: sess.cancel_event.is_set()), "V3 未触发"
        finally:
            if stop is not None:
                stop.set()
        decision = sess.safety_policy
        assert isinstance(decision, dict), decision
        assert decision.get("action") == "mark_interrupted", decision
        assert (decision.get("evidence") or {}).get("proposed_terminal_lifecycle") == "failed", decision
        assert sess.safety_valve == ex.SAFETY_VALVE_RESOURCE
        svc._ensure_turn_terminal(sess, msg)
        terminals = _terminal_rows(port, sid)
        assert len(terminals) == 1, terminals
        data = terminals[0]["data"]
        assert data.get("reason") == "failed", data
        assert data.get("error_code") == ex.SAFETY_ERROR_CODE_RESOURCE, data
        assert sid not in svc._resume_queued, "V3 资源阀不续跑"
    finally:
        svc.shutdown()


# ===========================================================================
# 2) P3 enqueue_resume 自动续跑（幂等 / 不重复 / 不丢失）
# ===========================================================================
def test_p3_enqueue_resume_for_v1_interrupted_auto_resumes_once():
    port = _ClockPort()
    svc, _pool, _controller = _make_service(
        port, runner=_OkRunner(), auto_resume=False,
        env={"EUREKA_SAFETY_PROGRESS_TIMEOUT_S": "0.5",
             "EUREKA_SAFETY_RUN_WALL_CLOCK_S": "0",
             "EUREKA_SAFETY_RSS_LIMIT_MB": "0",
             "EUREKA_SAFETY_AVAIL_FLOOR_MB": "0",
             "EUREKA_SAFETY_CHECK_INTERVAL_S": "0.05"})
    try:
        sid, sess = _create_busy(svc)
        msg = "msg-p3"
        with sess.lock:
            sess.active_message_id = msg
            sess.turn_started_mono = time.monotonic() - 1.0
            sess.last_progress_mono = time.monotonic() - 1.0
        stop = svc._start_safety_watchdog(sess, msg)
        try:
            assert _wait(lambda: sess.cancel_event.is_set()), "V1 未触发"
        finally:
            if stop is not None:
                stop.set()
        svc._ensure_turn_terminal(sess, msg)
        assert sid in svc._resume_queued
        assert svc.enqueue_resume(sid) is False, "重复 enqueue 必须幂等拒绝"
        out = svc.drain_resume_queue(max_items=1)
        assert out["drained"] == 1, out
        assert out["started"][0]["session_id"] == sid
        worker = sess.worker
        if worker is not None:
            worker.join(timeout=5.0)
        final = svc.state(sid)
        assert final["terminal_reason"] == "completed", final
        assert len([r for r in port.events_for(sid)
                    if r.get("type") == "session.created"]) == 1
        assert len([r for r in port.events_for(sid)
                    if r.get("type") == "message.user"]) == 1
        assert len(_terminal_rows(port, sid)) == 2, "interrupted + completed 各恰一次"
        again = svc.drain_resume_queue(max_items=1)
        assert again["drained"] == 0 and again["skipped"] == [], again
    finally:
        svc.shutdown()


def test_p3_reclaim_resumable_auto_resumes_and_no_duplicate():
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port, runner=_OkRunner(), auto_resume=False)
    try:
        sid, sess = _create_busy(svc)
        port.advance(_LEASE_TTL_MS + 1000)
        summary = svc.reclaim_expired_leases(session_ids=[sid], death_evidence=_DEATH_EV)
        assert summary["reclaimed"] == 1, summary
        assert sid in svc._resume_queued
        assert svc.enqueue_resume(sid) is False
        out = svc.drain_resume_queue(max_items=1)
        assert out["drained"] == 1, out
        worker = sess.worker
        if worker is not None:
            worker.join(timeout=5.0)
        final = svc.state(sid)
        assert final["terminal_reason"] == "completed", final
        assert len([r for r in port.events_for(sid)
                    if r.get("type") == "message.user"]) == 1
        assert len(_terminal_rows(port, sid)) == 2
    finally:
        svc.shutdown()


# ===========================================================================
# 3) 读面只观察（默认不 reclaim）
# ===========================================================================
def test_list_sessions_default_has_no_reclaim_side_effects_and_toggle_enables_scan():
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port)
    try:
        sid, sess = _create_busy(svc)
        port.advance(_LEASE_TTL_MS + 1000)
        page = svc.list_sessions(None, 50, None)
        row = next(r for r in page["sessions"] if r["session_id"] == sid)
        assert row["state"] == ex._BUSY, row
        assert _terminal_rows(port, sid) == [], "默认列表读不得产生终态"
        assert sid not in svc._resume_queued, "默认列表读不得产生队列副作用"
        assert sess.lease_fenced is False, "默认列表读不得触发 fencing/回收扫描"
        inc = svc.list_sessions_start(None, 50, None, 0)
        assert any(r["session_id"] == sid and r["state"] == ex._BUSY
                   for r in inc["sessions"])
        assert _terminal_rows(port, sid) == []
        assert sess.lease_fenced is False
        # 显式 no_reclaim 路径在所有开关下都不回收。
        svc._reclaim_on_read = True
        svc.list_sessions_no_reclaim(None, 50, None)
        assert sess.lease_fenced is False and _terminal_rows(port, sid) == []
        # 显式 EUREKA_RECLAIM_ON_READ 语义（self._reclaim_on_read=True）→ 触发扫描（policy fence）。
        svc.list_sessions(None, 50, None)
        assert sess.lease_fenced is True, "显式开关应触发 reclaim 扫描"
        assert _terminal_rows(port, sid) == [], "无独立死亡证据仍不写终态"
        # 显式维护入口 + 独立死亡证据 → 回收可续中断。
        summary = svc.reclaim_expired_leases(session_ids=[sid], death_evidence=_DEATH_EV)
        assert summary["reclaimed"] == 1
        assert _terminal_rows(port, sid)[0]["data"]["resumable"] is True
    finally:
        svc.shutdown()


def test_reclaim_on_read_env_toggle_is_observable(monkeypatch):
    monkeypatch.setenv("EUREKA_RECLAIM_ON_READ", "1")
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port)
    try:
        assert svc._reclaim_on_read is True
        sid, sess = _create_busy(svc)
        port.advance(_LEASE_TTL_MS + 1000)
        svc.list_sessions(None, 50, None)
        assert sess.lease_fenced is True
        assert _terminal_rows(port, sid) == []
    finally:
        svc.shutdown()


# ===========================================================================
# 4) 阈值单源
# ===========================================================================
def test_thresholds_single_source_from_module17_and_env_override_observable():
    ths = pub.get_thresholds()
    assert config_mod.THRESHOLD_VERSION == pub.DEFAULT_THRESHOLD_VERSION == ths["threshold_version"]
    cfg = ExecConfig()
    assert cfg.lease_ttl_ms == ths["lease_ttl_ms"]
    assert cfg.lease_defer_max_s == ths["lease_defer_max_s"]
    assert cfg.safety_progress_timeout_s == ths["safety_progress_timeout_s"]
    assert cfg.safety_run_wall_clock_s == ths["safety_run_wall_clock_s"]
    assert cfg.safety_rss_limit_mb == ths["safety_rss_limit_mb"]
    assert cfg.safety_avail_floor_mb == ths["safety_avail_floor_mb"]
    assert cfg.safety_check_interval_s == ths["safety_check_interval_s"]
    assert cfg.threshold_version == pub.DEFAULT_THRESHOLD_VERSION
    assert cfg.threshold_source == f"module17:{pub.DEFAULT_THRESHOLD_VERSION}"
    assert ex.DEFAULT_LEASE_DEFER_MAX_S == ths["lease_defer_max_s"]
    overridden = ExecConfig.from_env(env={
        "EUREKA_SAFETY_PROGRESS_TIMEOUT_S": "123",
        "EUREKA_SAFETY_CHECK_INTERVAL_S": "2.5",
    })
    assert overridden.safety_progress_timeout_s == 123.0
    assert overridden.safety_check_interval_s == 2.5
    assert overridden.threshold_version == pub.DEFAULT_THRESHOLD_VERSION
    assert overridden.threshold_source.startswith(f"module17:{pub.DEFAULT_THRESHOLD_VERSION}")
    assert "env_override" in overridden.threshold_source
    assert "EUREKA_SAFETY_PROGRESS_TIMEOUT_S" in overridden.threshold_source


# ===========================================================================
# 5) 矛盾修复（注释/文档与真实行为一致）
# ===========================================================================
def test_policy_decide_no_terminal_for_unknown_slow_without_independent_evidence():
    """未知/慢/覆盖不全/无独立证据时 module17 decide 永不给 terminal=true。"""
    sess = SessionState(
        session_id="ses_policy", agent="eureka",
        model={"provider": "p", "model_id": "m"}, metadata={},
        created_at_ms=0, state=ex._BUSY, liveness_state=ex.LIVENESS_ACTIVE,
        fencing_token=1,
    )
    frame = sess.frame()
    cases = [
        {"progress_age_ms": 999999, "observer_health": "unknown",
         "coverage_status": "complete"},
        {"progress_age_ms": 999999, "observer_health": "healthy",
         "coverage_status": "partial"},
        {"progress_age_ms": 1000, "observer_health": "healthy",
         "coverage_status": "complete", "lease_expired": True},
        {"progress_age_ms": 1000, "observer_health": "healthy",
         "coverage_status": "complete",
         "death_evidence": {"independent": False, "reason": "lease_expired"}},
    ]
    for evidence in cases:
        decision = ex._anyaforger_decide_frame(frame, evidence=evidence, now_ms=1)
        assert decision.get("terminal") is False, (evidence, decision)
        assert decision.get("action") in (
            "escalate", "wait", "observe", "fence", "no_op"), (evidence, decision)
def test_docstrings_realigned_with_lease_policy_behavior():
    hb_doc = inspect.getdoc(ExecutionService._start_lease_heartbeat) or ""
    assert "不 re-acquire 自愈" not in hb_doc, "stale 自愈矛盾注释必须清除"
    assert "EUREKA_FENCING_STALE" in hb_doc
    assert ("re-acquire" in hb_doc or "重取" in hb_doc), "应说明 stale 重取所有权"
    assert ("顺延" in hb_doc or "defer" in hb_doc.lower())
    defer_doc = inspect.getdoc(ExecutionService._renew_defer) or ""
    assert "lease_unknown" in defer_doc
    assert "独立死亡证据" in defer_doc
    reclaim_doc = inspect.getdoc(ExecutionService.reclaim_expired_leases) or ""
    assert "fence" in reclaim_doc.lower()
    assert "独立死亡证据" in reclaim_doc
    list_doc = inspect.getdoc(ExecutionService.list_sessions) or ""
    assert "只观察" in list_doc or "默认" in list_doc


# ===========================================================================
# 6) 父接口：module17 StateEnvelope / await_child_outcome + legacy null 保真
# ===========================================================================
class _FrameService:
    def __init__(self, frame):
        self._frame = frame

    def state(self, session_id):
        return dict(self._frame)


def _task_status_call(frame):
    parent = SimpleNamespace(session_id="ses_parent")
    return dispatch_tool("task_status", json.dumps({"task_id": "ses_child"}),
                         context={"service": _FrameService(frame), "session": parent})


def test_task_frame_terminal_resumable_explicit_null_not_compressed():
    assert builtin_tools._task_frame_terminal_resumable(
        {"lifecycle": "interrupted", "terminal_resumable": None, "resumable": False}) is None
    assert builtin_tools._task_frame_terminal_resumable(
        {"lifecycle": "interrupted", "terminal_resumable": True, "resumable": False}) is True
    assert builtin_tools._task_frame_terminal_resumable(
        {"lifecycle": "interrupted", "terminal_resumable": False, "resumable": True}) is False
    # 键缺失时兼容旧别名 fallback。
    assert builtin_tools._task_frame_terminal_resumable(
        {"lifecycle": "interrupted", "resumable": True}) is True


def test_task_status_consumes_module17_envelope_and_preserves_legacy_null():
    sess = SessionState(
        session_id="ses_child", agent="eureka",
        model={"provider": "p", "model_id": "m"}, metadata={},
        created_at_ms=0, state=ex._TERMINAL, terminal_reason="interrupted",
        interrupted_resumable=None, parent_id="ses_parent",
        liveness_state=ex.LIVENESS_ACTIVE, fencing_token=2,
    )
    frame = sess.frame()
    assert frame.get("lifecycle") == "interrupted"
    assert "terminal_resumable" in frame and frame["terminal_resumable"] is None
    envelope = pub.build_envelope(frame)
    res = _task_status_call(frame)
    assert res["ok"] is True, res
    content = res["content"]
    assert content["lifecycle"] == envelope["lifecycle"]
    assert content["liveness"] == envelope["liveness"]
    assert content["suspend_kind"] == envelope["suspend_kind"]
    assert content["transport"] == envelope["transport"]
    assert content["terminal_resumable"] is None, "legacy null 保真（不得压成 false）"
    assert content["resumable"] is None, "可续信号与 canonical 三态一致"
    assert builtin_tools._module17_state_envelope(_FrameService(frame), "ses_child", frame) is not None


def test_await_child_terminal_consumes_module17_await_child_outcome(monkeypatch):
    """生产调用点：await_child_terminal 经注入 KernelClientPort 调用 module17 await_child_outcome。"""
    real_pub = builtin_tools._load_anyaforger_public()
    calls = {"await_child_outcome": 0, "create_provider": 0, "kernel_client": None}

    class _SpyPub:
        def __getattr__(self, name):
            return getattr(real_pub, name)

        def create_provider(self, cfg):
            calls["create_provider"] += 1
            calls["kernel_client"] = cfg.get("kernel_client")
            return real_pub.create_provider(cfg)

        def await_child_outcome(self, provider, session_id, timeout_ms):
            calls["await_child_outcome"] += 1
            assert timeout_ms == 0
            return real_pub.await_child_outcome(provider, session_id, timeout_ms)

    monkeypatch.setattr(builtin_tools, "_load_anyaforger_public", lambda: _SpyPub())
    frame = {
        "session_id": "ses_done_child", "state": "terminal",
        "terminal_reason": "completed", "seq": 3,
        "lifecycle": "completed", "liveness": None, "suspend_kind": None,
        "terminal_resumable": None,
    }

    class _Svc:
        def state(self, sid):
            return dict(frame)

        def messages(self, **kw):
            return {"messages": [{"role": "assistant", "parts": [
                {"type": "text", "data": {"text": "child-done"}}]}]}

    result = builtin_tools.await_child_terminal(
        _Svc(), "ses_done_child", halt=None, name="task",
        subagent_type="general", timeout_s=1.0)
    assert result["ok"] is True, result
    assert result["content"]["text"] == "child-done"
    assert calls["await_child_outcome"] >= 1, "必须经 module17 await_child_outcome 消费"
    assert calls["create_provider"] >= 1
    port = calls["kernel_client"]
    assert port is not None
    assert callable(getattr(port, "fetch_child_frame", None))
    assert callable(getattr(port, "fetch_session_state", None))


def test_await_child_terminal_legacy_null_interrupted_does_not_auto_resume():
    """legacy interrupted(null) 不臆测可续：不得自动续跑同一 child。"""
    frame = {
        "session_id": "ses_child_null", "state": "terminal",
        "terminal_reason": "interrupted", "terminal_resumable": None,
        "resumable": False, "lifecycle": "interrupted",
        "liveness": None, "suspend_kind": None, "seq": 9,
    }

    class _Svc:
        def __init__(self):
            self.prompted = 0

        def state(self, sid):
            return dict(frame)

        def prompt(self, sid, body):
            self.prompted += 1

        def fetch_events(self, **kw):
            return [{"seq": 9, "type": "session.terminal",
                     "data": {"reason": "interrupted"}}]

    svc = _Svc()
    result = builtin_tools.await_child_terminal(
        svc, "ses_child_null", halt=None, name="task",
        subagent_type="general", timeout_s=1.0)
    assert result["ok"] is False, result
    assert svc.prompted == 0, "legacy null 不得被当作 resumable=true 自动续跑"


def test_production_call_points_source_assertions():
    ex_src = inspect.getsource(ex)
    bt_src = inspect.getsource(builtin_tools)
    assert "provider.decide(" in ex_src or ".decide(envelope=" in ex_src
    assert "import state_envelope" not in ex_src
    assert "from state_envelope" not in ex_src
    assert "anyaforger_public" in ex_src
    assert "await_child_outcome" in bt_src
    assert "get_child_state" in bt_src
    assert "_ServiceKernelClientPort" in bt_src
    assert "import state_envelope" not in bt_src
    assert "from state_envelope" not in bt_src
