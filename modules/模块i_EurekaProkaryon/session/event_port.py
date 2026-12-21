"""事件面端口 / 适配器（A0-HOT gateway 冻结端点）。

纪律：
- 执行面**不实现**事件账本；一切 durable 追加与 lease 操作经本端口转发给真相热面网关。
- 真相面不可用（包缺席 / 无写通道客户端 / URL·token 缺失 / 网关不可达）→ 显式失败，
  不静默降级、不本地兜底。
- 写通道失败一律上抛（`EUREKA_SHARD_DOWN` / 具体 409 错误码），不做本地缓存后静默补写。

网关冻结端点（`event/gateway.py`）：
`/internal/event/{append,terminal,query}`、`/internal/lease/{acquire,renew,release,get,list}`、
`/internal/counters`；鉴权头 `x-prokaryon-write-token`。

**token 轮换**：gateway 的 acquire（同 holder 续租）与 renew 都会使 `fencing_token + 1`；
调用方必须使用响应返回的新 token（旧 token 写入 → 409 `EUREKA_FENCING_STALE`）。
"""

from __future__ import annotations

import importlib
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable

from errors import EventPlaneUnavailable, ExecutionError, PortCapabilityMissing
from http_keepalive import HttpKeepAlivePool

EVENT_PLANE_PACKAGE = "modules.模块i_EurekaProkaryon.event"
ENV_GATEWAY_WRITE_URL = "EUREKA_GATEWAY_WRITE_URL"
ENV_WRITE_TOKEN = "EUREKA_PROKARYON_WRITE_TOKEN"
AUTH_HEADER = "x-prokaryon-write-token"
TERMINAL_REASONS = ("interrupted", "completed", "failed")
_TYPE_RE = re.compile(r"^[a-z][a-z0-9_]*(?:\.[a-z0-9_]+)+$")
_FALLBACK_PAGE_LIMIT = 200
_FALLBACK_MAX_PAGES = 25


def _dedupe_types(types) -> list[str]:
    """去重事件类型列表（保持首次出现顺序）；非字符串 / 空串忽略。"""
    if types is None:
        return []
    if isinstance(types, str):
        raw = [types]
    else:
        try:
            raw = list(types)
        except TypeError:
            return []
    result: list[str] = []
    seen: set[str] = set()
    for item in raw:
        if isinstance(item, str) and item and item not in seen:
            seen.add(item)
            result.append(item)
    return result


@dataclass(frozen=True)
class Envelope:
    aggregate_id: str
    type: str
    data: dict
    fencing_token: int
    event_id: str | None = None
    durable: bool = True
    causation_id: str | None = None
    correlation_id: str | None = None
    schema_version: int = 1
    expected_seq: int | None = None

    def to_row(self, *, event_id: str, seq: int, appended_at_ms: int) -> dict:
        return {
            "event_id": event_id,
            "aggregate_id": self.aggregate_id,
            "seq": int(seq),
            "type": self.type,
            "data": self.data,
            "durable": bool(self.durable),
            "causation_id": self.causation_id,
            "correlation_id": self.correlation_id,
            "fencing_token": int(self.fencing_token),
            "schema_version": int(self.schema_version),
            "appended_at_ms": int(appended_at_ms),
        }

    def to_gateway(self) -> dict:
        row = {
            "aggregate_id": self.aggregate_id,
            "type": self.type,
            "data": self.data,
            "durable": bool(self.durable),
            "causation_id": self.causation_id,
            "correlation_id": self.correlation_id,
            "fencing_token": int(self.fencing_token),
            "schema_version": int(self.schema_version),
        }
        if self.event_id is not None:
            row["event_id"] = self.event_id
        if self.expected_seq is not None:
            row["seq"] = int(self.expected_seq)
        return row

    def payload_key(self) -> tuple:
        return (
            self.aggregate_id,
            self.type,
            json.dumps(self.data, sort_keys=True, ensure_ascii=False, separators=(",", ":")),
            bool(self.durable),
            self.causation_id,
            self.correlation_id,
            int(self.fencing_token),
            int(self.schema_version),
        )


@dataclass(frozen=True)
class AppendResult:
    event_id: str
    aggregate_id: str
    seq: int
    appended_at_ms: int
    deduped: bool = False


