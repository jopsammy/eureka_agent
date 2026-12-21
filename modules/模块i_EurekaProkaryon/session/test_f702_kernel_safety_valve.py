# -*- coding: utf-8 -*-
"""F702：核侧「未测」补测 —— 非计数安全阀（KRN-062）+ 安全阀阈值配置（KRN-089）。

语义（承重）：
- 三阀按 NON-COUNT 判据触发（无进展 / 单 run 墙钟 / 资源），0 = 关闭（消融/回退）。
- 阀触发只置 `safety_valve` + `safety_error_code` + cancel/halt，**不直接写终态**
  （终态仍由唯一 durable writer `_ensure_turn_terminal` -> `_terminate_locked` 收口）。
- 模块17 四轴：V1 无进展 / V2 墙钟 → `interrupted(resumable=true)`（可续）；
  V3 资源阀 → `failed(TX_UNAVAILABLE)`。
- 配置阈值 env 解析正确、0=关闭、负值夹取、采样周期下限 0.05s。

只读产品行为；不改 session/*.py。
"""

from __future__ import annotations

import os
import sys
import threading
import time

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import execution as ex  # noqa: E402
from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from execution import ExecutionService, SessionState  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402


# ---------------------------------------------------------------- helpers
def _make_service(env: dict | None = None):
    event_port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=2, max_shards=2), manage_processes=False)
    controller = AepController(event_port, executor_id="exec", pool=pool)
    base = {"EUREKA_AEP_CONTROL": "1", "EUREKA_INSTANCE_ID": "inst-test"}
    if env:
        base.update(env)
    cfg = ExecConfig.from_env(env=base)
    service = ExecutionService(port=event_port, pool=pool, controller=controller, config=cfg)
    return service, event_port, pool


def _busy_sess(*, sid: str = "ses_valve", msg: str = "msg-1",
               age_s: float = 0.0) -> SessionState:
    now = time.monotonic() - max(0.0, age_s)
    return SessionState(
        session_id=sid, agent="eureka", model={"provider": "p", "model_id": "m"},
        metadata={}, created_at_ms=0, state="busy",
        turn_started_mono=now, last_progress_mono=now, active_message_id=msg,
    )


def _wait_event(event: threading.Event, timeout: float = 3.0) -> bool:
    return event.wait(timeout)


# =========================================================== KRN-062 安全阀触发语义
class TestSafetyValveTriggers:
    def test_all_valves_off_returns_none(self) -> None:
        """0 = 关闭（消融臂）：无任何阀 -> 不起看护线程（返回 None）。"""
        service, _, _ = _make_service(env={
            "EUREKA_SAFETY_PROGRESS_TIMEOUT_S": "0",
            "EUREKA_SAFETY_RUN_WALL_CLOCK_S": "0",
            "EUREKA_SAFETY_RSS_LIMIT_MB": "0",
            "EUREKA_SAFETY_AVAIL_FLOOR_MB": "0",
        })
        sess = _busy_sess()
        assert service._start_safety_watchdog(sess, sess.active_message_id) is None
        # 无看护 -> 永不被阀取消
        assert sess.cancel_event.is_set() is False
        assert sess.safety_valve is None

    def test_no_progress_valve_trips(self) -> None:
        service, _, _ = _make_service(env={
            "EUREKA_SAFETY_PROGRESS_TIMEOUT_S": "0.05",
            "EUREKA_SAFETY_RUN_WALL_CLOCK_S": "0",
            "EUREKA_SAFETY_RSS_LIMIT_MB": "0",
            "EUREKA_SAFETY_AVAIL_FLOOR_MB": "0",
            "EUREKA_SAFETY_CHECK_INTERVAL_S": "0.05",
        })
        sess = _busy_sess(age_s=0.02)
        stop = service._start_safety_watchdog(sess, sess.active_message_id)
        try:
            assert _wait_event(sess.cancel_event), "no_progress 阀未触发"
        finally:
            if stop is not None:
                stop.set()
        assert sess.safety_valve == ex.SAFETY_VALVE_NO_PROGRESS
        assert sess.safety_error_code == ex.SAFETY_ERROR_CODE_TIMEOUT
        # 阀只置标记 + 取消，不直接写终态（唯一写路契约）
        assert sess.state == "busy"
        assert sess.halt.is_set() is True

    def test_wall_clock_valve_trips(self) -> None:
        service, _, _ = _make_service(env={
            "EUREKA_SAFETY_PROGRESS_TIMEOUT_S": "0",
            "EUREKA_SAFETY_RUN_WALL_CLOCK_S": "0.05",
            "EUREKA_SAFETY_RSS_LIMIT_MB": "0",
            "EUREKA_SAFETY_AVAIL_FLOOR_MB": "0",
            "EUREKA_SAFETY_CHECK_INTERVAL_S": "0.05",
        })
        sess = _busy_sess(age_s=0.02)
        stop = service._start_safety_watchdog(sess, sess.active_message_id)
        try:
            assert _wait_event(sess.cancel_event), "wall_clock 阀未触发"
        finally:
            if stop is not None:
                stop.set()
        assert sess.safety_valve == ex.SAFETY_VALVE_WALL_CLOCK
        assert sess.safety_error_code == ex.SAFETY_ERROR_CODE_TIMEOUT

    def test_resource_valve_trips_on_high_rss(self, monkeypatch) -> None:
        service, _, _ = _make_service(env={
            "EUREKA_SAFETY_PROGRESS_TIMEOUT_S": "0",
            "EUREKA_SAFETY_RUN_WALL_CLOCK_S": "0",
            "EUREKA_SAFETY_RSS_LIMIT_MB": "1",
            "EUREKA_SAFETY_AVAIL_FLOOR_MB": "0",
            "EUREKA_SAFETY_CHECK_INTERVAL_S": "0.05",
        })
        # 故障注入：确定性越限读数（不依赖真实机器内存）
        monkeypatch.setattr(ex, "_read_resource_usage", lambda: (5000.0, 999999.0))
        sess = _busy_sess()
        stop = service._start_safety_watchdog(sess, sess.active_message_id)
        try:
            assert _wait_event(sess.cancel_event), "resource 阀未触发"
        finally:
            if stop is not None:
                stop.set()
        assert sess.safety_valve == ex.SAFETY_VALVE_RESOURCE
        assert sess.safety_error_code == ex.SAFETY_ERROR_CODE_RESOURCE

    def test_watchdog_stops_when_run_replaced(self) -> None:
        """看护线程仅守护当前 run；active_message_id 变更即自退（不误杀新 run）。"""
        service, _, _ = _make_service(env={
            "EUREKA_SAFETY_PROGRESS_TIMEOUT_S": "0.05",
            "EUREKA_SAFETY_RUN_WALL_CLOCK_S": "0",
            "EUREKA_SAFETY_RSS_LIMIT_MB": "0",
            "EUREKA_SAFETY_AVAIL_FLOOR_MB": "0",
            "EUREKA_SAFETY_CHECK_INTERVAL_S": "0.05",
        })
        sess = _busy_sess()
        service._start_safety_watchdog(sess, sess.active_message_id)
        with sess.lock:
            sess.active_message_id = "msg-2"  # 新 run 接管
        time.sleep(0.2)
        assert sess.cancel_event.is_set() is False
        assert sess.safety_valve is None


