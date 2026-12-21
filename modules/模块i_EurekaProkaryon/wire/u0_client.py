"""wire.u0_client · U0 桥侧适配用的**纯 HTTP 客户端**（FULL-BUILD · 组 C）。

硬边界：

* 只依赖标准库（``urllib`` / ``socket`` / ``json`` / ``threading`` / ``time``）；
* **不 import** 模块 i 的任何内部实现（不做 ``from aep import ...`` / ``session...``）；
* 只经 HTTP + JSON 与执行面交互（``GET/PUT /settings``、``GET /telemetry``、
  ``GET/POST /session*``、``GET /healthz``、``SSE /api/event``）；
* 每次请求都有超时；可配置有界重试（仅传输错误重试，HTTP 业务错误不重试）；
* 可取消：``cancel()`` 后任何等待点立即抛 :class:`U0Cancelled`；
* 不缓存任何密钥（客户端不持有凭据，鉴权由桥侧注入）。

时间墙：``wait_terminal`` 与重试退避均为可中断的有界等待（不无界轮询）。
"""

from __future__ import annotations

import json
import socket
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Iterable, Iterator, Mapping, Optional

__all__ = ["U0Cancelled", "U0Client", "U0ClientError"]


class U0Cancelled(Exception):
    """调用方取消（协作式：``cancel()`` 后所有等待点立即退出）。"""


class U0ClientError(Exception):
    """HTTP / 传输错误；``code`` 优先取后端闭集错误码（如 ``EUREKA_BAD_CONFIG``）。"""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        status: Optional[int] = None,
        body: Any = None,
    ) -> None:
        super().__init__(f"{code}: {message}")
        self.code = str(code)
        self.message = str(message)
        self.status = status
        self.body = body

    def as_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "status": self.status,
            "body": self.body,
        }


