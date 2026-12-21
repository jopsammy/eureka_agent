# -*- coding: utf-8 -*-
"""F702 面-E：桥面「未测」条目补测（BRG-075 / 076 / 089 / 127 / 131 / 132 / 133）。

覆盖：
- BRG-075 `_DroppingQueue.put_delta`：队列满丢 delta + dropped 计数 + on_drop 回调，
  回调异常不得影响背压，成功入队返回 True / 丢弃返回 False（不阻塞生产者）。
- BRG-076 `_DroppingQueue.put_terminal`：终态/控制帧永远入队（可突破容量）+ FIFO 顺序。
- BRG-089 `bridgeCounters.sseDeltaDrops`：`mark_sse_delta_drop` 聚合 + healthz snapshot 出口，
  以及 `_sse_flow` 的接线语义（on_drop -> mark_sse_delta_drop(1)）。
- BRG-127 有界 dropping 端到端语义：填满 -> 丢 delta -> 终态仍可达且 FIFO。
- BRG-131 `bridgeCounters.queueProfile`：p50/p95/count/dropped + 有界样本（1024）+ 负值夹取。
- BRG-132 loop-lag 采样器：tick 度量、严重滞后重锚、异常自愈、env 关闭。
- BRG-133 executor/admission 等待打点：取槽记录 executorWait，process_request 记录 admissionWait。

只读产品行为；不改 u0_http_bridge.py。红先证内嵌（消融臂 + 实臂两跑）。
"""

from __future__ import annotations

import logging
import threading
import time
from unittest import mock

import pytest

from 模块0_核适配层 import u0_http_bridge as bridge


# =========================================================== BRG-075 / 076 / 127
class TestDroppingQueue:
    def test_put_delta_drops_when_full_and_counts(self) -> None:
        calls: list[int] = []
        q = bridge._DroppingQueue(2, on_drop=lambda: calls.append(1))
        assert q.put_delta(b"d1") is True
        assert q.put_delta(b"d2") is True
        assert calls == []
        # 满：丢弃 + 计数 + 回调（不阻塞生产者）
        assert q.put_delta(b"d3") is False
        assert q.put_delta(b"d4") is False
        assert q.dropped == 2
        assert len(calls) == 2
        assert len(q) == 2

    def test_put_delta_callback_exception_is_swallowed(self) -> None:
        def _boom() -> None:
            raise RuntimeError("observer down")

        q = bridge._DroppingQueue(1, on_drop=_boom)
        assert q.put_delta(b"a") is True
        # 回调抛错不得穿透（背压观测失败不影响生产者路径）
        assert q.put_delta(b"b") is False
        assert q.dropped == 1

    def test_put_terminal_bypasses_capacity_and_keeps_fifo(self) -> None:
        q = bridge._DroppingQueue(2)
        q.put_delta(b"d1")
        q.put_delta(b"d2")
        assert q.put_delta(b"d3") is False  # 满丢 delta
        q.put_terminal(b"session.next.text.ended")  # 终态突破容量，不丢
        q.put_terminal(b"session.next.step.ended")
        assert q.dropped == 1
        # FIFO：在队 delta 先出，终态随后（丢 delta 不破坏终态到达顺序）
        assert [q.get(), q.get(), q.get(), q.get()] == [
            b"d1", b"d2", b"session.next.text.ended", b"session.next.step.ended"]
        assert q.get() is None

    def test_delta_classifier_includes_durable_new_name(self) -> None:
        assert bridge._is_delta_event({"type": "session.next.text.delta"}) is True
        assert bridge._is_delta_event({"type": "session.next.reasoning.delta"}) is True
        assert bridge._is_delta_event({"type": "part.text.delta"}) is True  # A4/G16 新核名
        assert bridge._is_delta_event({"type": "part.text.ended"}) is False
        assert bridge._is_delta_event({"type": "part.text.started"}) is False
        assert bridge._is_delta_event({"type": "session.next.step.ended"}) is False


