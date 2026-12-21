# -*- coding: utf-8 -*-
"""F21 R10 W8 桥 SSE 池缺陷修复套件（通道 A；红先证两跑制）。

变更档：.trae/documents/20261008_模块0_桥SSE池缺陷修复.md

钉住的消费方契约：
- R1（红主断言·修前红）：客户端在核订阅就绪窗口内异常 abort（RST）→ 桥必须偿还
  核订阅句柄（aclose），不得泄漏池槽——修前 200 头写异常跳过 aclose，核订阅连接
  永久滞留（W1 实证 30 条核连接 25 分钟不释放的代码可解释泄漏面）。
- R2（红主断言·修前红）：SSE 池满时池等待超时不得误报「SSE 连接/首帧超时」——
  KernelTimeoutError 且 error.code=SSE_POOL_TIMEOUT；同刻核直连 / 桥常规端点
  正常（对照组）。修前：文案「SSE 连接/首帧超时」且无 error.code。
- R3（红主断言·修前红）：静默流周期发出心跳注释帧（`:hb`，SSE 规范注释行）。
- R4（回归钉）：流建立后客户端断开（FIN）→ 上游核订阅在探测周期内回收。
- R5（单元钉）：`_sse_flow` 断开前置探测 / 写头失败 → 句柄偿还。
- R6（单元钉）：静默窗心跳失败 → 流回收（句柄关闭）。
- I7 器械自检：每案断言观测动作发生（mock 核侧真实 TCP 计数 / 收帧），判据非恒真。

mock 手法（popper-sword-coding 手法 #1 双路并发 / #7 消融）：本地回环 mock 核
（ThreadingHTTPServer，持 SSE 连接 + 真实 TCP 计数 + 可选响应头延迟）；桥实例走
独立测试端口（port=0）。全程不碰真实核（4096 已下线；硬约束禁拉起核/桥）。
窗口常量：探测周期测试内收窄为 250ms（生产缺省 15s）；底噪 = loopback 建连 < 10ms。

运行方式：`python -m pytest modules/模块0_核适配层/test_u0_bridge_sse_pool.py -v`
（或模块目录下 `python test_u0_bridge_sse_pool.py`）。
"""

import asyncio
import contextlib
import json
import os
import socket
import struct
import sys
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import httpx  # noqa: E402

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402


# ---- mock 核（本地回环；真实 TCP 连接计数） ----------------------------------------


class _MockSseKernelHandler(BaseHTTPRequestHandler):
    """mock 核：/event 持 SSE 连接（真实 TCP 计数 + 可选响应头延迟）；/ping 与
    /session/status 健康对照端点。

    - sse_active：当前活跃 /event 连接数（桥侧 aclose → 对端写失败 → 递减）；
    - sse_accepted：累计接受订阅数（器械自检用：观测动作发生性）；
    - header_delay_s：/event 响应头延迟（复现「桥在就绪屏障窗口等待核响应头」
      时客户端 abort 的泄漏窗口）。
    """

    protocol_version = "HTTP/1.1"
    header_delay_s = 0.0
    heartbeat_interval_s = 0.05
    lock = threading.Lock()
    sse_active = 0
    sse_accepted = 0

    @classmethod
    def reset_counts(cls) -> None:
        with cls.lock:
            cls.sse_active = 0
            cls.sse_accepted = 0

    def log_message(self, fmt: str, *args) -> None:  # 静默
        pass

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path in ("/event", "/api/event"):
            cls = type(self)
            with cls.lock:
                cls.sse_active += 1
                cls.sse_accepted += 1
            try:
                if cls.header_delay_s > 0:
                    time.sleep(cls.header_delay_s)
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.end_headers()
                self.close_connection = True
                while True:
                    # 服务端注释帧：①保持写侧活跃（桥侧关闭后首个写即报错，
                    # mock 据此发现对端关闭并递减计数）；②对桥读循环表现为
                    # 「无业务帧」（bridge 忽略注释行，aiter 不产出）。
                    self.wfile.write(b":kh\n\n")
                    self.wfile.flush()
                    time.sleep(type(self).heartbeat_interval_s)
            except OSError:
                pass
            finally:
                with type(self).lock:
                    type(self).sse_active -= 1
            return
        if path == "/ping":
            self._send_json(200, {"ok": True})
            return
        if path == "/session/status":
            self._send_json(200, {})
            return
        self._send_json(404, {"error": "mock kernel 404"})


