# -*- coding: utf-8 -*-
"""P4 起搏重连（2026-12-12 人类裁决）红先证：退避重试 7 次 × 1 秒 + 重连。

变更档：.trae/documents/20261212_模块0_F34恢复与观测解耦.md §六。
人类裁决：点4「恢复与观测解耦」改为修机制、不用物理侧门；起搏 = 退避重试 7 次 × 1 秒。

判据（popper-sword-coding 自愈 / 失败关闭 / 对账收口；静默即错）：
  - 对核调用 / 探针的**瞬态失败**（超时 / 连接错误 / slow）做**有界**退避重试；
  - 重试窗口内恢复 ⇒ 视为成功（healthy / 调用成功）；
  - 7 次仍失败 ⇒ bounded 判 degraded/unknown（抛出 / not ok），**不无限、不静默**。

红先证（两跑制）：
  - RED：把总尝试钳到 1（等价「无重试」旧行为）⇒ 瞬态失败立即判失败/不可观测；
  - GREEN：默认 7 次 ⇒ 同一失败序列在窗口内恢复即成功；
  - BOUNDED：持续失败 ⇒ 恰好 7 次尝试后判失败（计数 == 7）。
"""
from __future__ import annotations

import os
import sys
import types

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import f34_hang_guard as guard_mod  # noqa: E402
import f34_eureka_guard as e_guard  # noqa: E402
import kernel_guardian as kg  # noqa: E402

ATTEMPTS_ENV = "EUREKA_PACING_RETRY_ATTEMPTS"
INTERVAL_ENV = "EUREKA_PACING_RETRY_INTERVAL_S"


# ---------------------------------------------------------------------------
# 公共 fake clock
# ---------------------------------------------------------------------------


class _FakeClock:
    def __init__(self, start: float = 1_000_000.0) -> None:
        self.t = float(start)

    def now_ms(self) -> int:
        return int(self.t * 1000)

    def now(self) -> float:
        return self.t

    def sleep(self, seconds: float) -> None:
        self.t += max(0.0, float(seconds))


# ---------------------------------------------------------------------------
# 1) kernel_guardian：深健康 / 浅健康探针 7×1s 重试
# ---------------------------------------------------------------------------


class _Lock:
    def acquire(self) -> bool:
        return True

    def release(self) -> None:
        return None


class _Owner:
    def evaluate(self, pid):
        return kg.OwnershipResult(kg.OWNER_OURS, reason="fake")


def _kg_guard(tmp_path, *, probe_fn=None, deep_fn=None):
    paths = kg.GuardPaths(
        lease=str(tmp_path / "kernel_instance.json"),
        guard_record=str(tmp_path / "kernel_standalone_guard.json"),
        lock=str(tmp_path / "kernel_shared.lock"),
        launch_lock=str(tmp_path / "kernel_launch.lock"),
        reset_flag=str(tmp_path / "kernel_reset.request"),
        events=str(tmp_path / "kernel_standalone_events.log"),
        birth_dir=str(tmp_path / "kernel_birth"),
        stdout=str(tmp_path / "kernel_stdout.log"),
        stderr=str(tmp_path / "kernel_stderr.log"),
        guard_stdout=str(tmp_path / "kernel_guardian_stdout.log"),
        guard_stderr=str(tmp_path / "kernel_guardian_stderr.log"),
    )
    clock = _FakeClock()
    kwargs = dict(
        paths=paths,
        spawn_fn=lambda port, env: types.SimpleNamespace(pid=7000),
        health_fn=lambda port: None,
        port_scan_fn=lambda: [],
        ownership=_Owner(),
        lock=_Lock(),
        pid_alive_fn=lambda pid: True,
        stop_pid_fn=lambda pid, tree=False: True,
        wait_pid_dead_fn=lambda pid: True,
        sleep_fn=clock.sleep,
        now_fn=clock.now,
        poll_interval_s=5.0,
        miss_threshold=3,
        probe_window_s=5.0,
        second_kernel_scan_every=12,
        avail_mb_fn=lambda: 16384,
        rss_mb_fn=lambda: 50,
        plugin_preseed_fn=lambda *a, **k: True,
        mask_env_fn=lambda: {},
    )
    if probe_fn is not None:
        kwargs["health_probe_fn"] = probe_fn
    if deep_fn is not None:
        kwargs["deep_status_probe_fn"] = deep_fn
    return kg.KernelGuardian(**kwargs), clock


def _deep_flaky(state, recover_at):
    """前 recover_at 次失败（None 不可观测），之后成功。"""

    def probe(port, timeout):
        state["calls"] += 1
        if state["calls"] < recover_at:
            return None, "TimeoutError: read timed out"
        return {"ok": True}, None

    return probe


