"""HttpKeepAlivePool 复用连接的超时更新 RED/GREEN 测试（2026-12-16）。

场景（生产 fork 409 根因）：
- 池内空闲连接由早期短超时请求建立（socket timeout 较小，如 5s）；
- 后续请求显式要求更大超时（router→shard fork timeout=120s）；
- 复用连接时必须把**已有 socket** 的 timeout 更新为新值，否则 socket 仍按旧短超时
  触发 socket.timeout → 池重试一次（重复请求 / 第二次仍失败）→ 上层误报 409。

覆盖：
1. 假连接注入：_take 复用必须调用 sock.settimeout(new) 且 conn.timeout=new；
   settimeout 抛错 → 丢弃旧连接并新建（不继续用旧超时连接）。
2. 本地 http.server（127.0.0.1 随机端口）：短超时建连 → 更长超时请求且服务端延迟
   > 旧超时 → 改前旧 socket 超时触发重试（/slow 被请求 2 次）；改后 1 次成功。
"""

from __future__ import annotations

import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from http_keepalive import HttpKeepAlivePool  # noqa: E402


# ------------------------------------------------------------------ fakes
class _FakeSock:
    def __init__(self, *, fail: bool = False) -> None:
        self.calls: list[float] = []
        self.fail = fail

    def settimeout(self, value: float) -> None:
        self.calls.append(value)
        if self.fail:
            raise OSError("injected settimeout failure")


class _FakeConn:
    def __init__(self, *, timeout: float = 0.3, fail_settimeout: bool = False) -> None:
        self.timeout = timeout
        self.sock = _FakeSock(fail=fail_settimeout)
        self.closed = False

    def close(self) -> None:
        self.closed = True


def test_reused_connection_updates_socket_timeout():
    """RED（改前）：_take 只设 conn.timeout，未调 sock.settimeout → 复用仍是旧短超时。"""
    pool = HttpKeepAlivePool(timeout=0.3)
    key = ("127.0.0.1", 65530)
    fake = _FakeConn(timeout=0.3)
    pool._idle[key] = [fake]

    got = pool._take(key, 12.0)
    assert got is fake, "空闲连接应被复用"
    assert fake.timeout == 12.0
    assert fake.sock.calls == [12.0], (
        "复用连接必须对已有 sock 调用 settimeout(new_timeout)，不得沿用旧超时")


def test_settimeout_failure_discards_and_creates_new_connection():
    """settimeout 失败 → 丢弃旧连接并新建，不得继续用旧超时连接。"""
    pool = HttpKeepAlivePool(timeout=0.3)
    key = ("127.0.0.1", 65531)
    fake = _FakeConn(timeout=0.3, fail_settimeout=True)
    pool._idle[key] = [fake]

    got = pool._take(key, 12.0)
    assert got is not fake, "settimeout 失败必须丢弃旧连接并新建"
    assert fake.closed is True
    assert getattr(got, "timeout", None) == 12.0
    assert pool._idle.get(key) in (None, [])


# --------------------------------------------------------- local server
class _SendTimeHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    calls: dict[str, int] = {}
    calls_lock = threading.Lock()
    slow_delay_s = 0.8

    def log_message(self, fmt, *args):  # noqa: A003 - 静音测试输出
        return None

    def _record(self, name: str) -> None:
        with self.calls_lock:
            self.calls[name] = self.calls.get(name, 0) + 1

    def do_GET(self):  # noqa: N802
        self._record(self.path)
        if self.path == "/slow":
            time.sleep(self.slow_delay_s)
        payload = b"ok"
        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            self.wfile.flush()
        except Exception:  # noqa: BLE001 - 客户端超时关闭连接时静默
            return


class _Server:
    def __init__(self) -> None:
        _SendTimeHandler.calls = {}
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), _SendTimeHandler)
        self.httpd.daemon_threads = True
        self.port = int(self.httpd.server_address[1])
        self.thread = threading.Thread(target=self.httpd.serve_forever,
                                       kwargs={"poll_interval": 0.02}, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, exc_type, exc, tb):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(timeout=5)


def test_longer_timeout_reused_socket_not_timed_out_by_old_short_timeout():
    """短超时建连 → 长超时请求（服务端延迟 > 旧超时）应一次成功、不触发重复请求。

    改前：复用 socket 仍是 0.3s 超时 → 0.3s socket.timeout → pool 重试一次新连接，
    /slow 被请求 2 次（RED：calls==2）；改后：sock settimeout(3.0) 生效 → 1 次成功。
    """
    with _Server() as server:
        pool = HttpKeepAlivePool(timeout=0.3)
        try:
            status, body = pool.request("127.0.0.1", server.port, "GET", "/fast")
            assert status == 200 and body == b"ok"
            # 第一次短超时请求完成后连接回到空闲池（socket timeout 仍为 0.3s）。
            key = ("127.0.0.1", server.port)
            assert len(pool._idle.get(key, [])) == 1

            started = time.monotonic()
            status2, body2 = pool.request(
                "127.0.0.1", server.port, "GET", "/slow", timeout=3.0)
            elapsed = time.monotonic() - started
            assert status2 == 200 and body2 == b"ok"
            assert elapsed < 2.5, f"长超时请求不应按旧 0.3s 超时重试: {elapsed:.3f}s"
            with _SendTimeHandler.calls_lock:
                slow_calls = _SendTimeHandler.calls.get("/slow", 0)
            assert slow_calls == 1, (
                f"复用连接超时应更新为新值（否则旧超时触发 pool 重试重复请求）: {slow_calls}")
        finally:
            pool.close()
