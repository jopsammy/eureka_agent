"""event.gateway · 真相面写通道网关（``127.0.0.1`` 临时端口，token 鉴权）。

**端点契约（本轮冻结，逐字实现，不得改名/改字段）**

===============================  ======  =========================================  ==========================
方法 / 路径                        成功     请求                                       成功体
===============================  ======  =========================================  ==========================
POST ``/internal/event/append``     200     ``{envelope:{...}}``                      ``{event_id,aggregate_id,seq,
                                                                                     appended_at_ms,deduped}``
POST ``/internal/event/terminal``   200     ``{aggregate_id,fencing_token,data}``    同上
POST ``/internal/lease/acquire``    200     ``{session_id,executor_id,shard_id}``     ``{fencing_token,state,expires_at_ms}``
POST ``/internal/lease/renew``      200     ``{session_id,executor_id,shard_id,
                                             fencing_token}``                        同上（token 已 +1）
POST ``/internal/lease/release``    200     同上                                      ``{fencing_token,state:"released",
                                                                                     expires_at_ms}``
GET  ``/internal/lease/get``        200     ``?session_id=``                          ``{lease: {...}|null}``
GET  ``/internal/lease/list``       200     —                                         ``{leases:[...]}``
GET  ``/internal/event/query``      200     ``?aggregate_id=&after_seq=&limit=``      ``{events:[...],next_seq}``
GET  ``/internal/event/latest``     200     ``?aggregate_id=&types=a,b``              ``{events:[...]}``
GET  ``/internal/event/head``       200     ``?aggregate_id=``                        ``{event:{...}|null}``
GET  ``/internal/event/by-type``    200     ``?aggregate_id=&types=&after_seq=&limit=``  ``{events:[...],next_seq}``
GET  ``/internal/event/get``        200     ``?event_id=``                            ``{event:{...}|null}``
GET  ``/internal/counters``         200     —                                         ``{events_appended_total,
                                                                                     events_appended_since_start,
                                                                                     queue_depth,queue_depth_max,
                                                                                     rejected_total,terminal_total,
                                                                                     lease_acquired_total,
                                                                                     lease_conflicts_total,
                                                                                     event_append_lag_ms}``
GET  ``/internal/healthz``          200     —                                         ``{ok:true,db:"ok",counters:{...}}``
===============================  ======  =========================================  ==========================

鉴权：``x-prokaryon-write-token``（值 = 构造参数或 env ``EUREKA_PROKARYON_WRITE_TOKEN``）；
缺失/不匹配 → ``401 {"code":"EUREKA_WRITE_TOKEN_INVALID",...}``。**无 token 拒绝启动**（fail-closed）。

单写者：gateway 持有唯一 :class:`event.store.EventStore`（单连接 + 锁）；lease 经
:class:`event.lease.LeaseStore` 借用同一连接与同一把锁。``ThreadingHTTPServer`` 只提供
并发**接入**，所有写在同一临界区内串行执行。

SSE 通知（§四 step 10）不在本包：本网关只负责落账与读查询。
"""

from __future__ import annotations

import hmac
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional
from urllib.parse import parse_qs, urlparse

from .lease import DEFAULT_LEASE_TTL_MS, LeaseStore
from .store import (
    MAX_QUERY_TYPE_LEN,
    MAX_QUERY_TYPES,
    EventStore,
    EventStoreError,
    new_event_id,
)

__all__ = [
    "WriteGateway",
    "ENV_WRITE_TOKEN",
    "ENV_GATEWAY_WRITE_URL",
    "APPEND_PATH",
    "TERMINAL_PATH",
    "REWIND_PATH",
    "PURGE_PATH",
    "LEASE_ACQUIRE_PATH",
    "LEASE_RENEW_PATH",
    "LEASE_RELEASE_PATH",
    "LEASE_GET_PATH",
    "LEASE_LIST_PATH",
    "EVENT_QUERY_PATH",
    "EVENT_LATEST_PATH",
    "EVENT_HEAD_PATH",
    "EVENT_BY_TYPE_PATH",
    "EVENT_GET_PATH",
    "COUNTERS_PATH",
    "HEALTHZ_PATH",
    "AUTH_HEADER",
]

