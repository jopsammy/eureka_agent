# -*- coding: utf-8 -*-
"""F21 Wave3 F1 通道 A 测试：核口漂移重锚（u0_kernel_adapter）。

对应变更档：20261007_模块0_核口漂移与实例agent缺失修复.md（F1）。
红先证：test_reports/f21/r9/fixf/redfirst_f1_f2.json（判据两跑制）。

契约钉定对象（消费方契约，非实现细节）：
- 核通道连接失败（非超时）→ 重锚到活核口（dev-default runtime_ports 权威优先 +
  谱扫描族探测），KERNEL_BASE_URL 全局更新，后续请求/SSE 走新口；
- 重锚后 _request_json / connect_event_stream 对原请求透明白愈（重试一次）；
- 通道状态 KERNEL_CHANNEL_STATE.status：成功请求 up / 重锚无活口 down
  （healthz body 的 kernelChannel 数据源，u0_http_bridge._handle_healthz）。

窗口标定：单测为确定性 mock（无真实网络等待）；生产窗口标定见变更档
（探测上限 = 候选数 x REANCHOR_PROBE_TIMEOUT_S，真相源口首位命中 <2s）。

运行方式：在模块目录下执行 `python test_u0_kernel_reanchor.py`。
"""

import asyncio
import os
import sys
import unittest

import httpx

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402


def _mock_transport(alive_ports):
    """构造 MockTransport：alive_ports 内的口返回 200，其余抛 ConnectError。

    GET /api/health -> {"healthy": True}（探测判据——判据修正后）
    GET /            -> 403（**实机核行为**：F21 fixf 实弹暴露，原 GET /==200 假设错误）
    GET /event       -> SSE 200 头（connect_event_stream 判据）
    其余             -> {"model": "deepseek:deepseek-flash"}（_request_json 判据）
    """

    def handler(request: httpx.Request) -> httpx.Response:
        port = request.url.port
        if port in alive_ports:
            if request.url.path == "/api/health":
                return httpx.Response(200, json={"healthy": True})
            if request.url.path == "/event":
                return httpx.Response(
                    200, headers={"content-type": "text/event-stream"}, content=b"")
            if request.url.path == "/":
                return httpx.Response(403, json={"error": "forbidden"})
            return httpx.Response(200, json={"model": "deepseek:deepseek-flash"})
        raise httpx.ConnectError("connection refused (mock dead port)", request=request)

    return httpx.MockTransport(handler)