@dataclass(frozen=True)
class Lease:
    session_id: str
    executor_id: str
    shard_id: str
    fencing_token: int
    state: str
    acquired_at_ms: int
    expires_at_ms: int
    updated_at_ms: int

    def to_dict(self) -> dict:
        return {
            "session_id": self.session_id,
            "executor_id": self.executor_id,
            "shard_id": self.shard_id,
            "fencing_token": self.fencing_token,
            "state": self.state,
            "acquired_at_ms": self.acquired_at_ms,
            "expires_at_ms": self.expires_at_ms,
            "updated_at_ms": self.updated_at_ms,
        }

    @classmethod
    def from_dict(cls, raw: dict) -> "Lease":
        now = int(time.time() * 1000)
        return cls(
            session_id=raw["session_id"],
            executor_id=raw["executor_id"],
            shard_id=raw["shard_id"],
            fencing_token=int(raw["fencing_token"]),
            state=raw["state"],
            acquired_at_ms=int(raw.get("acquired_at_ms", now)),
            expires_at_ms=int(raw.get("expires_at_ms", now)),
            updated_at_ms=int(raw.get("updated_at_ms", now)),
        )


def validate_envelope(env: Envelope) -> None:
    if not isinstance(env.aggregate_id, str) or not env.aggregate_id:
        raise ExecutionError("EUREKA_BAD_REQUEST", "aggregate_id 缺失", details={"field": "aggregate_id"})
    if not isinstance(env.type, str) or not _TYPE_RE.match(env.type):
        raise ExecutionError("EUREKA_BAD_REQUEST", "type 非点分小写", details={"field": "type"})
    if not isinstance(env.data, dict):
        raise ExecutionError("EUREKA_BAD_REQUEST", "data 必须是 JSON object", details={"field": "data"})
    if not isinstance(env.fencing_token, int) or env.fencing_token < 1:
        raise ExecutionError("EUREKA_BAD_REQUEST", "fencing_token 必须 >= 1", details={"field": "fencing_token"})
    if int(env.schema_version) < 1:
        raise ExecutionError("EUREKA_BAD_REQUEST", "schema_version 必须 >= 1", details={"field": "schema_version"})
    if not env.durable:
        raise ExecutionError("EUREKA_BAD_REQUEST", "执行面只追加 durable 事实", details={"field": "durable"})
    if env.event_id is not None and not re.match(r"^evt_[a-z0-9]{20,32}$", env.event_id):
        raise ExecutionError("EUREKA_BAD_REQUEST", "event_id 格式非法", details={"field": "event_id"})
    if env.correlation_id == "" or env.causation_id == "":
        raise ExecutionError("EUREKA_BAD_REQUEST", "causation/correlation 禁止空串", details={"field": "correlation_id"})


