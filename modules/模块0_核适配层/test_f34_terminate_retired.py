# -*- coding: utf-8 -*-
"""f34 旧 terminate 路径退役（红先证）：无独立死亡证据永不 terminate。

覆盖：
- 基类 HangGuard：无 death 证据时 terminate_session 显式拒绝（client.terminate 调用 0 次）；
- EurekaHangGuard 默认：rootStrict 到期 → 只观察/升级/等待人类（terminate=0）；
- EurekaHangGuard rootStrict connected opt-in（旧开关 True）：仍拒绝 terminate（旧开关不再启用终止）；
- EurekaHangGuard 旧开关 transport_terminate_retired=False：不再恢复旧 terminate 行为；
- 独立死亡证据（provider）仍允许清理（既有契约不弱化）。
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import comm_health  # noqa: E402
import f34_eureka_guard as e_guard  # noqa: E402
import f34_hang_guard as guard_mod  # noqa: E402
import test_f34e_transport_wiring_and_root_strict as tr  # noqa: E402


@pytest.fixture(autouse=True)
def _reset_comm_health():
    comm_health.reset()
    yield
    comm_health.reset()


def _read_events(path):
    p = Path(path)
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


class _BaseClient:
    def __init__(self):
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
        return {"sessionId": session_id, "mode": "subtree", "accepted": True, "requestedAt": 1}


def _base_guard(tmp_path, **overrides):
    clock = tr.FakeClock()
    cfg = guard_mod.Config(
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
    )
    for k, v in overrides.items():
        setattr(cfg, k, v)
    client = _BaseClient()
    guard = guard_mod.HangGuard(
        cfg,
        clock=clock,
        client_factory=lambda base: client,
        rss_probe=lambda: 100,
        avail_probe=lambda: 20_000,
    )
    guard._client = client
    return guard, clock, client


def _entry(session_id="ses_child", *, root=False, now=1_000_000):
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


def _decision(session_id="ses_child", *, root_strict=None):
    details = {"rootId": session_id}
    if root_strict is not None:
        details.update({"rootStrictMs": root_strict, "rootStrictMet": True})
    return guard_mod.Decision(
        kind="terminate",
        target=session_id,
        reason="deepest eligible silent subtree",
        silence_ms=5000,
        tree_silence_ms=5000,
        details=details,
    )


def test_base_hang_guard_refuses_terminate_without_independent_death_evidence(tmp_path):
    guard, clock, client = _base_guard(tmp_path)
    guard.registry["ses_child"] = _entry(now=clock.now_ms())
    result = guard.terminate_session(guard.registry["ses_child"], _decision(), clock.now_ms())

    assert result["attempted"] is False, result
    assert result["confirmed"] is False, result
    assert result["terminateInvoked"] is False, result
    assert result.get("awaitingHumanDecision") is True, result
    assert client.terminate_calls == [], "无独立死亡证据不得调用 client.terminate"
    events = _read_events(guard.config.events_path)
    assert any(
        e.get("kind") in ("terminate_suppressed", "arbitration")
        and (e.get("awaitingHumanDecision") is True or e.get("suppressed") is True)
        for e in events
    ), events


def test_eureka_default_root_strict_no_terminate(tmp_path):
    guard, clock, client = tr._minimal_guard(tmp_path, transport_terminate_retired=True)
    entry = _entry("ses_root", root=True, now=clock.now_ms())
    guard.registry[entry.session_id] = entry
    result = guard.terminate_session(entry, tr._root_decision(), clock.now_ms())
    assert result["attempted"] is False
    assert result["terminateInvoked"] is False
    assert result.get("awaitingHumanDecision") is True
    assert client.terminate_calls == [], "默认 rootStrict 到期不得 terminate"


def test_root_strict_connected_opt_in_switch_no_longer_enables_terminate(tmp_path):
    guard, clock, client = tr._minimal_guard(
        tmp_path,
        transport_terminate_retired=True,
        transport_root_strict_connected_terminate=True,
    )
    assert guard.wire_kernel_transport() is True
    comm_health.report_rtt("f34_to_kernel", 10.0, ok=True)
    assert comm_health.transport_health_view(now_ms=clock.now_ms()).get("f34_to_kernel") == "normal"
    entry = _entry("ses_root", root=True, now=clock.now_ms())
    guard.registry[entry.session_id] = entry
    result = guard.terminate_session(entry, tr._root_decision(), clock.now_ms())
    assert result["attempted"] is False, "旧 opt-in 开关已退役：不得 terminate"
    assert result["terminateInvoked"] is False
    assert result.get("awaitingHumanDecision") is True
    assert client.terminate_calls == []
    assert guard.stats.get("transport_root_strict_allowed", 0) == 0


def test_legacy_transport_terminate_retired_false_no_longer_kills(tmp_path):
    guard, clock, client = tr._minimal_guard(tmp_path, transport_terminate_retired=False)
    entry = _entry("ses_root", root=True, now=clock.now_ms())
    guard.registry[entry.session_id] = entry
    result = guard.terminate_session(entry, tr._root_decision(), clock.now_ms())
    assert result["attempted"] is False, "旧开关 False 不再恢复 terminate"
    assert result["terminateInvoked"] is False
    assert client.terminate_calls == []
    assert guard.stats.get("terminate_attempts", 0) == 0


def test_independent_death_evidence_still_allows_cleanup(tmp_path):
    guard, clock, client = tr._minimal_guard(
        tmp_path,
        transport_terminate_retired=True,
    )
    guard._death_evidence_provider = lambda: "process_exit_confirmed"
    entry = _entry("ses_root", root=True, now=clock.now_ms())
    guard.registry[entry.session_id] = entry
    result = guard.terminate_session(entry, tr._root_decision(), clock.now_ms())
    assert client.terminate_calls and client.terminate_calls[0][0] == "ses_root"
    assert result.get("terminateInvoked") is False or result.get("attempted") is True