def test_deep_status_RED_no_retry_is_immediately_unknown(tmp_path, monkeypatch):
    """RED：1 次尝试（等价旧无重试）⇒ 首次瞬态失败即不可观测。"""
    monkeypatch.setenv(ATTEMPTS_ENV, "1")
    state = {"calls": 0}
    guard, _clock = _kg_guard(tmp_path, deep_fn=_deep_flaky(state, recover_at=3))
    ok, rtt, error = guard._probe_deep_status(4096)
    assert ok is False
    assert error and "TimeoutError" in error
    assert state["calls"] == 1, "无重试应立即判失败（不得吞掉/多次探测）"
    # RED 反事实：若判据恒真（ok 永 False），GREEN 用例必先红。
    with pytest.raises(AssertionError):
        assert ok is True


def test_deep_status_GREEN_recovers_within_retry_window(tmp_path, monkeypatch):
    """GREEN：默认 7 次 ⇒ 第 3 次恢复即判 ok（重试窗口内恢复 = healthy）。"""
    monkeypatch.setenv(ATTEMPTS_ENV, "7")
    monkeypatch.setenv(INTERVAL_ENV, "1.0")
    state = {"calls": 0}
    clock = _FakeClock()
    guard, _ = _kg_guard(tmp_path, deep_fn=_deep_flaky(state, recover_at=3))
    guard.sleep_fn = clock.sleep
    guard.now_fn = clock.now
    ok, rtt, error = guard._probe_deep_status(4096)
    assert ok is True
    assert error is None
    assert state["calls"] == 3, "第 3 次恢复即返回（不在窗口内继续空转）"
    assert clock.t - 1_000_000.0 == pytest.approx(2.0, abs=1e-6), "两次 1s 退避"


def test_deep_status_BOUNDED_persistent_failure_stops_at_7(tmp_path, monkeypatch):
    """BOUNDED：持续失败 ⇒ 恰好 7 次尝试后判不可观测（不无限）。"""
    monkeypatch.setenv(ATTEMPTS_ENV, "7")
    monkeypatch.setenv(INTERVAL_ENV, "1.0")
    state = {"calls": 0}

    def always_fail(port, timeout):
        state["calls"] += 1
        return None, "ConnectionAbortedError: aborted"

    guard, _ = _kg_guard(tmp_path, deep_fn=always_fail)
    ok, _rtt, error = guard._probe_deep_status(4096)
    assert ok is False
    assert state["calls"] == 7, "有界：7 次后停手（不得无界重试）"
    assert error and "ConnectionAborted" in error


def test_health_probe_GREEN_recovers_within_retry_window(tmp_path, monkeypatch):
    """GREEN：浅健康探针（周期路径 retry=True）第 4 次恢复即健康。"""
    monkeypatch.setenv(ATTEMPTS_ENV, "7")
    monkeypatch.setenv(INTERVAL_ENV, "1.0")
    state = {"calls": 0}

    def flaky(port, timeout):
        state["calls"] += 1
        if state["calls"] < 4:
            return None, "TimeoutError: timed out"
        return {"ok": True}, None

    guard, _ = _kg_guard(tmp_path, probe_fn=flaky)
    body, info = guard._probe_health(4096, retry=True)
    assert body == {"ok": True}
    assert state["calls"] == 4


def test_health_probe_RED_no_retry_single_attempt(tmp_path, monkeypatch):
    """RED：retry=False（spawn 等待路径）单次探测即失败（窗口由上层负责，不在此叠加）。"""
    monkeypatch.setenv(ATTEMPTS_ENV, "7")
    state = {"calls": 0}

    def flaky(port, timeout):
        state["calls"] += 1
        if state["calls"] < 4:
            return None, "TimeoutError: timed out"
        return {"ok": True}, None

    guard, _ = _kg_guard(tmp_path, probe_fn=flaky)
    body, info = guard._probe_health(4096, retry=False)
    assert body is None
    assert state["calls"] == 1
    assert info["error"] == "TimeoutError: timed out"


# ---------------------------------------------------------------------------
# 2) f34_eureka_guard：核调用（terminate / status）7×1s 重试 + 重连
# ---------------------------------------------------------------------------


class _FlakyState:
    def __init__(self, fail_n: int) -> None:
        self.fail_n = int(fail_n)
        self.calls = 0


class _FlakyClient:
    def __init__(self, state: _FlakyState) -> None:
        self._state = state

    def _maybe_fail(self) -> None:
        self._state.calls += 1
        if self._state.calls <= self._state.fail_n:
            raise guard_mod.KernelUnavailable("injected transient timeout")

    def status(self):
        self._maybe_fail()
        return {"ses": "idle"}

    def terminate(self, session_id, silence_ms):
        self._maybe_fail()
        return {"accepted": True}