class EventPort:
    """真相热面端口（接口契约）。实现方：gateway 适配器 / 测试用双。"""

    def append(self, env: Envelope) -> AppendResult:
        raise NotImplementedError

    def rewind(self, *, session_id: str, before_seq: int) -> dict:
        """受控回滚（撤回 user 消息及其后全部）；返回 ``{removed_events,new_head_seq}``。"""
        raise NotImplementedError

    def purge_session(self, *, session_id: str) -> dict:
        """整会话物理硬删；返回 ``{aggregate_id,removed_events,already_absent}``。"""
        raise NotImplementedError

    def request_terminal(self, *, session_id: str, fencing_token: int, reason: str,
                         interrupt_id: str | None = None,
                         final_message_id: str | None = None,
                         failed_shard_id: str | None = None,
                         error_code: str | None = None,
                         error_details: dict | None = None,
                         resumable: bool | None = None,
                         run_opener_seq: int | None = None) -> AppendResult:
        raise NotImplementedError

    def acquire(self, *, session_id: str, executor_id: str, shard_id: str, ttl_ms: int | None = None) -> Lease:
        raise NotImplementedError

    def renew(self, *, session_id: str, executor_id: str, shard_id: str, fencing_token: int) -> Lease:
        raise NotImplementedError

    def release(self, *, session_id: str, executor_id: str, shard_id: str, fencing_token: int) -> Lease:
        raise NotImplementedError

    def get_lease(self, session_id: str) -> Lease | None:
        raise NotImplementedError

    def list_leases(self) -> list[Lease]:
        raise NotImplementedError

    def fetch_events(self, *, session_id: str | None = None, after_seq: int = -1,
                     after_event_id: str | None = None, limit: int = 200) -> list[dict]:
        raise NotImplementedError

    def _collect_events_bounded(self, *, session_id: str) -> list[dict]:
        """旧测试双的默认分页扫描（limit=200，最多 25 页；永不发起 limit>200）。"""
        after = -1
        seen: set[str] = set()
        collected: list[dict] = []
        for _ in range(_FALLBACK_MAX_PAGES):
            page = self.fetch_events(
                session_id=session_id, after_seq=after, limit=_FALLBACK_PAGE_LIMIT
            )
            if not page:
                break
            max_seq = after
            added = 0
            for row in page:
                event_id = row.get("event_id")
                if event_id is not None and event_id in seen:
                    continue
                if event_id is not None:
                    seen.add(event_id)
                collected.append(row)
                added += 1
                seq_val = row.get("seq")
                if isinstance(seq_val, int) and not isinstance(seq_val, bool) and seq_val > max_seq:
                    max_seq = seq_val
            if added == 0 or max_seq <= after:
                break
            after = max_seq
            if len(page) < _FALLBACK_PAGE_LIMIT:
                break
        return collected

    def latest_events_by_type(self, *, session_id: str, types) -> list[dict]:
        """每个 type 最新一条（seq 最大），按 seq 升序返回；默认分页扫描兼容旧双。"""
        type_list = _dedupe_types(types)
        if not type_list:
            return []
        wanted = set(type_list)
        best: dict[str, dict] = {}
        for row in self._collect_events_bounded(session_id=session_id):
            event_type = row.get("type")
            if event_type not in wanted:
                continue
            seq_val = row.get("seq")
            current = best.get(event_type)
            if current is None or int(seq_val) > int(current.get("seq", -1)):
                best[event_type] = row
        events = list(best.values())
        events.sort(key=lambda item: int(item.get("seq", -1)))
        return events

    def latest_event(self, *, session_id: str) -> dict | None:
        """该聚合最新一条事件（seq 最大）；无事件 = None。默认分页扫描兼容旧双。"""
        latest: dict | None = None
        for row in self._collect_events_bounded(session_id=session_id):
            if latest is None or int(row.get("seq", -1)) > int(latest.get("seq", -1)):
                latest = row
        return latest

    def fetch_events_by_type(self, *, session_id: str, types, after_seq: int = -1,
                             limit: int = 200) -> list[dict]:
        """按 type 过滤读取（seq > after_seq，seq 升序，最多 limit）；默认分页扫描。"""
        type_list = _dedupe_types(types)
        if not type_list:
            return []
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            return []
        wanted = set(type_list)
        after = int(after_seq)
        result: list[dict] = []
        seen: set[str] = set()
        for _ in range(_FALLBACK_MAX_PAGES):
            page = self.fetch_events(
                session_id=session_id, after_seq=after, limit=_FALLBACK_PAGE_LIMIT
            )
            if not page:
                break
            max_seq = after
            added = 0
            for row in page:
                event_id = row.get("event_id")
                if event_id is not None and event_id in seen:
                    continue
                if event_id is not None:
                    seen.add(event_id)
                added += 1
                seq_val = row.get("seq")
                if isinstance(seq_val, int) and not isinstance(seq_val, bool) and seq_val > max_seq:
                    max_seq = seq_val
                if row.get("type") in wanted and isinstance(seq_val, int) \
                        and not isinstance(seq_val, bool) and seq_val > after:
                    result.append(row)
                    if len(result) >= limit:
                        result.sort(key=lambda item: int(item.get("seq", -1)))
                        return result
            if added == 0 or max_seq <= after:
                break
            after = max_seq
            if len(page) < _FALLBACK_PAGE_LIMIT:
                break
        result.sort(key=lambda item: int(item.get("seq", -1)))
        return result

    def get_event(self, *, event_id: str) -> dict | None:
        """按 event_id 取单条事件。默认未实现（router 捕获 NotImplementedError 回退旧扫描；
        GatewayEventPort / FakeEventPort 覆盖）。"""
        raise NotImplementedError

    def read_stats(self) -> dict:
        """读面计数（add-only；默认空）。"""
        return {}

    def counters(self) -> dict:
        return {}

    def now_ms(self) -> int:
        return int(time.time() * 1000)

    def close(self) -> None:
        return None

    # 网关未提供的 A0 契约外能力：显式缺失（不得静默用本地状态冒充）
    def mark_draining(self, *, session_id: str, executor_id: str, fencing_token: int) -> Lease:
        raise PortCapabilityMissing("gateway 未提供 /internal/lease/drain（drain 状态不可落账）")

    def restore_active(self, *, session_id: str, executor_id: str, fencing_token: int) -> Lease:
        raise PortCapabilityMissing("gateway 未提供 lease restore")


