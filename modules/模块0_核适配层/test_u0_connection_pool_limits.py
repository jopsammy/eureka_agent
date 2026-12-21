# -*- coding: utf-8 -*-
"""U0 桥→核连接池有界性套件（f14 SB4c / D1 产品缺陷修复）。

变更文档：.trae/documents/20261001_模块0_桥核连接池泄漏修复.md
W10-2（2026-10-08）：期望值随桥容量缺省上移 20/32 -> 32/48（变更档
      .trae/documents/20261008_模块0_桥容量参数化增强.md；单点定义 u0_capacity_params.py）。
依据：evidence/SB4b/o1/01_U1_live_allow_report.md §三（桥(16808)对核(4096)稳态 101 条 ESTABLISHED；
      池默认 max_connections=100 ⇒ 新核订阅排队 pool 超时 ⇒ GET /api/event 无响应头 ⇒ GES 建连超时）。

钉住的消费方契约（连接池边界）：
- R1（红主断言·修前红）：`_new_client` 显式有界 `httpx.Limits`（修前缺省 ⇒ 100/20）；
- R2（红主断言·修前红）：SSE 长连接走**独立池**（`KERNEL_SSE_LIMITS`），与普通请求池显式隔离；
- R3（红主断言·修前红，行为级/真实 TCP）：真实本地 TCP 持连接服务器上，`KERNEL_HTTP_LIMITS`
  上限下并发 `cap+5` 请求的**峰值连接数 ≤ cap**（修前默认 100 ⇒ 全放行 = 红）。

mock 手法（popper-sword-coding 手法 #1 双路并发 / #7 消融）：真实本地 TCP 服务器（非 mock 传输）。
窗口常量：`_SETTLE_S` = 0.5s —— 让池调度完成连接建立（底噪：本地 loopback 建连 <10ms ×3 余量）。

运行方式：`python -m pytest modules/模块0_核适配层/test_u0_connection_pool_limits.py -v`
"""

import asyncio
import os
import sys
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import httpx  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as k  # noqa: E402

# 期望的显式有界值（对齐 KERNEL_HTTP_LIMITS / KERNEL_SSE_LIMITS 缺省；W10-2: 32/48）
EXPECTED_HTTP_MAX = 32
EXPECTED_SSE_MAX = 48
_SETTLE_S = 0.5


def _pool_limits(client):
    pool = getattr(getattr(client, "_transport", None), "_pool", None)
    if pool is None:
        return None
    return {
        "max_connections": getattr(pool, "_max_connections", None),
        "max_keepalive_connections": getattr(pool, "_max_keepalive_connections", None),
    }


class _HoldServer:
    """本地 asyncio TCP 服务器：接受连接后持住（读满即视为持有），记录峰值并发连接数。"""

    def __init__(self) -> None:
        self.conns = 0
        self.peak = 0
        self._server = None
        self.port = None

    async def start(self) -> None:
        self._server = await asyncio.start_server(self._handle, "127.0.0.1", 0)
        self.port = self._server.sockets[0].getsockname()[1]

    async def _handle(self, reader, writer):
        self.conns += 1
        self.peak = max(self.peak, self.conns)
        try:
            while True:
                data = await reader.read(1024)
                if not data:
                    break
        except Exception:  # noqa: BLE001
            pass
        finally:
            self.conns -= 1
            try:
                writer.close()
            except Exception:  # noqa: BLE001
                pass

    async def stop(self) -> None:
        if self._server is not None:
            self._server.close()
            try:
                await self._server.wait_closed()
            except Exception:  # noqa: BLE001
                pass


class ConnectionPoolLimitsCase(unittest.TestCase):
    def test_http_pool_limits_explicit_bounded(self) -> None:
        """R1：普通请求池显式有界（修前：无 limits ⇒ 100/20 = 红）。"""
        client = k._new_client(k.REQUEST_TIMEOUT)
        limits = _pool_limits(client)
        self.assertIsNotNone(limits, "应能从 client 取到底层连接池")
        self.assertEqual(
            limits["max_connections"], EXPECTED_HTTP_MAX,
            "普通请求池 max_connections 应显式有界为 %d（修前默认 100）" % EXPECTED_HTTP_MAX,
        )
        asyncio.run(client.aclose())

    def test_sse_pool_isolated_from_http(self) -> None:
        """R2：SSE 长连接走独立池（KERNEL_SSE_LIMITS），与普通请求池显式隔离（修前红）。"""
        sse_limits = getattr(k, "KERNEL_SSE_LIMITS", None)
        self.assertIsNotNone(sse_limits, "应存在 KERNEL_SSE_LIMITS（SSE 独立池）")

        async def _get():
            return k._get_shared_client(k.SSE_TIMEOUT, k.KERNEL_SSE_LIMITS), k._get_shared_client()

        sse_client, http_client = asyncio.run(_get())
        self.assertIsNot(sse_client, http_client, "SSE 与普通请求应是不同 client（独立池）")
        sse_pl = _pool_limits(sse_client)
        http_pl = _pool_limits(http_client)
        self.assertEqual(sse_pl["max_connections"], EXPECTED_SSE_MAX)
        self.assertEqual(http_pl["max_connections"], EXPECTED_HTTP_MAX)
        asyncio.run(sse_client.aclose())
        asyncio.run(http_client.aclose())

    def test_pool_cap_bounds_peak_connections_real_tcp(self) -> None:
        """R3：真实 TCP 上并发 cap+5 请求的峰值连接数 ≤ cap（修前默认 100 ⇒ 全放行 = 红）。"""
        saved_base = k.KERNEL_BASE_URL
        server = _HoldServer()

        async def scenario():
            await server.start()
            k.KERNEL_BASE_URL = "http://127.0.0.1:%d" % server.port
            try:
                client = k._new_client(
                    httpx.Timeout(connect=5.0, read=5.0, write=5.0, pool=1.0)
                )
                n = EXPECTED_HTTP_MAX + 5
                tasks = [asyncio.ensure_future(client.get("/hold")) for _ in range(n)]
                await asyncio.sleep(_SETTLE_S)  # 结构性等待：连接尽量建立
                peak = server.peak
                for t in tasks:
                    t.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
                await client.aclose()
                return peak
            finally:
                k.KERNEL_BASE_URL = saved_base
                await server.stop()

        peak = asyncio.run(scenario())
        self.assertLessEqual(
            peak, EXPECTED_HTTP_MAX,
            "并发 %d 请求的峰值连接数应 ≤ 池上限 %d（修前默认 100 ⇒ 全放行）；实得 peak=%d"
            % (EXPECTED_HTTP_MAX + 5, EXPECTED_HTTP_MAX, peak),
        )
        self.assertGreater(peak, 0, "I7 器械自检：观测动作确实发生（peak>0，非伪绿）")


if __name__ == "__main__":
    unittest.main(verbosity=2)
