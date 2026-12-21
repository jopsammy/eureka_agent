"""桥全局 SSE tail/live 修复测试（2026-12-15）。

覆盖：
1. 内核 /api/event?tail=1：20k 历史不回放；新事件/新 aggregate 有界送达。
2. 桥全局 /api/event：走原生 durable tail（不回放历史）；新事件/新 aggregate 送达。
3. 桥全局流重连：带 Last-Event-ID 锚点续接，不重放历史；新建 aggregate 送达。
4. 反事实对照：把桥上游临时替换成旧 legacy `/event`（compat-full）→ 历史回放复现。
"""

from __future__ import annotations

import http.client
import json
import os
import socket
import sys
import threading
import time
from types import SimpleNamespace
from typing import Any, Optional

import pytest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
_REPO_ROOT = os.path.dirname(_PACKAGE_ROOT)
_KERNEL_SESSION = os.path.join(_REPO_ROOT, "modules", "模块i_EurekaProkaryon", "session")
for _p in (_REPO_ROOT, _PACKAGE_ROOT, _MODULE_ROOT, _KERNEL_SESSION):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402
from config import ExecConfig  # noqa: E402
from http_api import ExecutionApp, make_server  # noqa: E402
from router import RouterService, SessionMeta  # noqa: E402

SESSION_A = "ses_" + "a" * 24
SESSION_B = "ses_" + "b" * 24
SESSION_NEW = "ses_" + "c" * 24
HISTORY_N = 20000


class _HistoryPort:
    """轻量 EventPort 双：内存 20k 历史行 + O(1) head（供真实 RouterService/http_api 使用）。"""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._rows: list[dict] = []
        self._by_id: dict[str, dict] = {}
        self._by_sid: dict[str, list[dict]] = {}
        self._next_seq: dict[str, int] = {}
        self._clock_ms = int(time.time() * 1000)

    def append(self, sid: str, etype: str, data: Optional[dict] = None,
               *, seq: Optional[int] = None, event_id: Optional[str] = None,
               appended_at_ms: Optional[int] = None) -> dict:
        with self._lock:
            if seq is None:
                seq = int(self._next_seq.get(sid, -1)) + 1
            if appended_at_ms is None:
                self._clock_ms += 1
                appended_at_ms = self._clock_ms
            if event_id is None:
                event_id = f"evt_{sid[-4:]}_{seq:06d}"
            row = {
                "event_id": event_id,
                "aggregate_id": sid,
                "seq": int(seq),
                "type": etype,
                "data": dict(data or {}),
                "durable": True,
                "appended_at_ms": int(appended_at_ms),
            }
            self._rows.append(row)
            self._by_id[event_id] = row
            self._by_sid.setdefault(sid, []).append(row)
            self._next_seq[sid] = max(int(self._next_seq.get(sid, -1)), int(seq))
            return row

    def seed_history(self, sid: str, n: int) -> None:
        with self._lock:
            for i in range(n):
                self.append(sid, "message.user",
                            {"sessionID": sid, "text": f"hist-{i}"}, seq=i)

    def fetch_events(self, *, session_id=None, after_seq=-1, after_event_id=None,
                     limit=200) -> list[dict]:
        with self._lock:
            rows = list(self._rows)
        if session_id is not None:
            rows = [r for r in rows if r["aggregate_id"] == session_id]
        if after_event_id:
            anchor = self._by_id.get(after_event_id)
            if anchor is None or (session_id is not None
                                  and anchor["aggregate_id"] != session_id):
                from session.errors import ExecutionError  # noqa: PLC0415
                raise ExecutionError("EUREKA_BAD_REQUEST",
                                     "Last-Event-ID 不存在于该聚合",
                                     session_id, {"event_id": after_event_id})
            after_seq = max(int(after_seq), int(anchor["seq"]))
        after = int(after_seq)
        rows = [r for r in rows if int(r["seq"]) > after]
        if session_id is None:
            rows.sort(key=lambda r: (int(r["appended_at_ms"]),
                                     r["aggregate_id"], int(r["seq"])))
        else:
            rows.sort(key=lambda r: int(r["seq"]))
        return [dict(r) for r in rows[: int(limit)]]

    def latest_event(self, *, session_id: str) -> Optional[dict]:
        with self._lock:
            rows = self._by_sid.get(session_id, [])
            if not rows:
                return None
            return dict(max(rows, key=lambda r: int(r["seq"])))

    def get_event(self, *, event_id: str) -> Optional[dict]:
        with self._lock:
            row = self._by_id.get(event_id)
            return dict(row) if row else None


def _new_stack(port: _HistoryPort, sids: list[str],
               *, env: Optional[dict] = None) -> dict:
    old_env: dict = {}
    for key, value in (env or {}).items():
        old_env[key] = os.environ.get(key)
        os.environ[key] = str(value)
    try:
        cfg = ExecConfig(sse_heartbeat_ms=300, sse_max_backlog=64)
        router = RouterService(pool=None, port=port,
                               config=SimpleNamespace(lease_ttl_ms=5000))
        for sid in sids:
            router._meta[sid] = SessionMeta(
                session_id=sid, agent="eureka", model={},
                created_at_ms=0, shard_id="shard-1", seq=-1)
    finally:
        for key, value in old_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
    app = ExecutionApp(service=router, config=cfg)
    server = make_server(app, "127.0.0.1", 0)
    thread = threading.Thread(target=server.serve_forever,
                              kwargs={"poll_interval": 0.02}, daemon=True)
    thread.start()
    return {"cfg": cfg, "router": router, "app": app, "server": server,
            "thread": thread, "host": "127.0.0.1",
            "port": int(server.server_address[1])}


def _stop_stack(stack: dict) -> None:
    try:
        stack["app"].stopping.set()
    except Exception:
        pass
    try:
        stack["router"]._global_poll_stop.set()
        wake = getattr(stack["router"], "_global_wake", None)
        if wake is not None:
            wake.set()
    except Exception:
        pass
    try:
        stack["server"].shutdown()
        stack["server"].server_close()
    except Exception:
        pass
    try:
        stack["thread"].join(timeout=5)
    except Exception:
        pass