class GatewayEventPort(EventPort):
    """gateway HTTP 适配器：写方法委托 `open_write_channel_port()`，读方法走冻结 GET 端点。"""

    def __init__(self, client: Any, base_url: str, token: str, *, timeout: float = 10.0) -> None:
        self._client = client
        self.base_url = str(base_url).rstrip("/")
        self._token = str(token)
        self.timeout = float(timeout)
        self._last_appended_ms = 0
        # 读面（fetch_events/get_lease/counters）是高频轮询（SSE 每 50ms 一次）。每请求
        # 新建 TCP 连接会把主机临时端口池打满（Windows WinError 10048），此处复用进程内
        # keep-alive 池消除该 churn（与 router._http 用同一池实现，不改变请求/响应语义）。
        self._pool: HttpKeepAlivePool | None = None
        self._pool_lock = threading.Lock()
        self._stats_lock = threading.Lock()
        self._read_rows_total = 0
        self._read_calls_total = 0

    # ------------------------------------------------------------ write plane
    def append(self, env: Envelope) -> AppendResult:
        validate_envelope(env)
        try:
            result = self._client.append(env.to_gateway())
        except Exception as exc:
            raise _wrap_remote(exc) from exc
        append_result = AppendResult(
            event_id=result.event_id,
            aggregate_id=result.aggregate_id,
            seq=int(result.seq),
            appended_at_ms=int(result.appended_at_ms),
            deduped=bool(result.deduped),
        )
        self._last_appended_ms = max(self._last_appended_ms, append_result.appended_at_ms)
        return append_result

    def rewind(self, *, session_id: str, before_seq: int) -> dict:
        try:
            result = self._client.rewind(session_id, int(before_seq))
        except Exception as exc:
            raise _wrap_remote(exc) from exc
        return {
            "removed_events": int(result.removed_events),
            "new_head_seq": int(result.new_head_seq),
        }

    def purge_session(self, *, session_id: str) -> dict:
        try:
            result = self._client.purge(session_id)
        except Exception as exc:
            raise _wrap_remote(exc) from exc
        return {
            "aggregate_id": str(getattr(result, "aggregate_id", session_id)),
            "removed_events": int(result.removed_events),
            "already_absent": bool(result.already_absent),
        }

    def request_terminal(self, *, session_id: str, fencing_token: int, reason: str,
                         interrupt_id: str | None = None,
                         final_message_id: str | None = None,
                         failed_shard_id: str | None = None,
                         error_code: str | None = None,
                         error_details: dict | None = None,
                         resumable: bool | None = None,
                         run_opener_seq: int | None = None) -> AppendResult:
        if reason not in TERMINAL_REASONS:
            raise ExecutionError("EUREKA_BAD_REQUEST", f"terminal reason 非法: {reason!r}")
        data = {
            "reason": reason,
            "interrupt_id": interrupt_id,
            "final_message_id": final_message_id,
            "failed_shard_id": failed_shard_id,
            "error_code": error_code,
            "error_details": error_details,
        }
        # 模块17 四轴：resumable 仅 interrupted 终态携带（add-only；None 时不落键）。
        if resumable is not None:
            data["resumable"] = bool(resumable)
        # L1-A（2026-12-14）：run 身份证 = 开 run 的 message.user seq（终态按此归属，防丢终态）。
        if run_opener_seq is not None:
            data["run_opener_seq"] = int(run_opener_seq)
        try:
            result = self._client.terminal(session_id, int(fencing_token), data)
        except Exception as exc:
            raise _wrap_remote(exc) from exc
        append_result = AppendResult(result.event_id, result.aggregate_id, int(result.seq),
                                     int(result.appended_at_ms), bool(result.deduped))
        self._last_appended_ms = max(self._last_appended_ms, append_result.appended_at_ms)
        return append_result

    def acquire(self, *, session_id: str, executor_id: str, shard_id: str,
                ttl_ms: int | None = None) -> Lease:
        try:
            result = self._client.acquire_lease(session_id, executor_id, shard_id)
        except Exception as exc:
            raise _wrap_remote(exc) from exc
        return self._lease(session_id, executor_id, shard_id, result)

    def renew(self, *, session_id: str, executor_id: str, shard_id: str, fencing_token: int) -> Lease:
        try:
            result = self._client.renew_lease(session_id, executor_id, shard_id, int(fencing_token))
        except Exception as exc:
            raise _wrap_remote(exc) from exc
        return self._lease(session_id, executor_id, shard_id, result)

    def release(self, *, session_id: str, executor_id: str, shard_id: str, fencing_token: int) -> Lease:
        try:
            result = self._client.release_lease(session_id, executor_id, shard_id, int(fencing_token))
        except Exception as exc:
            raise _wrap_remote(exc) from exc
        return self._lease(session_id, executor_id, shard_id, result)

    @staticmethod
    def _lease(session_id: str, executor_id: str, shard_id: str, result: Any) -> Lease:
        now = int(time.time() * 1000)
        return Lease(
            session_id=session_id,
            executor_id=executor_id,
            shard_id=shard_id,
            fencing_token=int(result.fencing_token),
            state=str(result.state),
            acquired_at_ms=now,
            expires_at_ms=int(result.expires_at_ms),
            updated_at_ms=now,
        )

    # ------------------------------------------------------------- read plane
    def get_lease(self, session_id: str) -> Lease | None:
        payload = self._get("/internal/lease/get", {"session_id": session_id})
        raw = payload.get("lease")
        return None if raw is None else Lease.from_dict(raw)

    def list_leases(self) -> list[Lease]:
        payload = self._get("/internal/lease/list", {})
        return [Lease.from_dict(row) for row in payload.get("leases", [])]

    def latest_events_by_type(self, *, session_id: str, types) -> list[dict]:
        type_list = _dedupe_types(types)
        if not type_list:
            self._note_read(0)
            return []
        payload = self._get(
            "/internal/event/latest",
            {"aggregate_id": session_id, "types": ",".join(type_list)},
        )
        events = list(payload.get("events", []))
        self._note_read(len(events))
        return events

    def latest_event(self, *, session_id: str) -> dict | None:
        payload = self._get("/internal/event/head", {"aggregate_id": session_id})
        event = payload.get("event")
        self._note_read(0 if event is None else 1)
        return event

    def fetch_events_by_type(self, *, session_id: str, types, after_seq: int = -1,
                             limit: int = 200) -> list[dict]:
        type_list = _dedupe_types(types)
        if not type_list:
            self._note_read(0)
            return []
        payload = self._get(
            "/internal/event/by-type",
            {
                "aggregate_id": session_id,
                "types": ",".join(type_list),
                "after_seq": int(after_seq),
                "limit": int(limit),
            },
        )
        events = list(payload.get("events", []))
        self._note_read(len(events))
        return events

    def get_event(self, *, event_id: str) -> dict | None:
        payload = self._get("/internal/event/get", {"event_id": event_id})
        event = payload.get("event")
        self._note_read(0 if event is None else 1)
        return event

    def fetch_events(self, *, session_id: str | None = None, after_seq: int = -1,
                     after_event_id: str | None = None, limit: int = 200) -> list[dict]:
        if session_id is None:
            raise PortCapabilityMissing(
                "gateway /internal/event/query 要求 aggregate_id；跨聚合 SSE 由 exec 侧按会话聚合"
            )
        after = int(after_seq)
        rows: list[dict] = []
        remaining = int(limit)
        if after_event_id:
            # O(1) 锚点：按 event_id 主键取 ref，不再 limit=5000 全扫找锚点。
            ref = self.get_event(event_id=after_event_id)
            if ref is None or ref.get("aggregate_id") != session_id:
                raise ExecutionError("EUREKA_BAD_REQUEST", "Last-Event-ID 不存在于该聚合",
                                     session_id, {"event_id": after_event_id})
            after = max(after, int(ref["seq"]))
        payload = self._get("/internal/event/query",
                            {"aggregate_id": session_id, "after_seq": after, "limit": remaining})
        rows.extend(payload.get("events", []))
        self._note_read(len(rows))
        return rows

    def read_stats(self) -> dict:
        with self._stats_lock:
            return {
                "read_rows_total": self._read_rows_total,
                "read_calls_total": self._read_calls_total,
            }

    def _note_read(self, rows: int) -> None:
        with self._stats_lock:
            self._read_calls_total += 1
            self._read_rows_total += max(0, int(rows))

    def counters(self) -> dict:
        try:
            payload = self._get("/internal/counters", {})
        except Exception:
            return {}
        return dict(payload)

    def now_ms(self) -> int:
        """单调 epoch ms：保证 t0 严格大于任何已发出的 appended_at_ms。"""
        return max(int(time.time() * 1000), self._last_appended_ms + 1)

    # ---------------------------------------------------------------- helper
    def _get_pool(self) -> HttpKeepAlivePool:
        if self._pool is None:
            with self._pool_lock:
                if self._pool is None:
                    self._pool = HttpKeepAlivePool(timeout=self.timeout)
        return self._pool

    def close(self) -> None:
        pool = self._pool
        self._pool = None
        if pool is not None:
            try:
                pool.close()
            except Exception:  # noqa: BLE001
                pass

    def _get(self, path: str, query: dict) -> dict:
        query = {key: value for key, value in query.items() if value is not None}
        url = self.base_url + path
        if query:
            url += "?" + urllib.parse.urlencode(query)
        parsed = urllib.parse.urlparse(url)
        req_path = parsed.path or "/"
        if parsed.query:
            req_path += "?" + parsed.query
        host = parsed.hostname or "127.0.0.1"
        port = int(parsed.port or (443 if parsed.scheme == "https" else 80))
        try:
            status, raw = self._get_pool().request(
                host, port, "GET", req_path,
                headers={AUTH_HEADER: self._token}, timeout=self.timeout)
        except (urllib.error.URLError, OSError) as exc:
            # A6 / G15：**上游不可达 / 断连 / WinError 10048·10053** 属读面瞬态（可重试、不确定态），
            # 不得误标为 `EUREKA_SHARD_DOWN`（分片真下线由 router 侧 shard 活判据 / 网关显式码决定）。
            # 映射为 `EUREKA_NOT_READY`（503，retryable）；网关若显式报 SHARD_DOWN，经 _map_status
            # 原样保留（真正的分片下线码不被本节吞掉）。
            raise ExecutionError("EUREKA_NOT_READY", f"写通道不可达（不得静默降级）: {exc}",
                                 details={"path": path}) from exc
        if status >= 400:
            raise _map_status(status, raw)
        try:
            return json.loads(raw.decode("utf-8") or "{}")
        except Exception:  # noqa: BLE001 - 非 JSON 响应视作空载荷
            return {}


