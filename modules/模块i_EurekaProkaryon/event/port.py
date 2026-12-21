"""event.port · 给下游（``session/event_port.py``）的**稳定写通道**。

签名与 ``contracts/truth_hot_contract@0.md`` **§六 写入通道**逐字对齐，并补齐本轮冻结端点
（``event/gateway.py`` 模块 docstring 有完整端点表）：

    POST /internal/event/append     信封追加；x-prokaryon-write-token 鉴权；
                                    返回 {event_id, aggregate_id, seq, appended_at_ms, deduped}
    POST /internal/event/terminal   终态事实（唯一 session.terminal）
    POST /internal/lease/acquire    取 lease，返回 {fencing_token, state, expires_at_ms}；冲突 409
    POST /internal/lease/renew      续租（token +1）；旧 token → 409
    POST /internal/lease/release    释放；token 不匹配 → 409

两种实现（同一 :class:`EventWritePort` 协议）：

* :class:`LocalEventStorePort` — 同进程：``append``/``terminal`` 直连 :class:`event.store.EventStore`，
  lease 三方法真实现于 :class:`event.lease.LeaseStore`（同库同连接）。
* :class:`HttpEventWritePort` — 跨进程：``urllib`` 调 gateway（``127.0.0.1`` 临时端口）。
  由 :func:`open_write_channel_port` 按 env ``EUREKA_GATEWAY_WRITE_URL`` +
  ``EUREKA_PROKARYON_WRITE_TOKEN`` 构造。

纪律（§六 rules）：分片不得持有 DB 写句柄；通道失败必须上抛 409/5xx，**不得本地缓存后静默补写**。
远端 ``{code,message,details}`` 原样转成 :class:`EventStoreError`，调用方按 ``.code`` 映射 HTTP 状态。
"""

from __future__ import annotations

import http.client
import io as _io
import json
import os
import threading
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit
from dataclasses import dataclass
from typing import Any, Mapping, Optional, Protocol, runtime_checkable

from .gateway import (
    AUTH_HEADER,
    ENV_GATEWAY_WRITE_URL,
    ENV_WRITE_TOKEN,
    APPEND_PATH,
    LEASE_ACQUIRE_PATH,
    LEASE_RELEASE_PATH,
    LEASE_RENEW_PATH,
    REWIND_PATH,
    PURGE_PATH,
    TERMINAL_PATH,
)
from .lease import LeaseStore
from .store import EventStore, EventStoreError

__all__ = [
    "APPEND_PATH",
    "TERMINAL_PATH",
    "REWIND_PATH",
    "PURGE_PATH",
    "LEASE_ACQUIRE_PATH",
    "LEASE_RENEW_PATH",
    "LEASE_RELEASE_PATH",
    "AUTH_HEADER",
    "ENV_GATEWAY_WRITE_URL",
    "ENV_WRITE_TOKEN",
    "AppendResult",
    "RewindResult",
    "PurgeResult",
    "LeaseResult",
    "EventWritePort",
    "LocalEventStorePort",
    "HttpEventWritePort",
    "open_write_channel_port",
    "EventStoreError",
]

#: append 请求体 = 信封（不含 seq / appended_at_ms 时由写者补，§六 request）
Envelope = Mapping[str, Any]

DEFAULT_HTTP_TIMEOUT_S = 10.0


@dataclass(frozen=True)
class AppendResult:
    """``POST /internal/event/append`` 的 ``response_200``（字段逐字）。"""

    event_id: str
    aggregate_id: str
    seq: int
    appended_at_ms: int
    deduped: bool

    def as_dict(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id,
            "aggregate_id": self.aggregate_id,
            "seq": self.seq,
            "appended_at_ms": self.appended_at_ms,
            "deduped": self.deduped,
        }


