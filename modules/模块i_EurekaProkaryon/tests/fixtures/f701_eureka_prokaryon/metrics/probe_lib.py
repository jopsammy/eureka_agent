"""F701 A0-METER · 外部探针共用库（只读观测，不实现核内埋点）。

观测面（唯一允许）：
  - HTTP：execution_contract@0 §二（/session, /session/{id}/state, /session/{id}/interrupt,
    /healthz, /aep/*）
  - SSE ：GET /api/event（durable 事件信封，truth_hot_contract@0 §二）
  - SQLite：只读连接（file:...?mode=ro），event / aep_lease 等表
  - OS  ：进程树 RSS / PID / 端口 owner

本库不启动任何实例；live 执行由 tests/_harness/test_entry_adapter.py（F40 唯一入口）
在获授权后驱动。所有等待均为代码级墙（time.monotonic + threading.Timer 第二层）。

六值状态冻结：PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT。
诚实纪律：未测 = [UNMEASURED]；观测动作未发生 = UNDECIDABLE；
超时绝不写成 None / False / 空数组 / 0 条。
"""

from __future__ import annotations

import argparse
import contextlib
import ctypes
import ctypes.wintypes as wt
import hashlib
import http.client as httpclient
import json
import math
import os
import queue
import re
import socket
import sqlite3
import statistics
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Iterator, Mapping, Sequence

LIB_VERSION = "0.1.0"

# ---------------------------------------------------------------------------
# 冻结常量
# ---------------------------------------------------------------------------

STATUS_VALUES = ("PASS", "FAIL", "BLOCKED", "UNDECIDABLE", "STALL", "TIMEOUT")

WALL_DEFAULTS = {
    "step_s": 30.0,     # 每个等待型步骤 <= 30s
    "case_s": 120.0,    # 单案 <= 120s
    "whole_s": 300.0,   # 整轮 <= 300s（硬上限，>5min 需该轮人类授权）
    "stall_s": 30.0,    # 30s 无可观测进展 = STALL
}

DEFAULT_POLL_MS = 25          # M1 探针分辨率（metrics_contract@0 §2 M1）
DEFAULT_SSE_TIMEOUT_S = 5.0
DEFAULT_HTTP_TIMEOUT_S = 5.0

CREATE_NO_WINDOW = 0x08000000  # 一切子进程无窗（AGENTS §4.15）

# ---- HTTP 连接复用 / D-T2 瞬态端口耗尽修复（2026-11-12） --------------------
# 旧实现：每个请求 urllib.request.urlopen 新建 TCP；N=100 × 45s 下 TIME_WAIT 耗尽
# 动态端口（实测 862 次 WinError 10048），容量点被判 UNDECIDABLE。
# 新实现：按 (host, port, thread) 复用 http.client 连接（keep-alive）；连接失效有界重连。
REUSE_DISABLE_ENV = "EUREKA_PROBE_NO_REUSE"   # =1 禁用复用（红先证反事实 1）
RETRY_BACKOFFS_S = (0.05, 0.15, 0.4)          # <=3 次重连（指数退避 50/150/400ms）
TRANSIENT_WINERRORS = (10048, 10061)          # WSAEADDRINUSE / WSAECONNREFUSED = 瞬态
TRANSIENT_EXC_TYPES = (
    httpclient.RemoteDisconnected,
    httpclient.BadStatusLine,
    httpclient.CannotSendRequest,
    httpclient.ResponseNotReady,
    ConnectionResetError,
    ConnectionAbortedError,
    BrokenPipeError,
    ConnectionError,
    socket.timeout,
    TimeoutError,
)

ERROR_CODE_RE = re.compile(r"^EUREKA_[A-Z0-9_]+$")
EVENT_ID_RE = re.compile(r"^evt_[a-z0-9]{20,32}$")
SESSION_ID_RE = re.compile(r"^ses_[a-z0-9]{20,32}$")


# ---------------------------------------------------------------------------
# 时间墙 / 六值
# ---------------------------------------------------------------------------


class WallExceeded(RuntimeError):
    """代码级时间墙触发（stall / step / case / whole）。"""

    STATUS = {
        "stall": "STALL",
        "step": "TIMEOUT",
        "case": "TIMEOUT",
        "whole": "TIMEOUT",
    }

    def __init__(self, kind: str, limit_s: float, elapsed_s: float, phase: str = ""):
        self.kind = kind
        self.limit_s = limit_s
        self.elapsed_s = elapsed_s
        self.phase = phase
        super().__init__(
            f"wall_exceeded kind={kind} limit={limit_s}s elapsed={elapsed_s:.3f}s phase={phase}"
        )

    @property
    def status(self) -> str:
        return self.STATUS.get(self.kind, "TIMEOUT")


class ObservationTimeout(RuntimeError):
    """受限观测超时：该观测未发生，结论只能是「当前不可判定」。"""


class ObservationUnavailable(RuntimeError):
    """观测面不可达 / 不可读（网络错误、连接拒绝、字段缺失）。"""


class HardWatchdog:
    """threading.Timer 独立线程硬墙（第二道，防阻塞调用逃逸代码级检查）。"""

    def __init__(self, limit_s: float, kind: str = "case", on_fire: Callable[[], None] | None = None):
        self.limit_s = limit_s
        self.kind = kind
        self.on_fire = on_fire
        self.fired = False
        self.fired_at_s: float | None = None
        self._start = time.monotonic()
        self._timer = threading.Timer(limit_s, self._fire)
        self._timer.daemon = True

    def _fire(self) -> None:
        self.fired = True
        self.fired_at_s = time.monotonic() - self._start
        if self.on_fire is not None:
            try:
                self.on_fire()
            except Exception:
                pass

    def __enter__(self) -> "HardWatchdog":
        self._timer.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        self._timer.cancel()
        return False