class _RawSseClient:
    """最小 raw SSE 客户端：读响应头 + data 帧（忽略注释/心跳）。"""

    def __init__(self, port: int, path: str, *, headers: Optional[dict] = None,
                 timeout: float = 5.0) -> None:
        self.sock = socket.create_connection(("127.0.0.1", port), timeout=timeout)
        self.sock.settimeout(timeout)
        hdr = "".join(f"{k}: {v}\r\n" for k, v in (headers or {}).items())
        self.sock.sendall(
            (f"GET {path} HTTP/1.1\r\nHost: 127.0.0.1\r\n"
             f"Accept: text/event-stream\r\n{hdr}\r\n").encode("utf-8"))
        self.buf = b""
        self.header_text = ""
        self.status_code = 0
        while b"\r\n\r\n" not in self.buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                break
            self.buf += chunk
        head, _, rest = self.buf.partition(b"\r\n\r\n")
        self.header_text = head.decode("latin1", "replace")
        self.buf = rest
        first = self.header_text.split("\r\n", 1)[0]
        parts = first.split(" ")
        if len(parts) >= 2 and parts[1].isdigit():
            self.status_code = int(parts[1])

    def header(self, name: str) -> str:
        target = name.lower()
        for line in self.header_text.split("\r\n")[1:]:
            if ":" in line:
                k, v = line.split(":", 1)
                if k.strip().lower() == target:
                    return v.strip()
        return ""

    def read_event(self, timeout: float = 1.0) -> Optional[dict]:
        deadline = time.monotonic() + timeout
        while True:
            while b"\n\n" in self.buf:
                frame, _, self.buf = self.buf.partition(b"\n\n")
                for line in frame.splitlines():
                    if line.startswith(b"data:"):
                        payload = line[len(b"data:"):].strip()
                        try:
                            obj = json.loads(payload.decode("utf-8"))
                        except Exception:
                            continue
                        if isinstance(obj, dict):
                            return obj
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return None
            self.sock.settimeout(min(remaining, 0.2))
            try:
                chunk = self.sock.recv(4096)
            except socket.timeout:
                continue
            if not chunk:
                return None
            self.buf += chunk

    def close(self) -> None:
        try:
            self.sock.close()
        except OSError:
            pass


def _start_bridge(kernel_port: int) -> tuple:
    old_base = kernel.KERNEL_BASE_URL
    old_transport = kernel.KERNEL_TRANSPORT
    old_delay = kernel.RECONNECT_BASE_DELAY
    old_retries = kernel.MAX_RECONNECT_ATTEMPTS
    old_check_interval = bridge.SSE_CLIENT_CHECK_INTERVAL_MS
    kernel.KERNEL_BASE_URL = f"http://127.0.0.1:{kernel_port}"
    kernel.KERNEL_TRANSPORT = None
    kernel.RECONNECT_BASE_DELAY = 0.05
    kernel.MAX_RECONNECT_ATTEMPTS = 3
    bridge.SSE_CLIENT_CHECK_INTERVAL_MS = 100
    try:
        kernel._client_cache.clear()
    except Exception:
        pass
    server = bridge.create_bridge_server("127.0.0.1", 0)
    # 本套件聚焦全局流主路径；共享 terminal 泵由专门套件覆盖（避免跨测试残留连接）。
    server._native_pump = None
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = int(server.server_address[1])

    def _restore() -> None:
        try:
            pump = getattr(server, "_native_pump", None)
            if pump is not None:
                pump.stop()
        except Exception:
            pass
        try:
            server.shutdown()
            server.server_close()
        except Exception:
            pass
        try:
            thread.join(timeout=5)
        except Exception:
            pass
        kernel.KERNEL_BASE_URL = old_base
        kernel.KERNEL_TRANSPORT = old_transport
        kernel.RECONNECT_BASE_DELAY = old_delay
        kernel.MAX_RECONNECT_ATTEMPTS = old_retries
        bridge.SSE_CLIENT_CHECK_INTERVAL_MS = old_check_interval
        try:
            kernel._client_cache.clear()
        except Exception:
            pass

    return server, port, _restore


# --------------------------------------------------------------------------- 内核


def test_kernel_tail_cold_no_history_and_new_events_bounded():
    port = _HistoryPort()
    port.seed_history(SESSION_A, HISTORY_N)
    stack = _new_stack(port, [SESSION_A])
    client: Optional[_RawSseClient] = None
    try:
        client = _RawSseClient(stack["port"], "/api/event?tail=1")
        assert client.status_code == 200, client.status_code
        assert client.header("X-Eureka-Sse-Cursor-Mode") == "tail"
        # 冷启动不得回放任何历史帧
        assert client.read_event(timeout=0.5) is None, "tail 冷启动回放了历史事件"

        # 连接后既有会话新事件须在有界时间（<1s）内送达
        t0 = time.monotonic()
        port.append(SESSION_A, "message.user",
                    {"sessionID": SESSION_A, "text": "live-after-tail"})
        evt = client.read_event(timeout=1.5)
        elapsed = time.monotonic() - t0
        assert evt is not None, "既有会话新事件未送达"
        assert evt.get("type") == "message.user"
        assert (evt.get("data") or {}).get("text") == "live-after-tail"
        assert elapsed < 1.0, f"新事件送达延迟 {elapsed:.3f}s >= 1s"

        # 新建 aggregate 的事件也须送达（从 seq 0）
        stack["router"]._meta[SESSION_NEW] = SessionMeta(
            session_id=SESSION_NEW, agent="eureka", model={},
            created_at_ms=0, shard_id="shard-1", seq=-1)
        t1 = time.monotonic()
        port.append(SESSION_NEW, "session.created",
                    {"sessionID": SESSION_NEW, "info": {"id": SESSION_NEW}},
                    seq=0)
        evt2 = client.read_event(timeout=1.5)
        elapsed2 = time.monotonic() - t1
        assert evt2 is not None, "新建 aggregate 事件未送达"
        assert evt2.get("type") == "session.created"
        assert (evt2.get("data") or {}).get("sessionID") == SESSION_NEW
        assert elapsed2 < 1.0, f"新 aggregate 事件送达延迟 {elapsed2:.3f}s >= 1s"
    finally:
        if client is not None:
            client.close()
        _stop_stack(stack)