def _start_server(handler_cls: type) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def _wait_until(predicate, timeout_s: float, step_s: float = 0.05) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(step_s)
    return predicate()


def _abort_close(sock: socket.socket) -> None:
    """异常 abort 关闭（RST）：模拟客户端崩溃/异常断开（写侧立即报错）。"""
    try:
        linger = struct.pack("HH", 1, 0) if os.name == "nt" else struct.pack("ii", 1, 0)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, linger)
    except OSError:
        pass
    with contextlib.suppress(OSError):
        sock.close()


# ---- 集成基类（mock 核 + 独立桥实例） ---------------------------------------------


class _W8TestCase(unittest.TestCase):
    kernel_server = None
    bridge_server = None
    client = None
    bridge_port = 0
    bridge_url = ""

    @classmethod
    def setUpClass(cls) -> None:
        cls._old_base = kernel.KERNEL_BASE_URL
        cls._old_transport = kernel.KERNEL_TRANSPORT
        cls._old_interval = bridge.SSE_CLIENT_CHECK_INTERVAL_MS
        # W8 新常量：改前快照模块无此属性（红先证 RED 轮兼容，不得 AttributeError）
        cls._had_send_timeout = hasattr(bridge, "SSE_SEND_TIMEOUT_S")
        cls._old_send_timeout = getattr(bridge, "SSE_SEND_TIMEOUT_S", None)
        _MockSseKernelHandler.reset_counts()
        _MockSseKernelHandler.header_delay_s = 0.0
        cls.kernel_server = _start_server(_MockSseKernelHandler)
        kernel.KERNEL_BASE_URL = f"http://127.0.0.1:{cls.kernel_server.server_address[1]}"
        kernel.KERNEL_TRANSPORT = None
        cls.bridge_server = bridge.create_bridge_server("127.0.0.1", 0)
        # 上游已切原生 durable /api/event；本套件只钉单客户端订阅/偿还语义，
        # 关闭共享 terminal 泵（否则额外一条上游连接混入 sse_active/池上限观测）。
        cls.bridge_server._native_pump = None
        threading.Thread(target=cls.bridge_server.serve_forever, daemon=True).start()
        cls.bridge_port = cls.bridge_server.server_address[1]
        cls.bridge_url = f"http://127.0.0.1:{cls.bridge_port}"
        cls.client = httpx.Client(trust_env=False, timeout=15.0)
        # 探测周期收窄（生产缺省 15s 太长；本套件只验证回收语义，不验证缺省值）
        bridge.SSE_CLIENT_CHECK_INTERVAL_MS = 250

    @classmethod
    def tearDownClass(cls) -> None:
        if getattr(cls, "client", None):
            cls.client.close()
        if cls.bridge_server:
            cls.bridge_server.shutdown()
            cls.bridge_server.server_close()
        if cls.kernel_server:
            cls.kernel_server.shutdown()
            cls.kernel_server.server_close()
        kernel.KERNEL_BASE_URL = cls._old_base
        kernel.KERNEL_TRANSPORT = cls._old_transport
        bridge.SSE_CLIENT_CHECK_INTERVAL_MS = cls._old_interval
        if cls._had_send_timeout:
            bridge.SSE_SEND_TIMEOUT_S = cls._old_send_timeout
        _MockSseKernelHandler.header_delay_s = 0.0

    def _raw_connect(self) -> socket.socket:
        s = socket.create_connection(("127.0.0.1", self.bridge_port), timeout=5.0)
        s.settimeout(8.0)
        return s

    @staticmethod
    def _recv_until_headers(s: socket.socket) -> bytes:
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = s.recv(4096)
            if not chunk:
                break
            buf += chunk
        return buf


# ---- R1：就绪屏障窗口内客户端异常 abort → 核订阅偿还（红主断言） -------------------