@dataclass(frozen=True)
class RewindResult:
    """``POST /internal/event/rewind`` 的 ``response_200``（受控回滚结果）。"""

    removed_events: int
    new_head_seq: int

    def as_dict(self) -> dict[str, Any]:
        return {
            "removed_events": self.removed_events,
            "new_head_seq": self.new_head_seq,
        }


@dataclass(frozen=True)
class PurgeResult:
    """``POST /internal/event/purge`` 的 ``response_200``（整会话物理硬删结果）。"""

    aggregate_id: str
    removed_events: int
    already_absent: bool

    def as_dict(self) -> dict[str, Any]:
        return {
            "aggregate_id": self.aggregate_id,
            "removed_events": self.removed_events,
            "already_absent": self.already_absent,
        }


@dataclass(frozen=True)
class LeaseResult:
    """``/internal/lease/{acquire|renew|release}`` 的 ``response_200``（字段逐字）。"""

    fencing_token: int
    state: str
    expires_at_ms: int

    def as_dict(self) -> dict[str, Any]:
        return {
            "fencing_token": self.fencing_token,
            "state": self.state,
            "expires_at_ms": self.expires_at_ms,
        }


@runtime_checkable
class EventWritePort(Protocol):
    """下游（``session/event_port.py``）依赖的唯一协议。

    每个方法对应 §六 的一个端点；请求/响应字段与契约逐字一致。
    失败必须以 :class:`event.store.EventStoreError` 显式上抛——**不得返回 ``None`` / 静默丢弃**。
    """

    def append(self, envelope: Envelope) -> AppendResult:
        """``POST /internal/event/append``"""

    def rewind(self, aggregate_id: str, before_seq: int) -> "RewindResult":
        """``POST /internal/event/rewind``（受控回滚；单事务删 ``seq >= before_seq``）"""

    def purge(self, aggregate_id: str) -> "PurgeResult":
        """``POST /internal/event/purge``（整会话物理硬删；幂等）"""

    def acquire_lease(
        self,
        session_id: str,
        executor_id: str,
        shard_id: str,
        fencing_token: Optional[int] = None,
    ) -> LeaseResult:
        """``POST /internal/lease/acquire``；冲突 → ``EUREKA_LEASE_HELD`` / ``EUREKA_FENCING_STALE``"""

    def renew_lease(
        self,
        session_id: str,
        executor_id: str,
        shard_id: str,
        fencing_token: int,
    ) -> LeaseResult:
        """``POST /internal/lease/renew``；旧 token → ``EUREKA_FENCING_STALE``"""

    def release_lease(
        self,
        session_id: str,
        executor_id: str,
        shard_id: str,
        fencing_token: int,
    ) -> LeaseResult:
        """``POST /internal/lease/release``；旧 token → ``EUREKA_FENCING_STALE``"""


