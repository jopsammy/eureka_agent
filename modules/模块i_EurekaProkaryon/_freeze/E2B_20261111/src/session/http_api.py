"""执行面 HTTP 最小面（execution_contract@0 §二，含 SSE 与 AEP 管理面）。

只做传输与路由；业务语义在 ExecutionService / AepController / Pool。
"""

from __future__ import annotations

import json
import re
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from errors import ERROR_CODES, ExecutionError, PortCapabilityMissing

_RE_PROMPT = re.compile(r"^/session/([^/]+)/prompt$")
_RE_INTERRUPT = re.compile(r"^/session/([^/]+)/interrupt$")
_RE_STATE = re.compile(r"^/session/([^/]+)/state$")
_RE_MESSAGE = re.compile(r"^/session/([^/]+)/message$")
_RE_AEP_DRAIN = re.compile(r"^/aep/drain/([^/]+)$")


class ExecutionApp:
    """把 service / controller / pool / config 绑成一个可服务的应用对象。"""

    def __init__(self, *, service=None, controller=None, pool=None, config=None,
                 not_ready_reason: str | None = None, role: str = "executor") -> None:
        self.service = service
        self.controller = controller
        self.pool = pool
        self.config = config
        self.not_ready_reason = not_ready_reason
        self.role = role
        self.stopping = threading.Event()
        self._sse_dropped = 0

    def note_sse_drop(self) -> None:
        self._sse_dropped += 1
        if self.service is not None:
            self.service.note_sse_drop()

    @property
    def sse_dropped_total(self) -> int:
        return self._sse_dropped

    def stop(self) -> None:
        self.stopping.set()
        if self.service is not None:
            self.service.shutdown()


def _error_body(exc: BaseException) -> dict:
    code = getattr(exc, "code", None)
    if isinstance(code, str) and code in ERROR_CODES:
        return {
            "code": code,
            "message": str(getattr(exc, "message", exc)),
            "session_id": getattr(exc, "session_id", None),
            "details": getattr(exc, "details", None),
        }
    return {"code": "EUREKA_NOT_READY", "message": f"internal error: {exc}",
            "session_id": None, "details": None}