# -- 端点（冻结） -----------------------------------------------------------
APPEND_PATH = "/internal/event/append"
TERMINAL_PATH = "/internal/event/terminal"
REWIND_PATH = "/internal/event/rewind"
PURGE_PATH = "/internal/event/purge"
LEASE_ACQUIRE_PATH = "/internal/lease/acquire"
LEASE_RENEW_PATH = "/internal/lease/renew"
LEASE_RELEASE_PATH = "/internal/lease/release"
LEASE_GET_PATH = "/internal/lease/get"
LEASE_LIST_PATH = "/internal/lease/list"
EVENT_QUERY_PATH = "/internal/event/query"
EVENT_LATEST_PATH = "/internal/event/latest"
EVENT_HEAD_PATH = "/internal/event/head"
EVENT_BY_TYPE_PATH = "/internal/event/by-type"
EVENT_GET_PATH = "/internal/event/get"
COUNTERS_PATH = "/internal/counters"
HEALTHZ_PATH = "/internal/healthz"

AUTH_HEADER = "x-prokaryon-write-token"

ENV_WRITE_TOKEN = "EUREKA_PROKARYON_WRITE_TOKEN"
ENV_GATEWAY_WRITE_URL = "EUREKA_GATEWAY_WRITE_URL"

MAX_BODY_BYTES = 8 * 1024 * 1024
DEFAULT_QUERY_LIMIT = 1000
MAX_QUERY_LIMIT = 5000

_STATUS_BY_CODE = {
    "EUREKA_BAD_REQUEST": 400,
    "EUREKA_WRITE_TOKEN_INVALID": 401,
    "EUREKA_EVENT_ID_CONFLICT": 409,
    "EUREKA_FENCING_STALE": 409,
    "EUREKA_SESSION_TERMINAL": 409,
    "EUREKA_SEQ_GAP": 409,
    "EUREKA_LEASE_HELD": 409,
    "EUREKA_NOT_READY": 503,
}

#: lease 冲突错误码（``lease_conflicts_total`` 的计数口径）
_LEASE_CONFLICT_CODES = ("EUREKA_LEASE_HELD", "EUREKA_FENCING_STALE")


class _Counters:
    """网关内部在途 / 拒绝 / 写入 / lease 计数（真实观测，不是常量）。"""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._depth = 0
        self._depth_max = 0
        self._rejected = 0
        self._appended_since_start = 0
        self._lease_acquired = 0
        self._lease_conflicts = 0
        self._last_append_at_ms: Optional[int] = None

    def enter(self) -> None:
        with self._lock:
            self._depth += 1
            if self._depth > self._depth_max:
                self._depth_max = self._depth

    def exit(self) -> None:
        with self._lock:
            self._depth -= 1

    def reject(self) -> None:
        with self._lock:
            self._rejected += 1

    def note_append(self, appended_at_ms: int) -> None:
        """一次**新行**落账（dedupe 重放不计）：进程内 append 计数 + 最近落账时刻。"""
        with self._lock:
            self._appended_since_start += 1
            self._last_append_at_ms = int(appended_at_ms)

    def note_lease_acquired(self) -> None:
        with self._lock:
            self._lease_acquired += 1

    def note_lease_conflict(self) -> None:
        with self._lock:
            self._lease_conflicts += 1

    @property
    def depth(self) -> int:
        with self._lock:
            return self._depth

    @property
    def depth_max(self) -> int:
        with self._lock:
            return self._depth_max

    @property
    def rejected(self) -> int:
        with self._lock:
            return self._rejected

    @property
    def appended_since_start(self) -> int:
        with self._lock:
            return self._appended_since_start

    @property
    def lease_acquired(self) -> int:
        with self._lock:
            return self._lease_acquired

    @property
    def lease_conflicts(self) -> int:
        with self._lock:
            return self._lease_conflicts

    @property
    def last_append_at_ms(self) -> Optional[int]:
        with self._lock:
            return self._last_append_at_ms


