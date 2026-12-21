# -*- coding: utf-8 -*-
"""模块0 桥 P1 健壮性加固红先证测试（2026-12-16）。

覆盖：
A. `/healthz.readiness`（add-only、纯缓存读）：
   - ready 基线；loop lag 两级；核通道 down / unknown / stale；
   - 核空闲 stale→unknown 但 `comm.bridge_to_kernel=healthy` 有真实 sample 时仍 ready；
   - worker / sse 饱和 degraded；queueDepth 两级；build stale degraded；
   - 异常降级仍 200；builder 不触发采样器。
B. prewarm 陈旧快照：
   - `prewarm_healthz_block` add-only 时间戳 / age / stale 字段，旧字段保留；
   - 旧 incomplete 快照标 stale，新 incomplete 不标；
   - `prewarm()` 对 incomplete 可重试并转 complete，complete 后幂等；
   - 桥 `_prewarm_shared_client` 有界重试到 complete / 到次数上限即停。
"""

from __future__ import annotations

import asyncio
import os
import sys
import time
from types import SimpleNamespace
from unittest import mock

import pytest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402


def _now_ms() -> int:
    return int(time.time() * 1000)


def _channel(status: str, checked_at_ms: int) -> dict:
    return {
        "status": status,
        "baseUrl": "http://127.0.0.1:23336",
        "checkedAtMs": checked_at_ms,
        "reanchorCount": 0,
    }


def _kb(status: str = "up", health=True) -> dict:
    return {
        "backend": "prokaryon",
        "base_url": "http://127.0.0.1:23336",
        "source": "explicit",
        "health": health,
        "strict": True,
        "state": status,
    }


def _comm(chan_state: str = "healthy", sampled_at_ms=None) -> dict:
    now = _now_ms()
    if sampled_at_ms is None and chan_state == "healthy":
        sampled_at_ms = now
    chan = {
        "channel_id": "bridge_to_kernel",
        "state": chan_state,
        "reason": "test",
        "sampled_at_ms": sampled_at_ms,
    }
    return {
        "threshold_version": "comm-health/1",
        "asOfMs": now,
        "channels": {"bridge_to_kernel": chan},
        "transport_health": {"channel_id": "bridge_to_kernel", "state": "normal", "channels": {}},
    }


def _build(stale: bool = False) -> dict:
    return {
        "started_at_ms": 0,
        "loaded_mtime_max_ms": 0,
        "current_mtime_max_ms": 0,
        "stale": stale,
        "loaded_fingerprint": "test",
        "contract_version": "test",
        "modules": {},
    }


def _counters(**overrides) -> dict:
    base = {
        "queueDepth": 0,
        "queueDepthMax": 0,
        "workerBusy": 0,
        "workerCapacity": 24,
        "sseClientBusy": 0,
        "sseClientCapacity": 48,
        "queueProfile": {
            "loopLagP50Ms": 5.0,
            "loopLagP95Ms": 12.0,
            "loopLagCount": 10,
        },
    }
    qp = dict(base["queueProfile"])
    qp.update(overrides.pop("queueProfile", {}) or {})
    base.update(overrides)
    base["queueProfile"] = qp
    return base


class _FakeMetrics:
    def __init__(self, snapshot: dict) -> None:
        self._snapshot = snapshot

    def snapshot(self) -> dict:
        return dict(self._snapshot)


class _FakeHandler:
    def __init__(self) -> None:
        self.sent: list[dict] = []

    def _send_json(self, status: int, payload, extra_headers=None) -> None:
        self.sent.append({"status": status, "payload": payload, "headers": extra_headers})

    def _send_success(self, result) -> None:
        self._send_json(200, None if result is None else {"data": result})

    def last(self) -> dict:
        assert self.sent, "handler 未写入任何响应（观测动作未发生）"
        return self.sent[-1]