def test_kernel_last_event_id_reconnect_gap_and_new_aggregate():
    """重连带 Last-Event-ID：不回放历史；断窗事件接续；新 aggregate 从 0 送达。"""
    port = _HistoryPort()
    port.seed_history(SESSION_A, 2000)
    stack = _new_stack(port, [SESSION_A])
    c1: Optional[_RawSseClient] = None
    c2: Optional[_RawSseClient] = None
    try:
        c1 = _RawSseClient(stack["port"], "/api/event?tail=1")
        assert c1.status_code == 200
        assert c1.read_event(timeout=0.4) is None
        anchor = port.append(SESSION_A, "message.user",
                             {"sessionID": SESSION_A, "text": "anchor"})
        evt = c1.read_event(timeout=1.0)
        assert evt is not None and evt.get("event_id") == anchor["event_id"], evt
        c1.close()
        c1 = None

        # 断窗期间：既有会话新事件 + 新 aggregate 创建事件
        stack["router"]._meta[SESSION_NEW] = SessionMeta(
            session_id=SESSION_NEW, agent="eureka", model={},
            created_at_ms=0, shard_id="shard-1", seq=-1)
        port.append(SESSION_A, "message.user",
                    {"sessionID": SESSION_A, "text": "during-gap"})
        port.append(SESSION_NEW, "session.created",
                    {"sessionID": SESSION_NEW, "info": {"id": SESSION_NEW}},
                    seq=0)
        c2 = _RawSseClient(stack["port"], "/api/event",
                           headers={"Last-Event-ID": anchor["event_id"]})
        assert c2.status_code == 200, c2.status_code
        got = []
        deadline = time.monotonic() + 1.5
        while len(got) < 2 and time.monotonic() < deadline:
            item = c2.read_event(timeout=0.5)
            if item is not None:
                got.append(item)
        texts = [(e.get("aggregate_id"), (e.get("data") or {}).get("text"),
                  (e.get("data") or {}).get("sessionID")) for e in got]
        assert any(agg == SESSION_A and txt == "during-gap" for agg, txt, _ in texts), texts
        assert any(sid == SESSION_NEW for _, _, sid in texts), texts
        assert all(str(txt or "") != "hist-0" for _, txt, _ in texts), texts
    finally:
        if c1 is not None:
            c1.close()
        if c2 is not None:
            c2.close()
        _stop_stack(stack)


# --------------------------------------------------------------------------- 桥集成


def test_bridge_global_sse_tail_no_history_and_live_bounded():
    port = _HistoryPort()
    port.seed_history(SESSION_A, HISTORY_N)
    stack = _new_stack(port, [SESSION_A])
    bridge_server, bridge_port, restore_bridge = _start_bridge(stack["port"])
    client: Optional[_RawSseClient] = None
    try:
        client = _RawSseClient(bridge_port, "/api/event")
        assert client.status_code == 200, client.status_code
        # 旧实现（compat-full）会在毫秒级吐历史帧；新实现 tail 不得回放
        assert client.read_event(timeout=0.6) is None, \
            "桥全局 /api/event 冷启动仍回放了历史事件"

        t0 = time.monotonic()
        port.append(SESSION_A, "message.user",
                    {"sessionID": SESSION_A, "text": "bridge-live"})
        evt = client.read_event(timeout=1.5)
        elapsed = time.monotonic() - t0
        assert evt is not None, "桥全局流未送达既有会话新事件"
        assert evt.get("type") == "message.user", evt
        assert (evt.get("data") or {}).get("text") == "bridge-live", evt
        assert elapsed < 1.0, f"桥新事件送达延迟 {elapsed:.3f}s >= 1s"

        # 新建 aggregate
        stack["router"]._meta[SESSION_NEW] = SessionMeta(
            session_id=SESSION_NEW, agent="eureka", model={},
            created_at_ms=0, shard_id="shard-1", seq=-1)
        t1 = time.monotonic()
        port.append(SESSION_NEW, "session.created",
                    {"sessionID": SESSION_NEW, "info": {"id": SESSION_NEW}},
                    seq=0)
        evt2 = client.read_event(timeout=1.5)
        elapsed2 = time.monotonic() - t1
        assert evt2 is not None, "桥全局流未送达新建 aggregate 事件"
        assert evt2.get("type") == "session.created", evt2
        assert (evt2.get("data") or {}).get("sessionID") == SESSION_NEW, evt2
        assert elapsed2 < 1.0, f"桥新 aggregate 送达延迟 {elapsed2:.3f}s >= 1s"
    finally:
        if client is not None:
            client.close()
        restore_bridge()
        _stop_stack(stack)


def test_red_control_legacy_compat_path_replays_history():
    """反事实对照：旧上游（adapter legacy /event compat-full）会回放历史。

    新实现本身不走此路径；本用例记录旧路径行为，保证主用例的「无历史帧」断言
    确实能区分旧/新实现（RED 能力自检）。
    """
    port = _HistoryPort()
    port.seed_history(SESSION_A, 2000)
    stack = _new_stack(port, [SESSION_A])
    bridge_server, bridge_port, restore_bridge = _start_bridge(stack["port"])
    old_connect = bridge.connect_event_stream
    bridge.connect_event_stream = kernel.connect_event_stream  # 旧 compat /event
    client: Optional[_RawSseClient] = None
    try:
        client = _RawSseClient(bridge_port, "/api/event")
        assert client.status_code == 200
        # legacy compat /event 首帧是 server.connected；之后应紧跟历史回放帧
        evt = None
        deadline = time.monotonic() + 2.0
        while time.monotonic() < deadline:
            cand = client.read_event(timeout=0.5)
            if cand is None:
                break
            if cand.get("type") == "server.connected":
                continue
            evt = cand
            break
        assert evt is not None, "旧 compat 路径应回放历史帧（RED 自检失败）"
        assert str((evt.get("data") or {}).get("text", "")).startswith("hist-"), evt
    finally:
        if client is not None:
            client.close()
        bridge.connect_event_stream = old_connect
        restore_bridge()
        _stop_stack(stack)


# --------------------------------------------------------------------------- 桥重连


from http.server import BaseHTTPRequestHandler as _BaseHTTPRequestHandler  # noqa: E402