class LocalEventStorePort:
    """同进程写通道（gateway 内使用）：store + lease 都在同一进程、同一条写连接。"""

    def __init__(self, store: EventStore, leases: Optional[LeaseStore] = None) -> None:
        self._store = store
        self._leases = leases if leases is not None else LeaseStore(store)

    @property
    def store(self) -> EventStore:
        return self._store

    @property
    def leases(self) -> LeaseStore:
        return self._leases

    def append(self, envelope: Envelope) -> AppendResult:
        return _append_result(self._store.append(envelope))

    def rewind(self, aggregate_id: str, before_seq: int) -> "RewindResult":
        return _rewind_result(self._store.rewind(aggregate_id, before_seq))

    def purge(self, aggregate_id: str) -> "PurgeResult":
        stored = self._store.purge_session(aggregate_id)
        removed = int(stored["removed_events"])
        return PurgeResult(
            aggregate_id=aggregate_id,
            removed_events=removed,
            already_absent=removed == 0,
        )

    def terminal(
        self, aggregate_id: str, fencing_token: int, data: Mapping[str, Any]
    ) -> AppendResult:
        """终态写入（§七 producer；第二次 → ``EUREKA_SESSION_TERMINAL``）。"""
        payload = dict(data)
        stored = self._store.terminal(
            aggregate_id,
            reason=payload.get("reason"),
            fencing_token=fencing_token,
            interrupt_id=payload.get("interrupt_id"),
            final_message_id=payload.get("final_message_id"),
            failed_shard_id=payload.get("failed_shard_id"),
            # R1：转发 failed 终态的具体错误码/细节——不得在此丢弃有效 error_code（并因此
            # 让 failed+code 退化为 failed+null 被 store 拒），经 store 同一契约校验。
            error_code=payload.get("error_code"),
            error_details=payload.get("error_details"),
            causation_id=payload.get("causation_id"),
            correlation_id=payload.get("correlation_id"),
            event_id=payload.get("event_id"),
            # 模块17 四轴：interrupted 可续语义（仅 interrupted 合法，store 侧校验）。
            resumable=payload.get("resumable"),
            # event_envelope 1.4.0 / L1-A：开 run 的 message.user seq（store 侧校验并落账）。
            run_opener_seq=payload.get("run_opener_seq"),
        )
        return _append_result(stored)

    def acquire_lease(
        self,
        session_id: str,
        executor_id: str,
        shard_id: str,
        fencing_token: Optional[int] = None,
    ) -> LeaseResult:
        _reject_supplied_token(fencing_token)
        return LeaseResult(**self._leases.acquire(session_id, executor_id, shard_id))

    def renew_lease(
        self, session_id: str, executor_id: str, shard_id: str, fencing_token: int
    ) -> LeaseResult:
        return LeaseResult(
            **self._leases.renew(session_id, executor_id, shard_id, fencing_token)
        )

    def release_lease(
        self, session_id: str, executor_id: str, shard_id: str, fencing_token: int
    ) -> LeaseResult:
        return LeaseResult(
            **self._leases.release(session_id, executor_id, shard_id, fencing_token)
        )


_TLS = threading.local()
_TRANSIENT = (ConnectionError, TimeoutError, OSError, http.client.HTTPException)


class _KeepAliveMixin:
    """线程本地 HTTP keep-alive 池 + 有界重连（P1/D-T2：避免高并发逐请求新建 TCP）。"""

    base_url: str
    timeout: float

    def _parts(self):
        parts = urlsplit(self.base_url)
        host = parts.hostname or "127.0.0.1"
        port = parts.port or (443 if parts.scheme == "https" else 80)
        return parts.scheme, host, int(port)

    def _conn(self):
        scheme, host, port = self._parts()
        key = (id(self), scheme, host, port)
        conn = getattr(_TLS, "conn", None)
        if conn is None or getattr(_TLS, "key", None) != key:
            self._drop()
            cls = http.client.HTTPSConnection if scheme == "https" else http.client.HTTPConnection
            conn = cls(host, port, timeout=self.timeout)
            _TLS.conn = conn
            _TLS.key = key
        return conn

    def _drop(self):
        conn = getattr(_TLS, "conn", None)
        if conn is not None:
            try:
                conn.close()
            except Exception:  # noqa: BLE001
                pass
        _TLS.conn = None
        _TLS.key = None

    def _request(self, method: str, path: str, body, headers, *, attempts: int = 3):
        delay = 0.05
        last = None
        for attempt in range(attempts):
            try:
                conn = self._conn()
                conn.request(method, path, body=body, headers=dict(headers))
                resp = conn.getresponse()
                data = resp.read()
                status, hdrs = resp.status, resp.getheaders()
                if status >= 400:
                    raise urllib.error.HTTPError(self.base_url + path, status,
                                                 resp.reason or "", dict(hdrs), _io.BytesIO(data))
                return data
            except urllib.error.HTTPError:
                self._drop()
                raise
            except _TRANSIENT as exc:
                last = exc
                self._drop()
                if attempt + 1 < attempts:
                    time.sleep(delay)
                    delay = min(delay * 3, 0.4)
                    continue
                setattr(exc, "transient_exhausted", True)
                raise
        raise last  # pragma: no cover