def _call_healthz(
    *,
    channel: dict | None = None,
    kb: dict | None = None,
    comm: dict | None = None,
    build: dict | None = None,
    counters: dict | None = None,
    prewarm_block: dict | None = None,
    extra_patches=None,
) -> dict:
    now = _now_ms()
    channel = channel if channel is not None else _channel("up", now)
    kb = kb if kb is not None else _kb("up", True)
    comm = comm if comm is not None else _comm("healthy", now)
    build = build if build is not None else _build(False)
    counters = counters if counters is not None else _counters()
    prewarm_block = prewarm_block if prewarm_block is not None else {
        "status": "complete", "complete": True, "incomplete": False,
        "prewarm_incomplete": False,
    }
    kernel.KERNEL_CHANNEL_STATE = dict(channel)
    h = _FakeHandler()
    h.server = SimpleNamespace(_metrics=_FakeMetrics(counters))
    patches = [
        mock.patch.object(bridge, "b7_healthz_block", lambda: None),
        mock.patch.object(bridge, "f34_guard_healthz_block", lambda: {"enabled": False, "reason": "test"}),
        mock.patch.object(bridge, "kernel_backend_healthz_block", lambda: dict(kb)),
        mock.patch.object(bridge, "kernel_timing_healthz_block", lambda: {}),
        mock.patch.object(bridge, "comm_healthz_block", lambda ch=None: comm),
        mock.patch.object(bridge, "_get_anchor_d2", lambda: None),
        mock.patch.object(bridge, "anchor_index_status", lambda: {"enabled": False, "degraded": False}),
        mock.patch.object(bridge, "governance_ledger_health", lambda: {"status": "uninitialized"}),
        mock.patch.object(bridge, "bridge_build_block", lambda: dict(build)),
        mock.patch.object(bridge._kernel_cfg, "prewarm_state", lambda: {"status": "complete"}),
        mock.patch.object(bridge._kernel_cfg, "prewarm_healthz_block", lambda: dict(prewarm_block)),
    ]
    for name, fn in (extra_patches or {}).items():
        patches.append(mock.patch.object(bridge, name, fn))
    for p in patches:
        p.start()
    try:
        bridge._BridgeHandler._handle_healthz(h, {})
    finally:
        for p in reversed(patches):
            p.stop()
    return h.last()


# ---- A. readiness ---------------------------------------------------------

def test_readiness_ready_happy_path() -> None:
    resp = _call_healthz()
    assert resp["status"] == 200
    rd = resp["payload"]["data"]["readiness"]
    assert rd["ready"] is True
    assert rd["state"] == "ready"
    assert rd["reasons"] == []
    assert isinstance(rd["asOfMs"], int)
    assert rd["thresholdVersion"] == "bridge-readiness/1"
    assert isinstance(rd["signals"], dict)


def test_readiness_loop_lag_degraded_and_critical() -> None:
    degraded = _call_healthz(counters=_counters(queueProfile={"loopLagP95Ms": 300.0}))
    rd = degraded["payload"]["data"]["readiness"]
    assert rd["state"] == "degraded" and rd["ready"] is False
    assert "loop_lag_p95_high" in rd["reasons"]

    critical = _call_healthz(counters=_counters(queueProfile={"loopLagP95Ms": 1500.0}))
    rd2 = critical["payload"]["data"]["readiness"]
    assert rd2["state"] == "unready"
    assert "loop_lag_p95_critical" in rd2["reasons"]


def test_readiness_kernel_idle_unknown_with_comm_healthy_is_ready() -> None:
    now = _now_ms()
    data = _call_healthz(
        channel=_channel("unknown", now),
        kb=_kb("unknown", None),
        comm=_comm("healthy", now),
    )["payload"]["data"]
    assert data["readiness"]["state"] == "ready"
    assert data["readiness"]["ready"] is True
    assert data["readiness"]["reasons"] == []


def test_readiness_kernel_unknown_without_comm_healthy_is_unready() -> None:
    now = _now_ms()
    comm = _comm("unknown", None)
    data = _call_healthz(
        channel=_channel("unknown", now),
        kb=_kb("unknown", None),
        comm=comm,
    )["payload"]["data"]
    rd = data["readiness"]
    assert rd["state"] == "unready" and rd["ready"] is False
    assert "kernel_channel_unavailable" in rd["reasons"]


def test_readiness_kernel_down_is_unready() -> None:
    now = _now_ms()
    data = _call_healthz(
        channel=_channel("down", now),
        kb=_kb("down", False),
        comm=_comm("unknown", None),
    )["payload"]["data"]
    rd = data["readiness"]
    assert rd["state"] == "unready"
    assert "kernel_channel_down" in rd["reasons"]