class TestR1AbortDuringConnectWindow(_W8TestCase):
    def test_abort_rst_during_connect_reclaims_upstream(self) -> None:
        _MockSseKernelHandler.header_delay_s = 1.0  # 桥在窗口内等核响应头 ~1s
        base_active = _MockSseKernelHandler.sse_active
        base_accepted = _MockSseKernelHandler.sse_accepted
        s = self._raw_connect()
        s.sendall(b"GET /api/event?session_id=ses_w8_abort HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")
        # I7 器械自检：mock 核必须已收到订阅（观测动作发生）
        self.assertTrue(
            _wait_until(lambda: _MockSseKernelHandler.sse_accepted > base_accepted, 5.0),
            "I7：mock 核未收到订阅——观测动作未发生，结论不可判定",
        )
        self.assertGreater(_MockSseKernelHandler.sse_active, base_active, "I7：订阅连接应在场")
        time.sleep(0.2)  # 确保仍在响应头延迟窗内（0.2s < 1.0s）
        # 客户端异常 abort（RST）——断桥写侧此时写 200 头会立即报错
        _abort_close(s)
        # 桥必须偿还上游订阅（就绪屏障前置探测或写失败异常路径，双路径任一）
        ok = _wait_until(
            lambda: _MockSseKernelHandler.sse_active == base_active, 8.0
        )
        self.assertTrue(
            ok,
            "R1 红断言：客户端异常 abort 后核订阅必须偿还（池槽释放）；"
            f"实得 sse_active={_MockSseKernelHandler.sse_active}（修前=1 泄漏，池满成因）",
        )
        self.assertEqual(_MockSseKernelHandler.sse_active, base_active)


# ---- R4：流建立后客户端断开（FIN）→ 探测周期内回收（回归钉） -----------------------


class TestR4FinDisconnectReclaim(_W8TestCase):
    def test_fin_disconnect_reclaims_upstream(self) -> None:
        base_active = _MockSseKernelHandler.sse_active
        s = self._raw_connect()
        s.sendall(b"GET /api/event?session_id=ses_w8_fin HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")
        head = self._recv_until_headers(s)
        self.assertIn(b" 200 ", head.split(b"\r\n")[0], f"桥应回 200：{head[:80]!r}")
        self.assertTrue(
            _wait_until(lambda: _MockSseKernelHandler.sse_active > base_active, 5.0),
            "I7：mock 核订阅应在场（观测动作发生）",
        )
        s.close()  # 正常 FIN
        ok = _wait_until(lambda: _MockSseKernelHandler.sse_active == base_active, 6.0)
        self.assertTrue(
            ok,
            f"R4：客户端 FIN 断开后上游订阅应在探测周期内回收；实得 "
            f"sse_active={_MockSseKernelHandler.sse_active}",
        )


# ---- R3：静默流心跳注释帧（红主断言） ----------------------------------------------


class TestR3IdleHeartbeatFrame(_W8TestCase):
    def test_idle_stream_emits_heartbeat_comment_frames(self) -> None:
        base_accepted = _MockSseKernelHandler.sse_accepted
        s = self._raw_connect()
        s.sendall(b"GET /api/event?session_id=ses_w8_hb HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")
        head = self._recv_until_headers(s)
        self.assertIn(b" 200 ", head.split(b"\r\n")[0], f"桥应回 200：{head[:80]!r}")
        data = b""
        deadline = time.monotonic() + 3.0
        while time.monotonic() < deadline and b":hb" not in data:
            try:
                chunk = s.recv(4096)
            except socket.timeout:
                break
            if not chunk:
                break
            data += chunk
        s.close()
        # I7 器械自检：mock 核确实被订阅（观测动作发生）
        self.assertGreater(
            _MockSseKernelHandler.sse_accepted, base_accepted,
            "I7：mock 核未收到订阅——观测动作未发生",
        )
        self.assertIn(
            b":hb", data,
            "R3 红断言：静默流必须周期发出心跳注释帧（`:hb`；修前无心跳）",
        )
        self.assertNotIn(
            b"data:", data,
            "心跳窗口不应有业务帧（mock 核只发注释帧；若命中说明判据混入无关帧）",
        )


# ---- R2：SSE 池饱和 → 池等待超时语义 + 对照（红主断言） ----------------------------