class ReanchorTests(unittest.TestCase):
    """重锚核心行为（确定性 mock，红先证两跑见 fixf/redfirst_f1_f2.json）。"""

    def setUp(self):
        self._orig_base = kernel.KERNEL_BASE_URL
        self._orig_transport = kernel.KERNEL_TRANSPORT
        self._orig_last = kernel._reanchor_last_attempt
        self._orig_resolver = kernel._runtime_kernel_port
        kernel._reanchor_last_attempt = 0.0
        kernel._client_cache.clear()

    def tearDown(self):
        kernel.KERNEL_BASE_URL = self._orig_base
        kernel.KERNEL_TRANSPORT = self._orig_transport
        kernel._reanchor_last_attempt = self._orig_last
        kernel._runtime_kernel_port = self._orig_resolver
        kernel._client_cache.clear()

    def test_candidate_ports_lease_then_canonical_only(self):
        """D15（f36 W8）：shared 候选 = lease 口 + canonical 4096 单次；不枚举区间。"""
        kernel._runtime_kernel_port = lambda: 4140
        cands = kernel.candidate_kernel_ports()
        self.assertEqual(cands, [4140, 4096])
        self.assertEqual(len(cands), len(set(cands)))  # 去重

    def test_reanchor_moves_to_alive_port(self):
        """锚死 4096（连接失败）-> 重锚至 runtime 权威活口 4097。"""
        kernel.KERNEL_BASE_URL = "http://127.0.0.1:4096"
        kernel.KERNEL_TRANSPORT = _mock_transport({4097})
        kernel._runtime_kernel_port = lambda: 4097
        kernel._reanchor_last_attempt = 0.0
        result = asyncio.run(kernel.reanchor_kernel_base("unit-test"))
        self.assertEqual(result, "http://127.0.0.1:4097")
        self.assertEqual(kernel.KERNEL_BASE_URL, "http://127.0.0.1:4097")
        self.assertEqual(kernel.KERNEL_CHANNEL_STATE["status"], "up")
        self.assertGreaterEqual(kernel.KERNEL_CHANNEL_STATE["reanchorCount"], 1)

    def test_reanchor_no_alive_port_marks_down(self):
        """候选族全死：不重锚（返回 None，锚不变），通道状态 down（healthz 非假绿）。"""
        kernel.KERNEL_BASE_URL = "http://127.0.0.1:4096"
        kernel.KERNEL_TRANSPORT = _mock_transport(set())  # 全死
        kernel._runtime_kernel_port = lambda: None
        kernel._reanchor_last_attempt = 0.0
        result = asyncio.run(kernel.reanchor_kernel_base("unit-test-no-kernel"))
        self.assertIsNone(result)
        self.assertEqual(kernel.KERNEL_BASE_URL, "http://127.0.0.1:4096")  # 不伪造
        self.assertEqual(kernel.KERNEL_CHANNEL_STATE["status"], "down")

    def test_reanchor_throttled_within_window(self):
        """节流：窗口内二次调用直接返回 None（不重复扫口，失败风暴保护）。"""
        kernel.KERNEL_BASE_URL = "http://127.0.0.1:4096"
        kernel.KERNEL_TRANSPORT = _mock_transport({4097})
        kernel._runtime_kernel_port = lambda: 4097
        kernel._reanchor_last_attempt = 0.0
        first = asyncio.run(kernel.reanchor_kernel_base("t1"))
        self.assertIsNotNone(first)
        second = asyncio.run(kernel.reanchor_kernel_base("t2"))  # 窗口内
        self.assertIsNone(second)

    def test_request_json_self_heals_after_reanchor(self):
        """_request_json 连接失败 -> 自动重锚 + 重试一次 -> 透明成功（GES 500 消除机理）。"""
        kernel.KERNEL_BASE_URL = "http://127.0.0.1:4096"
        kernel.KERNEL_TRANSPORT = _mock_transport({4097})
        kernel._runtime_kernel_port = lambda: 4097
        kernel._reanchor_last_attempt = 0.0
        body = asyncio.run(kernel._request_json("GET", "/config"))
        self.assertEqual(body, {"model": "deepseek:deepseek-flash"})
        self.assertEqual(kernel.KERNEL_BASE_URL, "http://127.0.0.1:4097")
        self.assertEqual(kernel.KERNEL_CHANNEL_STATE["status"], "up")

    def test_connect_event_stream_self_heals_after_reanchor(self):
        """SSE 建连失败 -> 重锚 + 重发一次 -> 拿到 200 头（SSE 就绪屏障 500 消除机理）。"""
        kernel.KERNEL_BASE_URL = "http://127.0.0.1:4096"
        kernel.KERNEL_TRANSPORT = _mock_transport({4097})
        kernel._runtime_kernel_port = lambda: 4097
        kernel._reanchor_last_attempt = 0.0

        async def _flow():
            handle = await kernel.connect_event_stream()
            await handle.aclose()

        asyncio.run(_flow())
        self.assertEqual(kernel.KERNEL_BASE_URL, "http://127.0.0.1:4097")
        self.assertEqual(kernel.KERNEL_CHANNEL_STATE["status"], "up")

    def test_timeout_does_not_trigger_reanchor(self):
        """超时（核过载语义）不重锚：无活口场景下仍是失败关闭（不误判、不扫口）。"""
        calls = {"probe": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            raise httpx.ReadTimeout("simulated overload timeout", request=request)

        kernel.KERNEL_BASE_URL = "http://127.0.0.1:4096"
        kernel.KERNEL_TRANSPORT = httpx.MockTransport(handler)
        kernel._runtime_kernel_port = lambda: 4097
        kernel._reanchor_last_attempt = 0.0

        orig_probe = kernel._probe_kernel_port

        async def counting_probe(port):
            calls["probe"] += 1
            return False

        kernel._probe_kernel_port = counting_probe
        try:
            with self.assertRaises(kernel.KernelTimeoutError):
                asyncio.run(kernel._request_json("GET", "/config"))
        finally:
            kernel._probe_kernel_port = orig_probe
        self.assertEqual(calls["probe"], 0)  # 超时路径不触发重锚扫口


if __name__ == "__main__":
    unittest.main(verbosity=2)