def _eg_guard(tmp_path, state: _FlakyState):
    clock = _FakeClock()
    config = e_guard.EurekaConfig(
        events_path=str(tmp_path / "events.jsonl"),
        heartbeat_path=str(tmp_path / "heartbeat.json"),
        pidfile_path=str(tmp_path / "guard.pid"),
        log_path=str(tmp_path / "guard.log"),
        main_action_enabled=False,
        session_mapping_enabled=False,
    )
    guard = e_guard.EurekaHangGuard(
        config,
        clock=clock,
        client_factory=lambda base_url: _FlakyClient(state),
        rss_probe=lambda: 100,
        avail_probe=lambda: 20_000,
    )
    # 模拟已解析 endpoint；重连从 endpoint.base_url 新造 client。
    guard._endpoint = guard_mod.Endpoint(
        base_url="http://127.0.0.1:9", source="test", actual_port=9
    )
    guard._paced_real_client = None
    return guard, clock


def test_paced_kernel_call_RED_no_retry_raises(tmp_path, monkeypatch):
    """RED：1 次尝试（等价无重试）⇒ 首次瞬态失败立即抛出（→ degraded）。"""
    monkeypatch.setenv(ATTEMPTS_ENV, "1")
    state = _FlakyState(fail_n=1)
    guard, _clock = _eg_guard(tmp_path, state)
    with pytest.raises(guard_mod.KernelUnavailable):
        guard._paced_kernel_call("status")
    assert state.calls == 1


def test_paced_kernel_call_GREEN_recovers_with_reconnect(tmp_path, monkeypatch):
    """GREEN：7 次尝试 + 每次重连 ⇒ 第 4 次恢复即返回（窗口内恢复）。"""
    monkeypatch.setenv(ATTEMPTS_ENV, "7")
    monkeypatch.setenv(INTERVAL_ENV, "1.0")
    state = _FlakyState(fail_n=3)
    guard, clock = _eg_guard(tmp_path, state)
    result = guard._paced_kernel_call("status")
    assert result == {"ses": "idle"}
    assert state.calls == 4
    assert clock.t - 1_000_000.0 == pytest.approx(3.0, abs=1e-6), "三次 1s 退避"


def test_paced_kernel_call_BOUNDED_persistent_failure_stops_at_7(tmp_path, monkeypatch):
    """BOUNDED：持续失败 ⇒ 恰好 7 次尝试后抛出（有界、不假死、不无界）。"""
    monkeypatch.setenv(ATTEMPTS_ENV, "7")
    monkeypatch.setenv(INTERVAL_ENV, "1.0")
    state = _FlakyState(fail_n=10_000)
    guard, _clock = _eg_guard(tmp_path, state)
    with pytest.raises(guard_mod.KernelUnavailable):
        guard._paced_kernel_call("terminate", "ses_x", 1000)
    assert state.calls == 7
    assert guard.stats["kernel_paced_retry_exhausted"] == 1


def test_paced_kernel_call_does_not_retry_http_error(tmp_path, monkeypatch):
    """HTTP 状态响应（非瞬态传输）不重试：保持既有快速降级语义。"""
    monkeypatch.setenv(ATTEMPTS_ENV, "7")
    monkeypatch.setenv(INTERVAL_ENV, "0")

    class _HttpErrClient:
        def __init__(self):
            self.calls = 0

        def status(self):
            self.calls += 1
            raise guard_mod.KernelHTTPError(404, "/session/status", "not found")

    client = _HttpErrClient()
    config = e_guard.EurekaConfig(
        events_path=str(tmp_path / "events.jsonl"),
        heartbeat_path=str(tmp_path / "heartbeat.json"),
        pidfile_path=str(tmp_path / "guard.pid"),
        log_path=str(tmp_path / "guard.log"),
        main_action_enabled=False,
        session_mapping_enabled=False,
    )
    guard = e_guard.EurekaHangGuard(
        config,
        clock=_FakeClock(),
        client_factory=lambda base_url: client,
        rss_probe=lambda: 100,
        avail_probe=lambda: 20_000,
    )
    guard._endpoint = guard_mod.Endpoint(
        base_url="http://127.0.0.1:9", source="test", actual_port=9
    )
    guard._paced_real_client = client
    with pytest.raises(guard_mod.KernelHTTPError):
        guard._paced_kernel_call("status")
    assert client.calls == 1, "HTTP 404 属明确应答，不得重试"
