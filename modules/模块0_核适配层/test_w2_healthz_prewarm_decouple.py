# -*- coding: utf-8 -*-
"""W2：`/healthz` 与 prewarm 解耦（R-4-b 反转的通道 A 覆盖）。

基线：`.trae/documents/20261204_模块0_prewarm暖机加速.md` 第六章 §6.1 W2 / §6.6。
语义（解耦后）：
- `/healthz` **不再等待预热完成**——arming/warming 时立即返回 200（N1 = 桥自身死活）。
- 仍保留 `payload["prewarm"] = prewarm_healthz_block()`，`prewarm_incomplete` 可观测。
- 观测异常绝不使 healthz 变 5xx（保留 error 块）。

红先证（两跑制）：本文件在**旧实现**（健康闸门有界等待 `wait_prewarm_ready`）下，
等待行为用例 RED；切换为解耦实现后 GREEN。命令与产物见
`test_reports/prewarm_opt/leafW2/`。

运行：python -m pytest modules/模块0_核适配层/test_w2_healthz_prewarm_decouple.py -q
"""

from __future__ import annotations

import os
import sys
import time
from types import SimpleNamespace
from unittest import mock

_PACKAGE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402


class _FakeHandler:
    """最小 handler IO 面：只提供 _handle_healthz 实际用到的落点。"""

    def __init__(self) -> None:
        self.sent: list[dict] = []

    def _send_json(self, status: int, payload, extra_headers=None) -> None:
        self.sent.append({"status": status, "payload": payload, "headers": extra_headers})

    def _send_success(self, result) -> None:
        self._send_json(200, None if result is None else {"data": result})

    def last(self) -> dict:
        assert self.sent, "handler 未写入任何响应（观测动作未发生）"
        return self.sent[-1]


def _quiet_healthz_deps(*, prewarm_state, prewarm_block, wait_spy=None):
    """屏蔽 healthz 其他观测面，仅暴露被测 prewarm 闸门。"""
    return [
        mock.patch.object(bridge, "b7_healthz_block", lambda: None),
        mock.patch.object(bridge, "kernel_backend_healthz_block", lambda: {}),
        mock.patch.object(bridge, "kernel_timing_healthz_block", lambda: {}),
        mock.patch.object(bridge, "_get_anchor_d2", lambda: None),
        mock.patch.object(bridge, "anchor_index_status",
                          lambda: {"enabled": False, "degraded": False}),
        mock.patch.object(bridge, "governance_ledger_health",
                          lambda: {"status": "uninitialized"}),
        mock.patch.object(bridge._kernel_cfg, "prewarm_state", prewarm_state),
        mock.patch.object(bridge._kernel_cfg, "prewarm_healthz_block", prewarm_block),
    ] + ([mock.patch.object(bridge._kernel_cfg, "wait_prewarm_ready", wait_spy)]
         if wait_spy is not None else [])


def _call_healthz(patches) -> dict:
    h = _FakeHandler()
    h.server = SimpleNamespace(_metrics=None)
    for p in patches:
        p.start()
    try:
        bridge._BridgeHandler._handle_healthz(h, {})
    finally:
        for p in reversed(patches):
            p.stop()
    return h.last()


def test_healthz_does_not_call_wait_for_warming_prewarm():
    """解耦核心：warming 时不得调用同步等待（旧实现会调用 ⇒ RED）。"""
    calls: list = []

    def _wait_spy(timeout_ms=None):
        calls.append(timeout_ms)
        return {"ready": True, "complete": False, "prewarm_incomplete": True}

    patches = _quiet_healthz_deps(
        prewarm_state=lambda: {"status": "warming"},
        prewarm_block=lambda: {"status": "warming", "complete": False,
                               "incomplete": True, "prewarm_incomplete": True},
        wait_spy=_wait_spy,
    )
    resp = _call_healthz(patches)

    assert resp["status"] == 200, "healthz 必须恒 200（N1 语义）"
    data = resp["payload"]["data"]
    assert data["prewarm"]["prewarm_incomplete"] is True, "prewarm_incomplete 必须可观测"
    assert calls == [], "warming 时 healthz 不得同步等待预热（wait_prewarm_ready 调用 %r）" % calls


def test_healthz_warming_returns_within_immediate_budget():
    """行为级红线：即便预热在途，healthz 也不得因等待而拖慢（旧实现阻塞 ⇒ RED）。"""
    def _slow_wait(timeout_ms=None):
        time.sleep(1.5)
        return {"ready": True, "complete": False, "prewarm_incomplete": True}

    patches = _quiet_healthz_deps(
        prewarm_state=lambda: {"status": "warming"},
        prewarm_block=lambda: {"status": "warming", "complete": False,
                               "incomplete": True, "prewarm_incomplete": True},
        wait_spy=_slow_wait,
    )
    started = time.perf_counter()
    resp = _call_healthz(patches)
    elapsed = time.perf_counter() - started

    assert resp["status"] == 200
    assert elapsed < 0.5, (
        "healthz 在 warming 时应立即返回，实测 %.3fs（旧实现有界等待会 ≥1.5s）" % elapsed
    )


def test_healthz_prewarm_block_still_exposed_when_warming():
    """add-only 保留：解耦后 prewarm 块仍可读，消费方可自行判断就绪。"""
    patches = _quiet_healthz_deps(
        prewarm_state=lambda: {"status": "warming"},
        prewarm_block=lambda: {"status": "warming", "complete": False,
                               "incomplete": True, "prewarm_incomplete": True,
                               "elapsed_ms": 12.3, "profiles": {}, "errors": []},
    )
    resp = _call_healthz(patches)
    block = resp["payload"]["data"]["prewarm"]
    assert block["status"] == "warming"
    assert block["complete"] is False
    assert block["prewarm_incomplete"] is True


def test_healthz_complete_prewarm_reports_complete():
    patches = _quiet_healthz_deps(
        prewarm_state=lambda: {"status": "complete"},
        prewarm_block=lambda: {"status": "complete", "complete": True,
                               "incomplete": False, "prewarm_incomplete": False},
    )
    resp = _call_healthz(patches)
    assert resp["status"] == 200
    assert resp["payload"]["data"]["prewarm"]["complete"] is True


def test_healthz_prewarm_exception_keeps_200_and_error_block():
    """观测面异常绝不使 healthz 5xx；保留 error 块。"""
    def _boom():
        raise RuntimeError("prewarm boom")

    patches = _quiet_healthz_deps(
        prewarm_state=lambda: {"status": "warming"},
        prewarm_block=_boom,
    )
    resp = _call_healthz(patches)
    assert resp["status"] == 200, "异常不得使 healthz 变 5xx"
    block = resp["payload"]["data"]["prewarm"]
    assert block["status"] == "error"
    assert block["prewarm_incomplete"] is True