class _ScriptedNativeKernelHandler(_BaseHTTPRequestHandler):
    """原生 /api/event 脚本核：首连发 A 后 EOF；重连须带 Last-Event-ID=evt_A，发 B/C。"""

    protocol_version = "HTTP/1.1"
    requests: list[dict] = []
    lock = threading.Lock()

    @classmethod
    def reset(cls) -> None:
        with cls.lock:
            cls.requests = []

    def log_message(self, fmt, *args):  # noqa: D401
        pass

    def _record(self) -> dict:
        parsed = self.path
        headers = {k.lower(): v for k, v in self.headers.items()}
        entry = {"path": parsed, "last_event_id": headers.get("last-event-id", "")}
        with type(self).lock:
            type(self).requests.append(entry)
        return entry

    def _raw_row(self, sid: str, seq: int, eid: str, text: str) -> bytes:
        row = {
            "event_id": eid,
            "aggregate_id": sid,
            "seq": seq,
            "type": "message.user",
            "data": {"sessionID": sid, "text": text},
            "durable": True,
            "appended_at_ms": int(time.time() * 1000) + seq,
        }
        return ("data: " + json.dumps(row, ensure_ascii=False) + "\n\n").encode("utf-8")

    def do_GET(self) -> None:
        if not self.path.startswith("/api/event"):
            body = b'{"error":"not found"}'
            self.send_response(404)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        entry = self._record()
        anchor = entry["last_event_id"]
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        try:
            if not anchor:
                # 首连：tail 帧 A 后 EOF（触发桥重连）
                if "tail=1" not in self.path:
                    self.wfile.write(self._raw_row(SESSION_A, 0, "evt_HIST", "history"))
                else:
                    self.wfile.write(self._raw_row(SESSION_A, 0, "evt_A", "first"))
                self.wfile.flush()
                return
            if anchor == "evt_A":
                self.wfile.write(self._raw_row(SESSION_A, 1, "evt_B", "second"))
                self.wfile.write(self._raw_row(SESSION_NEW, 0, "evt_C", "new-agg"))
                self.wfile.flush()
                time.sleep(1.5)
                return
            self.wfile.write(self._raw_row(SESSION_A, 1, "evt_WRONG", "wrong-anchor"))
            self.wfile.flush()
        except OSError:
            pass


def test_bridge_global_sse_reconnect_uses_last_event_id_no_replay():
    _ScriptedNativeKernelHandler.reset()
    server = _http_server(_ScriptedNativeKernelHandler)
    port = int(server.server_address[1])
    old_base = kernel.KERNEL_BASE_URL
    old_transport = kernel.KERNEL_TRANSPORT
    old_delay = kernel.RECONNECT_BASE_DELAY
    old_retries = kernel.MAX_RECONNECT_ATTEMPTS
    old_check_interval = bridge.SSE_CLIENT_CHECK_INTERVAL_MS
    kernel.KERNEL_BASE_URL = f"http://127.0.0.1:{port}"
    kernel.KERNEL_TRANSPORT = None
    kernel.RECONNECT_BASE_DELAY = 0.05
    kernel.MAX_RECONNECT_ATTEMPTS = 3
    bridge.SSE_CLIENT_CHECK_INTERVAL_MS = 100
    try:
        kernel._client_cache.clear()
    except Exception:
        pass
    bridge_server = bridge.create_bridge_server("127.0.0.1", 0)
    # 只验证主全局流重连；关闭 terminal 泵以免第二条脚本连接混入观测。
    bridge_server._native_pump = None
    threading.Thread(target=bridge_server.serve_forever, daemon=True).start()
    bridge_port = int(bridge_server.server_address[1])
    client: Optional[_RawSseClient] = None
    try:
        client = _RawSseClient(bridge_port, "/api/event")
        assert client.status_code == 200
        first = client.read_event(timeout=2.0)
        assert first is not None, "首连事件未送达"
        assert (first.get("data") or {}).get("text") == "first", first
        second = client.read_event(timeout=3.0)
        assert second is not None, "重连后事件未送达"
        assert (second.get("data") or {}).get("text") == "second", second
        third = client.read_event(timeout=2.0)
        assert third is not None, "重连后新建 aggregate 事件未送达"
        assert (third.get("data") or {}).get("text") == "new-agg", third
        with _ScriptedNativeKernelHandler.lock:
            reqs = list(_ScriptedNativeKernelHandler.requests)
        assert len(reqs) >= 2, reqs
        assert "tail=1" in reqs[0]["path"], reqs
        assert reqs[1]["last_event_id"] == "evt_A", reqs
        texts = [str((e.get("data") or {}).get("text", ""))
                 for e in (first, second, third)]
        assert "history" not in texts and "wrong-anchor" not in texts, texts
    finally:
        if client is not None:
            client.close()
        try:
            bridge_server.shutdown()
            bridge_server.server_close()
        except Exception:
            pass
        try:
            server.shutdown()
            server.server_close()
        except Exception:
            pass
        kernel.KERNEL_BASE_URL = old_base
        kernel.KERNEL_TRANSPORT = old_transport
        kernel.RECONNECT_BASE_DELAY = old_delay
        kernel.MAX_RECONNECT_ATTEMPTS = old_retries
        bridge.SSE_CLIENT_CHECK_INTERVAL_MS = old_check_interval
        try:
            kernel._client_cache.clear()
        except Exception:
            pass


def _http_server(handler_cls: type):
    from http.server import ThreadingHTTPServer  # noqa: PLC0415
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


# --------------------------------------------------------------------------- 返修轮（复核 FAIL/GAP）


def test_kernel_tail_and_cursor_input_validation():
    port = _HistoryPort()
    port.seed_history(SESSION_A, 5)
    stack = _new_stack(port, [SESSION_A])
    clients: list = []
    try:
        for path, expected in (
            ("/api/event?tail=banana", 400),
            ("/api/event?after_seq=-2", 400),
            ("/api/event?after_seq=abc", 400),
            ("/api/event?session_id=%s&after_seq=-2" % SESSION_A, 400),
            ("/api/event?session_id=%s&tail=banana" % SESSION_A, 400),
        ):
            c = _RawSseClient(stack["port"], path)
            clients.append(c)
            assert c.status_code == expected, (path, c.status_code, c.header_text[:200])
        # 合法组合保持语义：tail=1 + after_seq 优先 after_seq
        c = _RawSseClient(stack["port"], "/api/event?tail=1&after_seq=0")
        clients.append(c)
        assert c.status_code == 200
        assert c.header("X-Eureka-Sse-Cursor-Mode") == "after-seq"
        ev = c.read_event(timeout=0.8)
        assert ev is not None and ev.get("seq") == 1, ev
    finally:
        for c in clients:
            c.close()
        _stop_stack(stack)


