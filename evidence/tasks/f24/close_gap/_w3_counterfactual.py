# -*- coding: utf-8 -*-
"""W3 红先证反事实：fake `_SseFlowHandler` 缺 `server`（置 None）时，
`_sse_flow` 必须在 `self.server._metrics` 处失败（AttributeError）。

期望：非零退出 + AttributeError（证明 server 替身是承重的，不是恒真）。
"""
from __future__ import annotations

import asyncio
import os
import sys

ROOT = r"D:\eureka_agent"
MODULES = os.path.join(ROOT, "modules")
MOD0 = os.path.join(MODULES, "模块0_核适配层")
for p in (MODULES, MOD0):
    if p not in sys.path:
        sys.path.insert(0, p)

import test_u0_timing as timing_test  # noqa: E402
import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402

Fake = timing_test.TestT17BridgeSseReconnect._FakeStreamHandle
evt_a1 = {"type": "session.next.text.delta", "sessionID": "ses_t17", "data": {"delta": "A1"}}
evt_b1 = {"type": "session.next.text.delta", "sessionID": "ses_t17", "data": {"delta": "B1"}}
handles = [Fake([evt_a1]), Fake([evt_b1], block_after=True)]
calls = {"n": 0}


async def _fake_connect():
    calls["n"] += 1
    return handles[min(calls["n"] - 1, len(handles) - 1)]


old_connect = bridge.connect_event_stream
old_interval = bridge.SSE_CLIENT_CHECK_INTERVAL_MS
old_delay = kernel.RECONNECT_BASE_DELAY
bridge.connect_event_stream = _fake_connect
bridge.SSE_CLIENT_CHECK_INTERVAL_MS = 5
kernel.RECONNECT_BASE_DELAY = 0.01
try:
    handler = timing_test._SseFlowHandler(close_after_checks=20)
    del handler.server  # 反事实：撤销 server 替身（缺属性 → self.server 属性查找即失败）
    asyncio.run(handler._sse_flow("ses_t17"))
finally:
    bridge.connect_event_stream = old_connect
    bridge.SSE_CLIENT_CHECK_INTERVAL_MS = old_interval
    kernel.RECONNECT_BASE_DELAY = old_delay

print("UNEXPECTED: _sse_flow returned without AttributeError (counterfactual not red)")
sys.exit(3)
