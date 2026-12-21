# -*- coding: utf-8 -*-
"""R15 W1-E3：停止确认 fresh 读（桥侧 500ms 微缓存 bypass）契约套件。

变更档：.trae/documents/20261118_模块0_停止确认fresh读.md（issue_id 模块0-20261118-05）
契约（R15 W1-E3 A/D/G）：
- A：`GET /api/session/status?fresh=1`（或 `X-Eureka-Fresh: 1`）**不得复用** TTL 微缓存
  成功载荷；允许加入同刻在途请求（in-flight 是新数据）。
- D：默认请求（无 fresh 参数/头）逐字节旧行为，TTL 内仍命中缓存；非停止路径不变。
- G：新增 add-only 计数器 `readCoalesceFreshRequests` / `readCoalesceFreshBypasses`
  经 `/healthz` `bridgeCounters` 暴露，可机判。

红先证（两跑制，先红后绿）：
- RED（改前）：本套件在未实现 fresh 通道时运行 ⇒ `test_f1` 主断言失败（fresh 请求
  仍返回缓存中的旧 busy 集）。红归因锚：缺陷栈 = 本文件断言；日志 = fetch 调用次数
  仅 1（第二次未实算）；状态快照 = 响应体仍为 ['ses_busy'] 且 healthz 无 fresh 计数。
- GREEN（改后）：同一断言通过。

器械自检：fresh 请求后 `readCoalesceFreshRequests` 增量 >0、`readCoalesceFreshBypasses`
增量 >0，且 fresh 请求下 `readCoalesceCacheHits` 不增（改前无 fresh 计数 ⇒ RED 同源）。
运行：python -m pytest modules/模块0_核适配层/test_r15_stop_fresh_read.py -v
"""

import asyncio
import http.client
import json
import os
import sys
import threading
import time
import unittest
from typing import Any

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402


class _Missing:
    pass


def _snapshot(server: Any) -> dict:
    metrics = getattr(server, "_metrics", None)
    return metrics.snapshot() if metrics is not None else {}


def _counter(server: Any, name: str) -> Any:
    return _snapshot(server).get(name)


class _FakeBusy:
    """busy 会话 id 序列替身；记录实算次数 + 首入信号（在途合流用）。"""

    def __init__(self, results: list, delay_s: float = 0.0) -> None:
        self.results = list(results)
        self.delay_s = delay_s
        self.calls = 0
        self.entered = threading.Event()

    async def __call__(self) -> list:
        self.calls += 1
        self.entered.set()
        if self.delay_s:
            await asyncio.sleep(self.delay_s)
        if self.results:
            return self.results.pop(0)
        return []