def _map_status(status: int, raw: bytes) -> Exception:
    payload: dict = {}
    try:
        parsed = json.loads(raw.decode("utf-8") or "{}")
        if isinstance(parsed, dict):
            payload = parsed
    except Exception:  # noqa: BLE001
        payload = {}
    if status in (401, 403):
        return EventPlaneUnavailable(
            f"写通道鉴权失败（{status}）：{payload.get('message') or 'token 缺失/不匹配'}")
    if status == 404:
        return PortCapabilityMissing(f"写通道缺少端点: {payload.get('message') or '404'}")
    code = payload.get("code")
    if isinstance(code, str) and code.startswith("EUREKA_"):
        return ExecutionError(code, str(payload.get("message") or code),
                              payload.get("session_id"), payload.get("details"), status=status)
    return ExecutionError("EUREKA_NOT_READY", f"写通道失败 HTTP {status}: {payload}",
                          status=status if 500 <= status <= 599 else 503)


def _map_http_error(exc: urllib.error.HTTPError) -> Exception:
    raw = b""
    try:
        raw = exc.read()
    except Exception:  # noqa: BLE001
        raw = b""
    payload: dict = {}
    try:
        parsed = json.loads(raw.decode("utf-8") or "{}")
        if isinstance(parsed, dict):
            payload = parsed
    except Exception:  # noqa: BLE001
        payload = {}
    if exc.code in (401, 403):
        return EventPlaneUnavailable(
            f"写通道鉴权失败（{exc.code}）：{payload.get('message') or 'token 缺失/不匹配'}")
    if exc.code == 404:
        return PortCapabilityMissing(f"写通道缺少端点: {payload.get('message') or '404'}")
    code = payload.get("code")
    if isinstance(code, str) and code.startswith("EUREKA_"):
        return ExecutionError(code, str(payload.get("message") or code),
                              payload.get("session_id"), payload.get("details"), status=exc.code)
    return ExecutionError("EUREKA_NOT_READY", f"写通道失败 HTTP {exc.code}: {payload}",
                          status=exc.code if 500 <= exc.code <= 599 else 503)


