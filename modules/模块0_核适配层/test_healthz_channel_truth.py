# -*- coding: utf-8 -*-
"""桥 `/healthz` 核通道真值修复（kernelChannel / kernelCheckedAtMs）。

对应变更档：20261215_模块0_桥healthz通道真值修复.md

覆盖（红先证 → GREEN）：
- mark_kernel_channel_up 成功请求刷新 checkedAtMs（含 1s 轻节流）；
- _ensure_strict_ready 的 cached=False / fresh probe 失败两条路径记 channel=down
  （checkedAtMs 新鲜），成功路径记 up；
- strict reanchor 节流命中仍记 down；
- healthz 读侧一致性护栏：backend down 压过 channel up；陈旧 up 无后端佐证降级 unknown；
  新鲜 up 保留；add-only kernelChannelAgeMs / kernelChannelSource；comm 块收到有效状态。

运行方式：在模块目录下执行 `python test_healthz_channel_truth.py`。
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
from types import SimpleNamespace
from unittest import mock

import httpx

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402
import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402


def _now_ms() -> int:
    return int(time.time() * 1000)


def _channel(status: str, checked_at_ms: int) -> dict:
    return {
        "status": status,
        "baseUrl": "http://127.0.0.1:23336",
        "checkedAtMs": checked_at_ms,
        "reanchorCount": 0,
    }


class StrictChannelSourceTests(unittest.TestCase):
    """源头修复：channel 状态与 checkedAtMs 真值。"""

    def setUp(self) -> None:
        self._saved_env_backend = os.environ.get("EUREKA_KERNEL_BACKEND")
        self._saved_env_base = os.environ.get("EUREKA_KERNEL_BASE_URL")
        self._saved_health = dict(kernel._BACKEND_HEALTH)
        self._saved_channel = dict(kernel.KERNEL_CHANNEL_STATE)
        self._saved_last_attempt = kernel._reanchor_last_attempt
        self._saved_probe = kernel._async_base_health_ok
        kernel._BACKEND_HEALTH.clear()

    def tearDown(self) -> None:
        kernel._BACKEND_HEALTH.clear()
        kernel._BACKEND_HEALTH.update(self._saved_health)
        kernel.KERNEL_CHANNEL_STATE = dict(self._saved_channel)
        kernel._reanchor_last_attempt = self._saved_last_attempt
        kernel._async_base_health_ok = self._saved_probe
        if self._saved_env_backend is None:
            os.environ.pop("EUREKA_KERNEL_BACKEND", None)
        else:
            os.environ["EUREKA_KERNEL_BACKEND"] = self._saved_env_backend
        if self._saved_env_base is None:
            os.environ.pop("EUREKA_KERNEL_BASE_URL", None)
        else:
            os.environ["EUREKA_KERNEL_BASE_URL"] = self._saved_env_base

    def _strict_env(self) -> str:
        base = "http://127.0.0.1:23336"
        os.environ["EUREKA_KERNEL_BACKEND"] = "prokaryon"
        os.environ["EUREKA_KERNEL_BASE_URL"] = base
        return base

    def test_mark_up_refreshes_checked_at_ms_when_up(self) -> None:
        """旧行为反例：status 已是 up 时 checkedAtMs 冻结（应刷新）。"""
        old_ms = _now_ms() - 5000
        kernel.KERNEL_CHANNEL_STATE = _channel("up", old_ms)
        before = _now_ms()
        kernel.mark_kernel_channel_up()
        state = kernel.KERNEL_CHANNEL_STATE
        self.assertEqual(state["status"], "up")
        self.assertGreaterEqual(
            state["checkedAtMs"], before,
            "RED: up 状态下成功请求也必须刷新 checkedAtMs（旧行为冻结为 %d）" % old_ms,
        )

    def test_mark_up_is_light_throttled_within_one_second(self) -> None:
        """轻节流：1s 内不换代 dict；超过节流窗后刷新。"""
        fresh_ms = _now_ms()
        state = _channel("up", fresh_ms)
        kernel.KERNEL_CHANNEL_STATE = state
        kernel.mark_kernel_channel_up()
        self.assertIs(
            kernel.KERNEL_CHANNEL_STATE, state,
            "节流窗口内不应每请求换 dict",
        )

        stale_ms = _now_ms() - 5000
        kernel.KERNEL_CHANNEL_STATE = _channel("up", stale_ms)
        before = _now_ms()
        kernel.mark_kernel_channel_up()
        self.assertGreaterEqual(
            kernel.KERNEL_CHANNEL_STATE["checkedAtMs"], before,
            "RED: 超过节流窗后必须刷新 checkedAtMs",
        )

    def test_strict_cached_false_marks_channel_down(self) -> None:
        """旧行为反例：cached=False 分支 raise 但不更新 channel（应 down）。"""
        base = self._strict_env()
        kernel._BACKEND_HEALTH[base] = {"ok": False, "checkedAtMs": _now_ms()}
        kernel.KERNEL_CHANNEL_STATE = _channel("up", _now_ms() - 60000)
        before = _now_ms()
        with self.assertRaises(kernel.KernelConnectionError):
            asyncio.run(kernel._ensure_strict_ready())
        state = kernel.KERNEL_CHANNEL_STATE
        self.assertEqual(state["status"], "down", "RED: cached=False 必须同步 channel=down")
        self.assertGreaterEqual(state["checkedAtMs"], before, "down 也必须刷新 checkedAtMs")
        self.assertEqual(state["baseUrl"], base)

    def test_strict_fresh_probe_failure_marks_channel_down(self) -> None:
        """旧行为反例：fresh probe 失败只写 backend health，不写 channel（应 down）。"""
        base = self._strict_env()
        kernel.KERNEL_CHANNEL_STATE = _channel("up", _now_ms() - 60000)

        async def _false(_base: str) -> bool:
            return False

        kernel._async_base_health_ok = _false
        before = _now_ms()
        with self.assertRaises(kernel.KernelConnectionError):
            asyncio.run(kernel._ensure_strict_ready())
        state = kernel.KERNEL_CHANNEL_STATE
        self.assertEqual(state["status"], "down", "RED: fresh probe 失败必须同步 channel=down")
        self.assertGreaterEqual(state["checkedAtMs"], before)
        self.assertIs(kernel._BACKEND_HEALTH[base]["ok"], False)

    def test_strict_success_marks_channel_up(self) -> None:
        """成功路径：fresh probe ok 后 channel=up 且 checkedAtMs 新鲜。"""
        base = self._strict_env()
        kernel.KERNEL_CHANNEL_STATE = _channel("down", _now_ms() - 60000)

        async def _true(_base: str) -> bool:
            return True

        kernel._async_base_health_ok = _true
        before = _now_ms()
        got = asyncio.run(kernel._ensure_strict_ready())
        self.assertEqual(got, base)
        state = kernel.KERNEL_CHANNEL_STATE
        self.assertEqual(state["status"], "up", "RED: strict 成功路径必须同步 channel=up")
        self.assertGreaterEqual(state["checkedAtMs"], before)
        self.assertIs(kernel._BACKEND_HEALTH[base]["ok"], True)

    def test_strict_reanchor_throttled_still_marks_down(self) -> None:
        """旧行为反例：strict 重锚节流命中先 return，channel 停留 up（应仍记 down）。"""
        base = self._strict_env()
        kernel.KERNEL_CHANNEL_STATE = _channel("up", _now_ms() - 60000)
        kernel._reanchor_last_attempt = time.monotonic()
        before = _now_ms()
        result = asyncio.run(kernel.reanchor_kernel_base("unit-test-throttled"))
        self.assertIsNone(result)
        state = kernel.KERNEL_CHANNEL_STATE
        self.assertEqual(state["status"], "down", "RED: 节流命中也不得掩盖通道 down")
        self.assertGreaterEqual(state["checkedAtMs"], before)
        self.assertIs(kernel._BACKEND_HEALTH[base]["ok"], False)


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


class HealthzChannelTruthTests(unittest.TestCase):
    """healthz 读侧一致性护栏（兜底）+ add-only 观测字段。"""

    def setUp(self) -> None:
        self._saved_channel = dict(kernel.KERNEL_CHANNEL_STATE)
        self._captured: list[object] = []

    def tearDown(self) -> None:
        kernel.KERNEL_CHANNEL_STATE = dict(self._saved_channel)

    def _handle(self, kb: dict, channel: dict) -> dict:
        kernel.KERNEL_CHANNEL_STATE = channel

        def _fake_comm(ch=None):
            self._captured.append(ch)
            return {"threshold_version": None, "asOfMs": _now_ms(), "channels": {}}

        patches = [
            mock.patch.object(bridge, "b7_healthz_block", lambda: None),
            mock.patch.object(bridge, "kernel_backend_healthz_block", lambda: dict(kb)),
            mock.patch.object(bridge, "kernel_timing_healthz_block", lambda: {}),
            mock.patch.object(bridge, "comm_healthz_block", _fake_comm),
            mock.patch.object(bridge, "_get_anchor_d2", lambda: None),
            mock.patch.object(bridge, "anchor_index_status",
                              lambda: {"enabled": False, "degraded": False}),
            mock.patch.object(bridge, "governance_ledger_health",
                              lambda: {"status": "uninitialized"}),
            mock.patch.object(bridge._kernel_cfg, "prewarm_state",
                              lambda: {"status": "ready"}),
            mock.patch.object(bridge._kernel_cfg, "prewarm_healthz_block",
                              lambda: {"status": "ready", "complete": True}),
        ]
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

    def test_backend_down_overrides_channel_up(self) -> None:
        """旧行为反例：backend down 与 channel up 同载荷矛盾（应输出 down）。"""
        now = _now_ms()
        kb = {"backend": "prokaryon", "base_url": "http://127.0.0.1:23336",
              "source": "explicit", "health": False, "strict": True, "state": "down"}
        resp = self._handle(kb, _channel("up", now))
        self.assertEqual(resp["status"], 200, "N1：/healthz 恒 200")
        data = resp["payload"]["data"]
        self.assertEqual(data["kernelChannel"], "down",
                         "RED: backend health=false/down 时 channel 不得仍报 up")
        self.assertEqual(data["kernelChannelSource"], "healthz_guard:kernel_backend_down")
        self.assertEqual(data["kernelCheckedAtMs"], now)
        self.assertIsInstance(data["kernelChannelAgeMs"], int)
        self.assertGreaterEqual(data["kernelChannelAgeMs"], 0)
        # comm 块必须收到有效状态（与顶层 kernelChannel 一致）
        self.assertTrue(self._captured)
        self.assertEqual(self._captured[-1].get("status"), "down")

    def test_stale_channel_up_without_backend_evidence_degrades_unknown(self) -> None:
        """旧行为反例：channel up 但 checkedAtMs 陈旧且无后端健康佐证（应降级 unknown）。"""
        old_ms = _now_ms() - 120000
        kb = {"backend": "prokaryon", "base_url": "http://127.0.0.1:23336",
              "source": "explicit", "health": None, "strict": True, "state": "unknown"}
        resp = self._handle(kb, _channel("up", old_ms))
        data = resp["payload"]["data"]
        self.assertEqual(data["kernelChannel"], "unknown",
                         "RED: 陈旧 up 无后端佐证不得继续断言 up")
        self.assertEqual(
            data["kernelChannelSource"],
            "healthz_guard:channel_stale_without_backend_evidence",
        )
        self.assertGreater(data["kernelChannelAgeMs"], 60000)
        self.assertEqual(data["kernelCheckedAtMs"], old_ms)

    def test_channel_up_with_missing_checked_at_and_no_evidence_degrades_unknown(self) -> None:
        kb = {"backend": "prokaryon", "health": None, "state": "unknown"}
        resp = self._handle(kb, _channel("up", 0))
        data = resp["payload"]["data"]
        self.assertEqual(data["kernelChannel"], "unknown")
        self.assertIsNone(data["kernelChannelAgeMs"])
        self.assertEqual(
            data["kernelChannelSource"],
            "healthz_guard:channel_stale_without_backend_evidence",
        )

    def test_fresh_channel_up_with_backend_evidence_preserved(self) -> None:
        now = _now_ms()
        kb = {"backend": "prokaryon", "base_url": "http://127.0.0.1:23336",
              "source": "explicit", "health": True, "strict": True, "state": "up"}
        resp = self._handle(kb, _channel("up", now))
        data = resp["payload"]["data"]
        self.assertEqual(data["kernelChannel"], "up")
        self.assertEqual(data["kernelChannelSource"], "kernel_channel")
        self.assertEqual(data["kernelCheckedAtMs"], now)
        self.assertIsInstance(data["kernelChannelAgeMs"], int)
        self.assertTrue(0 <= data["kernelChannelAgeMs"] < 60000)

    def test_stale_channel_up_with_backend_health_true_preserved(self) -> None:
        """后端健康佐证（health=True，TTL 内新鲜）存在时，不因 channel 龄期降级。"""
        old_ms = _now_ms() - 120000
        kb = {"backend": "prokaryon", "health": True, "state": "up"}
        resp = self._handle(kb, _channel("up", old_ms))
        data = resp["payload"]["data"]
        self.assertEqual(data["kernelChannel"], "up")
        self.assertEqual(data["kernelChannelSource"], "kernel_channel")

    def test_fresh_channel_up_without_backend_evidence_preserved_within_ttl(self) -> None:
        now = _now_ms()
        kb = {"backend": "prokaryon", "health": None, "state": "unknown"}
        resp = self._handle(kb, _channel("up", now))
        data = resp["payload"]["data"]
        self.assertEqual(data["kernelChannel"], "up")
        self.assertEqual(data["kernelChannelSource"], "kernel_channel")

    def test_unknown_down_unchanged_and_age_null_for_zero(self) -> None:
        kb = {"backend": "prokaryon", "health": None, "state": "unknown"}
        resp = self._handle(kb, _channel("unknown", 0))
        data = resp["payload"]["data"]
        self.assertEqual(data["kernelChannel"], "unknown")
        self.assertEqual(data["kernelChannelSource"], "kernel_channel")
        self.assertIsNone(data["kernelChannelAgeMs"])

        resp2 = self._handle(
            {"backend": "prokaryon", "health": False, "state": "down"},
            _channel("down", _now_ms()),
        )
        data2 = resp2["payload"]["data"]
        self.assertEqual(data2["kernelChannel"], "down")
        self.assertEqual(data2["kernelChannelSource"], "kernel_channel")

    def test_unknown_channel_with_backend_up_stays_unknown(self) -> None:
        """V5 R-HB-1：raw=unknown + backend health=true/up 不得伪造 up/down（保持 unknown）。"""
        now = _now_ms()
        kb = {"backend": "prokaryon", "base_url": "http://127.0.0.1:23336",
              "source": "explicit", "health": True, "strict": True, "state": "up"}
        resp = self._handle(kb, _channel("unknown", now))
        self.assertEqual(resp["status"], 200, "N1：/healthz 恒 200")
        data = resp["payload"]["data"]
        self.assertEqual(data["kernelChannel"], "unknown",
                         "raw=unknown 不得因 backend up 被伪造为 up/down")
        self.assertEqual(data["kernelChannelSource"], "kernel_channel")
        self.assertEqual(data["kernelCheckedAtMs"], now)
        self.assertIsInstance(data["kernelChannelAgeMs"], int)

    def test_down_channel_with_backend_up_never_contradicts(self) -> None:
        """V5 R-HB-1：raw=down + backend health=true/up 不得同载荷自相矛盾（降级 unknown）。"""
        now = _now_ms()
        kb = {"backend": "prokaryon", "base_url": "http://127.0.0.1:23336",
              "source": "explicit", "health": True, "strict": True, "state": "up"}
        resp = self._handle(kb, _channel("down", now))
        self.assertEqual(resp["status"], 200, "N1：/healthz 恒 200")
        data = resp["payload"]["data"]
        self.assertEqual(data["kernelChannel"], "unknown",
                         "不得出现 kernelChannel=down + kernel_backend up 矛盾")
        self.assertEqual(data["kernelChannelSource"], "healthz_guard:channel_down_backend_up")
        self.assertEqual(data["kernelCheckedAtMs"], now)
        self.assertIsInstance(data["kernelChannelAgeMs"], int)
        self.assertFalse(
            data["kernelChannel"] == "down" and data["kernel_backend"]["state"] == "up")

    def test_unwired_comm_block_explicit_unknown_and_no_kernel_channel_contradiction(self) -> None:
        """无真实采样时 comm.bridge_to_kernel=unknown（非 healthy/slow），与顶层 down 不复明矛盾。"""
        import 模块0_核适配层.comm_health as comm_health  # noqa: PLC0415

        comm_health.reset()
        try:
            now = _now_ms()
            kernel.KERNEL_CHANNEL_STATE = _channel("down", now)
            kb = {"backend": "prokaryon", "health": False, "state": "down"}
            h = _FakeHandler()
            h.server = SimpleNamespace(_metrics=None)
            patches = [
                mock.patch.object(bridge, "b7_healthz_block", lambda: None),
                mock.patch.object(bridge, "kernel_backend_healthz_block", lambda: dict(kb)),
                mock.patch.object(bridge, "kernel_timing_healthz_block", lambda: {}),
                mock.patch.object(bridge, "_get_anchor_d2", lambda: None),
                mock.patch.object(bridge, "anchor_index_status",
                                  lambda: {"enabled": False, "degraded": False}),
                mock.patch.object(bridge, "governance_ledger_health",
                                  lambda: {"status": "uninitialized"}),
                mock.patch.object(bridge._kernel_cfg, "prewarm_state",
                                  lambda: {"status": "ready"}),
                mock.patch.object(bridge._kernel_cfg, "prewarm_healthz_block",
                                  lambda: {"status": "ready", "complete": True}),
            ]
            for p in patches:
                p.start()
            try:
                bridge._BridgeHandler._handle_healthz(h, {})
            finally:
                for p in reversed(patches):
                    p.stop()
            data = h.last()["payload"]["data"]
            self.assertEqual(data["kernelChannel"], "down")
            chan = data["comm"]["channels"]["bridge_to_kernel"]
            self.assertEqual(chan["state"], "unknown")
            self.assertNotIn(chan["state"], ("healthy", "slow", "dead"))
            self.assertEqual(
                data["comm"]["transport_health"]["channels"]["bridge_to_kernel"],
                "abnormal",
            )
        finally:
            comm_health.reset()

    def test_healthz_always_200_even_when_guard_fields_conflict(self) -> None:
        kb = {"backend": "prokaryon", "health": False, "state": "down"}
        resp = self._handle(kb, _channel("up", 0))
        self.assertEqual(resp["status"], 200)


class _FakeResp:
    """最小 httpx 响应替身（仅覆盖被测函数读取的属性/方法）。"""

    def __init__(self, status_code=200, payload=None, lines=None):
        self.status_code = status_code
        self._content = (
            json.dumps(payload).encode("utf-8") if payload is not None else b""
        )
        self._lines = lines or []

    @property
    def content(self):
        return self._content

    @property
    def text(self):
        return self._content.decode("utf-8", "replace")

    def json(self):
        return json.loads(self._content.decode("utf-8"))

    async def aread(self):
        return self._content

    async def aclose(self):
        return None

    async def aiter_lines(self):
        for line in self._lines:
            yield line


class _FakeStreamCtx:
    def __init__(self, *, exc=None, response=None):
        self._exc = exc
        self._response = response

    async def __aenter__(self):
        if self._exc is not None:
            raise self._exc
        return self._response

    async def __aexit__(self, exc_type, exc, tb):
        return False


class _FakeClient:
    """最小共享 client 替身：按路径触发超时/连接失败/成功。"""

    def __init__(self, *, request_exc=None, response=None,
                 send_exc=None, send_response=None,
                 stream_exc=None, stream_response=None):
        self._request_exc = request_exc
        self._response = response
        self._send_exc = send_exc
        self._send_response = send_response
        self._stream_exc = stream_exc
        self._stream_response = stream_response

    async def request(self, method, path, json=None, params=None):
        if self._request_exc is not None:
            raise self._request_exc
        return self._response

    def build_request(self, method, path, params=None, headers=None):
        return {"method": method, "path": path}

    async def send(self, request, stream=False):
        if self._send_exc is not None:
            raise self._send_exc
        return self._send_response

    def stream(self, method, path, params=None, timeout=None):
        if self._stream_exc is not None:
            return _FakeStreamCtx(exc=self._stream_exc)
        return _FakeStreamCtx(response=self._stream_response)


class StrictChannelFailurePathsTests(unittest.TestCase):
    """strict backend 全失败/成功出口的通道真值同步（含超时/连接失败/无 base/SSE）。"""

    def setUp(self) -> None:
        self._saved_env_backend = os.environ.get("EUREKA_KERNEL_BACKEND")
        self._saved_env_base = os.environ.get("EUREKA_KERNEL_BASE_URL")
        self._saved_health = dict(kernel._BACKEND_HEALTH)
        self._saved_channel = dict(kernel.KERNEL_CHANNEL_STATE)
        self._saved_last_attempt = kernel._reanchor_last_attempt
        self._saved_probe = kernel._async_base_health_ok
        self._saved_get_client = kernel._get_shared_client
        kernel._BACKEND_HEALTH.clear()
        kernel._reanchor_last_attempt = 0.0

    def tearDown(self) -> None:
        kernel._BACKEND_HEALTH.clear()
        kernel._BACKEND_HEALTH.update(self._saved_health)
        kernel.KERNEL_CHANNEL_STATE = dict(self._saved_channel)
        kernel._reanchor_last_attempt = self._saved_last_attempt
        kernel._async_base_health_ok = self._saved_probe
        kernel._get_shared_client = self._saved_get_client
        if self._saved_env_backend is None:
            os.environ.pop("EUREKA_KERNEL_BACKEND", None)
        else:
            os.environ["EUREKA_KERNEL_BACKEND"] = self._saved_env_backend
        if self._saved_env_base is None:
            os.environ.pop("EUREKA_KERNEL_BASE_URL", None)
        else:
            os.environ["EUREKA_KERNEL_BASE_URL"] = self._saved_env_base

    def _strict_env(self, base: str = "http://127.0.0.1:23336") -> str:
        os.environ["EUREKA_KERNEL_BACKEND"] = "prokaryon"
        os.environ["EUREKA_KERNEL_BASE_URL"] = base
        return base

    def _legacy_env(self) -> None:
        os.environ.pop("EUREKA_KERNEL_BACKEND", None)
        os.environ.pop("EUREKA_KERNEL_BASE_URL", None)

    def _health_up(self, base: str) -> None:
        kernel._BACKEND_HEALTH[base] = {"ok": True, "checkedAtMs": _now_ms()}

    def _client(self, fake: _FakeClient) -> None:
        kernel._get_shared_client = lambda *a, **k: fake

    def _assert_down_fresh(self, before: int) -> dict:
        state = kernel.KERNEL_CHANNEL_STATE
        self.assertEqual(state["status"], "down",
                         "确证失败出口必须同步 channel=down（实际 %r）" % state)
        self.assertGreaterEqual(state["checkedAtMs"], before,
                                "down 也必须刷新 checkedAtMs")
        return state

    def _assert_unknown_fresh(self, before: int) -> dict:
        state = kernel.KERNEL_CHANNEL_STATE
        self.assertEqual(state["status"], "unknown",
                         "超时出口必须同步 channel=unknown（slow≠dead；实际 %r）" % state)
        self.assertGreaterEqual(state["checkedAtMs"], before,
                                "unknown 也必须刷新 checkedAtMs")
        return state

    def test_request_json_timeout_marks_unknown_but_keeps_backend_health(self) -> None:
        """单次请求超时：channel unknown + checkedAtMs 刷新；不置 backend health False（slow≠dead）。"""
        base = self._strict_env()
        self._health_up(base)
        old_ms = _now_ms() - 60000
        kernel.KERNEL_CHANNEL_STATE = _channel("up", old_ms)
        self._client(_FakeClient(request_exc=httpx.ReadTimeout("timeout")))
        before = _now_ms()
        with self.assertRaises(kernel.KernelTimeoutError):
            asyncio.run(kernel._request_json("GET", "/session/status"))
        state = self._assert_unknown_fresh(before)
        self.assertEqual(state["baseUrl"], base)
        self.assertIs(kernel._BACKEND_HEALTH[base]["ok"], True,
                      "超时只改观测通道（unknown），不得把后端健康缓存翻 False（会误触 fail-closed）")
        # V5 R-HB-1：同一 healthz 载荷不得出现 kernelChannel=down + kernel_backend up 矛盾。
        kb = kernel.kernel_backend_info(cached_only=True)
        self.assertIs(kb["health"], True)
        self.assertEqual(kb["state"], "up")
        eff = bridge.effective_kernel_channel_block(state, kb)
        self.assertEqual(eff["status"], "unknown",
                         "超时后 effective 必须保持 unknown（不得伪造 up/down）")
        self.assertFalse(eff["status"] == "down" and kb["state"] == "up")

    def test_request_json_connection_failure_marks_down_and_unhealthy(self) -> None:
        base = self._strict_env()
        self._health_up(base)
        kernel.KERNEL_CHANNEL_STATE = _channel("up", _now_ms() - 60000)
        self._client(_FakeClient(request_exc=httpx.ConnectError("refused")))
        before = _now_ms()
        with self.assertRaises(kernel.KernelConnectionError):
            asyncio.run(kernel._request_json("GET", "/session/status"))
        self._assert_down_fresh(before)
        self.assertIs(kernel._BACKEND_HEALTH[base]["ok"], False)

    def test_tx_http_json_timeout_marks_unknown_keeps_backend_health(self) -> None:
        base = self._strict_env()
        self._health_up(base)
        kernel.KERNEL_CHANNEL_STATE = _channel("up", _now_ms() - 60000)
        self._client(_FakeClient(request_exc=httpx.ReadTimeout("timeout")))
        before = _now_ms()
        with self.assertRaises(kernel.KernelTimeoutError):
            asyncio.run(kernel._tx_http_json("POST", "/internal/terminal"))
        state = self._assert_unknown_fresh(before)
        self.assertEqual(state["baseUrl"], base)
        self.assertIs(kernel._BACKEND_HEALTH[base]["ok"], True,
                      "超时仅观测通道 unknown，不改变业务健康门缓存")

    def test_tx_http_json_connection_failure_marks_down(self) -> None:
        base = self._strict_env()
        self._health_up(base)
        kernel.KERNEL_CHANNEL_STATE = _channel("up", _now_ms() - 60000)
        self._client(_FakeClient(request_exc=httpx.ConnectError("refused")))
        before = _now_ms()
        with self.assertRaises(kernel.KernelConnectionError):
            asyncio.run(kernel._tx_http_json("POST", "/internal/terminal"))
        self._assert_down_fresh(before)
        self.assertIs(kernel._BACKEND_HEALTH[base]["ok"], False)

    def test_tx_http_json_success_marks_up(self) -> None:
        """成功出口（非 strict 亦应刷新 up/checkedAtMs）。"""
        self._legacy_env()
        kernel.KERNEL_CHANNEL_STATE = _channel("down", _now_ms() - 60000)
        self._client(_FakeClient(response=_FakeResp(200, {"ok": 1})))
        before = _now_ms()
        status, body = asyncio.run(kernel._tx_http_json("POST", "/internal/terminal"))
        self.assertEqual(status, 200)
        self.assertEqual(body, {"ok": 1})
        state = kernel.KERNEL_CHANNEL_STATE
        self.assertEqual(state["status"], "up")
        self.assertGreaterEqual(state["checkedAtMs"], before)

    def test_tx_replay_raw_events_timeout_marks_unknown_keeps_health(self) -> None:
        base = self._strict_env()
        self._health_up(base)
        kernel.KERNEL_CHANNEL_STATE = _channel("up", _now_ms() - 60000)
        self._client(_FakeClient(stream_exc=httpx.ReadTimeout("timeout")))
        before = _now_ms()
        with self.assertRaises(kernel.KernelTimeoutError):
            asyncio.run(kernel._tx_replay_raw_events("ses_x", 0))
        state = self._assert_unknown_fresh(before)
        self.assertEqual(state["baseUrl"], base)
        self.assertIs(kernel._BACKEND_HEALTH[base]["ok"], True)

    def test_tx_replay_raw_events_connection_failure_marks_down(self) -> None:
        base = self._strict_env()
        self._health_up(base)
        kernel.KERNEL_CHANNEL_STATE = _channel("up", _now_ms() - 60000)
        self._client(_FakeClient(stream_exc=httpx.ConnectError("refused")))
        before = _now_ms()
        with self.assertRaises(kernel.KernelConnectionError):
            asyncio.run(kernel._tx_replay_raw_events("ses_x", 0))
        self._assert_down_fresh(before)
        self.assertIs(kernel._BACKEND_HEALTH[base]["ok"], False)

    def test_tx_replay_raw_events_success_marks_up(self) -> None:
        self._legacy_env()
        kernel.KERNEL_CHANNEL_STATE = _channel("down", _now_ms() - 60000)
        lines = ["data: " + json.dumps({"type": "session.terminal"})]
        resp = _FakeResp(200, payload=None, lines=lines)
        self._client(_FakeClient(stream_response=resp))
        before = _now_ms()
        events, drained, truncated = asyncio.run(
            kernel._tx_replay_raw_events("ses_x", 0))
        self.assertEqual(len(events), 1)
        self.assertTrue(drained)
        self.assertFalse(truncated)
        state = kernel.KERNEL_CHANNEL_STATE
        self.assertEqual(state["status"], "up")
        self.assertGreaterEqual(state["checkedAtMs"], before)

    def test_strict_no_base_resolve_marks_channel_down(self) -> None:
        """strict 无 base：resolve 返回 absent 且 raw channel 不得残留旧 up。"""
        os.environ["EUREKA_KERNEL_BACKEND"] = "prokaryon"
        os.environ.pop("EUREKA_KERNEL_BASE_URL", None)
        kernel.KERNEL_CHANNEL_STATE = _channel("up", _now_ms() - 60000)
        before = _now_ms()
        result = kernel.resolve_shared_kernel_endpoint()
        self.assertEqual(result, (None, "absent"))
        state = self._assert_down_fresh(before)
        self.assertEqual(state["baseUrl"], "")

    def test_strict_no_base_backend_info_refresh_marks_channel_down(self) -> None:
        os.environ["EUREKA_KERNEL_BACKEND"] = "prokaryon"
        os.environ.pop("EUREKA_KERNEL_BASE_URL", None)
        kernel.KERNEL_CHANNEL_STATE = _channel("up", _now_ms() - 60000)
        before = _now_ms()
        info = kernel.kernel_backend_info(refresh=True)
        self.assertEqual(info["state"], "down")
        self.assertIs(info["health"], False)
        state = self._assert_down_fresh(before)
        self.assertEqual(state["baseUrl"], "")

    def test_strict_no_base_cached_only_read_is_read_only(self) -> None:
        """healthz 读路径（cached_only）不得写 channel / 伪造 checkedAtMs。"""
        os.environ["EUREKA_KERNEL_BACKEND"] = "prokaryon"
        os.environ.pop("EUREKA_KERNEL_BASE_URL", None)
        old_ms = _now_ms() - 60000
        channel = _channel("down", old_ms)
        kernel.KERNEL_CHANNEL_STATE = channel
        kernel.kernel_backend_info(cached_only=True)
        self.assertIs(kernel.KERNEL_CHANNEL_STATE, channel,
                      "cached_only 读不得替换 KERNEL_CHANNEL_STATE")
        self.assertEqual(kernel.KERNEL_CHANNEL_STATE["checkedAtMs"], old_ms)

    def test_strict_invalid_base_marks_channel_down(self) -> None:
        self._strict_env("not-a-valid-url")
        kernel.KERNEL_CHANNEL_STATE = _channel("up", _now_ms() - 60000)
        before = _now_ms()
        with self.assertRaises(kernel.KernelConnectionError):
            asyncio.run(kernel._ensure_strict_ready())
        state = self._assert_down_fresh(before)
        self.assertEqual(state["baseUrl"], "not-a-valid-url")

    def test_connect_event_stream_timeout_marks_channel_unknown(self) -> None:
        base = self._strict_env()
        self._health_up(base)
        kernel.KERNEL_CHANNEL_STATE = _channel("up", _now_ms() - 60000)
        self._client(_FakeClient(send_exc=httpx.ConnectTimeout("timeout")))
        before = _now_ms()
        with self.assertRaises(kernel.KernelTimeoutError) as ctx:
            asyncio.run(kernel.connect_event_stream())
        self.assertEqual(getattr(ctx.exception, "error_code", None), "SSE_CONNECT_TIMEOUT")
        self._assert_unknown_fresh(before)
        self.assertIs(kernel._BACKEND_HEALTH[base]["ok"], True)

    def test_connect_native_event_stream_timeout_marks_channel_unknown(self) -> None:
        base = self._strict_env()
        self._health_up(base)
        kernel.KERNEL_CHANNEL_STATE = _channel("up", _now_ms() - 60000)
        self._client(_FakeClient(send_exc=httpx.ConnectTimeout("timeout")))
        before = _now_ms()
        with self.assertRaises(kernel.KernelTimeoutError) as ctx:
            asyncio.run(kernel.connect_native_event_stream())
        self.assertEqual(getattr(ctx.exception, "error_code", None), "SSE_CONNECT_TIMEOUT")
        self._assert_unknown_fresh(before)
        self.assertIs(kernel._BACKEND_HEALTH[base]["ok"], True)

    def test_connect_native_event_stream_success_marks_up(self) -> None:
        self._legacy_env()
        kernel.KERNEL_CHANNEL_STATE = _channel("down", _now_ms() - 60000)
        self._client(_FakeClient(send_response=_FakeResp(200, {"ok": True})))
        before = _now_ms()
        handle = asyncio.run(kernel.connect_native_event_stream())
        self.assertIsNotNone(handle)
        state = kernel.KERNEL_CHANNEL_STATE
        self.assertEqual(state["status"], "up")
        self.assertGreaterEqual(state["checkedAtMs"], before)


class HealthzRobustnessTests(unittest.TestCase):
    """`/healthz` 核心字段实时 + 诊断块短 TTL 缓存 + 异常不 5xx。"""

    def setUp(self) -> None:
        self._saved_channel = dict(kernel.KERNEL_CHANNEL_STATE)
        self._saved_env = {
            key: os.environ.get(key)
            for key in ("EUREKA_B7_DIR", "EUREKA_B7_ENGINE")
        }
        self._tmp = tempfile.mkdtemp(prefix="healthz_diag_cache_")
        os.environ["EUREKA_B7_DIR"] = self._tmp
        os.environ["EUREKA_B7_ENGINE"] = "ldr"
        cache = getattr(bridge, "_HEALTHZ_DIAG_CACHE", None)
        if cache is not None:
            cache.clear()

    def tearDown(self) -> None:
        cache = getattr(bridge, "_HEALTHZ_DIAG_CACHE", None)
        if cache is not None:
            cache.clear()
        kernel.KERNEL_CHANNEL_STATE = dict(self._saved_channel)
        for key, value in self._saved_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        shutil.rmtree(self._tmp, ignore_errors=True)

    def _call(self, *, kb=None, channel=None, overrides=None) -> dict:
        kb = kb if kb is not None else {
            "backend": "prokaryon", "base_url": "http://127.0.0.1:23336",
            "source": "explicit", "health": True, "strict": True, "state": "up",
        }
        channel = channel if channel is not None else _channel("up", _now_ms())
        kernel.KERNEL_CHANNEL_STATE = channel
        patches = {
            "b7_healthz_block": lambda: None,
            "f34_guard_healthz_block": lambda: {"enabled": False, "reason": "test"},
            "kernel_backend_healthz_block": lambda: dict(kb),
            "kernel_timing_healthz_block": lambda: {},
            "comm_healthz_block": lambda ch=None: {
                "threshold_version": None, "asOfMs": _now_ms(), "channels": {}},
            "_get_anchor_d2": lambda: None,
            "anchor_index_status": lambda: {"enabled": False, "degraded": False},
            "governance_ledger_health": lambda: {"status": "uninitialized"},
            "bridge_build_block": lambda: {
                "started_at_ms": 0, "loaded_mtime_max_ms": 0,
                "current_mtime_max_ms": 0, "stale": False,
                "loaded_fingerprint": "test", "contract_version": "test",
                "modules": {},
            },
        }
        if overrides:
            patches.update(overrides)
        started = []
        for name, fn in patches.items():
            if name == "bridge_build_block":
                p = mock.patch.object(bridge, name, fn)
            else:
                p = mock.patch.object(bridge, name, fn)
            p.start()
            started.append(p)
        p = mock.patch.object(bridge._kernel_cfg, "prewarm_healthz_block",
                              lambda: {"status": "ready", "complete": True})
        p.start()
        started.append(p)
        h = _FakeHandler()
        h.server = SimpleNamespace(_metrics=None)
        try:
            bridge._BridgeHandler._handle_healthz(h, {})
        finally:
            for patch in reversed(started):
                patch.stop()
        return h.last()

    def test_core_fields_realtime_within_diag_ttl(self) -> None:
        now = _now_ms()
        kb1 = {"backend": "prokaryon", "health": True, "state": "up"}
        resp1 = self._call(kb=kb1, channel=_channel("up", now))
        data1 = resp1["payload"]["data"]
        self.assertEqual(data1["kernelChannel"], "up")
        self.assertEqual(data1["kernel_backend"]["state"], "up")
        kb2 = {"backend": "prokaryon", "health": False, "state": "down"}
        resp2 = self._call(kb=kb2, channel=_channel("down", now + 1))
        data2 = resp2["payload"]["data"]
        self.assertEqual(data2["kernelChannel"], "down",
                         "核心字段必须实时（不得被诊断缓存污染）")
        self.assertEqual(data2["kernel_backend"]["state"], "down")
        self.assertEqual(data2["kernelCheckedAtMs"], now + 1)

    def test_b7_diag_block_cached_within_ttl_then_refreshed(self) -> None:
        calls = {"n": 0}

        def _b7():
            calls["n"] += 1
            return {"state": "running", "pid": 123, "lagMs": 5}

        self._call(overrides={"b7_healthz_block": _b7})
        self._call(overrides={"b7_healthz_block": _b7})
        self.assertEqual(calls["n"], 1,
                         "TTL 内 b7 诊断块应命中缓存（每请求不得重复读盘）")
        with mock.patch.object(bridge, "HEALTHZ_DIAG_CACHE_TTL_MS", 25):
            time.sleep(0.05)
            self._call(overrides={"b7_healthz_block": _b7})
        self.assertEqual(calls["n"], 2, "TTL 过期后应刷新诊断块")

    def test_failed_or_degraded_diag_blocks_not_cached(self) -> None:
        b7_calls = {"n": 0}
        f34_calls = {"n": 0}

        def _b7_failed():
            b7_calls["n"] += 1
            return {"state": "failed", "pid": 0}

        def _f34_degraded():
            f34_calls["n"] += 1
            return {"enabled": True, "state": "degraded"}

        overrides = {"b7_healthz_block": _b7_failed,
                     "f34_guard_healthz_block": _f34_degraded}
        self._call(overrides=overrides)
        self._call(overrides=overrides)
        self.assertEqual(b7_calls["n"], 2, "failed 块不得缓存（失败即时可见）")
        self.assertEqual(f34_calls["n"], 2, "degraded 块不得缓存")

    def test_healthy_f34_guard_cached_within_ttl(self) -> None:
        calls = {"n": 0}

        def _f34():
            calls["n"] += 1
            return {"enabled": True, "state": "running", "pid": 1}

        self._call(overrides={"f34_guard_healthz_block": _f34})
        self._call(overrides={"f34_guard_healthz_block": _f34})
        self.assertEqual(calls["n"], 1, "running 态 f34_guard 诊断块应 TTL 缓存")

    def test_diag_block_exceptions_never_5xx(self) -> None:
        def _boom(*_a, **_k):
            raise RuntimeError("diag boom")

        resp = self._call(overrides={
            "b7_healthz_block": _boom,
            "f34_guard_healthz_block": _boom,
            "kernel_timing_healthz_block": _boom,
            "anchor_index_status": _boom,
            "governance_ledger_health": _boom,
        })
        self.assertEqual(resp["status"], 200, "诊断块异常绝不使 healthz 5xx")
        data = resp["payload"]["data"]
        self.assertEqual(data["b7"]["state"], "failed")
        self.assertIn("diag boom", data["f34_guard"].get("reason", ""))
        self.assertIn("error", data.get("kernel_timing", {}))
        self.assertTrue(data["anchorD2"]["index"]["degraded"])

    def test_kernel_backend_block_exception_keeps_200(self) -> None:
        def _boom():
            raise RuntimeError("backend boom")

        resp = self._call(overrides={"kernel_backend_healthz_block": _boom})
        self.assertEqual(resp["status"], 200)
        data = resp["payload"]["data"]
        self.assertEqual(data["kernel_backend"]["state"], "unknown")
        self.assertIn("backend boom", data["kernel_backend"].get("error", ""))

    def test_build_block_exception_keeps_200(self) -> None:
        def _boom():
            raise RuntimeError("build boom")

        resp = self._call(overrides={"bridge_build_block": _boom})
        self.assertEqual(resp["status"], 200)
        data = resp["payload"]["data"]
        self.assertIn("build boom", data["build"].get("error", ""))
        self.assertTrue(data["build"]["stale"])

    def test_unexpected_handler_exception_falls_back_200(self) -> None:
        def _boom(*_a, **_k):
            raise RuntimeError("guard boom")

        resp = self._call(overrides={"effective_kernel_channel_block": _boom})
        self.assertEqual(resp["status"], 200,
                         "未预期异常也必须由 healthz 保险层降级为 200")
        data = resp["payload"]["data"]
        self.assertEqual(data["kernelChannel"], "unknown")
        self.assertEqual(data["kernelChannelSource"], "healthz_fallback")
        self.assertIn("guard boom", data.get("healthz_error", ""))

    def test_healthz_does_not_mutate_channel_checked_at(self) -> None:
        old_ms = _now_ms() - 120000
        kb = {"backend": "prokaryon", "health": None, "state": "unknown"}
        resp = self._call(kb=kb, channel=_channel("up", old_ms))
        data = resp["payload"]["data"]
        self.assertEqual(data["kernelCheckedAtMs"], old_ms)
        self.assertEqual(kernel.KERNEL_CHANNEL_STATE["checkedAtMs"], old_ms,
                         "healthz 读路径不得伪造/刷新 checkedAtMs")

    def test_handler_build_timing_upper_bound(self) -> None:
        t0 = time.monotonic()
        for _ in range(3):
            self._call()
        elapsed = time.monotonic() - t0
        self.assertLess(elapsed, 0.5,
                        "常规 /healthz 构建应快速；3 次实得 %.3fs" % elapsed)


if __name__ == "__main__":
    unittest.main(verbosity=2)
