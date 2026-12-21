"""F701 E0-ARM-HARNESS · 基线臂（opencode）canonical API 适配器。

作用：把探针使用的 **canonical 执行契约**（execution_contract@0 §二）
**翻译**到 opencode 1.19.0 的实际 HTTP 面：

    canonical                             opencode 1.19.0
    POST /session                         POST /session {}                  (200 → {id})
    POST /session/{sid}/prompt            POST /session/{ocid}/prompt_async (204)
    POST /session/{sid}/interrupt         POST /session/{ocid}/abort        (200 true)
    GET  /session/{sid}/state             GET  /session/status              (busy|retry → busy; 无键 → idle)
    GET  /session                         GET  /session                     (数组)
    GET  /session/{sid}/message            GET  /session/{ocid}/message      (数组)
    GET  /healthz                         由 DB 行数 + 在途计数 + 进程树 RSS 派生

**不得伪造**（README 同步声明）：
  - ``counters.terminal_total`` = **0**：opencode 无 durable 终态事实，如实 0。
  - ``counters.events_appended_total`` = sidecar ``SELECT count(*) FROM event``（实时，含镜像行
    与适配器自身 ``arm.*`` 审计行）。
  - ``claude``… 无关。适配器只做形状翻译与自身动作审计（``arm.interrupt`` /
    ``arm.executor_down``），**绝不**生成 ``session.terminal`` 之类核侧语义事件。
  - ``GET /state`` 在 executor 不可达时返回 ``terminal``（reason=``executor_down``）——这是
    **派生活性状态**，不是 durable 终态；用于 fail-closed 观测。

本模块只被 ``arm_env`` / ``run_case`` 在**本进程**内以线程方式启动。
"""

from __future__ import annotations

import json
import os
import re
import secrets
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Mapping
from urllib.parse import parse_qs, urlsplit

from mirror import Mirror

SESSION_RE = re.compile(r"^ses_[a-z0-9]{20,32}$")
BUSY_TYPES = ("busy", "retry")


def now_ms() -> int:
    return int(time.time() * 1000)