def test_kernel_session_tail_no_history_and_live():
    port = _HistoryPort()
    port.seed_history(SESSION_A, 100)
    stack = _new_stack(port, [SESSION_A])
    c: Optional[_RawSseClient] = None
    try:
        c = _RawSseClient(stack["port"],
                          f"/api/event?session_id={SESSION_A}&tail=1")
        assert c.status_code == 200, c.status_code
        assert c.header("X-Eureka-Sse-Cursor-Mode") == "session-tail"
        assert c.read_event(timeout=0.4) is None, "session tail 回放了历史"
        t0 = time.monotonic()
        port.append(SESSION_A, "message.user",
                    {"sessionID": SESSION_A, "text": "session-tail-live"})
        ev = c.read_event(timeout=1.2)
        assert ev is not None, "session tail 新事件未送达"
        assert (ev.get("data") or {}).get("text") == "session-tail-live"
        assert time.monotonic() - t0 < 1.0
    finally:
        if c is not None:
            c.close()
        _stop_stack(stack)


def test_bridge_400_anchor_reconnect_falls_back_to_tail():
    """FAIL-400：上游 400 锚点失效后清 stale anchor/关闭旧 handle，按 tail 续接。"""
    from http.server import BaseHTTPRequestHandler  # noqa: PLC0415
    reqs: list = []
    lock = threading.Lock()

    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def _row(self, text: str) -> bytes:
            row = {"event_id": f"evt_{text}", "aggregate_id": SESSION_A,
                   "seq": 0 if text == "first" else 1,
                   "type": "message.user",
                   "data": {"sessionID": SESSION_A, "text": text},
                   "durable": True, "appended_at_ms": int(time.time() * 1000)}
            return ("data: " + json.dumps(row) + "\n\n").encode("utf-8")

        def do_GET(self):
            leid = self.headers.get("Last-Event-ID", "")
            with lock:
                reqs.append({"path": self.path, "leid": leid})
            if leid:
                body = b'{"error":{"code":"EUREKA_BAD_REQUEST","message":"anchor invalid"}}'
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True
            with lock:
                tail_count = sum(1 for r in reqs if "tail=1" in r["path"])
            if "tail=1" in self.path:
                self.wfile.write(self._row("first" if tail_count <= 1 else "after-fallback"))
            else:
                self.wfile.write(self._row("history"))
            self.wfile.flush()

    kserver = _http_server(H)
    kport = int(kserver.server_address[1])
    bridge_server, bport, restore = _start_bridge(kport)
    bridge_server._native_pump = None
    c: Optional[_RawSseClient] = None
    try:
        c = _RawSseClient(bport, "/api/event", timeout=8.0)
        assert c.status_code == 200
        texts = []
        deadline = time.monotonic() + 5.0
        while len(texts) < 2 and time.monotonic() < deadline:
            e = c.read_event(timeout=0.8)
            if e is not None:
                texts.append((e.get("data") or {}).get("text"))
        assert "first" in texts, texts
        assert "after-fallback" in texts, f"400 后未回落 tail: {texts} / {reqs}"
        assert "history" not in texts, texts
        with lock:
            leid_reqs = [r for r in reqs if r["leid"]]
            tail_after = [r for r in reqs if not r["leid"] and "tail=1" in r["path"]]
        assert len(leid_reqs) == 1, f"失效锚点重复重试/未清锚: {leid_reqs}"
        assert len(tail_after) >= 2, reqs
    finally:
        if c is not None:
            c.close()
        restore()
        try:
            kserver.shutdown()
            kserver.server_close()
        except Exception:
            pass


def test_kernel_warm_coalescer_tail_live_bounded():
    """GAP-W：共享刷新器已预热时，tail=1 新连接仍须立即收到 head 之后的新事件。"""
    port = _HistoryPort()
    port.seed_history(SESSION_A, HISTORY_N)
    stack = _new_stack(port, [SESSION_A], env={
        "EUREKA_ROUTER_GLOBAL_BUFFER_MAX": "64",
        "EUREKA_ROUTER_GLOBAL_REFRESH_MS": "50",
        "EUREKA_ROUTER_GLOBAL_IDLE_MS": "500",
    })
    warm: Optional[_RawSseClient] = None
    c: Optional[_RawSseClient] = None
    try:
        warm = _RawSseClient(stack["port"], "/event")
        ev = warm.read_event(timeout=1.0)
        if ev and ev.get("type") == "server.connected":
            ev = warm.read_event(timeout=1.0)
        assert ev is not None, "warm legacy /event 未返回历史帧（预热未发生）"
        time.sleep(0.15)
        warm.close()
        warm = None
        router = stack["router"]
        assert router._global_refresh_rounds > 0
        c = _RawSseClient(stack["port"], "/api/event?tail=1")
        assert c.status_code == 200
        assert c.header("X-Eureka-Sse-Cursor-Mode") == "tail"
        assert c.read_event(timeout=0.5) is None, "warm 后 tail 冷连回放历史"
        t0 = time.monotonic()
        port.append(SESSION_A, "message.user",
                    {"sessionID": SESSION_A, "text": "warm-live"})
        ev2 = c.read_event(timeout=1.5)
        elapsed = time.monotonic() - t0
        assert ev2 is not None, "warm coalescer 拖住 tail=1 新事件（>1.5s 未达）"
        assert (ev2.get("data") or {}).get("text") == "warm-live"
        assert elapsed < 1.0, f"warm tail 新事件延迟 {elapsed:.3f}s >= 1s"
    finally:
        if warm is not None:
            warm.close()
        if c is not None:
            c.close()
        _stop_stack(stack)