class HttpEventWritePort(_KeepAliveMixin):
    """跨进程写通道：仅 ``127.0.0.1`` 的 gateway（token 鉴权，超时即失败）。"""

    def __init__(
        self,
        base_url: str,
        token: str,
        *,
        timeout: float = DEFAULT_HTTP_TIMEOUT_S,
    ) -> None:
        if not base_url or not token:
            raise ValueError("base_url and token are required")
        self.base_url = base_url.rstrip("/")
        self._token = str(token)
        self.timeout = float(timeout)

    # -- 写 ---------------------------------------------------------------

    def append(self, envelope: Envelope) -> AppendResult:
        payload = self._post(APPEND_PATH, {"envelope": dict(envelope)})
        return AppendResult(
            event_id=payload["event_id"],
            aggregate_id=payload["aggregate_id"],
            seq=int(payload["seq"]),
            appended_at_ms=int(payload["appended_at_ms"]),
            deduped=bool(payload.get("deduped", False)),
        )

    def rewind(self, aggregate_id: str, before_seq: int) -> "RewindResult":
        payload = self._post(
            REWIND_PATH, {"aggregate_id": aggregate_id, "before_seq": int(before_seq)}
        )
        return _rewind_result(payload)

    def purge(self, aggregate_id: str) -> "PurgeResult":
        payload = self._post(PURGE_PATH, {"aggregate_id": aggregate_id})
        return _purge_result(payload)

    def terminal(
        self, aggregate_id: str, fencing_token: int, data: Mapping[str, Any]
    ) -> AppendResult:
        payload = self._post(
            TERMINAL_PATH,
            {
                "aggregate_id": aggregate_id,
                "fencing_token": fencing_token,
                "data": dict(data),
            },
        )
        return _append_result(payload)

    def acquire_lease(
        self,
        session_id: str,
        executor_id: str,
        shard_id: str,
        fencing_token: Optional[int] = None,
    ) -> LeaseResult:
        _reject_supplied_token(fencing_token)
        payload = self._post(
            LEASE_ACQUIRE_PATH,
            {"session_id": session_id, "executor_id": executor_id, "shard_id": shard_id},
        )
        return LeaseResult(
            fencing_token=int(payload["fencing_token"]),
            state=payload["state"],
            expires_at_ms=int(payload["expires_at_ms"]),
        )

    def renew_lease(
        self, session_id: str, executor_id: str, shard_id: str, fencing_token: int
    ) -> LeaseResult:
        payload = self._post(
            LEASE_RENEW_PATH,
            {
                "session_id": session_id,
                "executor_id": executor_id,
                "shard_id": shard_id,
                "fencing_token": fencing_token,
            },
        )
        return LeaseResult(
            fencing_token=int(payload["fencing_token"]),
            state=payload["state"],
            expires_at_ms=int(payload["expires_at_ms"]),
        )

    def release_lease(
        self, session_id: str, executor_id: str, shard_id: str, fencing_token: int
    ) -> LeaseResult:
        payload = self._post(
            LEASE_RELEASE_PATH,
            {
                "session_id": session_id,
                "executor_id": executor_id,
                "shard_id": shard_id,
                "fencing_token": fencing_token,
            },
        )
        return LeaseResult(
            fencing_token=int(payload["fencing_token"]),
            state=payload["state"],
            expires_at_ms=int(payload["expires_at_ms"]),
        )

    # -- 内部 -------------------------------------------------------------

    def _post(self, path: str, body: Mapping[str, Any]) -> dict:
        raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers = {
            "Content-Type": "application/json; charset=utf-8",
            AUTH_HEADER: self._token,
        }
        try:
            data = self._request("POST", path, raw, headers)
            return json.loads(data.decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise _remote_error(exc) from None
        except (urllib.error.URLError, *_TRANSIENT) as exc:
            reason = getattr(exc, "reason", exc)
            raise EventStoreError(
                "EUREKA_NOT_READY",
                "write channel unreachable (no silent local retry)",
                {"base_url": self.base_url, "path": path, "reason": str(reason),
                 "transient_exhausted": bool(getattr(exc, "transient_exhausted", False))},
            ) from None


def open_write_channel_port(
    base_url: Optional[str] = None,
    token: Optional[str] = None,
    *,
    timeout: float = DEFAULT_HTTP_TIMEOUT_S,
) -> HttpEventWritePort:
    """按 env 打开 HTTP 写通道端口（缺 URL/token → 立即失败，不静默降级）。"""
    resolved_url = base_url or os.environ.get(ENV_GATEWAY_WRITE_URL)
    resolved_token = token or os.environ.get(ENV_WRITE_TOKEN)
    if not resolved_url:
        raise RuntimeError(
            f"write channel URL required: pass base_url=... or set env {ENV_GATEWAY_WRITE_URL}"
        )
    if not resolved_token:
        raise RuntimeError(
            f"write token required: pass token=... or set env {ENV_WRITE_TOKEN}"
        )
    return HttpEventWritePort(resolved_url, resolved_token, timeout=timeout)


# ---------------------------------------------------------------------------
# 小工具
# ---------------------------------------------------------------------------


def _append_result(payload: Mapping[str, Any]) -> AppendResult:
    return AppendResult(
        event_id=payload["event_id"],
        aggregate_id=payload["aggregate_id"],
        seq=int(payload["seq"]),
        appended_at_ms=int(payload["appended_at_ms"]),
        deduped=bool(payload.get("deduped", False)),
    )


def _rewind_result(payload: Mapping[str, Any]) -> RewindResult:
    return RewindResult(
        removed_events=int(payload["removed_events"]),
        new_head_seq=int(payload["new_head_seq"]),
    )


def _purge_result(payload: Mapping[str, Any]) -> PurgeResult:
    removed = int(payload["removed_events"])
    return PurgeResult(
        aggregate_id=str(payload["aggregate_id"]),
        removed_events=removed,
        already_absent=bool(payload.get("already_absent", removed == 0)),
    )


def _reject_supplied_token(fencing_token: Optional[int]) -> None:
    """acquire 的请求体不含 token（§六：`{session_id, executor_id, shard_id}`）。"""
    if fencing_token is not None:
        raise EventStoreError(
            "EUREKA_BAD_REQUEST",
            "acquire_lease does not accept fencing_token; token is assigned by the lease owner",
            {"fencing_token": fencing_token},
        )


def _remote_error(exc: urllib.error.HTTPError) -> EventStoreError:
    raw = b""
    try:
        raw = exc.read()
    except Exception:  # noqa: BLE001 - 读失败时按状态码兜底
        raw = b""
    payload: dict[str, Any] = {}
    if raw:
        try:
            parsed = json.loads(raw.decode("utf-8"))
            if isinstance(parsed, dict):
                payload = parsed
        except (UnicodeDecodeError, json.JSONDecodeError):
            payload = {}
    code = payload.get("code")
    message = payload.get("message") or f"write channel rejected with HTTP {exc.code}"
    details = payload.get("details") or {}
    if code not in (
        "EUREKA_BAD_REQUEST",
        "EUREKA_FENCING_STALE",
        "EUREKA_EVENT_ID_CONFLICT",
        "EUREKA_SESSION_TERMINAL",
        "EUREKA_SEQ_GAP",
        "EUREKA_LEASE_HELD",
        "EUREKA_NOT_READY",
        "EUREKA_WRITE_TOKEN_INVALID",
    ):
        details = {**details, "remote_code": code, "http_status": exc.code}
        code = "EUREKA_BAD_REQUEST"
    return EventStoreError(code, str(message), details)