class TestSafetyProgressTimeoutLayering:
    """显式 env=1200 钉旧分层契约（默认已下调为 300，本类只验证显式配置透传/触发；
    不得放宽 950 不触发 / 1200 触发）。"""

    def test_no_trip_within_guard_window_950s(self) -> None:
        """950s 无进展 < 1200s 阈值：核安全阀不得触发（F34 守卫窗口内）。"""
        service, _, _ = _make_service(env={
            "EUREKA_SAFETY_PROGRESS_TIMEOUT_S": "1200",
            "EUREKA_SAFETY_RUN_WALL_CLOCK_S": "0",
            "EUREKA_SAFETY_RSS_LIMIT_MB": "0",
            "EUREKA_SAFETY_AVAIL_FLOOR_MB": "0",
            "EUREKA_SAFETY_CHECK_INTERVAL_S": "0.05",
        })
        sess = _busy_sess(age_s=950.0)
        stop = service._start_safety_watchdog(sess, sess.active_message_id)
        try:
            time.sleep(0.2)
            assert sess.cancel_event.is_set() is False
            assert sess.safety_valve is None
        finally:
            if stop is not None:
                stop.set()

    def test_no_progress_valve_trips_at_1200s(self) -> None:
        """到达 1200s 阈值：触发 no_progress 阀并以 TX_STOP_TIMEOUT 收口。"""
        service, _, _ = _make_service(env={
            "EUREKA_SAFETY_PROGRESS_TIMEOUT_S": "1200",
            "EUREKA_SAFETY_RUN_WALL_CLOCK_S": "0",
            "EUREKA_SAFETY_RSS_LIMIT_MB": "0",
            "EUREKA_SAFETY_AVAIL_FLOOR_MB": "0",
            "EUREKA_SAFETY_CHECK_INTERVAL_S": "0.05",
        })
        sess = _busy_sess(age_s=1201.0)
        stop = service._start_safety_watchdog(sess, sess.active_message_id)
        try:
            assert _wait_event(sess.cancel_event), "1200s 阈值下 no_progress 阀未触发"
        finally:
            if stop is not None:
                stop.set()
        assert sess.safety_valve == ex.SAFETY_VALVE_NO_PROGRESS
        assert sess.safety_error_code == ex.SAFETY_ERROR_CODE_TIMEOUT
        assert ex.SAFETY_ERROR_CODE_TIMEOUT == "TX_STOP_TIMEOUT"