def test_kernel_shared_live_cursor_cross_session_gap():
    """GAP-L：另一连接推进共享游标后，重连锚点会话不得跳过非锚点会话断窗事件。"""
    port = _HistoryPort()
    port.seed_history(SESSION_A, 5)
    port.seed_history(SESSION_B, 5)
    stack = _new_stack(port, [SESSION_A, SESSION_B])
    c1 = c2 = c3 = None
    try:
        c1 = _RawSseClient(stack["port"], "/api/event?tail=1")
        assert c1.status_code == 200
        assert c1.read_event(timeout=0.35) is None
        a1 = port.append(SESSION_A, "message.user",
                         {"sessionID": SESSION_A, "text": "A1"})
        ev = c1.read_event(timeout=1.0)
        assert ev is not None and ev.get("event_id") == a1["event_id"], ev
        c1.close()
        c1 = None

        # 第二连接（模拟终端泵/另一个 SSE 客户端）推进共享 live 游标
        c2 = _RawSseClient(stack["port"], "/api/event?tail=1")
        assert c2.status_code == 200
        assert c2.read_event(timeout=0.35) is None
        b1 = port.append(SESSION_B, "message.user",
                         {"sessionID": SESSION_B, "text": "B1-gap"})
        ev2 = c2.read_event(timeout=1.0)
        assert ev2 is not None and ev2.get("event_id") == b1["event_id"], ev2

        # c1 仅带自身锚点 A1 重连；非锚点会话 B 的断窗 B1 必须送达
        c3 = _RawSseClient(stack["port"], "/api/event",
                           headers={"Last-Event-ID": a1["event_id"]})
        assert c3.status_code == 200, c3.status_code
        port.append(SESSION_B, "message.user",
                    {"sessionID": SESSION_B, "text": "B2-live"})
        got = []
        deadline = time.monotonic() + 1.5
        while time.monotonic() < deadline and not any(
                (e.get("data") or {}).get("text") == "B2-live" for e in got):
            item = c3.read_event(timeout=0.5)
            if item is not None:
                got.append(item)
        texts = [(e.get("data") or {}).get("text") for e in got]
        assert "B1-gap" in texts, f"非锚点会话断窗事件丢失: {texts}"
        assert "B2-live" in texts, texts
        assert not any(str(t or "").startswith("hist-") for t in texts), texts
    finally:
        for client in (c1, c2, c3):
            if client is not None:
                client.close()
        _stop_stack(stack)


def test_bridge_downstream_global_last_event_id_fills_gap():
    """R1：桥全局下游 Last-Event-ID 断窗续接（补断窗、不回放历史、新 aggregate 送达）。"""
    port = _HistoryPort()
    port.seed_history(SESSION_A, 100)
    stack = _new_stack(port, [SESSION_A])
    bridge_server, bport, restore = _start_bridge(stack["port"])
    bridge_server._native_pump = None
    c1 = c2 = None
    try:
        c1 = _RawSseClient(bport, "/api/event")
        assert c1.status_code == 200
        assert c1.read_event(timeout=0.5) is None
        port.append(SESSION_A, "message.user",
                    {"sessionID": SESSION_A, "text": "anchor"})
        first = c1.read_event(timeout=1.2)
        assert first is not None, "锚点事件未送达"
        anchor_id = first.get("id") or first.get("event_id")
        assert isinstance(anchor_id, str) and anchor_id, first
        c1.close()
        c1 = None

        stack["router"]._meta[SESSION_NEW] = SessionMeta(
            session_id=SESSION_NEW, agent="eureka", model={},
            created_at_ms=0, shard_id="shard-1", seq=-1)
        port.append(SESSION_A, "message.user",
                    {"sessionID": SESSION_A, "text": "gap-existing"})
        port.append(SESSION_NEW, "session.created",
                    {"sessionID": SESSION_NEW, "info": {"id": SESSION_NEW}},
                    seq=0)
        c2 = _RawSseClient(bport, "/api/event",
                           headers={"Last-Event-ID": anchor_id}, timeout=8.0)
        assert c2.status_code == 200, c2.status_code
        got = []
        deadline = time.monotonic() + 2.0
        while len(got) < 2 and time.monotonic() < deadline:
            item = c2.read_event(timeout=0.6)
            if item is not None:
                got.append(item)
        texts = [(e.get("data") or {}).get("text") for e in got]
        sids = [(e.get("data") or {}).get("sessionID") or e.get("sessionID")
                for e in got]
        assert "gap-existing" in texts, f"下游重连未补既有会话断窗: {texts}"
        assert SESSION_NEW in sids, f"下游重连未补新 aggregate: {sids}"
        assert not any(str(t or "").startswith("hist-") for t in texts), texts
        t0 = time.monotonic()
        port.append(SESSION_A, "message.user",
                    {"sessionID": SESSION_A, "text": "after-live"})
        live = c2.read_event(timeout=1.2)
        assert live is not None and (live.get("data") or {}).get("text") == "after-live"
        assert time.monotonic() - t0 < 1.0
    finally:
        if c1 is not None:
            c1.close()
        if c2 is not None:
            c2.close()
        restore()
        _stop_stack(stack)


