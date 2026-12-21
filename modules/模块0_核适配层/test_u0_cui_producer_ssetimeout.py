# -*- coding: utf-8 -*-
"""R2 红先证：CUI producer 不得因 SSE 空闲超时毒化 http.client 而提前退出。

场景（本地假 SSE HTTP 服务，127.0.0.1:0，无外部依赖）：
  回 200 + text/event-stream → 发帧1 → 空闲 1.5s（> --step-timeout 0.5s）
  → 发帧2 → 关闭连接。

期望：空闲空档被当作正常 idle tick，producer 不因 ``transport_error`` 退出，
      随后帧2被消费，最终以 ``eof``（服务端关闭）收尾。
RED（未修代码）：空闲后 step 超时毒化缓冲，下次 readline 抛
      ``OSError: cannot read from timed out object`` → transport_error 提前退出，
      帧2未被消费。
"""
from __future__ import annotations

import http.server
import os
import socketserver
import sys
import threading
import time
from types import SimpleNamespace

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
_ROOT = os.path.dirname(_PACKAGE_ROOT)
for _p in (_ROOT, _PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.u0_cui_producer as producer_mod  # noqa: E402

IDLE_S = 1.5          # 空闲空档，> step_timeout(0.5)
STEP_TIMEOUT_S = 0.5
IDLE_LIMIT_S = 10.0   # 远大于空档：不得判 idle_timeout


class _FakeSseHandler(http.server.BaseHTTPRequestHandler):
    # 镜像真实桥：HTTP/1.1 + `Connection: close` + until-close 体（生产 conn.sock=None）。
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):  # silence
        pass

    def _write(self, payload: bytes) -> bool:
        try:
            self.wfile.write(payload)
            self.wfile.flush()
            return True
        except (BrokenPipeError, ConnectionResetError, OSError):
            return False

    def do_GET(self):  # noqa: N802
        if self.path.split("?", 1)[0] != "/api/event":
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()
        if not self._write(b'data: {"type": "frame.one", "data": {}}\n\n'):
            return
        time.sleep(IDLE_S)  # 空闲空档（模拟无 SSE 帧）
        if not self._write(b'data: {"type": "frame.two", "data": {}}\n\n'):
            return
        self.close_connection = True


class _StubProducer:
    """最小 producer 替身，仅供 ``_consume`` 读取循环使用（不拉真 learner）。"""

    def __init__(self, data_dir: str):
        self.data_dir = data_dir
        self.fed = []
        self._capture_handle = None
        self._strategy_active = False
        self._arm = "S0"

    def feed(self, raw):
        self.fed.append(raw)

    def _note(self, kind, fields=None):
        pass

    def status_payload(self):
        return {"ts": int(time.time())}

    def snapshot(self):
        return {"published": [], "dropped": [], "sessions": {}}

    def mark_disconnected(self, reason):
        return []


def _make_args(url: str):
    return SimpleNamespace(
        timeout=8.0,
        idle_timeout=IDLE_LIMIT_S,
        step_timeout=STEP_TIMEOUT_S,
        terminal_poll=0.0,
        backfill_window=3.0,
        backfill_quiet=0.8,
        session_id="",
        after_seq=None,
        max_events=0,
        stop_file="",
        require_terminal=False,
        _event_url=url,
        _live_url=url,
        connect_timeout=2.0,
    )


def test_producer_survives_idle_gap_without_transport_error(tmp_path):
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), _FakeSseHandler)
    httpd.daemon_threads = True
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    url = "http://127.0.0.1:%d/api/event" % port
    try:
        # 连接超时=step_timeout(0.5)：生产里 conn.sock=None 使 set_timeout 成为 no-op，
        # 实读超时即此连接期超时；空闲 1.5s > 0.5s 必触发（复现毒化路径）。
        client = producer_mod._SseClient(url, timeout_s=STEP_TIMEOUT_S)
        assert client.open() == 200
        producer = _StubProducer(str(tmp_path))
        args = _make_args(url)
        try:
            result = producer_mod._consume(producer, client, args)
        finally:
            client.close()
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5.0)

    exit_reason = str(result.get("exit_reason") or "")
    fed = int(result.get("counters", {}).get("fed", 0))

    # 关键判据：空闲空档不得演变为 transport_error 提前退出
    assert not exit_reason.startswith("transport_error"), (
        "producer 因 SSE 空闲超时毒化提前退出: exit_reason=%r fed=%d error=%r"
        % (exit_reason, fed, result.get("counters", {}).get("error"))
    )
    # 空档后的第二帧必须被消费（不是首个空档即死）
    assert fed >= 2, "空闲后第二帧未被消费: fed=%d exit_reason=%r" % (fed, exit_reason)
    # 服务端随后关闭 → 正常 eof（或 deadline），不得是错误类
    assert exit_reason in ("eof", "deadline"), "非预期退出: %r" % (exit_reason,)


if __name__ == "__main__":
    import pathlib
    import tempfile

    with tempfile.TemporaryDirectory() as _d:
        test_producer_survives_idle_gap_without_transport_error(pathlib.Path(_d))