# =========================================================== BRG-089 / 127（metrics 接线）
class TestSseDeltaDropsMetric:
    def test_mark_and_snapshot(self) -> None:
        m = bridge._BridgeServerMetrics(worker_capacity=2, listen_backlog=16)
        assert m.snapshot()["sseDeltaDrops"] == 0
        m.mark_sse_delta_drop()
        m.mark_sse_delta_drop(3)
        assert m.snapshot()["sseDeltaDrops"] == 4

    def test_queue_on_drop_wired_to_metric(self) -> None:
        """复刻 `_sse_flow` 的 on_drop 接线：队列丢弃 -> sseDeltaDrops 聚合。"""
        m = bridge._BridgeServerMetrics(worker_capacity=2, listen_backlog=16)
        on_drop = lambda: m.mark_sse_delta_drop(1)  # noqa: E731 —— 与产品接线同构
        q = bridge._DroppingQueue(2, on_drop=on_drop)
        for i in range(5):
            q.put_delta(("d%d" % i).encode())
        assert q.dropped == 3
        assert m.snapshot()["sseDeltaDrops"] == 3
        # 终态永不丢：计数不因 terminal 增长
        q.put_terminal(b"terminal")
        assert m.snapshot()["sseDeltaDrops"] == 3


# =========================================================== BRG-131 queueProfile
class TestQueueProfile:
    def test_pctl_nearest_rank(self) -> None:
        assert bridge._pctl([], 0.5) == 0.0
        assert bridge._pctl([5], 0.50) == 5.0
        assert bridge._pctl([5], 0.95) == 5.0
        # n=4：p50 -> idx 1 = 2，p95 -> idx 3 = 4（最近秩）
        assert bridge._pctl([1, 2, 3, 4], 0.50) == 2.0
        assert bridge._pctl([1, 2, 3, 4], 0.95) == 4.0

    def test_snapshot_exposes_percentiles_and_counts(self) -> None:
        m = bridge._BridgeServerMetrics(worker_capacity=2, listen_backlog=16)
        for v in (10.0, 20.0, 30.0, 40.0):
            m.record_loop_lag(v)
        m.record_executor_wait(7.0)
        m.record_executor_wait(9.0)
        m.record_admission_wait(3.0)
        prof = m.snapshot()["queueProfile"]
        assert prof["loopLagP50Ms"] == 20.0
        assert prof["loopLagP95Ms"] == 40.0
        assert prof["loopLagCount"] == 4
        assert prof["executorWaitP50Ms"] == 7.0
        assert prof["executorWaitP95Ms"] == 9.0
        assert prof["executorWaitCount"] == 2
        assert prof["admissionWaitP50Ms"] == 3.0
        assert prof["admissionWaitCount"] == 1

    def test_negative_samples_clamped_to_zero(self) -> None:
        m = bridge._BridgeServerMetrics(worker_capacity=1, listen_backlog=1)
        m.record_loop_lag(-12.5)
        prof = m.snapshot()["queueProfile"]
        assert prof["loopLagP50Ms"] == 0.0
        assert prof["loopLagP95Ms"] == 0.0

    def test_samples_are_bounded_but_count_is_cumulative(self) -> None:
        m = bridge._BridgeServerMetrics(worker_capacity=1, listen_backlog=1)
        for _ in range(2000):
            m.record_loop_lag(1.0)
        assert len(m._loop_lag_samples) == 1024  # 有界样本
        assert m.snapshot()["queueProfile"]["loopLagCount"] == 2000  # 计数只增

    def test_dropped_aggregates_rejections(self) -> None:
        m = bridge._BridgeServerMetrics(worker_capacity=1, listen_backlog=1)
        m.mark_dropped(2)
        m.mark_rejected()          # 内部 +1
        m.mark_sse_rejected()      # 内部 +1
        assert m.snapshot()["queueProfile"]["dropped"] == 4

    def test_snapshot_depends_on_pctl_red_arm(self) -> None:
        """红先证：把 `_pctl` 消融为固定值，旧判据必红 -> 复原后绿。"""
        m = bridge._BridgeServerMetrics(worker_capacity=1, listen_backlog=1)
        m.record_loop_lag(50.0)
        with mock.patch.object(bridge, "_pctl", lambda values, q: -1.0):
            assert m.snapshot()["queueProfile"]["loopLagP50Ms"] == -1.0
        assert m.snapshot()["queueProfile"]["loopLagP50Ms"] == 50.0


# =========================================================== BRG-132 loop-lag sampler
class _FakeLoop:
    """最小 asyncio loop 替身：受控 clock + 记录下一次 call_at。"""

    def __init__(self, t: float = 100.0) -> None:
        self.t = t
        self.scheduled: list[tuple[float, object, tuple]] = []

    def time(self) -> float:
        return self.t

    def call_at(self, when: float, fn, *args) -> None:
        self.scheduled.append((when, fn, args))


class _Sink:
    def __init__(self, fail: bool = False) -> None:
        self.samples: list[float] = []
        self.fail = fail

    def record_loop_lag(self, ms: float) -> None:
        if self.fail:
            raise RuntimeError("sink down")
        self.samples.append(ms)