def _wrap_remote(exc: BaseException) -> BaseException:
    code = getattr(exc, "code", None)
    if isinstance(code, str) and code.startswith("EUREKA_"):
        details = getattr(exc, "details", None)
        message = getattr(exc, "message", None) or str(exc)
        return ExecutionError(code, str(message), details=details,
                              status=503 if code == "EUREKA_NOT_READY" else 409
                              if code != "EUREKA_BAD_REQUEST" else 400)
    if isinstance(exc, (PortCapabilityMissing, EventPlaneUnavailable)):
        return exc
    return ExecutionError("EUREKA_SHARD_DOWN", f"写通道错误: {type(exc).__name__}: {exc}")


def _repo_root() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(os.path.dirname(os.path.dirname(here)))


def _import_event_package(importer: Callable[[str], Any]) -> Any:
    root = _repo_root()
    added = False
    if root not in sys.path:
        sys.path.insert(0, root)
        added = True
    try:
        return importer(EVENT_PLANE_PACKAGE)
    except Exception as exc:  # 含 ImportError / 包内导入期异常
        raise EventPlaneUnavailable(
            "真相热面 event 包不可用（" + EVENT_PLANE_PACKAGE + "）："
            f"{type(exc).__name__}: {exc}。执行面不得自行实现事件账本，已 fail-closed。"
        ) from exc
    finally:
        if added and root in sys.path:
            try:
                sys.path.remove(root)
            except ValueError:  # pragma: no cover
                pass