class TestR2PoolSaturationSemantics(_W8TestCase):
    def setUp(self) -> None:
        self._saved_timeout = kernel.SSE_TIMEOUT
        self._saved_limits = kernel.KERNEL_SSE_LIMITS
        self._saved_cache = dict(kernel._client_cache)
        # 池上限收窄为 2 + 池等待 1s（复现配方 A 的最小化：不需要真等 32 条）
        kernel.SSE_TIMEOUT = httpx.Timeout(connect=5.0, read=None, write=5.0, pool=1.0)
        kernel.KERNEL_SSE_LIMITS = httpx.Limits(
            max_connections=2, max_keepalive_connections=0, keepalive_expiry=5.0
        )
        kernel._client_cache.clear()
        _MockSseKernelHandler.reset_counts()

    def tearDown(self) -> None:
        kernel.SSE_TIMEOUT = self._saved_timeout
        kernel.KERNEL_SSE_LIMITS = self._saved_limits
        kernel._client_cache.clear()
        kernel._client_cache.update(self._saved_cache)

    def test_pool_wait_timeout_classified_and_upstream_healthy(self) -> None:
        with contextlib.ExitStack() as stack:
            for i in range(2):
                resp = stack.enter_context(
                    self.client.stream("GET", f"{self.bridge_url}/api/event?session_id=ses_pool_{i}")
                )
                self.assertEqual(resp.status_code, 200)
            # I7 器械自检：mock 核侧 2 条真实订阅在场（观测动作发生）
            self.assertTrue(
                _wait_until(lambda: _MockSseKernelHandler.sse_active >= 2, 5.0),
                f"I7：mock 核应见 2 条活跃订阅；实得 {_MockSseKernelHandler.sse_active}",
            )
            # 对照组①：核侧直连健康且快（故障点在桥池，不在核）
            t0 = time.monotonic()
            with httpx.Client(trust_env=False, timeout=5.0) as direct:
                ping = direct.get(f"http://127.0.0.1:{self.kernel_server.server_address[1]}/ping")
            self.assertEqual(ping.status_code, 200)
            self.assertLess(time.monotonic() - t0, 3.0, "对照组：核侧直连必须健康且快")
            # 第 3 个桥订阅：池满 → 池等待超时（补丁 1s）
            t0 = time.monotonic()
            resp3 = self.client.get(
                f"{self.bridge_url}/api/event?session_id=ses_pool_3", timeout=15.0
            )
            elapsed = time.monotonic() - t0
            body = resp3.json()
            self.assertEqual(resp3.status_code, 500)
            self.assertEqual(body["error"]["name"], "KernelTimeoutError")
            self.assertEqual(
                body["error"].get("code"), "SSE_POOL_TIMEOUT",
                f"R2 红断言：池等待超时必须带 code=SSE_POOL_TIMEOUT；实得 body={body}",
            )
            self.assertIn("池", body["error"]["message"])
            self.assertNotIn(
                "首帧超时", body["error"]["message"],
                "池等待超时不得误报「首帧超时」（同刻核首帧正常）",
            )
            self.assertGreaterEqual(elapsed, 0.8, "应经历池等待（pool timeout=1s 补丁）")
            self.assertLess(elapsed, 10.0, "不得误用生产 30s 缺省（补丁路径验证）")
            # 对照组②：桥常规端点（非 SSE/普通请求池）健康
            st = self.client.get(f"{self.bridge_url}/api/session/status")
            self.assertEqual(st.status_code, 200)


# ---- R5/R6：单元级直测（无套接字；确定性红绿） -------------------------------------


class _FakeHandle:
    def __init__(self) -> None:
        self.closed = False

    async def aclose(self) -> None:
        self.closed = True


class _FailingWriter:
    def write(self, _data: bytes) -> None:
        raise ConnectionResetError("client gone")

    def flush(self) -> None:
        pass


class _FakeConn:
    def settimeout(self, _value: float) -> None:  # pragma: no cover - 记录型桩
        pass


class _FlowHost:
    """`_sse_flow` 最小宿主（含可控 `_client_closed` 与写头失败注入）。"""

    _sse_flow = bridge._BridgeHandler._sse_flow

    def __init__(self, client_closed: bool = False, fail_header: bool = False) -> None:
        self._closed = client_closed
        self._fail_header = fail_header
        self.status = None
        self.connection = _FakeConn()
        self.wfile = _FakeWriter()

    def _client_closed(self) -> bool:
        return self._closed

    def send_response(self, code: int, message=None) -> None:
        self.status = code
        if self._fail_header:
            raise ConnectionAbortedError("client aborted during header write")

    def send_header(self, _key: str, _value: str) -> None:
        pass

    def end_headers(self) -> None:
        pass

    async def _stream_events_with_reconnect(self, _handle, _session_id: str) -> None:
        # 写头成功后的书写失败等价路径：直接抛 OSError（模拟客户端异常 abort）
        raise ConnectionResetError("client gone during stream")