class U0Client:
    """最小 U0 桥 HTTP 客户端（无连接池状态、无内部模块依赖）。"""

    def __init__(
        self,
        base_url: str,
        *,
        timeout_s: float = 5.0,
        retries: int = 1,
        retry_backoff_ms: float = 100.0,
        cancel: Optional[threading.Event] = None,
    ) -> None:
        if not base_url:
            raise ValueError("base_url is required")
        self.base_url = str(base_url).rstrip("/")
        self.timeout_s = float(timeout_s)
        self.retries = max(0, int(retries))
        self.retry_backoff_ms = max(0.0, float(retry_backoff_ms))
        self._cancel = cancel if cancel is not None else threading.Event()
        self.stats: dict[str, int] = {"requests": 0, "retries": 0, "errors": 0}

    # -- 取消 --------------------------------------------------------------
    def cancel(self) -> None:
        self._cancel.set()

    @property
    def cancelled(self) -> bool:
        return self._cancel.is_set()

    def _check_cancel(self) -> None:
        if self._cancel.is_set():
            raise U0Cancelled("cancelled")

    def _sleep(self, delay_ms: float) -> None:
        deadline = time.monotonic() + max(0.0, delay_ms) / 1000.0
        while True:
            self._check_cancel()
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return
            time.sleep(min(0.02, remaining))

    # -- 核心请求 ----------------------------------------------------------
    def request(
        self,
        method: str,
        path: str,
        payload: Optional[Mapping[str, Any]] = None,
        *,
        timeout_s: Optional[float] = None,
        retries: Optional[int] = None,
    ) -> Any:
        self._check_cancel()
        method = str(method).upper()
        if not path.startswith("/"):
            raise ValueError("path must start with '/'")
        data = None
        headers = {"Accept": "application/json"}
        if payload is not None:
            data = json.dumps(dict(payload), ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        attempts = (self.retries if retries is None else max(0, int(retries))) + 1
        timeout = self.timeout_s if timeout_s is None else float(timeout_s)
        url = self.base_url + path
        last_error: Optional[BaseException] = None

        for attempt in range(attempts):
            self._check_cancel()
            self.stats["requests"] += 1
            request = urllib.request.Request(url, data=data, headers=headers, method=method)
            try:
                with urllib.request.urlopen(request, timeout=timeout) as response:
                    body = response.read()
                    return self._decode(body)
            except urllib.error.HTTPError as exc:
                raw = exc.read()
                parsed = self._decode(raw, tolerate=True)
                self.stats["errors"] += 1
                code = ""
                message = f"HTTP {exc.code}"
                if isinstance(parsed, Mapping):
                    code = str(parsed.get("code") or "")
                    message = str(parsed.get("message") or message)
                raise U0ClientError(code or f"HTTP_{exc.code}", message,
                                    status=int(exc.code), body=parsed) from exc
            except (urllib.error.URLError, socket.timeout, TimeoutError) as exc:
                last_error = exc
                if attempt + 1 < attempts:
                    self.stats["retries"] += 1
                    self._sleep(self.retry_backoff_ms * (2 ** attempt))
                    continue
                self.stats["errors"] += 1
                raise U0ClientError(
                    "U0_TRANSPORT_ERROR", f"{type(exc).__name__}: {exc}"
                ) from exc
        raise U0ClientError("U0_TRANSPORT_ERROR", str(last_error or "unknown"))

    @staticmethod
    def _decode(raw: bytes, *, tolerate: bool = False) -> Any:
        if not raw:
            return {}
        text = raw.decode("utf-8", "replace")
        try:
            return json.loads(text)
        except ValueError:
            if tolerate:
                return {"raw": text[:400]}
            raise U0ClientError("U0_BAD_JSON", "response is not valid JSON",
                                body={"raw": text[:400]})

    # -- 具体端点（只映射既有 HTTP 路由） ---------------------------------
    def healthz(self) -> Any:
        return self.request("GET", "/healthz")

    def create_session(self, payload: Optional[Mapping[str, Any]] = None) -> Any:
        body = dict(payload or {})
        body.setdefault("agent", "eureka")
        return self.request("POST", "/session", body)

    def adopt_session(self, payload: Mapping[str, Any]) -> Any:
        return self.request("POST", "/session/adopt", payload)

    def prompt(self, session_id: str, text: str) -> Any:
        return self.request("POST", f"/session/{_q(session_id)}/prompt", {"text": text})

    def interrupt(self, session_id: str, payload: Optional[Mapping[str, Any]] = None) -> Any:
        return self.request("POST", f"/session/{_q(session_id)}/interrupt", dict(payload or {}))

    def state(self, session_id: str) -> Any:
        return self.request("GET", f"/session/{_q(session_id)}/state")

    def messages(self, session_id: str, *, after_seq: int = -1, limit: int = 50) -> Any:
        query = urllib.parse.urlencode({"after_seq": int(after_seq), "limit": int(limit)})
        return self.request("GET", f"/session/{_q(session_id)}/message?{query}")

    def list_sessions(self, *, limit: int = 50, cursor: Optional[str] = None,
                      state: Optional[str] = None) -> Any:
        params: dict[str, Any] = {"limit": int(limit)}
        if cursor is not None:
            params["cursor"] = cursor
        if state is not None:
            params["state"] = state
        return self.request("GET", "/session?" + urllib.parse.urlencode(params))

    def get_settings(self) -> Any:
        return self.request("GET", "/settings")

    def put_settings(self, payload: Mapping[str, Any]) -> Any:
        return self.request("PUT", "/settings", payload)

    def get_telemetry(self) -> Any:
        return self.request("GET", "/telemetry")

    def wait_terminal(
        self,
        session_id: str,
        *,
        timeout_s: float = 20.0,
        poll_ms: float = 100.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> Any:
        """有界轮询直到 ``state == 'terminal'``（超时抛 ``U0_WAIT_TIMEOUT``）。"""
        deadline = clock() + max(0.1, float(timeout_s))
        while True:
            self._check_cancel()
            body = self.state(session_id)
            if isinstance(body, Mapping) and body.get("state") == "terminal":
                return body
            if clock() >= deadline:
                raise U0ClientError(
                    "U0_WAIT_TIMEOUT",
                    f"session {session_id} not terminal within {timeout_s}s",
                    body=body,
                )
            self._sleep(poll_ms)

    # -- SSE ---------------------------------------------------------------
    def iter_events(
        self,
        *,
        session_id: Optional[str] = None,
        after_seq: int = -1,
        max_events: Optional[int] = None,
        timeout_s: Optional[float] = None,
    ) -> Iterator[dict[str, Any]]:
        """订阅 ``GET /api/event``（SSE）；逐个产出 ``{"id","event","data"}``。"""
        params: dict[str, Any] = {"after_seq": int(after_seq)}
        if session_id is not None:
            params["session_id"] = session_id
        url = self.base_url + "/api/event?" + urllib.parse.urlencode(params)
        self._check_cancel()
        request = urllib.request.Request(
            url, headers={"Accept": "text/event-stream", "Cache-Control": "no-cache"}
        )
        try:
            response = urllib.request.urlopen(
                request, timeout=self.timeout_s if timeout_s is None else float(timeout_s)
            )
        except urllib.error.HTTPError as exc:
            parsed = self._decode(exc.read(), tolerate=True)
            code = parsed.get("code") if isinstance(parsed, Mapping) else None
            raise U0ClientError(code or f"HTTP_{exc.code}", "SSE subscribe failed",
                                status=int(exc.code), body=parsed) from exc
        except (urllib.error.URLError, socket.timeout, TimeoutError) as exc:
            raise U0ClientError("U0_TRANSPORT_ERROR",
                                f"SSE subscribe failed: {type(exc).__name__}: {exc}") from exc

        delivered = 0
        event_id: Optional[str] = None
        event_type: Optional[str] = None
        data_lines: list[str] = []
        try:
            while True:
                self._check_cancel()
                line = response.readline()
                if not line:
                    if data_lines:
                        yield _sse_frame(event_id, event_type, data_lines)
                    return
                text = line.decode("utf-8", "replace").rstrip("\r\n")
                if text == "":
                    if data_lines:
                        delivered += 1
                        yield _sse_frame(event_id, event_type, data_lines)
                        if max_events is not None and delivered >= int(max_events):
                            return
                    event_id, event_type, data_lines = None, None, []
                    continue
                if text.startswith(":"):
                    continue
                field, _, value = text.partition(":")
                if value.startswith(" "):
                    value = value[1:]
                if field == "id":
                    event_id = value
                elif field == "event":
                    event_type = value
                elif field == "data":
                    data_lines.append(value)
        finally:
            try:
                response.close()
            except OSError:
                pass


def _sse_frame(event_id: Optional[str], event_type: Optional[str],
               data_lines: Iterable[str]) -> dict[str, Any]:
    raw = "\n".join(data_lines)
    try:
        data: Any = json.loads(raw)
    except ValueError:
        data = {"raw": raw}
    return {"id": event_id, "event": event_type, "data": data}


def _q(value: str) -> str:
    return urllib.parse.quote(str(value), safe="")