class TestLoopLagSampler:
    def test_tick_records_lag_and_reschedules(self, monkeypatch) -> None:
        sink = _Sink()
        monkeypatch.setattr(bridge, "_loop_lag_sinks", [sink])
        loop = _FakeLoop(100.010)
        state = {"expected": 100.000}
        bridge._loop_lag_tick(loop, state)
        assert sink.samples == [pytest.approx(10.0, abs=0.5)]
        assert state["expected"] == pytest.approx(100.050)
        assert loop.scheduled and loop.scheduled[0][0] == pytest.approx(100.050)

    def test_tick_reanchors_after_severe_lag(self, monkeypatch) -> None:
        sink = _Sink()
        monkeypatch.setattr(bridge, "_loop_lag_sinks", [sink])
        loop = _FakeLoop(100.25)  # 比期望晚 250ms（> 一个 50ms 周期）
        state = {"expected": 100.00}
        bridge._loop_lag_tick(loop, state)
        assert sink.samples[0] == pytest.approx(250.0, abs=0.5)
        # 重锚：不再补跑，下一期 = now + interval
        assert state["expected"] == pytest.approx(100.30)
        assert loop.scheduled[0][0] == pytest.approx(100.30)

    def test_tick_self_heals_when_sink_raises(self, monkeypatch) -> None:
        bad = _Sink(fail=True)
        monkeypatch.setattr(bridge, "_loop_lag_sinks", [bad])
        loop = _FakeLoop(100.05)
        state = {"expected": 100.00}
        # sink 抛错被吞，采样器仍调度下一拍
        bridge._loop_lag_tick(loop, state)
        assert loop.scheduled, "采样器异常后必须重锚续跑（自愈）"

    def test_bootstrap_schedules_first_tick(self) -> None:
        loop = _FakeLoop(5.0)
        bridge._loop_lag_bootstrap(loop)
        assert loop.scheduled[0][0] == pytest.approx(5.0 + bridge._LOOP_LAG_INTERVAL_S)

    def test_register_respects_env_off(self, monkeypatch) -> None:
        monkeypatch.setenv("EUREKA_BRIDGE_LOOP_LAG_PROFILE", "0")
        monkeypatch.setattr(bridge, "_loop_lag_sinks", [])
        monkeypatch.setattr(bridge, "_loop_lag_started", False)
        # env 关闭：不登记 sink、不启动采样器
        bridge._register_loop_lag_sink(object())
        assert bridge._loop_lag_sinks == []
        assert bridge._loop_lag_started is False


# =========================================================== BRG-133 executor/admission waits
@pytest.fixture
def bridge_server(monkeypatch):
    # 显式关闭 loop-lag 采样器，避免测试污染全局 loop / 无关线程。
    monkeypatch.setenv("EUREKA_BRIDGE_LOOP_LAG_PROFILE", "0")
    server = bridge._BoundedThreadingHTTPServer(("127.0.0.1", 0), bridge._BridgeHandler)
    try:
        yield server
    finally:
        try:
            server.server_close()
        except Exception:  # noqa: BLE001
            pass


def _wait_for(predicate, timeout: float = 3.0, interval: float = 0.01) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    return predicate()


class TestExecutorAdmissionWait:
    def test_worker_slot_records_executor_wait(self, bridge_server) -> None:
        m = bridge_server._metrics
        assert m.snapshot()["queueProfile"]["executorWaitCount"] == 0
        bridge_server._acquire_worker_slot()
        bridge_server._release_worker_slot()
        assert m.snapshot()["queueProfile"]["executorWaitCount"] == 1

    def test_conn_slot_records_executor_wait(self, bridge_server) -> None:
        if bridge_server._conn_slot is None:
            pytest.skip("本环境未启用 per-request 槽模式")
        m = bridge_server._metrics
        bridge_server._acquire_conn_slot()
        bridge_server._release_conn_slot()
        assert m.snapshot()["queueProfile"]["executorWaitCount"] == 1

    def test_process_request_records_admission_wait(self, bridge_server) -> None:
        m = bridge_server._metrics
        # 只验证打点：把实际请求线程体替换为空操作（不碰网络/handler）。
        bridge_server.process_request_thread = lambda request, addr: None
        bridge_server.process_request(object(), ("127.0.0.1", 0))
        assert _wait_for(lambda: m.snapshot()["queueProfile"]["admissionWaitCount"] >= 1)
        # enter_queue / leave_queue 成对：admission 窗口后队列深度归零
        assert _wait_for(lambda: m.snapshot()["queueDepth"] == 0)