class _ServerCase(unittest.TestCase):
    def setUp(self) -> None:
        self._saved: dict = {}
        self._servers: list = []

    def tearDown(self) -> None:
        for server in self._servers:
            try:
                server.shutdown()
            finally:
                server.server_close()
        self._servers = []
        for key, old in self._saved.items():
            if old is _Missing:
                delattr(bridge, key)
            else:
                setattr(bridge, key, old)

    def _set(self, key: str, value: Any) -> None:
        if key not in self._saved:
            self._saved[key] = getattr(bridge, key, _Missing)
        setattr(bridge, key, value)

    def _start(self, fake: _FakeBusy, **extra: Any) -> tuple:
        for key, value in extra.items():
            self._set(key, value)
        old = bridge.fetch_busy_session_ids
        bridge.fetch_busy_session_ids = fake
        self.addCleanup(lambda: setattr(bridge, "fetch_busy_session_ids", old))
        server = bridge._BoundedThreadingHTTPServer(("127.0.0.1", 0), bridge._BridgeHandler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self._servers.append(server)
        return server, server.server_address[1]

    def _get(self, port: int, path: str, headers: dict | None = None,
             timeout: float = 5.0) -> tuple:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
        try:
            conn.request("GET", path, headers=headers or {})
            resp = conn.getresponse()
            return resp.status, resp.read(), dict(resp.getheaders())
        finally:
            conn.close()

    def _data(self, body: bytes) -> Any:
        return json.loads(body.decode("utf-8")).get("data")


class TestBridgeFreshBypass(_ServerCase):
    def test_f1_query_fresh_bypasses_ttl_cache(self) -> None:
        """F1（主 RED）：缓存 busy 后 `?fresh=1` 必须拿到新 idle（不得命中 TTL 缓存）。"""
        fake = _FakeBusy([["ses_busy"], []])
        server, port = self._start(fake, BRIDGE_READ_COALESCE_TTL_MS=2000)

        s1, b1, _ = self._get(port, "/api/session/status")
        self.assertEqual(s1, 200)
        self.assertEqual(self._data(b1), ["ses_busy"])
        self.assertEqual(fake.calls, 1)

        s2, b2, _ = self._get(port, "/api/session/status?fresh=1")
        self.assertEqual(s2, 200)
        # RED 主断言：改前该断言失败（fresh 被当作普通请求 ⇒ 返回缓存 ['ses_busy']）。
        self.assertEqual(self._data(b2), [],
                         "R15-E3-F1：fresh=1 必须 bypass 微缓存并实算新载荷（改前返回旧 busy）")
        self.assertEqual(fake.calls, 2, "R15-E3-F1：fresh 请求必须触发一次新实算")

        fresh_requests = _counter(server, "readCoalesceFreshRequests")
        fresh_bypasses = _counter(server, "readCoalesceFreshBypasses")
        cache_hits = _counter(server, "readCoalesceCacheHits")
        self.assertIsNotNone(fresh_requests, "R15-E3-G：healthz 须暴露 readCoalesceFreshRequests")
        self.assertIsNotNone(fresh_bypasses, "R15-E3-G：healthz 须暴露 readCoalesceFreshBypasses")
        self.assertGreaterEqual(fresh_requests, 1, "器械自检：fresh 调用计数应递增")
        self.assertGreaterEqual(fresh_bypasses, 1, "器械自检：fresh 应确实跳过有效缓存载荷")
        self.assertEqual(cache_hits, 0, "R15-E3-G：fresh 请求不得增加 cache-hit 计数（器械自检）")

        status, hb, _ = self._get(port, "/healthz")
        self.assertEqual(status, 200)
        counters = self._data(hb).get("bridgeCounters")
        self.assertIsInstance(counters, dict)
        self.assertIn("readCoalesceFreshRequests", counters)
        self.assertIn("readCoalesceFreshBypasses", counters)
        # 既有字段不动（add-only）。
        for key in ("readCoalesceLeaders", "readCoalesceJoined",
                    "readCoalesceCacheHits", "readCoalesceTtlMs"):
            self.assertIn(key, counters, f"add-only：既有字段 {key} 不得缺失")

        print("[R15-E3-SELFCHECK]", json.dumps({
            "case": "F1",
            "fetchCalls": fake.calls,
            "freshRequests": fresh_requests,
            "freshBypasses": fresh_bypasses,
            "cacheHitsAfterFresh": cache_hits,
            "firstBody": self._data(b1),
            "freshBody": self._data(b2),
        }, ensure_ascii=False), flush=True)

    def test_f2_header_fresh_is_equivalent(self) -> None:
        """F2：`X-Eureka-Fresh: 1` 与 query 等价（显式头形态）。"""
        fake = _FakeBusy([["ses_busy"], []])
        server, port = self._start(fake, BRIDGE_READ_COALESCE_TTL_MS=2000)

        self._get(port, "/api/session/status")
        status, body, _ = self._get(port, "/api/session/status",
                                   headers={"X-Eureka-Fresh": "1"})
        self.assertEqual(status, 200)
        self.assertEqual(self._data(body), [],
                         "R15-E3-F2：X-Eureka-Fresh: 1 必须与 fresh=1 同效")
        self.assertEqual(fake.calls, 2)
        self.assertGreaterEqual(_counter(server, "readCoalesceFreshBypasses"), 1)

    def test_f3_default_request_still_cache_hit(self) -> None:
        """F3（D 不变量）：默认请求 TTL 内仍命中缓存（不得全局删缓存 / 改 TTL 缺省）。"""
        fake = _FakeBusy([["ses_busy"], []])
        server, port = self._start(fake, BRIDGE_READ_COALESCE_TTL_MS=2000)

        _, b1, _ = self._get(port, "/api/session/status")
        _, b2, _ = self._get(port, "/api/session/status")
        self.assertEqual(self._data(b1), ["ses_busy"])
        self.assertEqual(self._data(b2), ["ses_busy"], "默认请求必须复用 TTL 内缓存")
        self.assertEqual(fake.calls, 1, "默认请求 TTL 内只实算一次（旧语义不变）")
        hits = _counter(server, "readCoalesceCacheHits")
        self.assertGreaterEqual(hits, 1, "非 fresh 路径 cache-hit 语义不变")
        self.assertEqual(_counter(server, "readCoalesceFreshRequests"), 0,
                         "默认请求不得被计入 fresh")

    def test_f4_fresh_may_join_inflight_leader(self) -> None:
        """F4（A 允许项）：fresh 允许加入同刻在途请求（in-flight 是新数据）。"""
        fake = _FakeBusy([[]], delay_s=0.4)
        server, port = self._start(fake, BRIDGE_READ_COALESCE_TTL_MS=2000)
        out: dict = {}

        def _plain() -> None:
            out["plain"] = self._get(port, "/api/session/status", timeout=8.0)

        t = threading.Thread(target=_plain, daemon=True)
        t.start()
        self.assertTrue(fake.entered.wait(3.0), "器械自检：领导者应已进入实算")
        s2, b2, _ = self._get(port, "/api/session/status?fresh=1", timeout=8.0)
        t.join(10)
        self.assertEqual(s2, 200)
        self.assertEqual(self._data(b2), [])
        self.assertEqual(fake.calls, 1, "R15-E3-F4：fresh 应加入在途领导者（不额外实算）")
        self.assertGreaterEqual(_counter(server, "readCoalesceFreshRequests"), 1)
        self.assertEqual(_counter(server, "readCoalesceCacheHits"), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