class Wall:
    """代码级时间墙（time.monotonic 检查；step / case / whole / stall）。"""

    def __init__(
        self,
        step_s: float = WALL_DEFAULTS["step_s"],
        case_s: float = WALL_DEFAULTS["case_s"],
        whole_s: float = WALL_DEFAULTS["whole_s"],
        stall_s: float = WALL_DEFAULTS["stall_s"],
        name: str = "probe",
    ):
        self.step_s = float(step_s)
        self.case_s = float(case_s)
        self.whole_s = float(whole_s)
        self.stall_s = float(stall_s)
        self.name = name
        self.start = time.monotonic()
        self.case_deadline = self.start + self.case_s
        self.whole_deadline = self.start + self.whole_s
        self.step_deadline: float | None = None
        self.step_name = ""
        self.last_progress = self.start
        self._abort_reason: str | None = None
        self._abort_kind = "whole"
        self._lock = threading.Lock()

    # -- 基本读数 ----------------------------------------------------------
    def elapsed(self) -> float:
        return time.monotonic() - self.start

    def remaining_case(self) -> float:
        return max(0.0, self.case_deadline - time.monotonic())

    def remaining_step(self) -> float:
        if self.step_deadline is None:
            return self.remaining_case()
        return max(0.0, self.step_deadline - time.monotonic())

    def progress(self, note: str = "") -> None:
        with self._lock:
            self.last_progress = time.monotonic()
        if note:
            write_progress({"wall": self.name, "note": note, "elapsed_s": round(self.elapsed(), 3)})

    def begin_step(self, name: str) -> None:
        self.step_name = name
        self.step_deadline = time.monotonic() + self.step_s
        self.progress(f"step:{name}")

    def end_step(self) -> None:
        self.step_deadline = None
        self.step_name = ""

    def abort(self, reason: str, kind: str = "whole") -> None:
        self._abort_reason = reason
        self._abort_kind = kind

    def check(self) -> None:
        now = time.monotonic()
        if self._abort_reason:
            raise WallExceeded(self._abort_kind, self.case_s, now - self.start, self._abort_reason)
        if self.stall_s > 0 and (now - self.last_progress) > self.stall_s:
            raise WallExceeded(
                "stall", self.stall_s, now - self.last_progress,
                self.step_name or "no-progress",
            )
        if self.step_deadline is not None and now > self.step_deadline:
            raise WallExceeded("step", self.step_s, now - self.step_deadline, self.step_name)
        if now > self.case_deadline:
            raise WallExceeded("case", self.case_s, now - self.case_deadline, "case")
        if now > self.whole_deadline:
            raise WallExceeded("whole", self.whole_s, now - self.whole_deadline, "whole")

    def sleep(self, seconds: float, check_interval_s: float = 0.02) -> None:
        target = time.monotonic() + max(0.0, seconds)
        while True:
            self.check()
            left = target - time.monotonic()
            if left <= 0:
                return
            time.sleep(min(check_interval_s, left))

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "elapsed_s": round(self.elapsed(), 3),
            "step_s": self.step_s,
            "case_s": self.case_s,
            "whole_s": self.whole_s,
            "stall_s": self.stall_s,
            "step_name": self.step_name,
        }


def wait_for(
    predicate: Callable[[], Any],
    timeout_s: float,
    interval_s: float = 0.025,
    wall: Wall | None = None,
    desc: str = "condition",
) -> Any:
    """有界轮询；超时抛 ObservationTimeout（不返回 None/False 冒充确认空）。"""
    deadline = time.monotonic() + max(0.0, timeout_s)
    while True:
        if wall is not None:
            wall.check()
            wall.progress(desc)
        value = predicate()
        if value:
            return value
        if time.monotonic() >= deadline:
            raise ObservationTimeout(f"observation_timeout desc={desc} timeout_s={timeout_s}")
        time.sleep(min(interval_s, max(0.0, deadline - time.monotonic())))


