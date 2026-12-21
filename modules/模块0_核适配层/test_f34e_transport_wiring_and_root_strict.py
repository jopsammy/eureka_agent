# -*- coding: utf-8 -*-
"""f34e 传输观测接线、rootStrict 到期终止语义、GAP-06 重启 warm-up 快速路径（2026-12-15）。

红先证（先写测试跑 RED，再改实现跑 GREEN）：
1. 未接线（transportHealth 空）→ 不再无限 silent suppress：transportWired:false +
   escalation 结构化信号，且重复日志有界（60s 一次 + 计数）。
2. 二轮收紧（独立复核 V1 GAP-F1）：默认（不传开关/False）connected + rootStrict
   到期 → 不终止、升级（EC-6/L2）、状态标记等待人类裁决/人工处理；仅 opt-in（True）
   才进入终止决策。超时 / HTTP 500 / 拒绝+对端存活 → 不杀（保留 P3 / G-1 A）。
3. 接线 disconnected_suspected → 保持抑制 + 升级；disconnected_confirmed 仍按
   独立死亡证据允许终止（既有契约不弱化）。
4. guard 重启 + inventory 完整 + stream ready + treeSilence 已超 rootStrict →
   不重复等 15min warm-up；stream 未 ready / inventory 降级仍等待。

不触碰真实 test_reports / 真实核 / 活栈；所有路径落 tmp_path。
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import comm_health  # noqa: E402
import f34_eureka_guard as e_guard  # noqa: E402
import f34_hang_guard as guard_mod  # noqa: E402
import test_f34_eureka_guard as h  # noqa: E402
from test_f34_eureka_guard import fake_bridge, fake_kernel  # noqa: F401,E402


class FakeClock:
    def __init__(self, start_ms: int = 1_000_000) -> None:
        self.t = int(start_ms)

    def now_ms(self) -> int:
        return self.t

    def sleep(self, seconds: float) -> None:
        self.t += int(max(0.0, float(seconds)) * 1000)

    def advance(self, ms: int) -> None:
        self.t += int(ms)


class _BareClient:
    """最小核面替身（仅逻辑/直调 terminate_session 用，不触网）。"""

    def __init__(self) -> None:
        self.sessions_rows = []
        self.status_map = {}
        self.permissions = []
        self.questions = []
        self._inventory_truncated = False
        self.terminate_calls = []

    def list_sessions(self):
        return list(self.sessions_rows)

    def status(self):
        return dict(self.status_map)

    def pending_permissions(self):
        return list(self.permissions)

    def pending_questions(self):
        return list(self.questions)

    def children(self, session_id):
        return []

    def messages(self, session_id):
        return []

    def terminate(self, session_id, silence_ms):
        self.terminate_calls.append((session_id, silence_ms))
        return {
            "sessionId": session_id,
            "mode": "subtree",
            "accepted": True,
            "requestedAt": 1,
            "cancelReason": {
                "reason": "hung",
                "sessionId": session_id,
                "silenceMs": silence_ms,
                "source": "arbiter",
                "owner": {"projectId": "proj", "agent": "eureka", "treeRootId": session_id},
            },
        }


def _minimal_config(tmp_path, **overrides):
    values = dict(
        lease_path=str(tmp_path / "kernel_instance.json"),
        events_path=str(tmp_path / "events.jsonl"),
        heartbeat_path=str(tmp_path / "heartbeat.json"),
        pidfile_path=str(tmp_path / "guard.pid"),
        log_path=str(tmp_path / "guard.log"),
        window_ms=400,
        tick_ms=100,
        grace_ms=100,
        confirm_ms=200,
        stale_factor=10,
        stream_mode=False,
        require_stream=False,
        scope_directory=None,
        long_active_alert_ms=10_000_000,
        long_active_alert_repeat_ms=10_000_000,
        verify_parent_notification=False,
        main_action_enabled=False,
        session_mapping_enabled=False,
        repacing_enabled=False,
        transport_terminate_retired=True,
    )
    values.update(overrides)
    return e_guard.EurekaConfig(**values)


def _minimal_guard(tmp_path, clock=None, client=None, **overrides):
    clock = clock or FakeClock()
    cfg = _minimal_config(tmp_path, **overrides)
    client = client or _BareClient()
    guard = e_guard.EurekaHangGuard(
        cfg,
        clock=clock,
        client_factory=lambda base: client,
        rss_probe=lambda: 100,
        avail_probe=lambda: 20_000,
    )
    guard._client = client
    return guard, clock, client


def _root_decision(session_id="ses_root", *, strict_ms=1200, tree_silence_ms=5000):
    return guard_mod.Decision(
        kind="terminate",
        target=session_id,
        reason="deepest eligible silent subtree",
        silence_ms=tree_silence_ms,
        tree_silence_ms=tree_silence_ms,
        details={
            "rootId": session_id,
            "rootStrictMs": strict_ms,
            "rootStrictMet": True,
        },
    )


def _entry(session_id="ses_root", *, root=True, now=1_000_000):
    return guard_mod.SessionEntry(
        session_id=session_id,
        parent_id=None if root else "ses_parent",
        busy=True,
        seeded_at_ms=now,
        last_activity_ms=now,
        window_ms=400,
        window_source="test-default",
        window_resolved=True,
        agent="eureka",
        project_id="proj",
    )


def _read_events(path):
    p = Path(path)
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            out.append(json.loads(line))
    return out


@pytest.fixture(autouse=True)
def _reset_comm_health():
    comm_health.reset()
    yield
    comm_health.reset()


# ---------------------------------------------------------------------------
# 1) 未接线（空 transportHealth）→ 显式 transportWired:false + 升级 + 日志有界
# ---------------------------------------------------------------------------


def test_unwired_empty_transport_not_silent_and_logs_bounded(tmp_path):
    guard, clock, client = _minimal_guard(tmp_path)
    entry = _entry(now=clock.now_ms())
    decision = _root_decision()

    results = []
    for _ in range(20):
        results.append(guard.terminate_session(entry, decision, clock.now_ms()))
        clock.advance(5_000)

    assert all(r["attempted"] is False and r["terminateInvoked"] is False for r in results)
    assert client.terminate_calls == []
    assert guard.stats["transport_terminate_suppressed"] == 20

    events = _read_events(guard.config.events_path)
    observes = [e for e in events if e.get("kind") == e_guard.TRANSPORT_OBSERVE_KIND]
    escalations = [e for e in events if e.get("kind") == e_guard.TRANSPORT_ESCALATE_KIND]
    assert len(observes) >= 1
    assert all(e.get("transportWired") is False for e in observes)
    assert all(e.get("transportHealth") == {} for e in observes)
    assert len(escalations) >= 1
    esc = escalations[0]
    assert esc.get("protocol") == "EC-6"
    assert esc.get("level") == "L2"
    assert esc.get("transportWired") is False
    assert esc.get("suppressedCount") >= 1

    log_lines = Path(guard.config.log_path).read_text(encoding="utf-8").splitlines()
    observe_lines = [l for l in log_lines if "[OBSERVE]" in l]
    escalate_lines = [l for l in log_lines if "[ESCALATE]" in l]
    assert len(observe_lines) <= 2, "60s 节流：100s 内 OBSERVE 日志应有界"
    assert len(escalate_lines) <= 1, "5min 升级：100s 内只应升级一次"
    assert len(log_lines) <= 4

    # 状态字段：heartbeat 显式 transportWired/transportHealth
    guard._write_heartbeat(clock.now_ms(), "abnormal")
    hb = json.loads(Path(guard.config.heartbeat_path).read_text(encoding="utf-8"))
    assert hb.get("transportWired") is False
    assert hb.get("transportHealth") == {}


def test_wire_failure_emits_explicit_false_and_single_warn(tmp_path, monkeypatch):
    guard, clock, _ = _minimal_guard(tmp_path)

    def _boom(*args, **kwargs):
        raise RuntimeError("wire boom")

    monkeypatch.setattr(comm_health, "wire_samplers", _boom)
    assert guard.wire_kernel_transport() is False
    assert guard._transport_wired is False
    # 二次调用不重复 WARN / 事件
    assert guard.wire_kernel_transport() is False
    log_lines = Path(guard.config.log_path).read_text(encoding="utf-8").splitlines()
    warns = [l for l in log_lines if "[WARN]" in l]
    assert len(warns) == 1
    events = _read_events(guard.config.events_path)
    failed = [e for e in events if e.get("kind") == "transport_wire_failed"]
    assert len(failed) == 1
    assert failed[0].get("transportWired") is False


# ---------------------------------------------------------------------------
# 2) 接线 connected + rootStrict 到期 → 终止决策发生
# ---------------------------------------------------------------------------


def test_default_connected_root_strict_expiry_suppresses_awaiting_human(
    fake_kernel, fake_bridge, tmp_path
):
    """默认（不传开关 = False）：connected + rootStrict 到期不终止，升级并等待人类。"""
    assert e_guard.EurekaConfig().transport_root_strict_connected_terminate is False
    fake_kernel.add_session("ses_root")
    guard = h.make_guard(
        fake_kernel,
        fake_bridge,
        tmp_path,
        transport_terminate_retired=True,
        death_evidence_provider=None,
        window_ms=200,
        root_strict_windows=3,
        tick_ms=100,
        stream_mode=True,
        require_stream=False,
        repacing_enabled=False,
        main_action_enabled=False,
        session_mapping_enabled=False,
        scope_directory=None,
    )
    try:
        assert guard.config.transport_root_strict_connected_terminate is False
        assert guard.wire_kernel_transport() is True
        guard.tick()
        view = comm_health.transport_health_view(now_ms=guard.now())
        assert view.get("f34_to_kernel") == "normal"

        now = guard.now()
        entry = guard.registry["ses_root"]
        entry.seeded_at_ms = now - 10_000
        entry.last_activity_ms = now - 10_000
        entry.window_resolved = True
        decision = guard.tick()

        assert h.terminate_ids(fake_kernel) == [], "默认不得因 connected+rootStrict 终止根"
        assert decision.kind == "abnormal_transport_observe"
        assert decision.details.get("awaitingHumanDecision") is True
        assert (
            decision.details.get("humanDecisionState")
            == e_guard.TRANSPORT_HUMAN_WAIT_STATE
        )
        assert guard.stats.get("transport_root_strict_allowed", 0) == 0
        assert guard.stats["transport_terminate_suppressed"] >= 1

        events = _read_events(guard.config.events_path)
        assert not [e for e in events if e.get("kind") == e_guard.TRANSPORT_GATE_KIND]
        observes = [
            e for e in events if e.get("kind") == e_guard.TRANSPORT_OBSERVE_KIND
        ]
        assert observes
        last_obs = observes[-1]
        assert last_obs.get("transportState") == "connected"
        assert last_obs.get("reason") == "root_strict_connected_terminate_retired"
        assert last_obs.get("awaitingHumanDecision") is True
        assert (
            last_obs.get("humanDecisionState")
            == e_guard.TRANSPORT_HUMAN_WAIT_STATE
        )
        escalations = [
            e for e in events if e.get("kind") == e_guard.TRANSPORT_ESCALATE_KIND
        ]
        assert len(escalations) == 1
        esc = escalations[0]
        assert esc.get("protocol") == "EC-6"
        assert esc.get("level") == "L2"
        assert esc.get("signalType") == "transport_suppressed"
        assert esc.get("reason") == "root_strict_connected_terminate_retired"
        assert esc.get("awaitingHumanDecision") is True
        assert esc.get("humanDecisionState") == e_guard.TRANSPORT_HUMAN_WAIT_STATE
        assert esc.get("action") == "escalate_human"

        hb = json.loads(Path(guard.config.heartbeat_path).read_text(encoding="utf-8"))
        assert hb.get("state") == "abnormal"
        assert hb.get("transportWired") is True
        assert hb.get("transportHealth", {}).get("f34_to_kernel") == "normal"
        assert hb.get("awaitingHumanDecision") is True
        assert hb.get("humanDecisionState") == e_guard.TRANSPORT_HUMAN_WAIT_STATE
    finally:
        guard._stop_stream()


def test_wired_connected_root_strict_opt_in_retired_suppresses(
    fake_kernel, fake_bridge, tmp_path
):
    """旧 opt-in（显式 True）已退役：connected + rootStrict 到期仍只升级/等待人类。"""
    fake_kernel.add_session("ses_root")
    guard = h.make_guard(
        fake_kernel,
        fake_bridge,
        tmp_path,
        transport_terminate_retired=True,
        transport_root_strict_connected_terminate=True,
        death_evidence_provider=None,
        window_ms=200,
        root_strict_windows=3,
        tick_ms=100,
        stream_mode=True,
        require_stream=False,
        repacing_enabled=False,
        main_action_enabled=False,
        session_mapping_enabled=False,
        scope_directory=None,
    )
    try:
        assert guard.wire_kernel_transport() is True
        assert guard._transport_wired is True

        guard.tick()
        view = comm_health.transport_health_view(now_ms=guard.now())
        assert view.get("f34_to_kernel") == "normal"  # /healthz 404 → busy_only status 回退成功

        now = guard.now()
        entry = guard.registry["ses_root"]
        entry.seeded_at_ms = now - 10_000
        entry.last_activity_ms = now - 10_000
        entry.window_resolved = True
        guard.tick()

        assert h.terminate_ids(fake_kernel) == [], \
            "旧 opt-in 开关已退役：connected + rootStrict 到期不得 terminate"
        assert guard.stats.get("transport_root_strict_allowed", 0) == 0
        events = _read_events(guard.config.events_path)
        gates = [e for e in events if e.get("kind") == "transport_gate"]
        assert not any(e.get("action") == "allow_root_strict_terminate" for e in gates)
        observes = [e for e in events if e.get("kind") == e_guard.TRANSPORT_OBSERVE_KIND]
        assert observes and observes[-1].get("awaitingHumanDecision") is True
        hb = json.loads(Path(guard.config.heartbeat_path).read_text(encoding="utf-8"))
        assert hb.get("transportWired") is True
        assert hb.get("transportHealth", {}).get("f34_to_kernel") == "normal"
        assert hb.get("terminatePolicy", {}).get("root_strict_connected_terminate") == \
            "refused_retired"
    finally:
        guard._stop_stream()


# ---------------------------------------------------------------------------
# 3) 接线 suspected → 抑制 + 升级；confirmed → 独立死亡证据仍允许终止
# ---------------------------------------------------------------------------


def test_connected_root_strict_rollback_switch_restores_suppress(
    fake_kernel, fake_bridge, tmp_path
):
    guard = h.make_guard(
        fake_kernel,
        fake_bridge,
        tmp_path,
        transport_terminate_retired=True,
        transport_root_strict_connected_terminate=False,
        death_evidence_provider=None,
        window_ms=200,
        root_strict_windows=3,
        stream_mode=False,
        require_stream=False,
        repacing_enabled=False,
        main_action_enabled=False,
        session_mapping_enabled=False,
        scope_directory=None,
    )
    try:
        assert guard.wire_kernel_transport() is True
        comm_health.report_rtt("f34_to_kernel", 10.0, ok=True)
        assert comm_health.transport_health_view().get("f34_to_kernel") == "normal"
        entry = _entry(now=guard.now())
        guard.registry[entry.session_id] = entry
        result = guard.terminate_session(entry, _root_decision(), guard.now())
        assert result["attempted"] is False
        assert result["reason"] == "root_strict_connected_terminate_retired"
        assert result["awaitingHumanDecision"] is True
        assert result["humanDecisionState"] == e_guard.TRANSPORT_HUMAN_WAIT_STATE
        assert result["transportWired"] is True
        assert result["transportState"] == "connected"
        assert guard.stats["transport_terminate_suppressed"] == 1
        events = _read_events(guard.config.events_path)
        escalations = [
            e for e in events if e.get("kind") == e_guard.TRANSPORT_ESCALATE_KIND
        ]
        assert len(escalations) == 1
        assert escalations[0].get("awaitingHumanDecision") is True
        assert (
            escalations[0].get("humanDecisionState")
            == e_guard.TRANSPORT_HUMAN_WAIT_STATE
        )
    finally:
        guard._stop_stream()


class _ProbeClient(_BareClient):
    """采样器替身：`request()` 按给定工厂抛错（超时 / 500 / 连接拒绝）。"""

    def __init__(self, error_factory):
        super().__init__()
        self._error_factory = error_factory
        self.request_calls = []

    def request(self, method, path, *, query=None, timeout=None, retries=None):
        self.request_calls.append((method, path))
        raise self._error_factory()


def test_probe_timeout_and_http_500_never_kill_and_keep_suppress(tmp_path):
    for label, factory in (
        ("timeout", lambda: guard_mod.KernelUnavailable("timed out")),
        ("http500", lambda: guard_mod.KernelHTTPError(500, "/healthz")),
    ):
        comm_health.reset()
        case_dir = tmp_path / label
        case_dir.mkdir()
        client = _ProbeClient(factory)
        guard, clock, _ = _minimal_guard(case_dir, client=client)
        assert guard.wire_kernel_transport() is True
        clock.advance(1000)
        guard._collect_transport_once(clock.now_ms())
        view = comm_health.transport_health_view(now_ms=clock.now_ms())
        assert view.get("f34_to_kernel") != "disconnected_confirmed", label
        assert guard._independent_death_evidence() is None, label

        entry = _entry(now=clock.now_ms())
        guard.registry[entry.session_id] = entry
        result = guard.terminate_session(entry, _root_decision(), clock.now_ms())
        assert result["attempted"] is False, label
        assert result["terminateInvoked"] is False, label
        assert result["deadEvidence"] is None, label
        assert result["awaitingHumanDecision"] is True, label
        assert client.terminate_calls == [], label
        events = _read_events(guard.config.events_path)
        escalations = [
            e for e in events if e.get("kind") == e_guard.TRANSPORT_ESCALATE_KIND
        ]
        assert len(escalations) == 1, label
        assert escalations[0].get("protocol") == "EC-6", label
        assert escalations[0].get("level") == "L2", label
    comm_health.reset()


def test_probe_refusal_with_peer_alive_never_kills(tmp_path):
    comm_health.reset()
    client = _ProbeClient(
        lambda: guard_mod.KernelUnavailable("Connection refused (WinError 10061)")
    )
    guard, clock, _ = _minimal_guard(tmp_path, client=client)
    guard._endpoint = guard_mod.Endpoint(
        base_url="http://127.0.0.1:1",
        source="lease",
        actual_port=1,
        lease={"pid": os.getpid()},
    )
    assert guard.wire_kernel_transport() is True
    for _ in range(4):
        clock.advance(1000)
        guard._collect_transport_once(clock.now_ms())
    view = comm_health.transport_health_view(now_ms=clock.now_ms())
    assert view.get("f34_to_kernel") != "disconnected_confirmed"
    assert guard._independent_death_evidence() is None

    entry = _entry(now=clock.now_ms())
    guard.registry[entry.session_id] = entry
    result = guard.terminate_session(entry, _root_decision(), clock.now_ms())
    assert result["attempted"] is False
    assert result["terminateInvoked"] is False
    assert result["deadEvidence"] is None
    assert result["awaitingHumanDecision"] is True
    assert client.terminate_calls == []
    events = _read_events(guard.config.events_path)
    assert any(
        e.get("kind") == e_guard.TRANSPORT_ESCALATE_KIND for e in events
    )
    comm_health.reset()


def test_wired_disconnected_suspected_suppresses_and_escalates(
    fake_kernel, fake_bridge, tmp_path
):
    guard = h.make_guard(
        fake_kernel,
        fake_bridge,
        tmp_path,
        transport_terminate_retired=True,
        death_evidence_provider=None,
        window_ms=200,
        root_strict_windows=3,
        stream_mode=False,
        require_stream=False,
        repacing_enabled=False,
        main_action_enabled=False,
        session_mapping_enabled=False,
        scope_directory=None,
    )
    try:
        assert guard.wire_kernel_transport() is True
        comm_health.report_unobservable("f34_to_kernel", "injected_suspected")
        entry = _entry(now=guard.now())
        guard.registry[entry.session_id] = entry
        decision = _root_decision()
        result = guard.terminate_session(entry, decision, guard.now())
        assert result["attempted"] is False
        assert guard.stats["transport_terminate_suppressed"] == 1
        events = _read_events(guard.config.events_path)
        observes = [e for e in events if e.get("kind") == e_guard.TRANSPORT_OBSERVE_KIND]
        assert observes and observes[-1].get("transportWired") is True
        assert observes[-1].get("transportState") == "disconnected_suspected"
        escalations = [e for e in events if e.get("kind") == e_guard.TRANSPORT_ESCALATE_KIND]
        assert len(escalations) == 1
        assert escalations[0].get("transportWired") is True
    finally:
        guard._stop_stream()


def test_wired_disconnected_confirmed_still_allows_death_cleanup(
    fake_kernel, fake_bridge, tmp_path
):
    fake_kernel.add_session("ses_root")
    guard = h.make_guard(
        fake_kernel,
        fake_bridge,
        tmp_path,
        transport_terminate_retired=True,
        death_evidence_provider=None,
        window_ms=200,
        root_strict_windows=3,
        tick_ms=100,
        stream_mode=True,
        require_stream=False,
        repacing_enabled=False,
        main_action_enabled=False,
        session_mapping_enabled=False,
        scope_directory=None,
    )
    try:
        assert guard.wire_kernel_transport() is True
        comm_health.report_death("f34_to_kernel", "process_exit_evidenced")
        assert comm_health.transport_health_view().get("f34_to_kernel") == "disconnected_confirmed"
        guard.tick()
        now = guard.now()
        entry = guard.registry["ses_root"]
        entry.seeded_at_ms = now - 10_000
        entry.last_activity_ms = now - 10_000
        entry.window_resolved = True
        guard.tick()
        assert h.terminate_ids(fake_kernel) == ["ses_root"]
    finally:
        guard._stop_stream()


# ---------------------------------------------------------------------------
# 4) GAP-06 重启 warm-up 快速路径
# ---------------------------------------------------------------------------


class _Gap06Client:
    def __init__(self, rows):
        self.rows = rows
        self.status_map = {}
        self.permissions = []
        self.questions = []
        self._inventory_truncated = False

    def list_sessions(self):
        return list(self.rows)

    def status(self):
        return dict(self.status_map)

    def pending_permissions(self):
        return list(self.permissions)

    def pending_questions(self):
        return list(self.questions)

    def children(self, session_id):
        return []

    def messages(self, session_id):
        return []


def _gap06_case(
    tmp_path,
    *,
    stream_ready=True,
    degraded=False,
    tree_silence_ms=5000,
    fast_path=True,
):
    clock = FakeClock(1_000_000)
    now = clock.now_ms()
    rows = [
        {
            "id": "ses_root",
            "parentID": None,
            "projectID": "proj",
            "agent": "eureka",
            "location": {"directory": "D:/eureka_agent"},
            "time": {"created": 0, "updated": 0},
            "title": "ses_root",
        }
    ]
    cfg = guard_mod.Config(
        lease_path=str(tmp_path / "kernel_instance.json"),
        events_path=str(tmp_path / "events.jsonl"),
        heartbeat_path=str(tmp_path / "heartbeat.json"),
        pidfile_path=str(tmp_path / "guard.pid"),
        log_path=str(tmp_path / "guard.log"),
        window_ms=1000,
        tick_ms=100,
        grace_ms=200,
        confirm_ms=200,
        stale_factor=10,
        stream_mode=True,
        require_stream=True,
        scope_directory=None,
        long_active_alert_ms=10**9,
        long_active_alert_repeat_ms=10**9,
        verify_parent_notification=False,
        state_persist=False,
        root_strict_restart_fast_path=fast_path,
    )
    client = _Gap06Client(rows)
    guard = guard_mod.HangGuard(
        cfg,
        clock=clock,
        client_factory=lambda base: client,
        probe_fn=lambda host, port, timeout: False,
        rss_probe=lambda: 100,
        avail_probe=lambda: 20_000,
    )
    guard._client = client
    # 模拟重启：新进程 seed/seeded_at = now，但已恢复既有 last_activity（静默远超 rootStrict）
    guard.ingest_inventory(rows, now)
    entry = guard.registry["ses_root"]
    entry.seeded_at_ms = now
    entry.last_activity_ms = now - tree_silence_ms
    entry.window_resolved = True
    entry.window_source = "test-default"
    if stream_ready:
        guard._stream = object()
        guard.stream_state.on_connect(now)  # ready frontier = now（重启后新连接）
    client.status_map = {"ses_root": {"type": "busy"}}
    guard.refresh_sources(now)
    if degraded:
        guard._inventory_status["degraded"] = True
        guard._inventory_status["reason"] = "inventory_over_budget"
    return guard, now


def test_gap06_restart_root_strict_fast_path_does_not_wait_15min(tmp_path):
    guard, now = _gap06_case(tmp_path, stream_ready=True, tree_silence_ms=5000)
    decision = guard.evaluate(now)
    assert decision.kind == "terminate"
    assert decision.target == "ses_root"
    assert decision.details.get("rootStrictMet") is True


def test_gap06_stream_not_ready_still_waits(tmp_path):
    guard, now = _gap06_case(tmp_path, stream_ready=False, tree_silence_ms=5000)
    decision = guard.evaluate(now)
    assert decision.kind != "terminate"


def test_gap06_inventory_degraded_still_waits(tmp_path):
    guard, now = _gap06_case(
        tmp_path, stream_ready=True, degraded=True, tree_silence_ms=5000
    )
    decision = guard.evaluate(now)
    assert decision.kind != "terminate"


def test_gap06_tree_silence_not_over_strict_still_waits(tmp_path):
    guard, now = _gap06_case(tmp_path, stream_ready=True, tree_silence_ms=1500)
    decision = guard.evaluate(now)
    assert decision.kind != "terminate"


def test_gap06_rollback_switch_disables_fast_path(tmp_path):
    guard, now = _gap06_case(
        tmp_path, stream_ready=True, tree_silence_ms=5000, fast_path=False
    )
    decision = guard.evaluate(now)
    assert decision.kind != "terminate"
