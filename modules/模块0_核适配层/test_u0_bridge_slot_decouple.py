# -*- coding: utf-8 -*-
"""F21 R17 lane B1 桥槽位解耦套件（α 槽位分离 / β 只读微合流 / γ keep-alive）。

变更档：.trae/documents/20261011_模块0_R17桥槽位解耦实施.md
依据：R15 B1 设计档（.trae/documents/20261011_模块0_桥槽位解耦方案候选.md）——
共享桥 24 worker 槽被 SSE 长连接挤占 + HTTP/1.0 每请求一连接 churn + 三类只读
轮询端点占风暴 ~91% ⇒ 交互路径同池排队（GetHistory 桥内 1.3-13.4s）。

钉住的判据（红先证两跑制：对改前快照 RED / 改后 GREEN）：
- A1（α）：SSE token 池满 → 新 SSE 快速 503（带 Retry-After，不建核订阅）。
- A2（α）：SSE 核订阅就绪 → worker 配额移交（反证：worker 槽=1 时 HTTP 请求不被
  SSE 挤死）；SSE 结束 → token 归还（sseClientBusy 归零）。
- A3（α）：_AdmissionLease 幂等释放（SSE 移交与线程收尾双重调用不得双放）。
- A4（α 回退口）：EUREKA_BRIDGE_SLOT_PARTITION=off → 移交不发生（旧共享行为）。
- B1（β）：同 key 并发合流（领导者 1 次实算 + 跟随者共享结果）。
- B2（β）：TTL 内二连发命中缓存（实算仍 1 次）。
- B3（β）：ok=False/unknown 不缓存（fail-closed 纪律）。
- B4（β 回退口）：TTL=0 → 无合流（逐字节旧行为）。
- B5（β）：session/status（全局键 + list 判据）参与合流。
- G1（γ）：同连接复用第二请求（HTTP/1.1）+ keepaliveRequests 计数 + 空闲连接不占
  worker 槽（workerBusy=0 而连接仍在）。
- G2（γ）：空闲超时回收（空闲窗内连接保持 → 超时后 EOF + 计数）。
- G3（γ 回退口）：EUREKA_BRIDGE_HTTP_KEEPALIVE=off → HTTP/1.0 逐请求关（旧行为）。
- G4（γ）：SSE 响应 Connection: close（HTTP/1.1 下禁复用，body 直到 EOF 语义保持）。
- M1（add-only）：healthz bridgeCounters 既有 7 字段不动 + α/β/γ 新增字段在位。

I7 器械自检：每案断言观测动作发生（503 实收/移交计数>0/二连发实算次数/连接确曾
存活再回收）；红先证 = 对 pre_snapshot 两文件快照跑同一套件（RED 输出留
test_reports/f21/r17/b1/）。
运行：python -m pytest modules/模块0_核适配层/test_u0_bridge_slot_decouple.py -v
"""

import asyncio
import http.client
import json
import os
import socket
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


def _wait_until(predicate, timeout_s: float, step_s: float = 0.05) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(step_s)
    return predicate()


def _snapshot(server: Any) -> dict:
    metrics = getattr(server, "_metrics", None)
    return metrics.snapshot() if metrics is not None else {}


class _FakeStreamHandle:
    """假核 SSE 句柄：静默长开（直到 aclose）；不触真实核（防环境级连接噪声）。"""

    def __init__(self) -> None:
        self.closed = False


    def aiter(self):
        async def _gen():
            while True:
                await asyncio.sleep(0.05)
                if False:  # pragma: no cover —— 保持 async generator 语义
                    yield {}

        return _gen().__aiter__()

    async def aclose(self) -> None:
        self.closed = True


def _install_fake_connect() -> tuple:
    """把 bridge.connect_event_stream 换成假实现；返回 (恢复函数, 记录器)。"""
    old = bridge.connect_event_stream
    state: dict = {"handles": [], "calls": 0}

    async def _fake():
        state["calls"] += 1
        handle = _FakeStreamHandle()
        state["handles"].append(handle)
        return handle

    bridge.connect_event_stream = _fake
    return (lambda: setattr(bridge, "connect_event_stream", old)), state