class TestSafetyValveTerminalCollection:
    def test_ensure_turn_terminal_writes_interrupted_resumable_for_v1(self) -> None:
        """模块17 §0.4-4：V1 无进展 = 进度停滞 → interrupted(resumable=true)，非 failed。"""
        service, event_port, _ = _make_service()
        status, frame = service.create_session(
            {"agent": "eureka", "model": {"provider": "p", "model_id": "m"}})
        assert status == 201
        sid = frame["session_id"]
        sess = service._get(sid)
        msg = "msg-safety"
        with sess.lock:
            sess.state = "busy"
            sess.active_message_id = msg
            sess.halt.set()
            sess.last_error = "no_progress: test"
            sess.safety_valve = ex.SAFETY_VALVE_NO_PROGRESS
            sess.safety_error_code = ex.SAFETY_ERROR_CODE_TIMEOUT
        service._ensure_turn_terminal(sess, msg)
        assert sess.state == "terminal"
        assert sess.terminal_reason == "interrupted"
        assert sess.interrupted_resumable is True
        terminals = [r for r in event_port.events_for(sid) if r["type"] == "session.terminal"]
        assert len(terminals) == 1, "安全阀收口必须经唯一终态写路（每 run 恰好一次）"
        assert terminals[0]["data"]["reason"] == "interrupted"
        assert terminals[0]["data"]["resumable"] is True
        # interrupted 不得携带 error_code（原因保留于 last_error / probe）。
        assert terminals[0]["data"].get("error_code") is None

    def test_model_cancelled_with_valve_maps_to_failed(self) -> None:
        service, event_port, _ = _make_service()
        _, frame = service.create_session(
            {"agent": "eureka", "model": {"provider": "p", "model_id": "m"}})
        sid = frame["session_id"]
        sess = service._get(sid)
        sess.safety_valve = ex.SAFETY_VALVE_RESOURCE
        sess.safety_error_code = ex.SAFETY_ERROR_CODE_RESOURCE
        service._on_model_cancelled(sess)
        assert sess.state == "terminal"
        assert sess.terminal_reason == "failed"
        terminals = [r for r in event_port.events_for(sid) if r["type"] == "session.terminal"]
        assert terminals and terminals[-1]["data"]["error_code"] == ex.SAFETY_ERROR_CODE_RESOURCE


# =========================================================== KRN-089 安全阀阈值配置
class TestSafetyValveConfig:
    def test_defaults(self) -> None:
        cfg = ExecConfig.from_env(env={})
        # V1 下调，待标定：默认无进展阀 1200s -> 300s。
        assert cfg.safety_progress_timeout_s == 300.0
        assert cfg.safety_run_wall_clock_s == 7200.0
        assert cfg.safety_rss_limit_mb == 4096
        assert cfg.safety_avail_floor_mb == 1024
        assert cfg.safety_check_interval_s == 5.0

    def test_env_overrides(self) -> None:
        cfg = ExecConfig.from_env(env={
            "EUREKA_SAFETY_PROGRESS_TIMEOUT_S": "123",
            "EUREKA_SAFETY_RUN_WALL_CLOCK_S": "456",
            "EUREKA_SAFETY_RSS_LIMIT_MB": "789",
            "EUREKA_SAFETY_AVAIL_FLOOR_MB": "321",
            "EUREKA_SAFETY_CHECK_INTERVAL_S": "2.5",
        })
        assert cfg.safety_progress_timeout_s == 123.0
        assert cfg.safety_run_wall_clock_s == 456.0
        assert cfg.safety_rss_limit_mb == 789
        assert cfg.safety_avail_floor_mb == 321
        assert cfg.safety_check_interval_s == 2.5
        # 环境解析非恒真（若忽略 env 会回默认 1200）
        assert cfg.safety_progress_timeout_s != 1200.0

    def test_zero_disables_each_valve(self) -> None:
        cfg = ExecConfig.from_env(env={
            "EUREKA_SAFETY_PROGRESS_TIMEOUT_S": "0",
            "EUREKA_SAFETY_RUN_WALL_CLOCK_S": "0",
            "EUREKA_SAFETY_RSS_LIMIT_MB": "0",
            "EUREKA_SAFETY_AVAIL_FLOOR_MB": "0",
        })
        assert cfg.safety_progress_timeout_s == 0.0
        assert cfg.safety_run_wall_clock_s == 0.0
        assert cfg.safety_rss_limit_mb == 0
        assert cfg.safety_avail_floor_mb == 0

    def test_negative_clamped_and_interval_floor(self) -> None:
        cfg = ExecConfig.from_env(env={
            "EUREKA_SAFETY_PROGRESS_TIMEOUT_S": "-5",
            "EUREKA_SAFETY_RUN_WALL_CLOCK_S": "-1",
            "EUREKA_SAFETY_RSS_LIMIT_MB": "-10",
            "EUREKA_SAFETY_AVAIL_FLOOR_MB": "-3",
            "EUREKA_SAFETY_CHECK_INTERVAL_S": "0.001",
        })
        assert cfg.safety_progress_timeout_s == 0.0
        assert cfg.safety_run_wall_clock_s == 0.0
        assert cfg.safety_rss_limit_mb == 0
        assert cfg.safety_avail_floor_mb == 0
        assert cfg.safety_check_interval_s == pytest.approx(0.05)  # 采样周期下限