def _status_of(exc: BaseException) -> int:
    status = getattr(exc, "status", None)
    if isinstance(status, int) and 400 <= status <= 599:
        return status
    code = getattr(exc, "code", None)
    if code == "EUREKA_NOT_READY":
        return 503
    return 409 if code else 500


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "EurekaProkaryonExec/0.1"

    # ------------------------------------------------------------- plumbing
    def log_message(self, fmt, *args):  # 静默：测试与探针不靠日志
        return

    @property
    def app(self) -> ExecutionApp:
        return self.server.app  # type: ignore[attr-defined]

    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    def _read_json(self) -> Any:
        length = self.headers.get("Content-Length")
        try:
            size = int(length) if length else 0
        except ValueError:
            raise ExecutionError("EUREKA_BAD_REQUEST", "Content-Length 非法")
        raw = self.rfile.read(size) if size > 0 else b""
        if not raw:
            return {}
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception as exc:
            raise ExecutionError("EUREKA_BAD_REQUEST", f"请求体不是合法 JSON: {exc}") from exc

    def _send_json(self, status: int, payload: dict) -> None:
        raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)
        self.wfile.flush()

    def _dispatch(self, method: str) -> None:
        app = self.app
        parsed = urlsplit(self.path)
        path = parsed.path
        if len(path) > 1 and path.endswith("/"):
            path = path.rstrip("/")
        query = parse_qs(parsed.query)

        try:
            if path == "/healthz":
                self._handle_healthz()
                return
            if app.not_ready_reason:
                raise ExecutionError("EUREKA_NOT_READY",
                                     f"执行面未就绪: {app.not_ready_reason}")

            if method == "POST" and path == "/session":
                status, body = app.service.create_session(self._read_json())
                self._send_json(status, body)
                return
            if method == "POST" and path == "/session/adopt":
                adopt = getattr(app.service, "adopt_session", None)
                if adopt is None:
                    raise ExecutionError("EUREKA_SESSION_NOT_FOUND", "adopt 未启用")
                status, body = adopt(self._read_json())
                self._send_json(status, body)
                return
            match = _RE_PROMPT.match(path)
            if method == "POST" and match:
                status, body = app.service.prompt(match.group(1), self._read_json())
                self._send_json(status, body)
                return
            match = _RE_INTERRUPT.match(path)
            if method == "POST" and match:
                body = self._read_json()
                status, payload = app.service.interrupt(match.group(1), body)
                self._send_json(status, payload)
                return
            match = _RE_STATE.match(path)
            if method == "GET" and match:
                self._send_json(200, app.service.state(match.group(1)))
                return
            match = _RE_MESSAGE.match(path)
            if method == "GET" and match:
                after_seq = self._int_query(query, "after_seq", -1)
                limit = self._int_query(query, "limit", 50)
                self._send_json(200, app.service.messages(match.group(1), after_seq, limit))
                return
            if method == "GET" and path == "/session":
                limit = self._int_query(query, "limit", 50)
                cursor = self._str_query(query, "cursor")
                state_filter = self._str_query(query, "state")
                self._send_json(200, app.service.list_sessions(cursor, limit, state_filter))
                return
            if method == "GET" and path == "/api/event":
                self._serve_sse(query)
                return

            if path.startswith("/aep/"):
                if not (app.config is not None and getattr(app.config, "aep_control", False)):
                    raise ExecutionError("EUREKA_SESSION_NOT_FOUND", "AEP 管理面未启用")
                self._dispatch_aep(method, path, query)
                return

            raise ExecutionError("EUREKA_SESSION_NOT_FOUND", f"未知路径: {method} {path}")
        except (ExecutionError,) as exc:
            if app.service is not None and 400 <= exc.status < 500:
                app.service.note_rejection()
            self._send_json(exc.status, exc.to_body())
        except PortCapabilityMissing as exc:
            if app.service is not None:
                app.service.note_rejection()
            self._send_json(503, {"code": "EUREKA_NOT_READY", "message": str(exc),
                                  "session_id": None, "details": None})
        except (BrokenPipeError, ConnectionResetError, socket.timeout):
            self.close_connection = True
        except Exception as exc:  # 兜底：仍用闭集错误码，不泄内部结构
            if app.service is not None:
                app.service.note_rejection()
            self._send_json(_status_of(exc), _error_body(exc))

    @staticmethod
    def _int_query(query: dict, key: str, default: int) -> int:
        raw = query.get(key)
        if not raw:
            return default
        try:
            return int(raw[0])
        except ValueError as exc:
            raise ExecutionError("EUREKA_BAD_REQUEST", f"{key} 必须是整数",
                                 details={"field": key}) from exc

    @staticmethod
    def _str_query(query: dict, key: str):
        raw = query.get(key)
        return None if not raw else raw[0]

    # --------------------------------------------------------------- handlers
    def _handle_healthz(self) -> None:
        app = self.app
        if app.not_ready_reason or app.service is None:
            reason = app.not_ready_reason or "event plane unavailable"
            self._send_json(503, {"ok": False, "code": "EUREKA_NOT_READY", "reason": reason})
            return
        body = app.service.healthz()
        if body.get("ok") is False or not body.get("ready"):
            self._send_json(503, body if body.get("ok") is False else
                            {"ok": False, "code": "EUREKA_NOT_READY", "reason": "no live shard"})
            return
        self._send_json(200, body)

    def _dispatch_aep(self, method: str, path: str, query: dict) -> None:
        app = self.app
        if method == "GET" and path == "/aep/leases":
            leases = getattr(app.service, "leases", lambda: app.controller.leases())()
            leases = [lease.to_dict() if hasattr(lease, "to_dict") else dict(lease) for lease in leases]
            self._send_json(200, leases)
            return
        if method == "GET" and path == "/aep/scale-events":
            self._send_json(200, app.pool.scale_events())
            return
        match = _RE_AEP_DRAIN.match(path)
        if method == "POST" and match:
            payload = self._read_json() or {}
            drain = getattr(app.service, "drain", None)
            if drain is None:
                drain = app.controller.drain
                result = drain(match.group(1), target_shard_id=payload.get("target_shard_id"))
            else:
                result = drain(match.group(1), target_shard_id=payload.get("target_shard_id"))
            self._send_json(202, result)
            return
        if method == "POST" and path == "/aep/shards/scale":
            payload = self._read_json()
            if not isinstance(payload, dict):
                raise ExecutionError("EUREKA_BAD_REQUEST", "请求体必须是 JSON object")
            # 契约：`{n}`（AEP 扩缩覆盖）；`n_target` 为兼容别名。
            n_target = payload.get("n", payload.get("n_target"))
            if not isinstance(n_target, int) or isinstance(n_target, bool):
                raise ExecutionError("EUREKA_BAD_REQUEST", "n 必须是整数",
                                     details={"field": "n"})
            reason = payload.get("reason") or "manual"
            scale = getattr(app.service, "scale", None)
            result = scale(n_target, str(reason)) if scale is not None else \
                app.pool.set_target(n_target, str(reason))
            self._send_json(202, result)
            return
        raise ExecutionError("EUREKA_SESSION_NOT_FOUND", f"未知 AEP 路径: {method} {path}")

    # -------------------------------------------------------------------- SSE
    def _serve_sse(self, query: dict) -> None:
        app = self.app
        service = app.service
        session_id = self._str_query(query, "session_id")
        after_seq = self._int_query(query, "after_seq", -1)
        last_event_id = self.headers.get("Last-Event-ID")
        if session_id and not service.exists(session_id):
            raise ExecutionError("EUREKA_SESSION_NOT_FOUND", "session 不存在", session_id)

        heartbeat_s = max(0.01, float(app.config.sse_heartbeat_ms) / 1000.0)
        backlog = max(1, int(app.config.sse_max_backlog))
        limit = min(200, backlog)

        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()
        try:
            self.connection.settimeout(5.0)
        except OSError:  # pragma: no cover
            pass

        cursor = int(after_seq)
        pending_last_id = last_event_id
        last_sent = time.monotonic()
        try:
            while not app.stopping.is_set():
                rows = service.fetch_events(session_id=session_id, after_seq=cursor,
                                            after_event_id=pending_last_id, limit=limit)
                if rows:
                    for row in rows:
                        frame = (
                            f"id: {row['event_id']}\n"
                            f"event: {row['type']}\n"
                            f"data: {json.dumps(row, ensure_ascii=False, separators=(',', ':'))}\n\n"
                        ).encode("utf-8")
                        self.wfile.write(frame)
                        cursor = int(row["seq"])
                        pending_last_id = None
                    self.wfile.flush()
                    last_sent = time.monotonic()
                    continue
                if time.monotonic() - last_sent >= heartbeat_s:
                    self.wfile.write(b": hb\n\n")
                    self.wfile.flush()
                    last_sent = time.monotonic()
                time.sleep(0.05)
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True
        except socket.timeout:
            app.note_sse_drop()
            self.close_connection = True
        self.close_connection = True


def make_server(app: ExecutionApp, host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    handler = type("BoundExecutionHandler", (_Handler,), {})
    server = ThreadingHTTPServer((host, int(port)), handler)
    server.daemon_threads = True
    server.app = app  # type: ignore[attr-defined]
    return server