def test_readiness_stale_kernel_unready_unless_comm_healthy() -> None:
    old = _now_ms() - 120_000
    stale_only = _call_healthz(
        channel=_channel("up", old),
        kb=_kb("unknown", None),
        comm=_comm("unknown", None),
    )["payload"]["data"]
    rd = stale_only["readiness"]
    assert rd["state"] == "unready"
    assert "kernel_channel_stale" in rd["reasons"]

    stale_but_comm = _call_healthz(
        channel=_channel("up", old),
        kb=_kb("unknown", None),
        comm=_comm("healthy", _now_ms()),
    )["payload"]["data"]
    assert stale_but_comm["readiness"]["state"] == "ready"


def test_readiness_worker_and_sse_saturation_degraded() -> None:
    data = _call_healthz(counters=_counters(workerBusy=24, sseClientBusy=48))["payload"]["data"]
    rd = data["readiness"]
    assert rd["state"] == "degraded" and rd["ready"] is False
    assert "worker_saturated" in rd["reasons"]
    assert "sse_saturated" in rd["reasons"]


def test_readiness_queue_depth_two_levels() -> None:
    degraded = _call_healthz(counters=_counters(queueDepth=8))["payload"]["data"]["readiness"]
    assert degraded["state"] == "degraded"
    assert "queue_backlog" in degraded["reasons"]

    critical = _call_healthz(counters=_counters(queueDepth=32))["payload"]["data"]["readiness"]
    assert critical["state"] == "unready"
    assert "queue_backlog_critical" in critical["reasons"]


def test_readiness_build_stale_degraded() -> None:
    data = _call_healthz(build=_build(True))["payload"]["data"]
    rd = data["readiness"]
    assert rd["state"] == "degraded"
    assert "build_stale" in rd["reasons"]


def test_readiness_exception_degrades_and_healthz_stays_200() -> None:
    def _boom(*_a, **_k):
        raise RuntimeError("readiness boom")

    resp = _call_healthz(extra_patches={"build_readiness_block": _boom})
    assert resp["status"] == 200
    rd = resp["payload"]["data"]["readiness"]
    assert rd["ready"] is False
    assert rd["state"] == "degraded"
    assert any(str(r).startswith("readiness_error:RuntimeError") for r in rd["reasons"])


def test_readiness_builder_is_pure_cache_read_no_sampler() -> None:
    payload = {
        "kernelChannel": "up",
        "kernelChannelSource": "kernel_channel",
        "comm": _comm("healthy", _now_ms()),
        "build": _build(False),
        "bridgeCounters": _counters(),
    }
    with mock.patch("模块0_核适配层.comm_health.collect_once",
                    side_effect=AssertionError("readiness 触发了采样器")):
        rd = bridge.build_readiness_block(payload, now_ms=_now_ms())
    assert rd["state"] == "ready"


# ---- B. prewarm -----------------------------------------------------------

class _PrewarmStateGuard:
    def __enter__(self):
        self._saved = {
            k: (dict(v) if isinstance(v, dict) else list(v) if isinstance(v, list) else v)
            for k, v in kernel._PREWARM_STATE.items()
        }
        self._done = kernel._PREWARM_DONE.is_set()
        return self

    def __exit__(self, *_exc):
        with kernel._PREWARM_LOCK:
            kernel._PREWARM_STATE.clear()
            kernel._PREWARM_STATE.update(self._saved)
        if self._done:
            kernel._PREWARM_DONE.set()
        else:
            kernel._PREWARM_DONE.clear()
        return False


def _set_prewarm(**fields) -> None:
    with kernel._PREWARM_LOCK:
        kernel._PREWARM_STATE.update(fields)


def test_prewarm_healthz_block_adds_time_fields_and_keeps_old() -> None:
    with _PrewarmStateGuard():
        _set_prewarm(
            status="complete", complete=True, incomplete=False,
            started_at_ms=1000, finished_at_ms=2000, elapsed_ms=1.0,
            profiles={"default": 1.0}, errors=[],
        )
        block = kernel.prewarm_healthz_block()
        for key in ("status", "complete", "incomplete", "prewarm_incomplete",
                    "elapsed_ms", "profiles", "errors"):
            assert key in block
        assert block["status"] == "complete"
        assert block["started_at_ms"] == 1000
        assert block["finished_at_ms"] == 2000
        assert isinstance(block["captured_at_ms"], int)
        assert isinstance(block["age_ms"], int) and block["age_ms"] >= 0
        assert isinstance(block["stale_after_ms"], int)
        assert block["stale"] is False