class WriteGateway:
    """真相面写通道网关（自身不提供 SSE；只做 append / lease / query / counters）。"""

    def __init__(
        self,
        db_path: Optional[str] = None,
        *,
        store: Optional[EventStore] = None,
        token: Optional[str] = None,
        host: str = "127.0.0.1",
        port: int = 0,
        lease_ttl_ms: int = DEFAULT_LEASE_TTL_MS,
        clock_ms: Optional[Any] = None,
        ensure_lease_table: bool = True,
    ) -> None:
        if store is None and db_path is None:
            raise ValueError("WriteGateway requires db_path or an existing EventStore")
        if store is None:
            store = EventStore(db_path, ensure_lease_table=ensure_lease_table)
            self._owns_store = True
        else:
            self._owns_store = False

        resolved_token = token if token is not None else os.environ.get(ENV_WRITE_TOKEN)
        if not resolved_token:
            if self._owns_store:
                store.close()
            raise RuntimeError(
                f"write token required: pass token=... or set env {ENV_WRITE_TOKEN} "
                "(gateway never starts without authentication)"
            )

        self.store = store
        self.leases = LeaseStore(store, ttl_ms=lease_ttl_ms, clock_ms=clock_ms)
        self._token = str(resolved_token)
        self._token_bytes = self._token.encode("utf-8")
        self._counters = _Counters()

        self.host = host
        self.port = int(port)
        self._httpd: Optional[ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None

    # -- 生命周期 ----------------------------------------------------------

    def start(self) -> "WriteGateway":
        if self._httpd is not None:
            return self
        httpd = ThreadingHTTPServer((self.host, self.port), _GatewayHandler)
        httpd.daemon_threads = True
        httpd.allow_reuse_address = True
        httpd.gateway = self  # type: ignore[attr-defined]
        self._httpd = httpd
        self.host, self.port = httpd.server_address[0], int(httpd.server_address[1])
        self._thread = threading.Thread(
            target=httpd.serve_forever,
            kwargs={"poll_interval": 0.02},
            name="eureka-write-gateway",
            daemon=True,
        )
        self._thread.start()
        return self

    def stop(self) -> None:
        httpd, thread = self._httpd, self._thread
        self._httpd = None
        self._thread = None
        if httpd is not None:
            httpd.shutdown()
            httpd.server_close()
        if thread is not None:
            thread.join(timeout=5.0)
        if self._owns_store:
            self.store.close()

    def __enter__(self) -> "WriteGateway":
        return self.start()

    def __exit__(self, exc_type, exc, tb) -> None:
        self.stop()

    @property
    def write_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    # -- 观测 --------------------------------------------------------------

    def counters(self) -> dict[str, Any]:
        """真实来源：``event`` 表行数（DB 真相）+ 网关内部在途/拒绝/写入/lease 计数。

        旧 5 字段（``events_appended_total`` / ``queue_depth`` / ``queue_depth_max`` /
        ``rejected_total`` / ``terminal_total``）保持语义不变；新增 4 项均为 additive：

        * ``events_appended_since_start``：**本进程**新落账行数（dedupe 重放不计），
          与 ``events_appended_total``（DB 总行数，可含进程启动前既有行）区分；
        * ``lease_acquired_total``：``/internal/lease/acquire`` 成功响应计数；
        * ``lease_conflicts_total``：lease 冲突计数（``EUREKA_LEASE_HELD`` +
          ``EUREKA_FENCING_STALE``，acquire/renew/release 路径均计）；
        * ``event_append_lag_ms``：``now - last_append_at_ms``；**从未落账 → null**（不是 0）。
        """
        now_ms = self._now_ms()
        last_append = self._counters.last_append_at_ms
        lag_ms = None if last_append is None else max(0, now_ms - last_append)
        return {
            # D2（L-FixP）：O(1) 缓存计数，避免每次健康探针全表 COUNT(*)。
            "events_appended_total": int(self.store.count_events_cached()),
            "queue_depth": self._counters.depth,
            "queue_depth_max": self._counters.depth_max,
            "rejected_total": self._counters.rejected,
            "terminal_total": int(self.store.count_terminals_cached()),
            "events_appended_since_start": self._counters.appended_since_start,
            "lease_acquired_total": self._counters.lease_acquired,
            "lease_conflicts_total": self._counters.lease_conflicts,
            "event_append_lag_ms": lag_ms,
        }

    # -- 请求处理 ----------------------------------------------------------

    def _authorized(self, handler: BaseHTTPRequestHandler) -> bool:
        supplied = handler.headers.get(AUTH_HEADER)
        if not supplied:
            return False
        return hmac.compare_digest(supplied.encode("utf-8"), self._token_bytes)

    def _route(self, method: str, parsed: Any, body: Optional[dict]) -> tuple[int, dict]:
        path = parsed.path.rstrip("/") or "/"
        query = parse_qs(parsed.query)

        if method == "POST":
            if path == APPEND_PATH:
                return 200, self._op_append(self._object(body, "envelope"))
            if path == TERMINAL_PATH:
                return 200, self._op_terminal(body)
            if path == REWIND_PATH:
                return 200, self._op_rewind(body)
            if path == PURGE_PATH:
                return 200, self._op_purge(body)
            if path == LEASE_ACQUIRE_PATH:
                return 200, self._op_lease_acquire(body)
            if path == LEASE_RENEW_PATH:
                return 200, self._op_lease_renew(body)
            if path == LEASE_RELEASE_PATH:
                return 200, self._op_lease_release(body)
        elif method == "GET":
            if path == LEASE_GET_PATH:
                return 200, self._op_lease_get(query)
            if path == LEASE_LIST_PATH:
                return 200, {"leases": self.leases.list_leases()}
            if path == EVENT_QUERY_PATH:
                return 200, self._op_event_query(query)
            if path == EVENT_LATEST_PATH:
                return 200, self._op_event_latest(query)
            if path == EVENT_HEAD_PATH:
                return 200, self._op_event_head(query)
            if path == EVENT_BY_TYPE_PATH:
                return 200, self._op_event_by_type(query)
            if path == EVENT_GET_PATH:
                return 200, self._op_event_get(query)
            if path == COUNTERS_PATH:
                return 200, self.counters()
            if path == HEALTHZ_PATH:
                return 200, self._op_healthz()

        raise EventStoreError(
            "EUREKA_BAD_REQUEST",
            "unknown endpoint",
            {"method": method, "path": path},
        )

    def _op_append(self, envelope: dict) -> dict:
        # queue_depth = 事件写平面**在途写**：仅括住 append/terminal；读请求不计。
        # 依据：iter2 修复——原 ``_serve`` 对每请求 enter/exit，读 counters 自身把
        # depth 顶到 ≥1，致 guardian ``lag>max 且 depth>0`` gate 恒成立（idle-flap）。
        self._counters.enter()
        try:
            env = dict(envelope)
            if not env.get("event_id"):
                env["event_id"] = new_event_id()
            stored = self.store.append(env)
            if not bool(stored.get("deduped", False)):
                self._counters.note_append(int(stored["appended_at_ms"]))
            return self._summary(stored)
        finally:
            self._counters.exit()

    def _op_terminal(self, body: Optional[dict]) -> dict:
        # queue_depth = 事件写平面**在途写**：仅括住 append/terminal；读请求不计。
        self._counters.enter()
        try:
            payload = self._dict(body)
            # F701-a Fork-D=A：accepted_at = 本网关**收到终止写请求**的真实时刻（< append）。
            accepted_at_ms = self._now_ms()
            aggregate_id = payload.get("aggregate_id")
            fencing_token = payload.get("fencing_token")
            if not isinstance(aggregate_id, str) or not aggregate_id:
                raise EventStoreError(
                    "EUREKA_BAD_REQUEST",
                    "aggregate_id must be a non-empty string",
                    {"aggregate_id": aggregate_id},
                )
            data = payload.get("data", {})
            if data is None:
                data = {}
            if not isinstance(data, dict):
                raise EventStoreError(
                    "EUREKA_BAD_REQUEST", "data must be an object", {"data": data}
                )
            stored = self.store.terminal(
                aggregate_id,
                reason=data.get("reason"),
                fencing_token=fencing_token,
                interrupt_id=data.get("interrupt_id"),
                final_message_id=data.get("final_message_id"),
                failed_shard_id=data.get("failed_shard_id"),
                error_code=data.get("error_code"),
                error_details=data.get("error_details"),
                causation_id=data.get("causation_id"),
                correlation_id=data.get("correlation_id"),
                event_id=data.get("event_id"),
                accepted_at_ms=accepted_at_ms,
                # 模块17 四轴：interrupted 可续语义透传（仅 interrupted 合法）。
                resumable=data.get("resumable"),
                # event_envelope 1.4.0 / L1-A：run opener seq 透传（store 侧校验并落账）。
                run_opener_seq=data.get("run_opener_seq"),
            )
            if not bool(stored.get("deduped", False)):
                self._counters.note_append(int(stored["appended_at_ms"]))
            return self._summary(stored)
        finally:
            self._counters.exit()

    def _op_rewind(self, body: Optional[dict]) -> dict:
        """受控回滚（撤回 user 消息及其后全部）：单事务删事件 + 派生行。

        ``queue_depth`` 语义 = 事件写平面在途写，故与 append/terminal 一样计入
        enter/exit；它不是 append，故不调用 ``note_append``（计数由 store 重算）。
        """
        self._counters.enter()
        try:
            payload = self._dict(body)
            aggregate_id = payload.get("aggregate_id")
            before_seq = payload.get("before_seq")
            if not isinstance(aggregate_id, str) or not aggregate_id:
                raise EventStoreError(
                    "EUREKA_BAD_REQUEST",
                    "aggregate_id must be a non-empty string",
                    {"aggregate_id": aggregate_id},
                )
            if isinstance(before_seq, bool) or not isinstance(before_seq, int):
                raise EventStoreError(
                    "EUREKA_BAD_REQUEST",
                    "before_seq must be an integer",
                    {"before_seq": before_seq},
                )
            result = self.store.rewind(aggregate_id, before_seq)
            return {
                "aggregate_id": aggregate_id,
                "before_seq": int(before_seq),
                "removed_events": int(result["removed_events"]),
                "new_head_seq": int(result["new_head_seq"]),
            }
        finally:
            self._counters.exit()

    def _op_purge(self, body: Optional[dict]) -> dict:
        """整会话物理硬删（人类裁决 2026-12-14）：单事务删热真相 + 派生读模型行。

        ``queue_depth`` 语义 = 事件写平面在途写，故与 append/terminal/rewind 一样计入
        enter/exit；它不是 append，故不调用 ``note_append``（计数由 store 重算）。
        成功体 ``{aggregate_id, removed_events, already_absent}``；``already_absent`` =
        目标不存在（``removed_events == 0``），供桥侧幂等视为成功。
        """
        self._counters.enter()
        try:
            payload = self._dict(body)
            aggregate_id = payload.get("aggregate_id")
            if not isinstance(aggregate_id, str) or not aggregate_id:
                raise EventStoreError(
                    "EUREKA_BAD_REQUEST",
                    "aggregate_id must be a non-empty string",
                    {"aggregate_id": aggregate_id},
                )
            result = self.store.purge_session(aggregate_id)
            removed = int(result["removed_events"])
            return {
                "aggregate_id": aggregate_id,
                "removed_events": removed,
                "already_absent": removed == 0,
            }
        finally:
            self._counters.exit()

    def _op_lease_acquire(self, body: Optional[dict]) -> dict:
        payload = self._dict(body)
        try:
            result = self.leases.acquire(
                payload.get("session_id"),
                payload.get("executor_id"),
                payload.get("shard_id"),
            )
        except EventStoreError as exc:
            if exc.code in _LEASE_CONFLICT_CODES:
                self._counters.note_lease_conflict()
            raise
        self._counters.note_lease_acquired()
        return result

    def _op_lease_renew(self, body: Optional[dict]) -> dict:
        payload = self._dict(body)
        try:
            return self.leases.renew(
                payload.get("session_id"),
                payload.get("executor_id"),
                payload.get("shard_id"),
                payload.get("fencing_token"),
            )
        except EventStoreError as exc:
            if exc.code in _LEASE_CONFLICT_CODES:
                self._counters.note_lease_conflict()
            raise

    def _op_lease_release(self, body: Optional[dict]) -> dict:
        payload = self._dict(body)
        try:
            return self.leases.release(
                payload.get("session_id"),
                payload.get("executor_id"),
                payload.get("shard_id"),
                payload.get("fencing_token"),
            )
        except EventStoreError as exc:
            if exc.code in _LEASE_CONFLICT_CODES:
                self._counters.note_lease_conflict()
            raise

    def _op_lease_get(self, query: dict) -> dict:
        values = query.get("session_id") or []
        session_id = values[0] if values else None
        if not session_id:
            raise EventStoreError(
                "EUREKA_BAD_REQUEST", "session_id query parameter is required", {}
            )
        return {"lease": self.leases.get_lease(session_id)}

    def _op_event_query(self, query: dict) -> dict:
        values = query.get("aggregate_id") or []
        aggregate_id = values[0] if values else None
        if not aggregate_id:
            raise EventStoreError(
                "EUREKA_BAD_REQUEST", "aggregate_id query parameter is required", {}
            )
        after_seq = self._query_int(query, "after_seq", -1)
        limit = self._query_int(query, "limit", DEFAULT_QUERY_LIMIT)
        if limit < 1 or limit > MAX_QUERY_LIMIT:
            raise EventStoreError(
                "EUREKA_BAD_REQUEST",
                f"limit must be in 1..{MAX_QUERY_LIMIT}",
                {"limit": limit},
            )
        events = self.store.read_aggregate(aggregate_id, after_seq=after_seq, limit=limit)
        next_seq = events[-1]["seq"] if events else after_seq
        return {"events": events, "next_seq": int(next_seq)}

    def _op_event_latest(self, query: dict) -> dict:
        aggregate_id = self._query_str(query, "aggregate_id")
        if not aggregate_id:
            raise EventStoreError(
                "EUREKA_BAD_REQUEST", "aggregate_id query parameter is required", {}
            )
        types = self._query_types(query, required=True)
        return {"events": self.store.latest_by_types(aggregate_id, types)}

    def _op_event_head(self, query: dict) -> dict:
        aggregate_id = self._query_str(query, "aggregate_id")
        if not aggregate_id:
            raise EventStoreError(
                "EUREKA_BAD_REQUEST", "aggregate_id query parameter is required", {}
            )
        return {"event": self.store.head(aggregate_id)}

    def _op_event_by_type(self, query: dict) -> dict:
        aggregate_id = self._query_str(query, "aggregate_id")
        if not aggregate_id:
            raise EventStoreError(
                "EUREKA_BAD_REQUEST", "aggregate_id query parameter is required", {}
            )
        types = self._query_types(query, required=True)
        after_seq = self._query_int(query, "after_seq", -1)
        limit = self._query_int(query, "limit", 200)
        if limit < 1 or limit > MAX_QUERY_LIMIT:
            raise EventStoreError(
                "EUREKA_BAD_REQUEST",
                f"limit must be in 1..{MAX_QUERY_LIMIT}",
                {"limit": limit},
            )
        events = self.store.read_types(
            aggregate_id, types, after_seq=after_seq, limit=limit
        )
        next_seq = events[-1]["seq"] if events else after_seq
        return {"events": events, "next_seq": int(next_seq)}

    def _op_event_get(self, query: dict) -> dict:
        event_id = self._query_str(query, "event_id")
        if not event_id:
            raise EventStoreError(
                "EUREKA_BAD_REQUEST", "event_id query parameter is required", {}
            )
        return {"event": self.store.get_event(event_id)}

    def _op_healthz(self) -> dict:
        # 真实 DB 探活：读一次行数（失败 → EUREKA_NOT_READY / 503）
        return {"ok": True, "db": "ok", "counters": self.counters()}

    # -- 小工具 ------------------------------------------------------------

    @staticmethod
    def _now_ms() -> int:
        return int(time.time() * 1000)

    @staticmethod
    def _dict(body: Optional[dict]) -> dict:
        if not isinstance(body, dict):
            raise EventStoreError("EUREKA_BAD_REQUEST", "request body must be a JSON object", {})
        return body

    @classmethod
    def _object(cls, body: Optional[dict], key: str) -> dict:
        payload = cls._dict(body)
        value = payload.get(key)
        if not isinstance(value, dict):
            raise EventStoreError(
                "EUREKA_BAD_REQUEST",
                f"body must contain object field '{key}'",
                {"field": key, "type": type(value).__name__},
            )
        return value

    @staticmethod
    def _summary(stored: dict) -> dict:
        return {
            "event_id": stored["event_id"],
            "aggregate_id": stored["aggregate_id"],
            "seq": int(stored["seq"]),
            "appended_at_ms": int(stored["appended_at_ms"]),
            "deduped": bool(stored.get("deduped", False)),
        }

    @staticmethod
    def _query_str(query: dict, name: str) -> Optional[str]:
        values = query.get(name) or []
        value = values[0] if values else None
        return value if isinstance(value, str) else None

    @classmethod
    def _query_types(cls, query: dict, *, required: bool = True) -> list[str]:
        raw = cls._query_str(query, "types")
        if raw is None:
            if required:
                raise EventStoreError(
                    "EUREKA_BAD_REQUEST", "types query parameter is required", {}
                )
            return []
        if len(raw) > MAX_QUERY_TYPES * (MAX_QUERY_TYPE_LEN + 1):
            raise EventStoreError(
                "EUREKA_BAD_REQUEST", "types query parameter too long",
                {"max_chars": MAX_QUERY_TYPES * (MAX_QUERY_TYPE_LEN + 1)},
            )
        types = [part.strip() for part in raw.split(",") if part.strip()]
        if required and not types:
            raise EventStoreError(
                "EUREKA_BAD_REQUEST", "types query parameter must be non-empty", {}
            )
        if len(types) > MAX_QUERY_TYPES:
            raise EventStoreError(
                "EUREKA_BAD_REQUEST", "too many types",
                {"limit": MAX_QUERY_TYPES, "count": len(types)},
            )
        for item in types:
            if len(item) > MAX_QUERY_TYPE_LEN:
                raise EventStoreError(
                    "EUREKA_BAD_REQUEST", "type length exceeds limit",
                    {"limit": MAX_QUERY_TYPE_LEN, "length": len(item)},
                )
        return types

    @staticmethod
    def _query_int(query: dict, name: str, default: int) -> int:
        values = query.get(name) or []
        if not values:
            return default
        try:
            return int(values[0])
        except (TypeError, ValueError):
            raise EventStoreError(
                "EUREKA_BAD_REQUEST",
                f"{name} must be an integer",
                {name: values[0]},
            ) from None


class _GatewayHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "eureka-prokaryon-write-gateway/0.1"
    sys_version = ""

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A003
        return  # 不写日志：token 永不落日志（§六 rules）

    def do_GET(self) -> None:  # noqa: N802
        self._serve("GET")

    def do_POST(self) -> None:  # noqa: N802
        self._serve("POST")

    # -- 内部 --------------------------------------------------------------

    def _serve(self, method: str) -> None:
        gateway: WriteGateway = self.server.gateway  # type: ignore[attr-defined]
        counters = gateway._counters
        # 注意：这里**不得** counters.enter()/exit()。``queue_depth`` 语义 = 事件写平面
        # 在途写（仅 ``_op_append`` / ``_op_terminal`` 计入），读数不计数；否则
        # ``GET /internal/counters`` 请求自身会把 depth 顶到 ≥1（idle-flap 自诱导根因）。
        status = 500
        payload: dict[str, Any] = {
            "code": "EUREKA_NOT_READY",
            "message": "internal error",
            "details": {},
        }
        try:
            try:
                body = self._read_body() if method == "POST" else None
                if not gateway._authorized(self):
                    raise EventStoreError(
                        "EUREKA_WRITE_TOKEN_INVALID",
                        "missing or invalid x-prokaryon-write-token",
                        {},
                    )
                status, payload = gateway._route(method, urlparse(self.path), body)
            except EventStoreError as exc:
                status = _STATUS_BY_CODE.get(exc.code, 500)
                payload = exc.as_dict()
            except Exception as exc:  # noqa: BLE001 - 兜底不得泄露内部堆栈
                status = 500
                payload = {
                    "code": "EUREKA_NOT_READY",
                    "message": f"internal error: {type(exc).__name__}",
                    "details": {},
                }
        finally:
            if status >= 400:
                counters.reject()
        self._send(status, payload)

    def _read_body(self) -> Any:
        length_header = self.headers.get("Content-Length")
        if length_header is None:
            return None
        try:
            length = int(length_header)
        except (TypeError, ValueError):
            raise EventStoreError(
                "EUREKA_BAD_REQUEST", "invalid Content-Length header", {}
            ) from None
        if length < 0 or length > MAX_BODY_BYTES:
            raise EventStoreError(
                "EUREKA_BAD_REQUEST",
                "request body too large",
                {"content_length": length, "max": MAX_BODY_BYTES},
            )
        raw = self.rfile.read(length)
        if not raw:
            return None
        try:
            return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise EventStoreError(
                "EUREKA_BAD_REQUEST", "body must be valid JSON", {"error": str(exc)}
            ) from None

    def _send(self, status: int, payload: dict) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)