def _raw_sse_connect(port: int, timeout: float = 6.0) -> tuple:
    """开一条 raw SSE 连接并读到响应头；返回 (socket, 头文本, 状态码行)。"""
    sock = socket.create_connection(("127.0.0.1", port), timeout=timeout)
    sock.settimeout(timeout)
    sock.sendall(b"GET /api/event?session_id=r17_unit HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")
    buf = b""
    while b"\r\n\r\n" not in buf:
        chunk = sock.recv(4096)
        if not chunk:
            break
        buf += chunk
    head = buf.decode("latin1", "replace")
    return sock, head, head.split("\r\n", 1)[0]


def _headers_dict(head: str) -> dict:
    out = {}
    for line in head.split("\r\n")[1:]:
        if ":" in line:
            k, _, v = line.partition(":")
            out[k.strip().lower()] = v.strip()
    return out


class _ServerCase(unittest.TestCase):
    """起桥接（随机端口，不触真实核）；用例级参数 patch + 收尾还原。"""

    def setUp(self) -> None:
        self._saved: dict = {}
        self._servers: list = []
        # SSE 探测周期收窄（回收语义验证用；生产缺省 15s 太长）
        self._set("SSE_CLIENT_CHECK_INTERVAL_MS", 200)
        self._set("SSE_CLIENT_CHECK_THROTTLE_MS", 100)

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

    def _start(self, **extra: Any) -> tuple:
        for key, value in extra.items():
            self._set(key, value)
        server = bridge._BoundedThreadingHTTPServer(("127.0.0.1", 0), bridge._BridgeHandler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self._servers.append(server)
        return server, server.server_address[1]

    def _get(self, port: int, path: str, timeout: float = 5.0) -> tuple:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
        try:
            conn.request("GET", path)
            resp = conn.getresponse()
            return resp.status, resp.read(), dict(resp.getheaders())
        finally:
            conn.close()


# ---- A：α 槽位分离 ----------------------------------------------------------------


class TestAlphaSlotPartition(_ServerCase):
    def test_a1_sse_pool_full_fast_503(self) -> None:
        """A1：SSE token 池满 -> 快速 503（Retry-After）+ 不建核订阅 + 计数。"""
        restore, state = _install_fake_connect()
        self.addCleanup(restore)
        server, port = self._start(BRIDGE_SSE_CLIENT_MAX=1, BRIDGE_SLOT_PARTITION=True,
                                   BRIDGE_HTTP_KEEPALIVE=True)
        sse_slot = getattr(server, "_sse_slot", None)
        self.assertIsNotNone(sse_slot, "A1 红断言：改前无 SSE token 池（槽位未分离）")
        # I7 器械自检：占满唯一 token（模拟一条在流 SSE）
        self.assertTrue(sse_slot.acquire(blocking=False), "I7：应能占满唯一 SSE token")
        sock, head, status_line = _raw_sse_connect(port)
        try:
            self.assertIn(" 503 ", status_line, f"A1：池满必须快速 503；实得 {status_line!r}")
            self.assertEqual(_headers_dict(head).get("retry-after"), "1",
                             "A1：503 须带 Retry-After")
            self.assertEqual(state["calls"], 0, "A1：池满快速失败不得先建核订阅")
            self.assertGreaterEqual(_snapshot(server).get("sseRejected", 0), 1,
                                    "A1：sseRejected 计数应递增（改前无该计数）")
        finally:
            sock.close()
            sse_slot.release()

    def test_a2_sse_handoff_frees_worker_slot(self) -> None:
        """A2：SSE 就绪后 worker 配额移交——槽=1 时 HTTP 请求不被 SSE 挤死。"""
        restore, state = _install_fake_connect()
        self.addCleanup(restore)
        server, port = self._start(BRIDGE_MAX_WORKERS=1, BRIDGE_SLOT_PARTITION=True,
                                   BRIDGE_SSE_CLIENT_MAX=4, BRIDGE_HTTP_KEEPALIVE=True)
        sock, _head, status_line = _raw_sse_connect(port)
        try:
            self.assertIn(" 200 ", status_line, f"SSE 应 200：{status_line!r}")
            self.assertTrue(
                _wait_until(lambda: _snapshot(server).get("sseHandoffs", 0) >= 1, 3.0),
                "A2 红断言：SSE 核订阅就绪后必须发生槽位移交（改前无 sseHandoffs）",
            )
            self.assertEqual(_snapshot(server).get("workerBusy", -1), 0,
                             "A2：移交后 SSE 不得再占 worker 槽")
            # 反证：worker 槽=1 时，第二条连接的健康检查必须能立刻拿到槽（不被 SSE 挤死）
            t0 = time.monotonic()
            status, _body, _hdrs = self._get(port, "/healthz", timeout=2.0)
            elapsed = time.monotonic() - t0
            self.assertEqual(status, 200, "A2：SSE 在流时 HTTP 请求应可服务")
            self.assertLess(elapsed, 1.5, "A2：HTTP 请求不得等 SSE 流结束（槽移交反证）")
        finally:
            sock.close()
        self.assertTrue(
            _wait_until(lambda: _snapshot(server).get("sseClientBusy", 1) == 0, 5.0),
            "A2：SSE 结束后 token 必须归还（sseClientBusy 归零）",
        )
        self.assertTrue(state["handles"] and state["handles"][0].closed,
                        "A2：SSE 流结束后假核订阅句柄须被偿还")

    def test_a3_lease_release_idempotent(self) -> None:
        """A3：准入租约幂等释放（双调用不双放；workerBusy 归零）。"""
        lease_cls = getattr(bridge, "_AdmissionLease", None)
        self.assertIsNotNone(lease_cls, "A3 红断言：改前无 _AdmissionLease（移交配套）")
        server, _port = self._start(BRIDGE_MAX_WORKERS=2)
        acquire = getattr(server, "_acquire_worker_slot", None)
        self.assertIsNotNone(acquire, "A3 红断言：改前无槽位账本方法")
        acquire()
        self.assertEqual(_snapshot(server).get("workerBusy"), 1)
        lease = lease_cls(server, lease_cls.WORKER)
        lease.release()
        lease.release()  # 幂等：第二次为 no-op（不得 ValueError 双放）
        self.assertEqual(_snapshot(server).get("workerBusy"), 0,
                         "A3：租约释放后 workerBusy 应归零")
        self.assertTrue(server._slot.acquire(blocking=False), "A3：槽位应恰好归还一次")
        server._slot.release()

    def test_a4_partition_off_rollback(self) -> None:
        """A4（回退口）：SLOT_PARTITION=off -> 移交不发生（旧共享行为）。"""
        restore, _state = _install_fake_connect()
        self.addCleanup(restore)
        server, port = self._start(BRIDGE_MAX_WORKERS=1, BRIDGE_SLOT_PARTITION=False,
                                   BRIDGE_HTTP_KEEPALIVE=True)
        sock, _head, status_line = _raw_sse_connect(port)
        try:
            self.assertIn(" 200 ", status_line)
            time.sleep(0.4)
            self.assertEqual(_snapshot(server).get("sseHandoffs", 0), 0,
                             "A4：off 时不得发生槽位移交（回退语义）")
            self.assertEqual(_snapshot(server).get("sseClientBusy", 0), 0,
                             "A4：off 时不占 SSE token（旧共享模型）")
        finally:
            sock.close()


# ---- B：β 只读微合流 ---------------------------------------------------------------


class _FakeGov:
    """治理函数替身：可注入延迟与返回值序列；记录调用。"""

    def __init__(self, results: list, delay_s: float = 0.0) -> None:
        self.results = list(results)
        self.delay_s = delay_s
        self.calls = 0
        self.entered = threading.Event()

    def __call__(self, sid: str) -> dict:
        self.calls += 1
        self.entered.set()
        if self.delay_s:
            time.sleep(self.delay_s)
        if self.results:
            return self.results.pop(0)
        return {"ok": True, "submissions": []}


class TestBetaReadCoalesce(_ServerCase):
    def _mount(self, name: str, fake: Any) -> None:
        old = getattr(bridge, name)
        setattr(bridge, name, fake)
        self.addCleanup(lambda: setattr(bridge, name, old))

    def test_b1_inflight_join_single_computation(self) -> None:
        """B1：同 key 并发——领导者实算 1 次，跟随者共享同结果。"""
        fake = _FakeGov([{"ok": True, "status": "execution_succeeded"}], delay_s=0.6)
        self._mount("governance_query_by_child_session", fake)
        server, port = self._start(BRIDGE_READ_COALESCE_TTL_MS=500)
        self.assertIsNotNone(getattr(server, "_read_coalescer", None),
                             "B1 红断言：改前无微合流器")
        out: dict = {}

        def _worker(tag: str) -> None:
            try:
                out[tag] = self._get(port, "/api/governance/child/ses_join/status", timeout=8.0)
            except Exception as exc:  # noqa: BLE001
                out[tag] = ("EXC", exc)

        t1 = threading.Thread(target=_worker, args=("a",), daemon=True)
        t1.start()
        self.assertTrue(fake.entered.wait(3.0), "I7：领导者请求应已进入实算")
        t2 = threading.Thread(target=_worker, args=("b",), daemon=True)
        t2.start()
        t1.join(10)
        t2.join(10)
        self.assertEqual(out["a"][0], 200, f"B1：领导者 200；实得 {out['a']}")
        self.assertEqual(out["b"][0], 200, f"B1：跟随者 200；实得 {out['b']}")
        self.assertEqual(fake.calls, 1, "B1 红断言：同 key 并发应合流为 1 次实算")
        self.assertGreaterEqual(_snapshot(server).get("readCoalesceJoined", 0), 1,
                                "B1：readCoalesceJoined 应递增（改前无该计数）")

    def test_b2_ttl_cache_hit(self) -> None:
        """B2：TTL 内二连发命中缓存（实算仍 1 次）。"""
        fake = _FakeGov([{"ok": True, "status": "execution_succeeded"}])
        self._mount("governance_query_by_child_session", fake)
        server, port = self._start(BRIDGE_READ_COALESCE_TTL_MS=2000)
        s1, b1, _ = self._get(port, "/api/governance/child/ses_ttl/status")
        s2, b2, _ = self._get(port, "/api/governance/child/ses_ttl/status")
        self.assertEqual((s1, s2), (200, 200))
        self.assertEqual(json.loads(b1), json.loads(b2), "B2：缓存命中结果等值")
        self.assertEqual(fake.calls, 1, "B2 红断言：TTL 内应只实算 1 次")
        self.assertGreaterEqual(_snapshot(server).get("readCoalesceCacheHits", 0), 1,
                                "B2：readCoalesceCacheHits 应递增（改前无该计数）")

    def test_b3_unknown_not_cached(self) -> None:
        """B3：ok=False/unknown 不缓存（fail-closed 纪律）。"""
        fake = _FakeGov([
            {"ok": False, "status": "unknown", "message": "未找到"},
            {"ok": True, "status": "execution_succeeded"},
        ])
        self._mount("governance_query_by_child_session", fake)
        server, port = self._start(BRIDGE_READ_COALESCE_TTL_MS=2000)
        s1, b1, _ = self._get(port, "/api/governance/child/ses_unc/status")
        s2, b2, _ = self._get(port, "/api/governance/child/ses_unc/status")
        self.assertEqual(s1, 200)
        self.assertEqual(json.loads(b1).get("data", {}).get("ok"), False)
        self.assertEqual(s2, 200)
        self.assertEqual(json.loads(b2).get("data", {}).get("ok"), True,
                         "B3：unknown 不得被缓存（第二次须实算并可见状态变化）")
        self.assertEqual(fake.calls, 2, "B3 红断言：unknown 不入缓存 -> 第二次仍实算")

    def test_b4_ttl_zero_switch_off(self) -> None:
        """B4（回退口）：TTL=0 -> 无合流（逐字节旧行为：每请求实算）。"""
        fake = _FakeGov([{"ok": True, "status": "a"}, {"ok": True, "status": "b"}])
        self._mount("governance_query_by_child_session", fake)
        server, port = self._start(BRIDGE_READ_COALESCE_TTL_MS=0)
        self.assertIsNone(getattr(server, "_read_coalescer", None),
                          "B4：TTL=0 应禁用微合流器")
        self._get(port, "/api/governance/child/ses_off/status")
        self._get(port, "/api/governance/child/ses_off/status")
        self.assertEqual(fake.calls, 2, "B4：关闭后每请求实算（旧行为钉）")

    def test_b5_session_status_endpoint_coalesced(self) -> None:
        """B5：session/status（全局键 + list 判据）参与合流。"""
        calls = {"n": 0}

        async def _fake_busy():
            calls["n"] += 1
            await asyncio.sleep(0.2)
            return ["ses_busy"]

        old = bridge.fetch_busy_session_ids
        bridge.fetch_busy_session_ids = _fake_busy
        self.addCleanup(lambda: setattr(bridge, "fetch_busy_session_ids", old))
        server, port = self._start(BRIDGE_READ_COALESCE_TTL_MS=2000)
        s1, b1, _ = self._get(port, "/api/session/status")
        s2, b2, _ = self._get(port, "/api/session/status")
        self.assertEqual((s1, s2), (200, 200))
        self.assertEqual(json.loads(b1)["data"], ["ses_busy"])
        self.assertEqual(json.loads(b2)["data"], ["ses_busy"])
        self.assertEqual(calls["n"], 1, "B5 红断言：TTL 内 session/status 应只实算 1 次")
        self.assertGreaterEqual(_snapshot(server).get("readCoalesceCacheHits", 0), 1)


# ---- G：γ keep-alive --------------------------------------------------------------


class TestGammaKeepAlive(_ServerCase):
    def test_g1_connection_reuse_and_idle_not_squatting(self) -> None:
        """G1：同连接复用第二请求（HTTP/1.1）+ 空闲连接不占 worker 槽。"""
        server, port = self._start(BRIDGE_HTTP_KEEPALIVE=True, BRIDGE_MAX_WORKERS=2)
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5.0)
        try:
            conn.request("GET", "/healthz")
            r1 = conn.getresponse()
            r1.read()
            self.assertEqual(r1.status, 200)
            self.assertEqual(r1.version, 11,
                             "G1 红断言：keep-alive 开启后响应应为 HTTP/1.1（改前 1.0）")
            self.assertTrue(_wait_until(
                lambda: _snapshot(server).get("connectionsBusy", 0) >= 1, 2.0),
                "G1：连接应计为 busy（改前无该计数）")
            self.assertTrue(_wait_until(
                lambda: _snapshot(server).get("workerBusy", -1) == 0, 2.0),
                "G1：空闲 keep-alive 连接不得占 worker 槽")
            conn.request("GET", "/healthz")
            r2 = conn.getresponse()
            r2.read()
            self.assertEqual(r2.status, 200, "G1：同连接第二请求应被服务（连接复用）")
            self.assertGreaterEqual(_snapshot(server).get("keepaliveRequests", 0), 1,
                                    "G1：keepaliveRequests 应递增（改前无该计数）")
        finally:
            conn.close()

    def test_g2_idle_timeout_reclaims(self) -> None:
        """G2：空闲窗内连接保持 -> 空闲超时后回收（EOF + 计数）。"""
        server, port = self._start(BRIDGE_HTTP_KEEPALIVE=True,
                                   BRIDGE_KEEPALIVE_IDLE_TIMEOUT_S=0.8)
        sock = socket.create_connection(("127.0.0.1", port), timeout=5.0)
        try:
            sock.settimeout(5.0)
            sock.sendall(b"GET /healthz HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")
            buf = b""
            while b"\r\n\r\n" not in buf:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                buf += chunk
            head, _, rest = buf.partition(b"\r\n\r\n")
            self.assertIn(b" 200 ", head.split(b"\r\n", 1)[0])
            # 读净响应体（Content-Length 定长；防余量字节干扰后续 EOF 判定）
            length = 0
            for line in head.split(b"\r\n")[1:]:
                if line.lower().startswith(b"content-length:"):
                    length = int(line.split(b":", 1)[1].strip())
            while len(rest) < length:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                rest += chunk
            # I7 器械自检：空闲窗内连接必须仍在（未回收）——改前 1.0 语义下此处立即 EOF
            sock.settimeout(0.35)
            alive = False
            try:
                data = sock.recv(1)
                alive = data != b""
            except socket.timeout:
                alive = True  # 无数据且未关闭 = 空闲存活（新行为）
            self.assertTrue(alive, "G2 红断言：keep-alive 空闲窗内连接不得立即关闭（改前 EOF）")
            sock.settimeout(3.0)
            eof = False
            try:
                eof = sock.recv(1) == b""
            except socket.timeout:
                eof = False
            self.assertTrue(eof, "G2：空闲超时后连接应被服务端回收（EOF）")
            self.assertGreaterEqual(_snapshot(server).get("keepaliveIdleClosed", 0), 1,
                                    "G2：keepaliveIdleClosed 应递增（改前无该计数）")
        finally:
            sock.close()

    def test_g3_keepalive_off_rollback(self) -> None:
        """G3（回退口）：HTTP_KEEPALIVE=off -> HTTP/1.0 响应（旧行为钉）。"""
        server, port = self._start(BRIDGE_HTTP_KEEPALIVE=False)
        sock = socket.create_connection(("127.0.0.1", port), timeout=5.0)
        try:
            sock.settimeout(5.0)
            sock.sendall(b"GET /healthz HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")
            buf = b""
            while b"\r\n\r\n" not in buf:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                buf += chunk
            self.assertIn(b"HTTP/1.0 200", buf.split(b"\r\n", 1)[0],
                          "G3：off 时响应协议应为 HTTP/1.0（逐字节旧行为）")
        finally:
            sock.close()

    def test_g4_sse_connection_close_header(self) -> None:
        """G4：SSE 响应在 HTTP/1.1 下显式 Connection: close（body 直到 EOF 语义保持）。"""
        restore, _state = _install_fake_connect()
        self.addCleanup(restore)
        server, port = self._start(BRIDGE_HTTP_KEEPALIVE=True)
        sock, head, status_line = _raw_sse_connect(port)
        try:
            self.assertIn(" 200 ", status_line)
            self.assertEqual(_headers_dict(head).get("connection", "").lower(), "close",
                             "G4 红断言：HTTP/1.1 下 SSE 必须显式 Connection: close（防误复用）")
        finally:
            sock.close()