def test_bridge_single_session_replay_never_opens_legacy_event():
    """R2：单会话重放 + live 段不得再请求 legacy /event compat-full。"""
    from http.server import BaseHTTPRequestHandler  # noqa: PLC0415
    paths: list = []
    lock = threading.Lock()

    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            with lock:
                paths.append(self.path)
            if path == "/event":
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.end_headers()
                self.close_connection = True
                return
            if path != "/api/event":
                self.send_response(404)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True
            if "after_seq" in self.path and "tail=1" not in self.path:
                rows = [
                    {"event_id": f"evt_d_{i}", "aggregate_id": "ses_" + "d" * 24,
                     "seq": i, "type": "message.user",
                     "data": {"sessionID": "ses_" + "d" * 24, "text": f"d-{i}"},
                     "durable": True, "appended_at_ms": int(time.time() * 1000) + i}
                    for i in (0, 1)
                ]
                for row in rows:
                    self.wfile.write(("data: " + json.dumps(row) + "\n\n").encode())
            self.wfile.flush()

    kserver = _http_server(H)
    kport = int(kserver.server_address[1])
    bridge_server, bport, restore = _start_bridge(kport)
    bridge_server._native_pump = None
    c: Optional[_RawSseClient] = None
    sid = "ses_" + "d" * 24
    try:
        c = _RawSseClient(bport, f"/api/event?session_id={sid}&after_seq=-1",
                          timeout=8.0)
        assert c.status_code == 200, c.status_code
        texts = []
        deadline = time.monotonic() + 2.0
        while len(texts) < 2 and time.monotonic() < deadline:
            e = c.read_event(timeout=0.5)
            if e is not None:
                texts.append((e.get("data") or {}).get("text"))
        assert texts == ["d-0", "d-1"], texts
        with lock:
            legacy = [p for p in paths if p.split("?", 1)[0] == "/event"]
            native = [p for p in paths if p.split("?", 1)[0] == "/api/event"]
        assert not legacy, f"桥仍打开 legacy /event compat-full: {legacy}"
        assert any("tail=1" in p and f"session_id={sid}" in p for p in native), native
    finally:
        if c is not None:
            c.close()
        restore()
        try:
            kserver.shutdown()
            kserver.server_close()
        except Exception:
            pass


def test_bridge_prelude_no_duplicate_mapped_seq_gap_live():
    """RR1：mapped 帧（session.status 等无顶层 seq）不得致 prelude 重放已送达事件；
    显式 Last-Event-ID 重连 0 duplicate + 断窗齐 + live 通 + 新 aggregate 送达。"""
    port = _HistoryPort()
    stack = _new_stack(port, [SESSION_A])
    bridge_server, bport, restore = _start_bridge(stack["port"])
    bridge_server._native_pump = None
    c1 = cdup = c2 = None
    try:
        c1 = _RawSseClient(bport, "/api/event")
        assert c1.status_code == 200
        assert c1.read_event(timeout=0.5) is None
        received_ids: list = []
        for seq, etype, data in (
            (0, "message.user", {"sessionID": SESSION_A, "text": "u0"}),
            (1, "session.status", {"sessionID": SESSION_A,
                                   "status": {"type": "busy"}}),
            (2, "session.status", {"sessionID": SESSION_A,
                                   "status": {"type": "idle"}}),
        ):
            port.append(SESSION_A, etype, data, seq=seq)
            ev = c1.read_event(timeout=1.2)
            assert ev is not None, f"c1 未收到 seq={seq} {etype}"
            received_ids.append(ev.get("id"))
        anchor = received_ids[-1]
        assert anchor, received_ids
        # 旧连接存活时新连接带锚点重连：不得重复已送达的 mapped status 事件
        cdup = _RawSseClient(bport, "/api/event",
                             headers={"Last-Event-ID": anchor}, timeout=8.0)
        assert cdup.status_code == 200
        assert cdup.read_event(timeout=0.6) is None, "mapped 帧重连重复投递"
        cdup.close()
        cdup = None
        c1.close()
        c1 = None

        # 断窗：既有会话 mapped status gap + 新 aggregate + 后续 live
        stack["router"]._meta[SESSION_NEW] = SessionMeta(
            session_id=SESSION_NEW, agent="eureka", model={},
            created_at_ms=0, shard_id="shard-1", seq=-1)
        port.append(SESSION_A, "session.status",
                    {"sessionID": SESSION_A, "status": {"type": "busy"},
                     "reason": "gap-status"}, seq=3)
        port.append(SESSION_NEW, "session.created",
                    {"sessionID": SESSION_NEW, "info": {"id": SESSION_NEW}}, seq=0)
        c2 = _RawSseClient(bport, "/api/event",
                           headers={"Last-Event-ID": anchor}, timeout=8.0)
        assert c2.status_code == 200
        got = []
        deadline = time.monotonic() + 2.0
        while len(got) < 2 and time.monotonic() < deadline:
            item = c2.read_event(timeout=0.6)
            if item is not None:
                got.append(item)
        port.append(SESSION_A, "message.user",
                    {"sessionID": SESSION_A, "text": "live-after-rr1"}, seq=4)
        live = c2.read_event(timeout=1.2)
        if live is not None:
            got.append(live)
        ids = [e.get("id") for e in got]
        duplicates = [i for i in ids if i in received_ids]
        assert duplicates == [], f"重连重复投递已送达 mapped 事件: {duplicates}"
        assert any((e.get("data") or {}).get("reason") == "gap-status" for e in got), got
        sids = [(e.get("data") or {}).get("sessionID") or e.get("sessionID") for e in got]
        assert SESSION_NEW in sids, f"新 aggregate 未补齐: {sids}"
        assert any((e.get("data") or {}).get("text") == "live-after-rr1" for e in got), got
        assert not any(str((e.get("data") or {}).get("text") or "").startswith("hist-")
                       for e in got), got
    finally:
        for client in (c1, cdup, c2):
            if client is not None:
                client.close()
        restore()
        _stop_stack(stack)


def test_bridge_noheader_reconnect_race_gap_not_lost():
    """RR2：旧连接已断但桥尚未探测时读到 gap 不得推进 remembered；无 header 重连补 gap。"""
    port = _HistoryPort()
    stack = _new_stack(port, [SESSION_A])
    bridge_server, bport, restore = _start_bridge(stack["port"])
    bridge_server._native_pump = None
    c1 = c2 = c3 = None
    try:
        c1 = _RawSseClient(bport, "/api/event")
        assert c1.status_code == 200
        assert c1.read_event(timeout=0.4) is None
        port.append(SESSION_A, "message.user",
                    {"sessionID": SESSION_A, "text": "anchor"}, seq=0)
        ev = c1.read_event(timeout=1.2)
        assert ev is not None
        anchor = ev.get("id")
        c1.close()
        c1 = None
        # close 后立即追加 gap 并等 0.2s：旧桥流仍可能读走 gap，但客户端未收到
        port.append(SESSION_A, "message.user",
                    {"sessionID": SESSION_A, "text": "gap-race"}, seq=1)
        time.sleep(0.2)
        server = bridge_server
        assert getattr(server, "_global_sse_last_event_id", None) == anchor, \
            "未交付 gap 推进了 remembered 锚点"
        cursors = dict(getattr(server, "_global_sse_cursors", {}))
        assert cursors.get(SESSION_A) == 0, cursors

        # 无 header 同进程重连：须补齐 gap
        c2 = _RawSseClient(bport, "/api/event")
        assert c2.status_code == 200
        got = []
        deadline = time.monotonic() + 1.2
        while time.monotonic() < deadline and not got:
            item = c2.read_event(timeout=0.4)
            if item is not None:
                got.append(item)
        texts = [(e.get("data") or {}).get("text") for e in got]
        assert "gap-race" in texts, f"无 header 重连丢 gap: {texts}"
        c2.close()
        c2 = None

        # 显式 header 路径同样补齐且不重复
        c3 = _RawSseClient(bport, "/api/event",
                           headers={"Last-Event-ID": anchor}, timeout=8.0)
        assert c3.status_code == 200
        got3 = []
        deadline = time.monotonic() + 1.2
        while time.monotonic() < deadline and not got3:
            item = c3.read_event(timeout=0.4)
            if item is not None:
                got3.append(item)
        texts3 = [(e.get("data") or {}).get("text") for e in got3]
        assert "gap-race" in texts3, f"header 重连丢 gap: {texts3}"
    finally:
        for client in (c1, c2, c3):
            if client is not None:
                client.close()
        restore()
        _stop_stack(stack)


