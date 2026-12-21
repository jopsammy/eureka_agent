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
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable

from errors import EventPlaneUnavailable, ExecutionError, PortCapabilityMissing

EVENT_PLANE_PACKAGE = "modules.模块i_EurekaProkaryon.event"
ENV_GATEWAY_WRITE_URL = "EUREKA_GATEWAY_WRITE_URL"
ENV_WRITE_TOKEN = "EUREKA_PROKARYON_WRITE_TOKEN"
AUTH_HEADER = "x-prokaryon-write-token"
TERMINAL_REASONS = ("interrupted", "completed", "failed")
_TYPE_RE = re.compile(r"^[a-z][a-z0-9_]*(?:\.[a-z0-9_]+)+$")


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

    def request_terminal(self, *, session_id: str, fencing_token: int, reason: str,
                         interrupt_id: str | None = None,
                         final_message_id: str | None = None,
                         failed_shard_id: str | None = None,
                         error_code: str | None = None,
                         error_details: dict | None = None) -> AppendResult:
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

    def request_terminal(self, *, session_id: str, fencing_token: int, reason: str,
                         interrupt_id: str | None = None,
                         final_message_id: str | None = None,
                         failed_shard_id: str | None = None,
                         error_code: str | None = None,
                         error_details: dict | None = None) -> AppendResult:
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
            scan = self._get("/internal/event/query",
                             {"aggregate_id": session_id, "after_seq": -1, "limit": 5000})
            events = scan.get("events", [])
            index = next((i for i, row in enumerate(events) if row.get("event_id") == after_event_id), None)
            if index is None:
                raise ExecutionError("EUREKA_BAD_REQUEST", "Last-Event-ID 不存在于该聚合",
                                     session_id, {"event_id": after_event_id})
            after = int(events[index]["seq"])
        payload = self._get("/internal/event/query",
                            {"aggregate_id": session_id, "after_seq": after, "limit": remaining})
        rows.extend(payload.get("events", []))
        return rows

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
    def _get(self, path: str, query: dict) -> dict:
        query = {key: value for key, value in query.items() if value is not None}
        url = self.base_url + path
        if query:
            url += "?" + urllib.parse.urlencode(query)
        request = urllib.request.Request(url, method="GET", headers={AUTH_HEADER: self._token})
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return json.loads(response.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as exc:
            raise _map_http_error(exc) from None
        except (urllib.error.URLError, OSError) as exc:
            raise ExecutionError("EUREKA_SHARD_DOWN", f"写通道不可达（不得静默降级）: {exc}",
                                 details={"path": path}) from exc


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