def test_prewarm_old_incomplete_snapshot_marked_stale() -> None:
    now = kernel._prewarm_now_ms()
    with _PrewarmStateGuard():
        _set_prewarm(
            status="incomplete", complete=False, incomplete=True,
            started_at_ms=now - 121_000, finished_at_ms=now - 120_000,
            errors=["strict_not_ready:test"],
        )
        old_block = kernel.prewarm_healthz_block()
        assert old_block["prewarm_incomplete"] is True
        assert old_block["stale"] is True
        assert old_block["age_ms"] >= 120_000

        _set_prewarm(
            status="incomplete", complete=False, incomplete=True,
            started_at_ms=now - 10, finished_at_ms=now,
            errors=["strict_not_ready:test"],
        )
        fresh_block = kernel.prewarm_healthz_block()
        assert fresh_block["stale"] is False


def test_prewarm_retry_from_incomplete_and_complete_is_idempotent() -> None:
    with _PrewarmStateGuard():
        _set_prewarm(status="incomplete", complete=False, incomplete=True,
                     errors=["strict_not_ready:test"])
        client_calls = {"n": 0}

        def _fake_client(*_a, **_k):
            client_calls["n"] += 1
            return object()

        async def _fake_ready() -> str:
            return "http://127.0.0.1:23336"

        with mock.patch.object(kernel, "_prewarm_disabled", lambda: False), \
             mock.patch.object(kernel, "_is_strict_backend", lambda: True), \
             mock.patch.object(kernel, "_ensure_strict_ready", _fake_ready), \
             mock.patch.object(kernel, "_get_shared_client", _fake_client), \
             mock.patch.object(kernel, "_prewarm_sse_enabled", lambda: False):
            asyncio.run(kernel.prewarm())
            first = client_calls["n"]
            assert kernel.prewarm_state()["status"] == "complete"
            assert kernel.prewarm_healthz_block()["prewarm_incomplete"] is False
            assert first == 2

            asyncio.run(kernel.prewarm())
            assert client_calls["n"] == first, "complete 后重试必须幂等（不再构造）"


def test_prewarm_shared_client_bounded_retry_until_complete() -> None:
    calls = {"n": 0}

    def _fake_run_async(coro):
        calls["n"] += 1
        close = getattr(coro, "close", None)
        if callable(close):
            close()
        return None

    def _state():
        if calls["n"] >= 2:
            return {"status": "complete", "complete": True, "incomplete": False}
        return {"status": "incomplete", "complete": False, "incomplete": True,
                "errors": ["strict_not_ready:test"]}

    with mock.patch.object(bridge, "_run_async", _fake_run_async), \
         mock.patch.object(bridge._kernel_cfg, "prewarm_state", _state), \
         mock.patch.object(bridge, "_PREWARM_RETRY_MAX_ATTEMPTS", 4), \
         mock.patch.object(bridge, "_PREWARM_RETRY_BASE_DELAY_S", 0.0), \
         mock.patch.object(bridge, "_PREWARM_RETRY_MAX_DELAY_S", 0.0), \
         mock.patch.object(bridge, "_PREWARM_RETRY_MAX_TOTAL_S", 5.0):
        bridge._prewarm_shared_client()
    assert calls["n"] == 2


def test_prewarm_shared_client_stops_at_max_attempts() -> None:
    calls = {"n": 0}

    def _fake_run_async(coro):
        calls["n"] += 1
        close = getattr(coro, "close", None)
        if callable(close):
            close()
        return None

    def _state():
        return {"status": "incomplete", "complete": False, "incomplete": True,
                "errors": ["strict_not_ready:test"]}

    with mock.patch.object(bridge, "_run_async", _fake_run_async), \
         mock.patch.object(bridge._kernel_cfg, "prewarm_state", _state), \
         mock.patch.object(bridge, "_PREWARM_RETRY_MAX_ATTEMPTS", 3), \
         mock.patch.object(bridge, "_PREWARM_RETRY_BASE_DELAY_S", 0.0), \
         mock.patch.object(bridge, "_PREWARM_RETRY_MAX_DELAY_S", 0.0), \
         mock.patch.object(bridge, "_PREWARM_RETRY_MAX_TOTAL_S", 5.0):
        bridge._prewarm_shared_client()
    assert calls["n"] == 3