def test_bridge_downstream_unknown_anchor_falls_back_tail():
    """跨桥重启/未知锚点：下游 Last-Event-ID 不可解析时回落 tail（200/无历史/live 通）。"""
    port = _HistoryPort()
    port.seed_history(SESSION_A, 50)
    stack = _new_stack(port, [SESSION_A])
    bridge_server, bport, restore = _start_bridge(stack["port"])
    bridge_server._native_pump = None
    c: Optional[_RawSseClient] = None
    try:
        c = _RawSseClient(bport, "/api/event",
                          headers={"Last-Event-ID": "evt_unknown_anchor"}, timeout=8.0)
        assert c.status_code == 200, c.status_code
        assert c.read_event(timeout=0.5) is None, "未知锚点回落 tail 后仍回放历史"
        t0 = time.monotonic()
        port.append(SESSION_A, "message.user",
                    {"sessionID": SESSION_A, "text": "live-after-unknown-anchor"})
        ev = c.read_event(timeout=1.2)
        assert ev is not None and (ev.get("data") or {}).get("text") == "live-after-unknown-anchor", ev
        assert time.monotonic() - t0 < 1.0
    finally:
        if c is not None:
            c.close()
        restore()
        _stop_stack(stack)


def test_bridge_remembered_anchor_400_fallback_tail_clears_prelude(monkeypatch):
    """问题4：remembered 锚点 HTTP 400 回落 tail 时不得把旧 prelude 注入 tail_fresh 句柄。"""
    from http.server import BaseHTTPRequestHandler  # noqa: PLC0415
    reqs: list = []
    lock = threading.Lock()

    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def _row(self, text: str) -> bytes:
            row = {"event_id": f"evt_{text}", "aggregate_id": SESSION_A,
                   "seq": 0, "type": "message.user",
                   "data": {"sessionID": SESSION_A, "text": text},
                   "durable": True, "appended_at_ms": int(time.time() * 1000)}
            return ("data: " + json.dumps(row) + "\n\n").encode("utf-8")

        def do_GET(self):
            leid = self.headers.get("Last-Event-ID", "")
            with lock:
                reqs.append({"path": self.path, "leid": leid})
            if leid:
                body = b'{"error":{"code":"EUREKA_BAD_REQUEST","message":"anchor invalid"}}'
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True
            self.wfile.write(self._row("live-after-fallback"))
            self.wfile.flush()
            time.sleep(0.5)

    kserver = _http_server(H)
    kport = int(kserver.server_address[1])
    bridge_server, bport, restore = _start_bridge(kport)
    bridge_server._native_pump = None
    bridge_server._global_sse_last_event_id = "evt_stale"
    bridge_server._global_sse_last_anchor = {
        "event_id": "evt_stale", "sid": SESSION_A, "seq": 0}
    bridge_server._global_sse_cursors = {SESSION_A: 0}
    prelude_calls: list = []

    async def _fake_prelude(server_obj, *, anchor_meta=None, **kwargs):
        prelude_calls.append(anchor_meta)
        return [{
            "event_id": "evt_prelude_fresh", "aggregate_id": SESSION_A,
            "seq": 1, "type": "message.user",
            "data": {"sessionID": SESSION_A, "text": "prelude-fresh"},
            "durable": True, "appended_at_ms": int(time.time() * 1000),
        }]

    monkeypatch.setattr(bridge, "_global_resume_prelude", _fake_prelude)
    c: Optional[_RawSseClient] = None
    try:
        c = _RawSseClient(bport, "/api/event", timeout=8.0)
        assert c.status_code == 200
        texts = []
        deadline = time.monotonic() + 4.0
        while time.monotonic() < deadline and not texts:
            e = c.read_event(timeout=0.6)
            if e is not None:
                texts.append((e.get("data") or {}).get("text"))
        assert "live-after-fallback" in texts, f"400 后未回落 tail: {texts} / {reqs}"
        assert "prelude-fresh" not in texts, f"400 回落 tail 仍注入 prelude: {texts}"
        assert prelude_calls == [], f"400 回落 tail 不应再取 prelude: {prelude_calls}"
    finally:
        if c is not None:
            c.close()
        restore()
        try:
            kserver.shutdown()
            kserver.server_close()
        except Exception:
            pass


def test_bridge_global_invalid_cursor_400():
    port = _HistoryPort()
    port.seed_history(SESSION_A, 5)
    stack = _new_stack(port, [SESSION_A])
    bridge_server, bport, restore = _start_bridge(stack["port"])
    bridge_server._native_pump = None
    clients: list = []
    try:
        for query_path in ("/api/event?after_seq=-2", "/api/event?after_seq=abc",
                           "/api/event?tail=banana"):
            c = _RawSseClient(bport, query_path)
            clients.append(c)
            assert c.status_code == 400, (query_path, c.status_code, c.header_text[:160])
    finally:
        for c in clients:
            c.close()
        restore()
        _stop_stack(stack)