def _rss_bytes_tree(root_pid: int | None) -> int:
    """进程树 RSS 合计（psutil 优先；ctypes 兜底）。读不到返回 0（不静默少算成 None）。"""
    if not root_pid:
        return 0
    try:
        import psutil  # type: ignore
    except Exception:  # pragma: no cover - optional
        psutil = None
    if psutil is not None:
        try:
            proc = psutil.Process(int(root_pid))
            total = int(proc.memory_info().rss)
            for child in proc.children(recursive=True):
                try:
                    total += int(child.memory_info().rss)
                except Exception:  # noqa: BLE001
                    continue
            return total
        except Exception:  # noqa: BLE001
            return 0
    try:  # Windows fallback
        import ctypes
        import ctypes.wintypes as wt

        class _PMC(ctypes.Structure):
            _fields_ = [
                ("cb", wt.DWORD), ("PageFaultCount", wt.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        handle = kernel32.OpenProcess(0x1000 | 0x0010, False, int(root_pid))
        if not handle:
            return 0
        try:
            counters = _PMC()
            counters.cb = ctypes.sizeof(_PMC)
            if not psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
                return 0
            return int(counters.WorkingSetSize)
        finally:
            kernel32.CloseHandle(handle)
    except Exception:  # noqa: BLE001
        return 0


class BaselineAdapter:
    """canonical 前端（ThreadingHTTPServer，127.0.0.1:0）。"""

    def __init__(
        self,
        *,
        opencode_base_url: str,
        mirror: Mirror,
        offset: int | None,
        opencode_pid: int | None,
        opencode_port: int | None,
        host: str = "127.0.0.1",
    ) -> None:
        self.opencode_base_url = opencode_base_url.rstrip("/")
        self.mirror = mirror
        self.offset = offset
        self.opencode_pid = int(opencode_pid) if opencode_pid else None
        self.opencode_port = int(opencode_port) if opencode_port else None
        self.host = host
        self._lock = threading.RLock()
        self._sessions: dict[str, str] = {}        # canonical -> opencode
        self._reverse: dict[str, str] = {}         # opencode -> canonical
        self._terminal: set[str] = set()           # canonical sessions observed as executor_down
        self._inflight = 0
        self._inflight_max = 0
        self._rejected = 0
        self._httpd: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self.port = 0

    # ------------------------------------------------------------------ life
    def start(self) -> "BaselineAdapter":
        handler = type("BoundBaselineHandler", (_Handler,), {})
        httpd = ThreadingHTTPServer((self.host, 0), handler)
        httpd.daemon_threads = True
        httpd.allow_reuse_address = True
        httpd.adapter = self  # type: ignore[attr-defined]
        self._httpd = httpd
        self.port = int(httpd.server_address[1])
        self._thread = threading.Thread(
            target=httpd.serve_forever, kwargs={"poll_interval": 0.02},
            name="f701-baseline-adapter", daemon=True,
        )
        self._thread.start()
        return self

    def stop(self) -> None:
        httpd, thread = self._httpd, self._thread
        self._httpd = None
        self._thread = None
        if httpd is not None:
            try:
                httpd.shutdown()
                httpd.server_close()
            except Exception:  # noqa: BLE001
                pass
        if thread is not None:
            thread.join(timeout=5.0)

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    # ----------------------------------------------------------- canonical API
    def create_session(self, body: Any) -> tuple[int, dict]:
        if not isinstance(body, Mapping):
            body = {}
        raw = body.get("session_id")
        canonical = raw if isinstance(raw, str) and SESSION_RE.match(raw) else ("ses_" + secrets.token_hex(12))
        with self._lock:
            existing = self._sessions.get(canonical)
            if existing is not None:
                return 200, self._creation_frame(canonical)
        status, payload = self._oc("POST", "/session", {})
        ocid = payload.get("id") if isinstance(payload, Mapping) else None
        if status not in (200, 201) or not isinstance(ocid, str) or not ocid:
            self._note_rejected()
            return 503, {
                "code": "EUREKA_NOT_READY",
                "message": f"opencode_session_create_failed status={status}",
                "session_id": canonical,
                "details": None,
            }
        with self._lock:
            self._sessions[canonical] = ocid
            self._reverse[ocid] = canonical
        return 201, self._creation_frame(canonical)

    def prompt(self, canonical: str, body: Any) -> tuple[int, dict]:
        ocid = self._ocid(canonical)
        if ocid is None:
            return self._not_found(canonical)
        if not isinstance(body, Mapping):
            body = {}
        text = body.get("text")
        if not isinstance(text, str) or not text:
            parts = body.get("parts")
            if isinstance(parts, list):
                text = "".join(
                    str(p.get("text") or "") for p in parts if isinstance(p, Mapping) and p.get("type") == "text"
                )
        if not isinstance(text, str):
            text = ""
        message_id = body.get("message_id") or body.get("messageID") or ("msg_" + secrets.token_hex(12))
        with self._lock:
            self._inflight += 1
            self._inflight_max = max(self._inflight_max, self._inflight)
        try:
            status, payload = self._oc(
                "POST", f"/session/{ocid}/prompt_async",
                {"messageID": str(message_id), "parts": [{"type": "text", "text": text}]},
            )
        finally:
            with self._lock:
                self._inflight -= 1
        if status in (200, 201, 202, 204):
            return 202, {"accepted": True, "message_id": str(message_id), "admitted_seq": None}
        self._note_rejected()
        return 503, {
            "code": "EUREKA_NOT_READY",
            "message": f"opencode_prompt_failed status={status} error={self._error_text(payload)}",
            "session_id": canonical,
            "details": None,
        }

    def interrupt(self, canonical: str, body: Any) -> tuple[int, dict]:
        ocid = self._ocid(canonical)
        if ocid is None:
            return self._not_found(canonical)
        if not isinstance(body, Mapping):
            body = {}
        interrupt_id = body.get("interrupt_id") or ("int_" + secrets.token_hex(12))
        accepted_at_ms = now_ms()
        status, payload = self._oc("POST", f"/session/{ocid}/abort", {})
        if status not in (200, 201, 202, 204):
            self._note_rejected()
            return 503, {
                "code": "EUREKA_NOT_READY",
                "message": f"opencode_abort_failed status={status} error={self._error_text(payload)}",
                "session_id": canonical,
                "details": None,
            }
        try:
            self.mirror.append_audit(
                canonical, "arm.interrupt",
                {
                    "interrupt_id": str(interrupt_id),
                    "accepted_at_ms": int(accepted_at_ms),
                    "source": "baseline_adapter",
                    "opencode_session_id": ocid,
                },
                correlation_id=str(interrupt_id),
            )
        except Exception:  # noqa: BLE001 - 审计失败不阻断中断语义
            pass
        return 202, {
            "accepted_at_ms": int(accepted_at_ms),
            "interrupt_id": str(interrupt_id),
            "interrupt_seq": None,
        }

    def state(self, canonical: str) -> tuple[int, dict]:
        ocid = self._ocid(canonical)
        if ocid is None:
            return self._not_found(canonical)
        status, payload = self._oc("GET", "/session/status")
        if status != 200 or not isinstance(payload, Mapping):
            self._mark_executor_down(canonical, ocid)
            return 200, self._state_frame(canonical, "terminal", terminal_reason="executor_down")
        entry = payload.get(ocid)
        if isinstance(entry, Mapping) and entry.get("type") in BUSY_TYPES:
            return 200, self._state_frame(canonical, "busy")
        if canonical in self._terminal:
            return 200, self._state_frame(canonical, "terminal", terminal_reason="executor_down")
        return 200, self._state_frame(canonical, "idle")

    def list_sessions(self, query: Mapping[str, list[str]]) -> tuple[int, dict]:
        _, payload = self._oc("GET", "/session/status")
        status_map = payload if isinstance(payload, Mapping) else {}
        rows: list[dict[str, Any]] = []
        with self._lock:
            items = list(self._sessions.items())
        for canonical, ocid in items:
            entry = status_map.get(ocid)
            if isinstance(entry, Mapping) and entry.get("type") in BUSY_TYPES:
                state = "busy"
            elif canonical in self._terminal:
                state = "terminal"
            else:
                state = "idle"
            rows.append({
                "session_id": canonical,
                "state": state,
                "executor_pid": self.opencode_pid,
                "executor_shard_id": None,
            })
        state_filter = (query.get("state") or [None])[0]
        if state_filter:
            rows = [row for row in rows if row["state"] == state_filter]
        return 200, {"sessions": rows, "next_cursor": None}

    def messages(self, canonical: str, query: Mapping[str, list[str]]) -> tuple[int, dict]:
        ocid = self._ocid(canonical)
        if ocid is None:
            return self._not_found(canonical)
        status, payload = self._oc("GET", f"/session/{ocid}/message")
        if status != 200:
            return 200, {"session_id": canonical, "messages": [], "next_cursor": None}
        messages = payload if isinstance(payload, list) else (
            payload.get("messages") if isinstance(payload, Mapping) else []
        )
        return 200, {"session_id": canonical, "messages": messages or [], "next_cursor": None}

    # ---------------------------------------------------------------- healthz
    def healthz(self) -> dict[str, Any]:
        status, payload = self._oc("GET", "/session/status", timeout=2.0)
        busy = 0
        if status == 200 and isinstance(payload, Mapping):
            busy = sum(1 for entry in payload.values()
                       if isinstance(entry, Mapping) and entry.get("type") in BUSY_TYPES)
        # 计数面 = **同一个 sidecar 镜像库**（与探针 --db 同一文件、同一表），
        # 且在同一次调用内以单条 SQL 快照，消除跨源/跨语句的边界差。
        counters_snapshot = self.mirror.counter_snapshot()
        with self._lock:
            depth = self._inflight
            depth_max = self._inflight_max
            rejected = self._rejected
            sessions_total = len(self._sessions)
        rss = _rss_bytes_tree(self.opencode_pid)
        return {
            "ok": True,
            "ready": True,
            "role": "baseline-adapter",
            "pid": os.getpid(),
            "now_ms": now_ms(),
            "counters": {
                "events_appended_total": int(counters_snapshot["events_appended_total"]),
                # queue_depth = 适配器「在途 prompt 请求数」（已受理未完成；外部可观测）
                "queue_depth": int(depth),
                "queue_depth_max": int(depth_max),
                "rejected_total": int(rejected),
                # opencode 无 durable 终态事实 → sidecar 无 session.terminal 行，如实 0
                "terminal_total": int(counters_snapshot["terminal_total"]),
            },
            "pool": {
                "mode": "fixed",
                "n_current": 1,
                "n_target": 1,
                "min_shards": 1,
                "max_shards": 1,
                "target_sessions_per_shard": 1,
                "shards": [{
                    "shard_id": "opencode-executor",
                    "pid": int(self.opencode_pid or 0),
                    "port": int(self.opencode_port or 0),
                    "sessions_active": int(busy),
                    "sessions_total": int(sessions_total),
                    "rss_bytes": int(rss),
                    "draining": False,
                    "dead": False,
                }],
            },
            "instance": {
                "offset": self.offset,
                "http_port": int(self.port),
                "pid": os.getpid(),
                "ports": {"http": int(self.port)},
            },
        }

    # ---------------------------------------------------------------- helpers
    def _oc(self, method: str, path: str, body: Any = None, timeout: float = 5.0) -> tuple[int, Any]:
        data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers = {"Accept": "application/json"}
        if data is not None:
            headers["Content-Type"] = "application/json; charset=utf-8"
        req = urllib.request.Request(self.opencode_base_url + path, data=data, headers=headers,
                                     method=method.upper())
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
                code = int(resp.status)
        except urllib.error.HTTPError as exc:
            raw = exc.read() if exc.fp else b""
            code = int(exc.code)
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as exc:
            return 0, {"error": f"{type(exc).__name__}: {exc}"}
        try:
            parsed = json.loads(raw.decode("utf-8") or "null")
        except (UnicodeDecodeError, json.JSONDecodeError):
            parsed = None
        return code, parsed

    def _ocid(self, canonical: str) -> str | None:
        with self._lock:
            return self._sessions.get(canonical)

    def canonical_of_opencode(self, ocid: str) -> str | None:
        """opencode session id → canonical session id（供 mirror 重映射 aggregate_id）。"""
        with self._lock:
            return self._reverse.get(str(ocid))

    def _creation_frame(self, canonical: str) -> dict[str, Any]:
        return {
            "session_id": canonical,
            "created_at_ms": now_ms(),
            "state": "idle",
            "version": 0,
            "seq": -1,
            "fencing_token": 1,
            "executor_shard_id": None,
            "executor_pid": self.opencode_pid,
        }

    def _state_frame(self, canonical: str, state: str, terminal_reason: str | None = None) -> dict[str, Any]:
        return {
            "session_id": canonical,
            "state": state,
            "version": 0,
            "seq": -1,
            "fencing_token": 1,
            "executor_shard_id": None,
            "executor_pid": self.opencode_pid,
            "active_message_id": None,
            "terminal_reason": terminal_reason,
            "terminal_event_id": None,
        }

    def _mark_executor_down(self, canonical: str, ocid: str) -> None:
        with self._lock:
            if canonical in self._terminal:
                return
            self._terminal.add(canonical)
        try:
            self.mirror.append_audit(
                canonical, "arm.executor_down",
                {
                    "reason": "executor_down",
                    "status": "failed",
                    "source": "baseline_adapter",
                    "opencode_session_id": ocid,
                    "observed_at_ms": now_ms(),
                },
                correlation_id="executor_down",
            )
        except Exception:  # noqa: BLE001
            pass

    def _not_found(self, canonical: str) -> tuple[int, dict]:
        self._note_rejected()
        return 404, {
            "code": "EUREKA_SESSION_NOT_FOUND",
            "message": "session 不存在",
            "session_id": canonical,
            "details": None,
        }

    def _note_rejected(self) -> None:
        with self._lock:
            self._rejected += 1

    @staticmethod
    def _error_text(payload: Any) -> str:
        if isinstance(payload, Mapping):
            return str(payload.get("error") or payload.get("message") or "")[:200]
        return ""


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "F701BaselineAdapter/0.1"

    def log_message(self, fmt, *args):  # 静默
        return

    @property
    def adapter(self) -> BaselineAdapter:
        return self.server.adapter  # type: ignore[attr-defined]

    def do_GET(self):  # noqa: N802
        self._dispatch("GET")

    def do_POST(self):  # noqa: N802
        self._dispatch("POST")

    def _read_json(self) -> Any:
        try:
            size = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            size = 0
        raw = self.rfile.read(size) if size > 0 else b""
        if not raw:
            return {}
        try:
            return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return {}

    def _send(self, status: int, payload: dict[str, Any]) -> None:
        raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)
        self.wfile.flush()

    def _dispatch(self, method: str) -> None:
        adapter = self.adapter
        parsed = urlsplit(self.path)
        path = parsed.path
        if len(path) > 1 and path.endswith("/"):
            path = path.rstrip("/")
        query = parse_qs(parsed.query)
        try:
            if method == "GET" and path == "/healthz":
                self._send(200, adapter.healthz())
                return
            if method == "POST" and path == "/session":
                status, body = adapter.create_session(self._read_json())
                self._send(status, body)
                return
            if method == "GET" and path == "/session":
                status, body = adapter.list_sessions(query)
                self._send(status, body)
                return
            match = re.match(r"^/session/([^/]+)/prompt$", path)
            if method == "POST" and match:
                status, body = adapter.prompt(match.group(1), self._read_json())
                self._send(status, body)
                return
            match = re.match(r"^/session/([^/]+)/interrupt$", path)
            if method == "POST" and match:
                status, body = adapter.interrupt(match.group(1), self._read_json())
                self._send(status, body)
                return
            match = re.match(r"^/session/([^/]+)/state$", path)
            if method == "GET" and match:
                status, body = adapter.state(match.group(1))
                self._send(status, body)
                return
            match = re.match(r"^/session/([^/]+)/message$", path)
            if method == "GET" and match:
                status, body = adapter.messages(match.group(1), query)
                self._send(status, body)
                return
            adapter._note_rejected()
            self._send(404, {
                "code": "EUREKA_SESSION_NOT_FOUND",
                "message": f"未知路径: {method} {path}",
                "session_id": None,
                "details": None,
            })
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True
        except Exception as exc:  # noqa: BLE001 - 兜底仍用闭集错误码
            adapter._note_rejected()
            self._send(500, {
                "code": "EUREKA_NOT_READY",
                "message": f"adapter internal error: {type(exc).__name__}",
                "session_id": None,
                "details": None,
            })