class _FakeWriter:
    def __init__(self) -> None:
        self.out: list[bytes] = []

    def write(self, data: bytes) -> None:
        self.out.append(data)

    def flush(self) -> None:
        pass


class TestR5UnitSseFlowRepay(unittest.TestCase):
    def _run_flow(self, host: _FlowHost) -> _FakeHandle:
        handle = _FakeHandle()

        async def _fake_connect():
            return handle

        old = bridge.connect_event_stream
        bridge.connect_event_stream = _fake_connect
        try:
            asyncio.run(host._sse_flow("ses_unit"))
        finally:
            bridge.connect_event_stream = old
        return handle

    def test_client_closed_before_200_repays_handle(self) -> None:
        """R5a：就绪屏障窗口客户端已断开 → 不发 200 且偿还句柄（修前：发 200 且不偿还）。"""
        host = _FlowHost(client_closed=True)
        handle = self._run_flow(host)
        self.assertIsNone(host.status, "客户端已断开时不得再写 200")
        self.assertTrue(handle.closed, "R5a 红断言：核订阅句柄必须偿还（修前泄漏）")

    def test_header_write_failure_repays_handle(self) -> None:
        """R5b：200 头写出失败（异常 abort）→ 吞异常且偿还句柄（修前：上抛且泄漏）。"""
        host = _FlowHost(client_closed=False, fail_header=True)
        handle = self._run_flow(host)  # 修复后不得向上抛 ConnectionAbortedError
        self.assertEqual(host.status, 200)
        self.assertTrue(handle.closed, "R5b 红断言：写头失败路径必须偿还句柄（修前泄漏）")


class _HeartbeatHost:
    """`_stream_events` 心跳回收宿主：wfile 写失败 + 静默核流。"""

    _stream_events = bridge._BridgeHandler._stream_events

    def __init__(self, close_after_checks: int) -> None:
        self.wfile = _FailingWriter()
        self.checks = 0
        self.heartbeat_calls = 0
        self.close_after_checks = close_after_checks

    def _client_closed(self) -> bool:
        self.checks += 1
        return self.checks >= self.close_after_checks

    def _sse_heartbeat(self) -> bool:
        # 终态路线测量点：真实心跳实现（wfile 写失败 → False）；修前无此调用。
        self.heartbeat_calls += 1
        return bridge._BridgeHandler._sse_heartbeat(self)


class _SilentHandle:
    def __init__(self) -> None:
        self.closed = False

    async def _gen(self):
        while True:
            await asyncio.sleep(60)  # 静默核流（不产出业务帧）
            yield {"type": "unreachable"}  # pragma: no cover —— 保 async generator 语义

    def aiter(self):
        return self._gen().__aiter__()

    async def aclose(self) -> None:
        self.closed = True


class TestR6UnitHeartbeatReclaim(unittest.TestCase):
    def test_heartbeat_attempted_and_stream_reclaimed(self) -> None:
        """R6：静默窗心跳写失败 → 流回收（心跳被尝试 ≥1 次 + 句柄关闭）。

        修前：静默窗无任何写侧探测（heartbeat_calls=0）——本断言红。
        边界：close_after_checks 兜底防修前代码路径无限循环（判据不依赖它）。
        """
        old_interval = bridge.SSE_CLIENT_CHECK_INTERVAL_MS
        bridge.SSE_CLIENT_CHECK_INTERVAL_MS = 50
        try:
            host = _HeartbeatHost(close_after_checks=50)
            handle = _SilentHandle()
            asyncio.run(host._stream_events(handle, "ses_hb_unit"))
        finally:
            bridge.SSE_CLIENT_CHECK_INTERVAL_MS = old_interval
        self.assertGreaterEqual(
            host.heartbeat_calls, 1,
            "R6 红断言：静默窗必须尝试心跳写探（修前为 0——写侧永不探测）",
        )
        self.assertTrue(handle.closed, "心跳失败后核订阅必须偿还")


if __name__ == "__main__":
    unittest.main(verbosity=2)
