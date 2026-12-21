# -*- coding: utf-8 -*-
"""模块17 #6 验收：`/healthz` 增 `comm` 块（add-only，纯缓存读）；`kernelChannel` 语义不变。

位置：`u0_http_bridge._handle_healthz`
契约：`.trae/documents/20261212_模块17_波动非死亡_连接韧性架构.md` §二 A2 / §八 #6。
- add-only：新增 `payload["comm"]`，不改既有字段/语义；`kernelChannel` 仍 up/down/unknown。
- A2 纯缓存读：healthz 读面**绝不**触发 comm_health 采样器（观测通道 != 被观测通道）。
- 桥只重连核、不杀核（本块仅观测，不产生动作）。
"""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace
from unittest import mock

_PACKAGE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.comm_health as comm_health  # noqa: E402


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


def _quiet_patches():
    return [
        mock.patch.object(bridge, "b7_healthz_block", lambda: None),
        mock.patch.object(bridge, "kernel_backend_healthz_block", lambda: {}),
        mock.patch.object(bridge, "kernel_timing_healthz_block", lambda: {}),
        mock.patch.object(bridge, "_get_anchor_d2", lambda: None),
        mock.patch.object(bridge, "anchor_index_status",
                          lambda: {"enabled": False, "degraded": False}),
        mock.patch.object(bridge, "governance_ledger_health",
                          lambda: {"status": "uninitialized"}),
        mock.patch.object(bridge._kernel_cfg, "prewarm_state", lambda: {"status": "ready"}),
        mock.patch.object(
            bridge._kernel_cfg,
            "prewarm_healthz_block",
            lambda: {"status": "ready", "complete": True},
        ),
    ]


def _call_healthz() -> dict:
    h = _FakeHandler()
    h.server = SimpleNamespace(_metrics=None)
    patches = _quiet_patches()
    for p in patches:
        p.start()
    try:
        bridge._BridgeHandler._handle_healthz(h, {})
    finally:
        for p in reversed(patches):
            p.stop()
    return h.last()


def _assert(observed, expected, counterfactual):
    """两跑制：反事实断言可红 + 正向断言必须通过（轻量版，无需落盘 harness）。"""
    assert counterfactual != expected
    try:
        assert observed == counterfactual
    except AssertionError:
        pass
    else:  # pragma: no cover - 反事实必须失败
        raise AssertionError("red-first proof failed: counterfactual did not raise")
    assert observed == expected, "observed=%r expected=%r" % (observed, expected)


def test_healthz_adds_comm_block_and_keeps_kernel_channel():
    comm_health.reset()
    try:
        comm_health.register_channel("bridge_to_kernel", "bridge<->kernel")
        comm_health.report_rtt("bridge_to_kernel", 12.5, ok=True)
        before = comm_health.snapshot()
        resp = _call_healthz()
        after = comm_health.snapshot()
    finally:
        comm_health.reset()

    assert resp["status"] == 200, "healthz 必须恒 200（N1 = 桥自身死活）"
    data = resp["payload"]["data"]

    # add-only 新块存在（RED 反事实 = 改动前无 comm 键 → 断言可红）。
    _assert("comm" in data, True, False)
    comm = data["comm"]
    _assert(isinstance(comm.get("channels"), dict), True, False)
    _assert("threshold_version" in comm, True, False)
    _assert("asOfMs" in comm, True, False)
    # 纯缓存读：信号来自 report，不含同步探测（A2）。
    _assert("bridge_to_kernel" in comm["channels"], True, False)
    _assert(
        comm["channels"]["bridge_to_kernel"].get("rtt_ms"),
        12.5,
        None,
    )
    _assert(
        comm["channels"]["bridge_to_kernel"].get("state"),
        "healthy",
        "slow",
    )
    # 模块17 A 轴映射/校验已入 comm 块（add-only）。
    _assert("transport_health" in comm, True, False)
    _assert(
        comm["transport_health"]["channels"].get("bridge_to_kernel"),
        "normal",
        None,
    )

    # 既有 kernelChannel 语义不变（up/down/unknown）。
    _assert(data.get("kernelChannel") in {"up", "down", "unknown"}, True, False)

    # A2：healthz 读面绝不触发采样器（before/after 采样计数一致）。
    _assert(
        comm_health.get_registry().sampler_invocations(),
        0,
        1,
    )
    # before/after 快照的 sampled_at 不应因 healthz 读取而推进（无探测）。
    _assert(
        after["bridge_to_kernel"]["sampled_at_ms"],
        before["bridge_to_kernel"]["sampled_at_ms"],
        -1,
    )


def test_unwired_bridge_to_kernel_is_explicit_unknown_not_fake_health() -> None:
    """无真实采样时 bridge_to_kernel 只给显式 unknown；down 不得映射 slow，更不得 disconnected。"""
    comm_health.reset()
    try:
        mod = bridge.comm_healthz_block({"status": "down"})
        chan = mod["channels"]["bridge_to_kernel"]
        assert chan["state"] == "unknown", chan
        assert chan["state"] != "slow" and chan["state"] != "healthy"
        assert chan["state"] != "dead"
        assert "transport_health" in mod
        assert mod["transport_health"]["channels"].get("bridge_to_kernel") == "abnormal"
    finally:
        comm_health.reset()


def test_real_sample_not_overwritten_by_kernel_channel_projection() -> None:
    comm_health.reset()
    try:
        comm_health.register_channel("bridge_to_kernel", "bridge<->kernel")
        comm_health.report_rtt("bridge_to_kernel", 20.0, ok=True)
        before = comm_health.snapshot()["bridge_to_kernel"]["sampled_at_ms"]
        mod = bridge.comm_healthz_block({"status": "down"})
        chan = mod["channels"]["bridge_to_kernel"]
        assert chan["state"] == "healthy"
        assert chan["rtt_ms"] == 20.0
        assert chan["sampled_at_ms"] == before
    finally:
        comm_health.reset()


def test_healthz_comm_block_is_fail_soft():
    """comm_health 读面异常时 healthz 仍 200，返回 fail-soft 空块（不 5xx）。"""
    with mock.patch.object(
        bridge, "comm_healthz_block", side_effect=RuntimeError("injected comm failure")
    ):
        resp = _call_healthz()
    assert resp["status"] == 200
    data = resp["payload"]["data"]
    assert "comm" in data
    assert data["comm"]["channels"] == {}
    assert "error" in data["comm"]