# ---- M：counters add-only -----------------------------------------------------------


class TestCountersAddOnly(_ServerCase):
    def test_m1_healthz_counters_backward_compatible(self) -> None:
        """M1：既有 7 字段不动 + α/β/γ 新字段在位（add-only）。"""
        server, port = self._start()
        status, body, _ = self._get(port, "/healthz")
        self.assertEqual(status, 200)
        data = json.loads(body)["data"]
        counters = data.get("bridgeCounters")
        self.assertIsInstance(counters, dict, "M1：healthz 应含 bridgeCounters")
        for key in ("accepted", "rejected", "queueDepth", "queueDepthMax",
                    "workerBusy", "workerCapacity", "listenBacklog"):
            self.assertIn(key, counters, f"M1：既有字段 {key} 不得缺失（add-only）")
        for key in ("sseClientBusy", "sseClientCapacity", "sseHandoffs", "sseRejected",
                    "readCoalesceLeaders", "readCoalesceJoined", "readCoalesceCacheHits",
                    "readCoalesceTtlMs", "connectionsBusy", "connectionsCapacity",
                    "keepaliveRequests", "keepaliveIdleClosed"):
            self.assertIn(key, counters, f"M1 红断言：新字段 {key} 应存在（改前无）")
        self.assertEqual(counters["workerCapacity"], getattr(bridge, "BRIDGE_MAX_WORKERS", -1),
                         "M1：既有字段语义不变")


if __name__ == "__main__":
    unittest.main(verbosity=2)