def load_event_port(env: dict | None = None,
                    importer: Callable[[str], Any] | None = None) -> EventPort:
    """加载事件面端口（优先 `event.open_write_channel_port()`；失败即 fail-closed）。"""
    env = dict(os.environ if env is None else env)
    importer = importlib.import_module if importer is None else importer

    if str(env.get("EUREKA_EVENT_PLANE", "")).strip().lower() in ("disabled", "off", "none"):
        raise EventPlaneUnavailable("EUREKA_EVENT_PLANE=disabled：执行面拒绝在无真相热面时启动")

    base_url = env.get(ENV_GATEWAY_WRITE_URL)
    token = env.get(ENV_WRITE_TOKEN)
    if not base_url or not token:
        raise EventPlaneUnavailable(
            f"真相面写通道未配置：需要 {ENV_GATEWAY_WRITE_URL} + {ENV_WRITE_TOKEN}"
            "（执行面不自行实现事件账本，已 fail-closed）"
        )

    pkg = _import_event_package(importer)
    factory = getattr(pkg, "open_write_channel_port", None)
    if not callable(factory):
        raise EventPlaneUnavailable(
            "event 包在场但未暴露 open_write_channel_port()；执行面不自行实现事件账本"
        )
    try:
        client = factory(base_url=base_url, token=token,
                         timeout=float(env.get("EUREKA_WRITE_TIMEOUT_S", "10")))
    except EventPlaneUnavailable:
        raise
    except Exception as exc:
        raise EventPlaneUnavailable(
            f"open_write_channel_port() 失败: {type(exc).__name__}: {exc}") from exc

    return GatewayEventPort(client, base_url, token,
                            timeout=float(env.get("EUREKA_WRITE_TIMEOUT_S", "10")))