def configure_stdio() -> None:
    """强制 UTF-8 输出（证据落盘确定性；避免 Windows 控制台代码页漂移）。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def now_ms() -> int:
    return int(time.time() * 1000)


def monotonic_ms() -> int:
    return int(time.monotonic() * 1000)


def write_progress(payload: Mapping[str, Any]) -> None:
    """把 PROGRESS 行写入 TEST_WALL_PROGRESS_FILE（F40 heartbeat 协议）。"""
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not path:
        return
    try:
        line = "PROGRESS " + json.dumps(dict(payload), ensure_ascii=False, sort_keys=True)
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except OSError:
        pass


# ---------------------------------------------------------------------------
# HTTP / SSE
# ---------------------------------------------------------------------------


@dataclass
class HttpResult:
    method: str
    url: str
    status: int
    body: Any
    raw: str
    headers: dict[str, str] = field(default_factory=dict)
    elapsed_ms: float = 0.0

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300

    def code(self) -> str | None:
        if isinstance(self.body, Mapping):
            for key in ("code", "error_code", "error"):
                value = self.body.get(key)
                if isinstance(value, str) and ERROR_CODE_RE.match(value):
                    return value
        return None

    def as_dict(self) -> dict[str, Any]:
        return {
            "method": self.method,
            "url": self.url,
            "status": self.status,
            "code": self.code(),
            "elapsed_ms": round(self.elapsed_ms, 3),
        }


class HttpClient:
    """极简 HTTP 客户端（stdlib http.client + 线程本地 keep-alive 复用）。

    D-T2（2026-11-12）：每次 urlopen 新建 TCP 会在 N=100/45s 下耗尽本机动态端口
    （TIME_WAIT + WinError 10048）。现按 ``(host, port, thread)`` 复用连接：
      - 线程本地独立连接（绝不跨线程共享）；
      - 响应必须 ``resp.read()`` 读完，连接才可安全复用；
      - 连接失效（RemoteDisconnected / reset / timeout / 10048 / 10061）→ 关闭 + 有界重连
        （<=3 次，退避 50/150/400ms）；10048/10061 计为瞬态，重试耗尽才计入失败并带
        ``transient_exhausted=true`` 标记；
      - ``EUREKA_PROBE_NO_REUSE=1`` 关闭复用（红先证反事实）。
    对外方法签名不变（调用方零改动）。
    """

    def __init__(
        self,
        base_url: str,
        timeout_s: float = DEFAULT_HTTP_TIMEOUT_S,
        wall: Wall | None = None,
        headers: Mapping[str, str] | None = None,
        reuse: bool | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout_s = float(timeout_s)
        self.wall = wall
        self.headers = {"Accept": "application/json"}
        if headers:
            self.headers.update(dict(headers))
        if reuse is None:
            reuse = os.environ.get(REUSE_DISABLE_ENV, "").strip().lower() not in (
                "1", "true", "yes", "on",
            )
        self.reuse = bool(reuse)
        self._local = threading.local()
        self._conns_lock = threading.Lock()
        self._all_conns: list[httpclient.HTTPConnection] = []
        self._stats_lock = threading.Lock()
        self._stats: dict[str, int] = {
            "requests": 0,
            "attempts": 0,
            "retries": 0,
            "transient_retries": 0,
            "transient_exhausted": 0,
            "connections": 0,
            "reuse_hits": 0,
            "reconnects": 0,
        }

    def _url(self, path: str, params: Mapping[str, Any] | None = None) -> str:
        if path.startswith("http://") or path.startswith("https://"):
            url = path
        else:
            url = self.base_url + ("" if path.startswith("/") else "/") + path
        if params:
            clean = {k: v for k, v in params.items() if v is not None}
            if clean:
                url += ("&" if "?" in url else "?") + urllib.parse.urlencode(clean)
        return url

    # -- connection pool ---------------------------------------------------
    def _thread_conns(self) -> dict[tuple[str, str, int], httpclient.HTTPConnection]:
        conns = getattr(self._local, "conns", None)
        if conns is None:
            conns = {}
            self._local.conns = conns
        return conns

    def _new_conn(self, scheme: str, host: str, port: int) -> httpclient.HTTPConnection:
        cls = httpclient.HTTPSConnection if scheme == "https" else httpclient.HTTPConnection
        conn = cls(host, port, timeout=self.timeout_s)
        with self._conns_lock:
            self._all_conns.append(conn)
        with self._stats_lock:
            self._stats["connections"] += 1
        return conn

    def _pooled_conn(self, scheme: str, host: str, port: int) -> httpclient.HTTPConnection:
        key = (scheme, host, port)
        conns = self._thread_conns()
        conn = conns.get(key)
        if conn is None:
            conn = self._new_conn(scheme, host, port)
            conns[key] = conn
        else:
            with self._stats_lock:
                self._stats["reuse_hits"] += 1
        return conn

    def _drop_key(self, key: tuple[str, str, int]) -> None:
        conns = self._thread_conns()
        conn = conns.pop(key, None)
        if conn is not None:
            with contextlib.suppress(Exception):
                conn.close()
            with self._stats_lock:
                self._stats["reconnects"] += 1

    def _split(self, url: str) -> tuple[tuple[str, str, int], str]:
        parts = urllib.parse.urlsplit(url)
        scheme = (parts.scheme or ("https" if self.base_url.lower().startswith("https://") else "http")).lower()
        host = parts.hostname or "127.0.0.1"
        port = int(parts.port or (443 if scheme == "https" else 80))
        target = urllib.parse.urlunsplit(("", "", parts.path or "/", parts.query, ""))
        return (scheme, host, port), target

    def _transient_kind(self, exc: BaseException) -> tuple[bool, bool]:
        """返回 (transient, resource_exhaustion)，沿 reason/__cause__ 链判定。"""
        transient = False
        resource = False
        seen: set[int] = set()
        stack: list[BaseException] = [exc]
        while stack:
            cur = stack.pop()
            if cur is None or id(cur) in seen:
                continue
            seen.add(id(cur))
            if isinstance(cur, TRANSIENT_EXC_TYPES):
                transient = True
            if isinstance(cur, OSError):
                win = getattr(cur, "winerror", None)
                if win is None:
                    win = cur.errno
                if win in TRANSIENT_WINERRORS:
                    transient = True
                    resource = True
            reason = getattr(cur, "reason", None)
            if isinstance(reason, BaseException):
                stack.append(reason)
            if cur.__cause__ is not None:
                stack.append(cur.__cause__)
            if cur.__context__ is not None:
                stack.append(cur.__context__)
        return transient, resource

    def _send_once(
        self,
        method: str,
        url: str,
        data: bytes | None,
        hdrs: Mapping[str, str],
    ) -> tuple[int, str, dict[str, str]]:
        key, target = self._split(url)
        scheme, host, port = key
        if self.reuse:
            conn = self._pooled_conn(scheme, host, port)
            close_after = False
        else:
            conn = self._new_conn(scheme, host, port)
            close_after = True
        try:
            conn.request(method.upper(), target, body=data, headers=dict(hdrs))
            resp = conn.getresponse()
            try:
                raw = resp.read().decode("utf-8", errors="replace")
                status = int(resp.status)
                resp_headers = {str(k): str(v) for k, v in resp.getheaders()}
            finally:
                with contextlib.suppress(Exception):
                    resp.close()
        finally:
            if close_after:
                with contextlib.suppress(Exception):
                    conn.close()
        if self.reuse:
            conn_header = ""
            for k, v in resp_headers.items():
                if k.lower() == "connection":
                    conn_header = v.strip().lower()
                    break
            if conn_header == "close" or getattr(conn, "sock", None) is None:
                self._drop_key(key)
        return status, raw, resp_headers

    def request(
        self,
        method: str,
        path: str,
        body: Any = None,
        params: Mapping[str, Any] | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> HttpResult:
        if self.wall is not None:
            self.wall.check()
            self.wall.progress(f"http:{method}:{path}")
        url = self._url(path, params)
        data = None
        hdrs = dict(self.headers)
        if body is not None:
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
            hdrs["Content-Type"] = "application/json; charset=utf-8"
        if headers:
            hdrs.update(dict(headers))
        hdrs.setdefault("Connection", "keep-alive" if self.reuse else "close")
        started = time.monotonic()
        attempts = 0
        with self._stats_lock:
            self._stats["requests"] += 1
        while True:
            attempts += 1
            with self._stats_lock:
                self._stats["attempts"] += 1
            try:
                status, raw, resp_headers = self._send_once(method, url, data, hdrs)
                break
            except Exception as exc:  # noqa: BLE001 - 分类后重抛
                transient, resource = self._transient_kind(exc)
                if self.reuse:
                    # 失效连接必须丢弃，避免下一次继续复用半死 socket。
                    self._drop_key(self._split(url)[0])
                if not transient:
                    raise ObservationUnavailable(
                        f"http_unavailable method={method} path={path} "
                        f"error={type(exc).__name__}: {exc}"
                    ) from exc
                if attempts > len(RETRY_BACKOFFS_S):
                    with self._stats_lock:
                        self._stats["transient_exhausted"] += 1
                    err = ObservationUnavailable(
                        f"http_unavailable method={method} path={path} "
                        f"error={type(exc).__name__}: {exc} transient_exhausted=true "
                        f"attempts={attempts}"
                    )
                    err.transient_exhausted = True  # type: ignore[attr-defined]
                    raise err from exc
                with self._stats_lock:
                    self._stats["retries"] += 1
                    if resource:
                        self._stats["transient_retries"] += 1
                delay = RETRY_BACKOFFS_S[attempts - 1]
                if self.wall is not None:
                    self.wall.sleep(delay)
                else:
                    time.sleep(delay)
        elapsed_ms = (time.monotonic() - started) * 1000.0
        parsed: Any
        try:
            parsed = json.loads(raw) if raw.strip() else None
        except json.JSONDecodeError:
            parsed = None
        if self.wall is not None:
            self.wall.progress(f"http_done:{method}:{path}:{status}")
        return HttpResult(
            method=method.upper(),
            url=url,
            status=status,
            body=parsed,
            raw=raw,
            headers=resp_headers,
            elapsed_ms=elapsed_ms,
        )

    def get(self, path: str, params: Mapping[str, Any] | None = None) -> HttpResult:
        return self.request("GET", path, params=params)

    def post(self, path: str, body: Any = None) -> HttpResult:
        return self.request("POST", path, body=body)

    def healthz(self) -> dict[str, Any]:
        res = self.get("/healthz")
        if res.status == 503:
            body = res.body if isinstance(res.body, Mapping) else {}
            raise ObservationUnavailable(
                f"healthz_not_ready code={body.get('code')} reason={body.get('reason')}"
            )
        if res.status != 200 or not isinstance(res.body, Mapping):
            raise ObservationUnavailable(f"healthz_unreadable status={res.status}")
        return dict(res.body)

    @property
    def stats(self) -> dict[str, int]:
        with self._stats_lock:
            return dict(self._stats)

    def close(self) -> None:
        """关闭当前线程持有的连接（线程安全的最小清理）。"""
        conns = getattr(self._local, "conns", None)
        if not conns:
            return
        for conn in list(conns.values()):
            with contextlib.suppress(Exception):
                conn.close()
        conns.clear()

    def close_all(self) -> None:
        """关闭本客户端创建的所有连接（须在 worker 线程结束后调用）。"""
        self.close()
        with self._conns_lock:
            conns = list(self._all_conns)
            self._all_conns.clear()
        for conn in conns:
            with contextlib.suppress(Exception):
                conn.close()



class SSEStats:
    def __init__(self) -> None:
        self.events = 0
        self.heartbeats = 0
        self.timed_out = False
        self.errors: list[str] = []

    def as_dict(self) -> dict[str, Any]:
        return {
            "events": self.events,
            "heartbeats": self.heartbeats,
            "timed_out": self.timed_out,
            "errors": list(self.errors),
        }


class SSEClient:
    """GET /api/event 的只读 SSE 读取器（durable 帧，信封见 truth_hot_contract@0 §二）。"""

    def __init__(
        self,
        client: HttpClient,
        path: str = "/api/event",
        session_id: str | None = None,
        after_seq: int | None = -1,
        last_event_id: str | None = None,
        read_timeout_s: float = DEFAULT_SSE_TIMEOUT_S,
    ):
        self.client = client
        self.path = path
        self.session_id = session_id
        self.after_seq = after_seq
        self.last_event_id = last_event_id
        self.read_timeout_s = float(read_timeout_s)

    def _url(self) -> str:
        params: dict[str, Any] = {}
        if self.session_id:
            params["session_id"] = self.session_id
        if self.after_seq is not None:
            params["after_seq"] = self.after_seq
        return self.client._url(self.path, params)  # noqa: SLF001 - 同库内部使用

    def collect(
        self,
        until: Callable[[list[dict[str, Any]]], bool] | None = None,
        max_events: int = 1000,
        max_seconds: float = 30.0,
        wall: Wall | None = None,
    ) -> tuple[list[dict[str, Any]], SSEStats]:
        stats = SSEStats()
        events: list[dict[str, Any]] = []
        headers = dict(self.client.headers)
        headers["Accept"] = "text/event-stream"
        # SSE 是长连接流式读取：不得走 keep-alive 复用（会卡住后续请求）。
        headers["Connection"] = "close"
        if self.last_event_id:
            headers["Last-Event-ID"] = self.last_event_id
        req = urllib.request.Request(self._url(), headers=headers, method="GET")
        deadline = time.monotonic() + max(0.0, max_seconds)
        timeout = max(0.5, min(self.read_timeout_s, max_seconds))
        try:
            resp = urllib.request.urlopen(req, timeout=timeout)
        except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError) as exc:
            raise ObservationUnavailable(f"sse_unavailable error={type(exc).__name__}: {exc}") from exc
        buf: list[str] = []
        try:
            while True:
                if wall is not None:
                    wall.check()
                    wall.progress("sse_read")
                if time.monotonic() >= deadline:
                    stats.timed_out = True
                    break
                try:
                    line = resp.readline()
                except socket.timeout:
                    stats.timed_out = True
                    break
                if not line:
                    break
                text = line.decode("utf-8", errors="replace").rstrip("\r\n")
                if text == "":
                    ev = _parse_sse_block(buf)
                    buf = []
                    if ev is None:
                        continue
                    if ev.get("_heartbeat"):
                        stats.heartbeats += 1
                        continue
                    if ev.get("data") is not None:
                        events.append(ev)
                        stats.events += 1
                    if len(events) >= max_events:
                        break
                    if until is not None and until(events):
                        break
                    continue
                buf.append(text)
        finally:
            with contextlib.suppress(Exception):
                resp.close()
        return events, stats


def _parse_sse_block(lines: Sequence[str]) -> dict[str, Any] | None:
    if not lines:
        return None
    if all(line.startswith(":") for line in lines):
        return {"_heartbeat": True}
    payload: dict[str, Any] = {"id": None, "event": None, "data": None}
    data_lines: list[str] = []
    for line in lines:
        if line.startswith(":"):
            continue
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        value = value[1:] if value.startswith(" ") else value
        if key == "id":
            payload["id"] = value
        elif key == "event":
            payload["event"] = value
        elif key == "data":
            data_lines.append(value)
    if data_lines:
        raw = "\n".join(data_lines)
        try:
            payload["data"] = json.loads(raw)
        except json.JSONDecodeError:
            payload["data"] = {"_raw": raw}
    return payload if (payload["data"] is not None or payload["id"]) else None


def sse_envelope(ev: Mapping[str, Any]) -> dict[str, Any] | None:
    """从 SSE 帧提取 durable 事件信封（v2 envelope 双层回退：payload 或 data.*）。"""
    data = ev.get("data")
    if not isinstance(data, Mapping):
        return None
    if "event_id" in data:
        return dict(data)
    inner = data.get("data")
    if isinstance(inner, Mapping) and "event_id" in inner:
        return dict(inner)
    return None


# ---------------------------------------------------------------------------
# OS 进程指标（Windows；psutil 优先，ctypes 兜底）
# ---------------------------------------------------------------------------


def _psutil_module():
    try:
        import psutil  # type: ignore
        return psutil
    except Exception:  # pragma: no cover - optional dependency
        return None


class _PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wt.DWORD),
        ("cntUsage", wt.DWORD),
        ("th32ProcessID", wt.DWORD),
        ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
        ("th32ModuleID", wt.DWORD),
        ("cntThreads", wt.DWORD),
        ("th32ParentProcessID", wt.DWORD),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", wt.DWORD),
        ("szExeFile", ctypes.c_wchar * 260),
    ]


class _PROCESS_MEMORY_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("cb", wt.DWORD),
        ("PageFaultCount", wt.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def _ctypes_process_table() -> dict[int, dict[str, Any]]:
    table: dict[int, dict[str, Any]] = {}
    if os.name != "nt":
        return table
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    TH32CS_SNAPPROCESS = 0x00000002
    kernel32.CreateToolhelp32Snapshot.restype = wt.HANDLE
    snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snap in (0, None) or snap == wt.HANDLE(-1).value:
        return table
    try:
        entry = _PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(_PROCESSENTRY32W)
        ok = kernel32.Process32FirstW(snap, ctypes.byref(entry))
        while ok:
            pid = int(entry.th32ProcessID)
            table[pid] = {
                "pid": pid,
                "ppid": int(entry.th32ParentProcessID),
                "rss_bytes": None,
                "cmdline": entry.szExeFile,
                "create_time": None,
            }
            ok = kernel32.Process32NextW(snap, ctypes.byref(entry))
    finally:
        kernel32.CloseHandle(snap)
    return table


def _ctypes_rss_bytes(pid: int) -> int | None:
    if os.name != "nt":
        return None
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    PROCESS_VM_READ = 0x0010
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_VM_READ, False, int(pid))
    if not handle:
        return None
    try:
        counters = _PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(_PROCESS_MEMORY_COUNTERS)
        if not psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
            return None
        return int(counters.WorkingSetSize)
    finally:
        kernel32.CloseHandle(handle)


def process_table() -> dict[int, dict[str, Any]]:
    ps = _psutil_module()
    table: dict[int, dict[str, Any]] = {}
    if ps is not None:
        for proc in ps.process_iter(["pid", "ppid", "name", "cmdline", "create_time"]):
            info = proc.info
            pid = int(info["pid"])
            rss = None
            with contextlib.suppress(Exception):
                rss = int(proc.memory_info().rss)
            table[pid] = {
                "pid": pid,
                "ppid": int(info.get("ppid") or 0),
                "rss_bytes": rss,
                "cmdline": " ".join(info.get("cmdline") or []) or (info.get("name") or ""),
                "create_time": info.get("create_time"),
            }
        return table
    table = _ctypes_process_table()
    for pid, row in table.items():
        row["rss_bytes"] = _ctypes_rss_bytes(pid)
    return table


def descendants(root_pids: Iterable[int], table: Mapping[int, Mapping[str, Any]] | None = None) -> set[int]:
    tbl = table if table is not None else process_table()
    children: dict[int, list[int]] = {}
    for pid, row in tbl.items():
        children.setdefault(int(row.get("ppid") or 0), []).append(int(pid))
    seen: set[int] = set()
    stack = [int(p) for p in root_pids if int(p) in tbl or int(p) > 0]
    while stack:
        pid = stack.pop()
        if pid in seen:
            continue
        seen.add(pid)
        for child in children.get(pid, []):
            if child not in seen:
                stack.append(child)
    return seen


def process_tree_rss(root_pids: Iterable[int], table: Mapping[int, Mapping[str, Any]] | None = None) -> dict[str, Any]:
    tbl = table if table is not None else process_table()
    roots = [int(p) for p in root_pids if p is not None]
    pids = descendants(roots, tbl)
    per_pid: dict[str, int | None] = {}
    total = 0
    missing: list[int] = []
    for pid in sorted(pids):
        rss = tbl.get(pid, {}).get("rss_bytes")
        if rss is None:
            missing.append(pid)
            per_pid[str(pid)] = None
            continue
        per_pid[str(pid)] = int(rss)
        total += int(rss)
    return {
        "roots": roots,
        "pids": sorted(pids),
        "rss_total_bytes": total,
        "rss_per_pid": per_pid,
        "missing_rss_pids": missing,
    }


class _MIB_TCPROW_OWNER_PID(ctypes.Structure):
    _fields_ = [
        ("dwState", wt.DWORD),
        ("dwLocalAddr", wt.DWORD),
        ("dwLocalPort", wt.DWORD),
        ("dwRemoteAddr", wt.DWORD),
        ("dwRemotePort", wt.DWORD),
        ("dwOwningPid", wt.DWORD),
    ]


class _MIB_TCP6ROW_OWNER_PID(ctypes.Structure):
    _fields_ = [
        ("ucLocalAddr", ctypes.c_ubyte * 16),
        ("dwLocalScopeId", wt.DWORD),
        ("dwLocalPort", wt.DWORD),
        ("ucRemoteAddr", ctypes.c_ubyte * 16),
        ("dwRemoteScopeId", wt.DWORD),
        ("dwRemotePort", wt.DWORD),
        ("dwState", wt.DWORD),
        ("dwOwningPid", wt.DWORD),
    ]


def _ctypes_port_owners(port: int) -> set[int]:
    """GetExtendedTcpTable 遍历 IPv4 + IPv6，全部 owner 去重（禁 -First 1）。"""
    if os.name != "nt":
        return set()
    AF_INET, AF_INET6 = 2, 23
    TCP_TABLE_OWNER_PID_ALL = 5
    iphlpapi = ctypes.WinDLL("iphlpapi", use_last_error=True)
    owners: set[int] = set()
    for family, struct_type in ((AF_INET, _MIB_TCPROW_OWNER_PID), (AF_INET6, _MIB_TCP6ROW_OWNER_PID)):
        size = wt.DWORD(0)
        try:
            rc = iphlpapi.GetExtendedTcpTable(None, ctypes.byref(size), False, family, TCP_TABLE_OWNER_PID_ALL, 0)
        except Exception:
            continue
        if size.value == 0:
            continue
        buf = (ctypes.c_ubyte * size.value)()
        rc = iphlpapi.GetExtendedTcpTable(buf, ctypes.byref(size), False, family, TCP_TABLE_OWNER_PID_ALL, 0)
        if rc != 0 or size.value < 4:
            continue
        count = ctypes.cast(buf, ctypes.POINTER(wt.DWORD))[0]
        offset = ctypes.sizeof(wt.DWORD)
        row_size = ctypes.sizeof(struct_type)
        if row_size <= 0:
            continue
        for i in range(int(count)):
            row = struct_type.from_buffer(buf, offset + i * row_size)
            local_port = socket.ntohs(int(row.dwLocalPort) & 0xFFFF)
            if local_port == int(port):
                owners.add(int(row.dwOwningPid))
    return owners


def _netstat_port_owners(port: int) -> set[int]:
    """netstat -ano 兜底：同时解析 TCP / TCPv6，收齐全部 owner（禁 -First 1）。"""
    args = ["netstat", "-ano", "-p", "tcp"]
    try:
        out = run_hidden(args, timeout_s=10.0).stdout
    except Exception:
        return set()
    owners: set[int] = set()
    args6 = ["netstat", "-ano", "-p", "tcpv6"]
    with contextlib.suppress(Exception):
        out += "\n" + run_hidden(args6, timeout_s=10.0).stdout
    for line in out.splitlines():
        fields = line.split()
        if len(fields) < 5 or fields[0].upper() not in ("TCP", "TCPV6"):
            continue
        local = fields[1]
        pid_field = fields[-1]
        if not pid_field.isdigit():
            continue
        if local.rsplit(":", 1)[-1] != str(int(port)):
            continue
        owners.add(int(pid_field))
    return owners


def port_owner_pids(port: int) -> set[int]:
    ps = _psutil_module()
    if ps is not None:
        owners: set[int] = set()
        try:
            for conn in ps.net_connections(kind="tcp"):
                if conn.laddr and int(conn.laddr.port) == int(port) and conn.pid:
                    owners.add(int(conn.pid))
        except Exception:
            owners = set()
        if owners:
            return owners
    owners = _ctypes_port_owners(port)
    if owners:
        return owners
    return _netstat_port_owners(port)


@dataclass
class HiddenResult:
    returncode: int
    stdout: str
    stderr: str
    elapsed_ms: float


def run_hidden(argv: Sequence[str], timeout_s: float = 10.0, cwd: str | None = None) -> HiddenResult:
    """无窗子进程（creationflags=0x08000000）；subprocess timeout 仅第二层墙。"""
    started = time.monotonic()
    proc = subprocess.run(
        list(argv),
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=timeout_s,
        creationflags=CREATE_NO_WINDOW,
        check=False,
    )
    return HiddenResult(
        returncode=int(proc.returncode),
        stdout=proc.stdout or "",
        stderr=proc.stderr or "",
        elapsed_ms=(time.monotonic() - started) * 1000.0,
    )


def kill_pid(pid: int, hard: bool = False) -> dict[str, Any]:
    """按本实例 PID 精确终止（不按进程名 / 端口模糊杀）。"""
    ps = _psutil_module()
    result: dict[str, Any] = {"pid": int(pid), "hard": bool(hard), "method": None, "ok": False, "error": None}
    if ps is not None:
        try:
            proc = ps.Process(int(pid))
            result["method"] = "psutil.kill" if hard else "psutil.terminate"
            proc.kill() if hard else proc.terminate()
            try:
                proc.wait(timeout=5.0)
            except Exception:
                pass
            result["ok"] = not proc.is_running()
            return result
        except Exception as exc:  # pragma: no cover - platform dependent
            result["error"] = f"{type(exc).__name__}: {exc}"
    try:
        import signal
        os.kill(int(pid), signal.SIGTERM)
        result["method"] = result["method"] or "os.kill:SIGTERM"
        result["ok"] = True
    except Exception as exc:  # pragma: no cover
        result["error"] = f"{type(exc).__name__}: {exc}"
    return result


# ---------------------------------------------------------------------------
# SQLite（只读）
# ---------------------------------------------------------------------------


def open_db_readonly(path: str, timeout_s: float = 5.0) -> sqlite3.Connection:
    if not os.path.isfile(path):
        raise ObservationUnavailable(f"db_missing path={path}")
    uri = "file:" + urllib.parse.quote(os.path.abspath(path).replace("\\", "/")) + "?mode=ro"
    try:
        conn = sqlite3.connect(uri, uri=True, timeout=timeout_s)
    except sqlite3.Error as exc:
        raise ObservationUnavailable(f"db_unreadable path={path} error={exc}") from exc
    conn.row_factory = sqlite3.Row
    return conn


def db_stats(path: str, aggregate_id: str | None = None) -> dict[str, Any]:
    """event 表外部读数：行数 / 最大 appended_at_ms / terminal 行 / post-terminal 计数。"""
    conn = open_db_readonly(path)
    try:
        if aggregate_id is None:
            row = conn.execute(
                "SELECT count(*) AS n, coalesce(max(appended_at_ms), -1) AS max_ts FROM event"
            ).fetchone()
            return {"count": int(row["n"]), "max_appended_at_ms": int(row["max_ts"])}
        row = conn.execute(
            "SELECT count(*) AS n, coalesce(max(appended_at_ms), -1) AS max_ts "
            "FROM event WHERE aggregate_id = ?",
            (aggregate_id,),
        ).fetchone()
        terminal_rows = conn.execute(
            "SELECT event_id, seq, appended_at_ms, data FROM event "
            "WHERE aggregate_id = ? AND type = 'session.terminal'",
            (aggregate_id,),
        ).fetchall()
        terminal_count = len(terminal_rows)
        terminal_max = max((int(r["appended_at_ms"]) for r in terminal_rows), default=None)
        post_terminal = 0
        if terminal_max is not None:
            post = conn.execute(
                "SELECT count(*) AS n FROM event WHERE aggregate_id = ? AND appended_at_ms > ?",
                (aggregate_id, int(terminal_max)),
            ).fetchone()
            post_terminal = int(post["n"])
        return {
            "count": int(row["n"]),
            "max_appended_at_ms": int(row["max_ts"]),
            "terminal_count": terminal_count,
            "terminal_event_ids": [str(r["event_id"]) for r in terminal_rows],
            "terminal_appended_at_ms": terminal_max,
            "post_terminal_events": post_terminal,
        }
    finally:
        conn.close()


def db_count_after(path: str, aggregate_id: str, appended_after_ms: int, exclude_type: str | None = None) -> int:
    conn = open_db_readonly(path)
    try:
        if exclude_type is None:
            row = conn.execute(
                "SELECT count(*) AS n FROM event WHERE aggregate_id = ? AND appended_at_ms > ?",
                (aggregate_id, int(appended_after_ms)),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT count(*) AS n FROM event WHERE aggregate_id = ? AND appended_at_ms > ? AND type != ?",
                (aggregate_id, int(appended_after_ms), exclude_type),
            ).fetchone()
        return int(row["n"])
    finally:
        conn.close()


def db_seq_list(path: str, aggregate_id: str) -> list[int]:
    conn = open_db_readonly(path)
    try:
        rows = conn.execute(
            "SELECT seq FROM event WHERE aggregate_id = ? ORDER BY seq ASC", (aggregate_id,)
        ).fetchall()
        return [int(r["seq"]) for r in rows]
    finally:
        conn.close()


def db_events(path: str, aggregate_id: str, after_seq: int = -1, limit: int = 500) -> list[dict[str, Any]]:
    """按 (aggregate_id, seq) 升序读事件行（只读；语义探针用）。"""
    conn = open_db_readonly(path)
    try:
        rows = conn.execute(
            "SELECT event_id, aggregate_id, seq, type, data, durable, causation_id, "
            "correlation_id, fencing_token, schema_version, appended_at_ms FROM event "
            "WHERE aggregate_id = ? AND seq > ? ORDER BY seq ASC LIMIT ?",
            (aggregate_id, int(after_seq), int(limit)),
        ).fetchall()
        out: list[dict[str, Any]] = []
        for row in rows:
            item = dict(row)
            raw = item.get("data")
            if isinstance(raw, str):
                try:
                    item["data"] = json.loads(raw)
                except json.JSONDecodeError:
                    item["data"] = {"_raw": raw}
            out.append(item)
        return out
    finally:
        conn.close()


def db_search(path: str, needle: str, aggregate_id: str | None = None, limit: int = 20) -> int:
    """注入类器械自检：注入内容 / interrupt_id 在核侧账本可检索。"""
    conn = open_db_readonly(path)
    try:
        pattern = "%" + needle.replace("%", "\\%").replace("_", "\\_") + "%"
        if aggregate_id is None:
            row = conn.execute(
                "SELECT count(*) AS n FROM event WHERE (data LIKE ? ESCAPE '\\' OR event_id LIKE ? ESCAPE '\\')",
                (pattern, pattern),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT count(*) AS n FROM event WHERE aggregate_id = ? "
                "AND (data LIKE ? ESCAPE '\\' OR event_id LIKE ? ESCAPE '\\')",
                (aggregate_id, pattern, pattern),
            ).fetchone()
        return min(int(row["n"]), int(limit))
    finally:
        conn.close()


def db_lease_rows(path: str) -> list[dict[str, Any]]:
    conn = open_db_readonly(path)
    try:
        rows = conn.execute(
            "SELECT session_id, executor_id, shard_id, fencing_token, state, "
            "acquired_at_ms, expires_at_ms, updated_at_ms FROM aep_lease"
        ).fetchall()
        return [dict(r) for r in rows]
    except sqlite3.Error as exc:
        raise ObservationUnavailable(f"aep_lease_unreadable error={exc}") from exc
    finally:
        conn.close()


def seq_is_gapless(seqs: Sequence[int]) -> bool:
    if not seqs:
        return True
    return list(seqs) == list(range(min(seqs), min(seqs) + len(seqs))) and min(seqs) in (0, -1)


def canonical_events(rows: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """语义探针对比用规范化（只保留语义相关字段）。"""
    out: list[dict[str, Any]] = []
    for row in rows:
        data = row.get("data")
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except json.JSONDecodeError:
                data = {"_raw": data}
        out.append({
            "seq": int(row.get("seq", -1)),
            "type": row.get("type"),
            "data": data,
            "durable": bool(row.get("durable", True)),
            "correlation_id": row.get("correlation_id"),
            "causation_id": row.get("causation_id"),
        })
    return out


# ---------------------------------------------------------------------------
# 器械自检
# ---------------------------------------------------------------------------


@dataclass
class SelfCheckItem:
    name: str
    applicable: bool
    ok: bool | None
    detail: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "applicable": self.applicable,
            "ok": self.ok,
            "detail": self.detail,
            "state": "N/A" if not self.applicable else ("OK" if self.ok else ("FAIL" if self.ok is False else "UNKNOWN")),
        }


def selfcheck_na(name: str, detail: str) -> SelfCheckItem:
    return SelfCheckItem(name=name, applicable=False, ok=None, detail=detail)


def selfcheck(name: str, ok: bool, detail: str) -> SelfCheckItem:
    return SelfCheckItem(name=name, applicable=True, ok=bool(ok), detail=detail)


def selfcheck_unknown(name: str, detail: str) -> SelfCheckItem:
    return SelfCheckItem(name=name, applicable=True, ok=None, detail=detail)


def selfcheck_failed(items: Sequence[SelfCheckItem]) -> bool:
    """任一 applicable 且 ok=False → 器械自检不成立（结论只能 UNDECIDABLE）。"""
    return any(item.applicable and item.ok is False for item in items)


def selfcheck_unknowns(items: Sequence[SelfCheckItem]) -> bool:
    return any(item.applicable and item.ok is None for item in items)


def selfcheck_blocking(items: Sequence[SelfCheckItem]) -> bool:
    """任一自检项为 False 或未确立（None）→ 不得判 PASS/FAIL。"""
    return selfcheck_failed(items) or selfcheck_unknowns(items)


def check_instance_consistency(
    client: HttpClient,
    expected_offset: int | None,
    expected_port: int | None,
    shared_pids: Iterable[int] | None = None,
) -> list[SelfCheckItem]:
    """实例归属类：offset / PID 树 / 端口三源一致（不成立 = BLOCKED，不得注入）。"""
    items: list[SelfCheckItem] = []
    try:
        health = client.healthz()
    except ObservationUnavailable as exc:
        return [selfcheck("instance_healthz", False, str(exc))]
    instance = health.get("instance") if isinstance(health.get("instance"), Mapping) else {}
    offset = instance.get("offset")
    ports = instance.get("ports") if isinstance(instance.get("ports"), Mapping) else {}
    http_port = ports.get("http")
    health_pid = health.get("pid")
    items.append(selfcheck(
        "instance_offset",
        expected_offset is None or offset == expected_offset,
        f"expected={expected_offset} actual={offset}",
    ))
    if expected_port is None:
        items.append(selfcheck_unknown("instance_http_port", "expected_port 未提供，无法核对端口三源"))
    else:
        owners = port_owner_pids(expected_port)
        same_port = (http_port == expected_port)
        owner_ok = bool(owners)
        in_tree = False
        if owners:
            tree = descendants(owners)
            in_tree = health_pid is not None and int(health_pid) in tree
        items.append(selfcheck(
            "instance_http_port",
            bool(same_port and owner_ok and in_tree),
            f"expected_port={expected_port} healthz.ports.http={http_port} "
            f"owners={sorted(owners)} healthz.pid={health_pid} pid_in_owner_tree={in_tree}",
        ))
    shared = {int(p) for p in (shared_pids or []) if p is not None}
    items.append(selfcheck(
        "instance_not_shared_kernel",
        not (shared & set(port_owner_pids(expected_port))) if expected_port else True,
        f"shared_pids={sorted(shared)} owners={sorted(port_owner_pids(expected_port)) if expected_port else []}",
    ))
    return items


def check_measurement_exclusive(root_pids: Iterable[int]) -> SelfCheckItem:
    """测量独占：本实例进程树内不得出现构建 / 子代理活动（保守启发式）。"""
    signatures = ("electron-vite", "vitest", "tsc", "webpack", "rollup", "esbuild", "pytest")
    tbl = process_table()
    hits: list[str] = []
    for pid in sorted(descendants(root_pids, tbl)):
        cmd = str(tbl.get(pid, {}).get("cmdline") or "").lower()
        for sig in signatures:
            if sig in cmd:
                hits.append(f"{pid}:{sig}")
                break
    return selfcheck(
        "measurement_exclusive",
        not hits,
        "no build/subagent signature in instance tree" if not hits else "hits=" + ",".join(hits),
    )


# ---------------------------------------------------------------------------
# 结果 / 输出
# ---------------------------------------------------------------------------


@dataclass
class ProbeResult:
    metric: str
    arm: str
    status: str
    reason: str = ""
    value: Any = None
    unit: str = ""
    samples_n: int = 0
    window_ms: int | None = None
    judgement: str = "undecidable"   # met | not_met | undecidable
    source_files: list[str] = field(default_factory=list)
    source_fingerprint: str = ""
    evidence: dict[str, Any] = field(default_factory=dict)
    selfcheck: list[dict[str, Any]] = field(default_factory=list)
    wall: dict[str, Any] = field(default_factory=dict)
    unmeasured: bool = False

    def __post_init__(self) -> None:
        if self.status not in STATUS_VALUES:
            raise ValueError(f"invalid status: {self.status}")
        if self.status != "PASS" and not self.reason:
            raise ValueError("non-PASS result requires non-empty reason")
        if self.judgement not in ("met", "not_met", "undecidable"):
            raise ValueError(f"invalid judgement: {self.judgement}")

    def as_dict(self) -> dict[str, Any]:
        return {
            "metric": self.metric,
            "arm": self.arm,
            "status": self.status,
            "reason": self.reason,
            "value": self.value,
            "unit": self.unit,
            "samples_n": int(self.samples_n),
            "window_ms": self.window_ms,
            "judgement": self.judgement,
            "source_files": list(self.source_files),
            "source_fingerprint": self.source_fingerprint,
            "evidence": self.evidence,
            "selfcheck": list(self.selfcheck),
            "wall": dict(self.wall),
            "unmeasured": bool(self.unmeasured),
            "lib_version": LIB_VERSION,
        }


def fingerprint_files(paths: Iterable[str]) -> str:
    h = hashlib.sha256()
    for path in sorted(str(p) for p in paths):
        h.update(os.path.basename(path).encode("utf-8"))
        try:
            with open(path, "rb") as fh:
                for chunk in iter(lambda: fh.read(65536), b""):
                    h.update(chunk)
        except OSError:
            h.update(b"<missing>")
    return h.hexdigest()


def emit_result(result: ProbeResult, json_out: str | None = None) -> str:
    payload = result.as_dict()
    text = json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2)
    if json_out:
        parent = os.path.dirname(os.path.abspath(json_out))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(json_out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(text)
    return text


def result_from_exception(metric: str, arm: str, exc: BaseException, wall: Wall, items: Sequence[SelfCheckItem] | None = None) -> ProbeResult:
    """异常 → 六值（绝不把超时写成空值 / False / 空数组）。"""
    sc = [i.as_dict() for i in (items or [])]
    if isinstance(exc, WallExceeded):
        return ProbeResult(
            metric=metric, arm=arm, status=exc.status,
            reason=f"wall_{exc.kind}:{exc.phase} limit_s={exc.limit_s} elapsed_s={round(exc.elapsed_s, 3)}",
            evidence={"exception": type(exc).__name__, "wall_kind": exc.kind, "phase": exc.phase},
            selfcheck=sc, wall=wall.as_dict(), unmeasured=True,
        )
    if isinstance(exc, ObservationTimeout):
        return ProbeResult(
            metric=metric, arm=arm, status="UNDECIDABLE",
            reason=f"observation_timeout: {exc}",
            evidence={"exception": type(exc).__name__},
            selfcheck=sc, wall=wall.as_dict(), unmeasured=True,
        )
    if isinstance(exc, ObservationUnavailable):
        return ProbeResult(
            metric=metric, arm=arm, status="UNDECIDABLE",
            reason=f"observation_unavailable: {exc}",
            evidence={"exception": type(exc).__name__},
            selfcheck=sc, wall=wall.as_dict(), unmeasured=True,
        )
    return ProbeResult(
        metric=metric, arm=arm, status="UNDECIDABLE",
        reason=f"unexpected_error: {type(exc).__name__}: {exc}",
        evidence={"exception": type(exc).__name__},
        selfcheck=sc, wall=wall.as_dict(), unmeasured=True,
    )


# ---------------------------------------------------------------------------
# 通用 CLI
# ---------------------------------------------------------------------------


def base_argparser(description: str, metric_default: str = "") -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--metric", default=metric_default, help="指标名（写入 result）")
    parser.add_argument("--arm", default="treatment", choices=("baseline", "fixed", "adaptive", "treatment"))
    parser.add_argument("--base-url", default=os.environ.get("EUREKA_PROKARYON_BASE_URL", "http://127.0.0.1:23336"))
    parser.add_argument("--db", default=os.environ.get("EUREKA_PROKARYON_DB", ""), help="SQLite 事件库路径（只读）")
    parser.add_argument("--offset", type=int, default=_env_int("EUREKA_PROKARYON_OFFSET"))
    parser.add_argument("--config", default="", help="JSON 配置（与 CLI 合并，CLI 优先）")
    parser.add_argument("--manifest", default="", help="threshold_manifest JSON（判定式用；缺席 → judgement=undecidable）")
    parser.add_argument("--baseline-json", default="", help="基线臂 result JSON（判定式用）")
    parser.add_argument("--n-sweep", default="1,10,50,100", help="M3 扫描的 N 集合（逗号分隔）")
    parser.add_argument("--samples", type=int, default=40, help="每臂观测数下限 n_min_design=40")
    parser.add_argument("--w-ms", type=int, default=_env_int("EUREKA_F701_W_MS", 200), help="prereg.load.W_ms（两臂同值）")
    parser.add_argument("--step-timeout-s", type=float, default=WALL_DEFAULTS["step_s"])
    parser.add_argument("--case-timeout-s", type=float, default=WALL_DEFAULTS["case_s"])
    parser.add_argument("--whole-timeout-s", type=float, default=WALL_DEFAULTS["whole_s"])
    parser.add_argument("--stall-s", type=float, default=WALL_DEFAULTS["stall_s"])
    parser.add_argument("--json-out", default="")
    parser.add_argument("--selfcheck", action="store_true", help="只打印本探针的器械自检清单（不观测）")
    parser.add_argument("--dry-run", action="store_true", help="只打印执行计划与自检项，不做任何 live 观测")
    return parser


def _env_int(name: str, default: int | None = None) -> int | None:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def load_config(args: argparse.Namespace) -> dict[str, Any]:
    cfg: dict[str, Any] = {}
    if getattr(args, "config", ""):
        with open(args.config, "r", encoding="utf-8") as fh:
            loaded = json.load(fh)
        if not isinstance(loaded, Mapping):
            raise ValueError("config must be a JSON object")
        cfg.update(dict(loaded))
    for key in ("base_url", "db", "offset", "w_ms", "samples", "manifest", "baseline_json"):
        cli = getattr(args, key, None)
        env_key = {
            "base_url": "EUREKA_PROKARYON_BASE_URL",
            "db": "EUREKA_PROKARYON_DB",
            "offset": "EUREKA_PROKARYON_OFFSET",
            "w_ms": "EUREKA_F701_W_MS",
        }.get(key)
        if key not in cfg and env_key and os.environ.get(env_key):
            cfg[key] = getattr(args, key)
        elif key not in cfg or cli not in (None, ""):
            cfg[key] = cli if cli not in (None, "") else cfg.get(key)
    if "n_sweep" not in cfg:
        cfg["n_sweep"] = parse_n_sweep(getattr(args, "n_sweep", "1,10,50,100"))
    return cfg


def parse_n_sweep(raw: Any) -> list[int]:
    if isinstance(raw, (list, tuple)):
        values = [int(x) for x in raw]
    else:
        values = [int(x) for x in str(raw).split(",") if str(x).strip() != ""]
    out = sorted({int(v) for v in values if int(v) >= 0})
    if not out:
        raise ValueError("n_sweep must contain at least one non-negative integer")
    return out


def make_wall(args: argparse.Namespace) -> Wall:
    wall = Wall(
        step_s=float(args.step_timeout_s),
        case_s=float(args.case_timeout_s),
        whole_s=float(args.whole_timeout_s),
        stall_s=float(args.stall_s),
    )
    # 第二层：threading.Timer 独立线程硬墙；触发后 Wall.check() 立即抛 TIMEOUT。
    watchdog = HardWatchdog(
        min(wall.case_s, wall.whole_s),
        kind="case",
        on_fire=lambda: wall.abort("hard_watchdog", kind="case"),
    )
    watchdog.__enter__()
    wall.hard_watchdog = watchdog  # type: ignore[attr-defined]
    return wall


def load_json_file(path: str) -> dict[str, Any]:
    if not path:
        return {}
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, Mapping):
        raise ValueError(f"expected JSON object in {path}")
    return dict(data)


def manifest_value(manifest: Mapping[str, Any], *keys: str, default: Any = None) -> Any:
    """从 threshold_manifest 取阈值（支持扁平 / primary / secondary_aep 嵌套）。"""
    for key in keys:
        if key in manifest:
            return manifest[key]
    for section in ("primary", "secondary_aep", "metrics"):
        sub = manifest.get(section)
        if isinstance(sub, Mapping):
            for key in keys:
                if key in sub:
                    return sub[key]
    return default


def percentile(values: Sequence[float], pct: float) -> float | None:
    if not values:
        return None
    ordered = sorted(float(v) for v in values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (len(ordered) - 1) * (pct / 100.0)
    low = int(math.floor(rank))
    high = int(math.ceil(rank))
    if low == high:
        return ordered[low]
    return ordered[low] + (ordered[high] - ordered[low]) * (rank - low)


def median(values: Sequence[float]) -> float | None:
    if not values:
        return None
    return float(statistics.median([float(v) for v in values]))


def status_from_judgement(judgement: str) -> str:
    if judgement == "met":
        return "PASS"
    if judgement == "not_met":
        return "FAIL"
    return "UNDECIDABLE"


def dry_run_payload(plan: Mapping[str, Any], selfcheck_items: Sequence[SelfCheckItem]) -> dict[str, Any]:
    """dry-run 诚实输出：不做观测，状态 = UNDECIDABLE（不是 PASS/FAIL）。"""
    return {
        "dry_run": True,
        "status": "UNDECIDABLE",
        "reason": "dry_run_no_live_observation",
        "plan": dict(plan),
        "selfcheck": [i.as_dict() for i in selfcheck_items],
        "unmeasured": True,
        "note": "本包只产探针定义与代码，不跑 live；未观测项一律 [UNMEASURED]。",
    }


def dry_selfcheck(names: Sequence[tuple[str, str]]) -> list[SelfCheckItem]:
    return [selfcheck_unknown(name, "dry-run: " + detail) for name, detail in names]
