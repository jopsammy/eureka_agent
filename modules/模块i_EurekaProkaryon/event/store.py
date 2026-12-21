"""event.store · A0-HOT 真相热面写/读实现（append-only，单写者）。

唯一依据：``contracts/truth_hot_contract@0.md`` / ``@0.json``

    §二 事件信封（字段即列名，禁止改名）
    §三 DDL（event / event_sequence + 唯一索引 + 终态恰好一次）
    §四 append 协议（逐步可机判）
    §五 去重与拒绝语义
    §六 写入通道（gateway 内部）
    §七 终态事实 session.terminal
    §八 append-only 与「无硬删」
    §十 契约测试 T-HOT-1..T-HOT-10

硬约束（与本包写面纪律一致）：

* **append-only**：本模块**不提供** ``remove()/delete()/purge()/update()/drop()`` 任何入口；
  对 ``event`` 表只有 ``INSERT`` / ``SELECT``。维护动作仅限文件级冷备份与 ``VACUUM``。
* **单写者**：进程内唯一 ``sqlite3`` 写连接 + ``threading.RLock`` 串行化；
  **不声称**支持多进程并发写（AEP 分片经 gateway 写入通道，§一 / §六）。
* **冲突显式失败**：fencing 过期 / 去重冲突 / 终态二次 / seq 不连续
  一律抛 :class:`EventStoreError`（带契约错误码），**不得静默 return**。
"""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import re
import sqlite3
import threading
import time
import uuid
from typing import Any, Iterable, Mapping, Optional

from . import purge as _purge_module
from .outbox import (
    OUTBOX_DDL,
    OUTBOX_STATUSES,
    insert_outbox_row,
    row_to_outbox,
)
from .rewind import RewindTargetError, rewind_events

__all__ = [
    "EventStore",
    "EventStoreError",
    "FORBIDDEN_API_NAMES",
    "ERROR_CODES",
    "TERMINAL_TYPE",
    "new_event_id",
]

# ---------------------------------------------------------------------------
# 契约常量
# ---------------------------------------------------------------------------

TERMINAL_TYPE = "session.terminal"
TERMINAL_REASONS = ("interrupted", "completed", "failed")
#: 关闭态（最新事件 = terminal）下唯一允许的 append：新 run 的 prompt-opener（R15 W1-E7）。
RUN_OPENER_TYPE = "message.user"
#: 旧库（session 级终态唯一索引）→ run 级载体的迁移标记（见 _migrate_terminal_scope_locked）。
_LEGACY_TERMINAL_INDEX = "event_session_terminal_once"

ERROR_CODES = (
    "EUREKA_BAD_REQUEST",
    "EUREKA_FENCING_STALE",
    "EUREKA_EVENT_ID_CONFLICT",
    "EUREKA_SESSION_TERMINAL",
    "EUREKA_SEQ_GAP",
    "EUREKA_LEASE_HELD",
    "EUREKA_NOT_READY",
    "EUREKA_WRITE_TOKEN_INVALID",
)

#: 本类**不得**出现的公开 API 名（append-only / 无硬删，§八）
FORBIDDEN_API_NAMES = ("remove", "delete", "purge", "update", "drop", "truncate", "erase")

EVENT_ID_RE = re.compile(r"^evt_[a-z0-9]{20,32}$")
AGGREGATE_ID_RE = re.compile(r"^ses_[a-z0-9]{20,32}$")
TYPE_RE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z0-9_]+)+$")
#: 终态 error_code 合法形态（与 public/schema/terminal/terminal_event.schema.json 1.1.0 同源）：
#: `TX_*` 目录码 或 核侧 `model_*` 命名空间。failed 终态必须命中其一（见 _terminal_cause / terminal()）。
TERMINAL_ERROR_CODE_RE = re.compile(r"^(TX_[A-Z_]+|model_[a-z0-9_]+)$")

#: 信封字段（§二，字段即列名）
ENVELOPE_FIELDS = (
    "event_id",
    "aggregate_id",
    "seq",
    "type",
    "data",
    "durable",
    "causation_id",
    "correlation_id",
    "fencing_token",
    "schema_version",
    "appended_at_ms",
)
_ALLOWED_KEYS = frozenset(ENVELOPE_FIELDS)

_REQUIRED_FIELDS = ("event_id", "aggregate_id", "type", "data", "fencing_token")

#: 去重载荷比较字段（§四 step 5 / §五）
_DEDUPE_FIELDS = (
    "aggregate_id",
    "type",
    "data",
    "durable",
    "fencing_token",
    "schema_version",
)

_DDL_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ddl.sql")
_REQUIRED_TABLE = "event"
#: FULL-BUILD 组 B：事务性 outbox 与热面同库同事务；缺表 = 未就绪（启动守卫）。
_REQUIRED_OUTBOX_TABLE = "outbox"
_REQUIRED_INDEXES = ("event_aggregate_seq_uidx", "event_run_terminal_once")

#: 查询端点输入上限（G4）：types 数量 / 单 type 长度；超限 400（有界验证，不构造超大 SQL）。
MAX_QUERY_TYPES = 128
MAX_QUERY_TYPE_LEN = 128


# ---------------------------------------------------------------------------
# 错误
# ---------------------------------------------------------------------------


class EventStoreError(Exception):
    """契约错误（错误码闭集见 :data:`ERROR_CODES`）。

    ``code`` 与 ``contracts/truth_hot_contract@0.json`` ``append_protocol.rejection_codes``
    及 ``execution_contract@0 §二`` 错误码闭集一致。
    """

    def __init__(self, code: str, message: str, details: Optional[Mapping[str, Any]] = None):
        if code not in ERROR_CODES:
            raise ValueError(f"unknown error code: {code}")
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.details: dict[str, Any] = dict(details or {})

    def as_dict(self) -> dict[str, Any]:
        return {"code": self.code, "message": self.message, "details": dict(self.details)}


def _bad(message: str, details: Optional[Mapping[str, Any]] = None) -> "EventStoreError":
    return EventStoreError("EUREKA_BAD_REQUEST", message, details)


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _normalize_types(types: Any, *, allow_empty: bool) -> list[str]:
    """去重并校验事件类型列表（保持首次出现顺序）。"""
    if types is None:
        raw: list[Any] = []
    elif isinstance(types, str):
        raw = [types]
    else:
        try:
            raw = list(types)
        except TypeError:
            raise _bad("types must be an iterable of strings", {"types": types}) from None
    result: list[str] = []
    seen: set[str] = set()
    for item in raw:
        if not isinstance(item, str) or not item:
            raise _bad("types must contain non-empty strings", {"type": item})
        if len(item) > MAX_QUERY_TYPE_LEN:
            raise _bad("type length exceeds limit", {"limit": MAX_QUERY_TYPE_LEN,
                                                     "length": len(item)})
        if item not in seen:
            seen.add(item)
            result.append(item)
    if not result and not allow_empty:
        raise _bad("types must be non-empty", {"types": raw})
    if len(result) > MAX_QUERY_TYPES:
        raise _bad("too many types", {"limit": MAX_QUERY_TYPES, "count": len(result)})
    return result


def _canonical_json(value: Any) -> str:
    """规范化 JSON（键序固定 + 无多余空白）——重放逐字节一致的前提。"""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _iso_ms(ms: int) -> str:
    """epoch ms -> RFC3339 UTC（毫秒精度，`...Z`）——对齐 `public/schema/terminal` 时间正则。"""
    stamp = datetime.datetime.fromtimestamp(int(ms) / 1000.0, datetime.timezone.utc)
    return stamp.strftime("%Y-%m-%dT%H:%M:%S.") + f"{int(ms) % 1000:03d}Z"


def _assert_terminal_error_code_contract(reason: Any, error_code: Any) -> None:
    """终态 error_code 契约（唯一强制点；`terminal()` 与 `append()` 共用）。

    - ``reason=failed`` ⇒ error_code 必须为非空字符串且命中 ``TERMINAL_ERROR_CODE_RE``
      （``TX_*`` 或 ``model_*``）；缺码 / 非法形态一律 fail-closed 拒绝写入。
    - 非 ``failed`` ⇒ error_code 必须为 null（双向钉死，防非 failed 带错码）。

    抽出为模块级 helper，使 ``EventStore.terminal()`` 与直接 ``append(session.terminal)``
    共用同一真相源约束——任何写者都不得绕过本闸门产出 failed+null / 非法码。
    """
    if reason == "failed":
        if not (isinstance(error_code, str) and error_code):
            raise _bad(
                "reason=failed 必须携带非空 error_code",
                {"reason": reason, "error_code": error_code},
            )
        if not TERMINAL_ERROR_CODE_RE.match(error_code):
            raise _bad(
                "reason=failed 的 error_code 必须形如 TX_* 或 model_*",
                {"reason": reason, "error_code": error_code},
            )
    elif error_code is not None:
        raise _bad(
            "非 failed 终态不得携带 error_code",
            {"reason": reason, "error_code": error_code},
        )


def _assert_terminal_resumable_contract(reason: Any, resumable: Any) -> None:
    """终态 ``resumable`` 契约（模块17 四轴；``terminal()`` 与 ``append()`` 共用）。

    - 必须为 bool 或 null；
    - **只允许出现在 ``reason=interrupted``** 的终态（completed/failed 不得携带）；
    - legacy 兼容：``resumable=None`` 允许（不落键；读模型投影为 NULL=不可判定）；
      canonical 新事件由写者显式发射 bool。
    """
    if resumable is None:
        return
    if not isinstance(resumable, bool):
        raise _bad("resumable 必须是 bool/null", {"resumable": resumable})
    if reason != "interrupted":
        raise _bad(
            "resumable 只允许出现在 interrupted 终态",
            {"reason": reason, "resumable": resumable},
        )


def _assert_session_status_contract(data: Mapping[str, Any]) -> None:
    """``session.status`` 写前契约（event_envelope 1.4.0 ``session_status_data``）。

    canonical status = busy|idle；``running`` 仅只读别名，写者不得发射；liveness 仅
    busy 可用，suspend_kind 当且仅当 liveness=suspended。
    """
    status = data.get("status")
    if status == "running":
        raise _bad(
            "session.status.status=running 是只读别名，写者不得发射（仅 busy|idle）",
            {"status": status},
        )
    if status not in ("busy", "idle"):
        raise _bad("session.status.status 必须是 busy|idle", {"status": status})
    liveness = data.get("liveness")
    if liveness is not None and liveness not in ("active", "suspended", "stalled"):
        raise _bad(
            "session.status.liveness 必须是 active|suspended|stalled|null",
            {"liveness": liveness},
        )
    suspend_kind = data.get("suspend_kind")
    if suspend_kind is not None and suspend_kind not in ("task", "question", "io", "phase"):
        raise _bad(
            "session.status.suspend_kind 必须是 task|question|io|phase|null",
            {"suspend_kind": suspend_kind},
        )
    if status == "idle" and (liveness is not None or suspend_kind is not None):
        raise _bad(
            "session.status status=idle 不得携带 liveness/suspend_kind",
            {"status": status, "liveness": liveness, "suspend_kind": suspend_kind},
        )
    if liveness == "suspended" and suspend_kind is None:
        raise _bad(
            "session.status liveness=suspended 必须携带 suspend_kind",
            {"status": status},
        )
    if suspend_kind is not None and liveness != "suspended":
        raise _bad(
            "session.status suspend_kind 非空 ⇒ liveness 必须为 suspended",
            {"liveness": liveness, "suspend_kind": suspend_kind},
        )


def _assert_terminal_optional_fields(data: Mapping[str, Any]) -> None:
    """``session_terminal_data`` optional 字段形态（1.4.0）：非 bool 整数 ≥0。"""
    for key in ("run_id", "terminal_seq", "run_opener_seq"):
        if key not in data:
            continue
        value = data.get(key)
        if value is None:
            continue
        if not _is_int(value) or value < 0:
            raise _bad(
                f"session.terminal.{key} 必须是非负整数",
                {key: value},
            )


def _terminal_cause(reason: Any, interrupt_id: Any, error_code: Any) -> str:
    """从真实终止上下文推导 cause（非空字符串；不伪造新语义）。

    注：``reason="failed"`` 的 ``error_code`` 由 :func:`_assert_terminal_error_code_contract`
    （经 ``terminal()`` / ``append()``）前置强制非空且合法，故本函数对 failed 缺码**不可达**；
    若仍被调用到缺码 failed，直接 fail-closed（**不再用 ``run_failed`` 兜底掩盖缺码**）。
    """
    if reason == "failed":
        if isinstance(error_code, str) and TERMINAL_ERROR_CODE_RE.match(error_code):
            return error_code
        raise ValueError(
            "terminal cause: reason=failed 缺合法 error_code（契约违例，拒绝以 run_failed 掩盖）"
        )
    if reason == "interrupted":
        return "user_interrupt" if interrupt_id else "interrupt"
    return "run_completed"


def _scope_digest_for(session_id: str) -> str:
    """节点范围 digest = sha256(canonical([session_id]))（与适配层 compat 投影同源口径）。"""
    body = _canonical_json([session_id]).encode("utf-8")
    return "sha256:" + hashlib.sha256(body).hexdigest()


def _enrich_terminal_v2(
    conn: sqlite3.Connection, env: Mapping[str, Any], data: dict[str, Any], appended_at_ms: int
) -> None:
    """F701-a Fork-D=A：为 `session.terminal` 事件补全 V2 生命周期字段（值全部来自真实事实）。

    非伪造纪律：
    - id 类（transaction/terminal/idempotency/lease）= 本次真实终止生成的稳定标识；
    - 时间四相 = 本次 durable 终止写入是单个同步事务，全部落在真实 append 时刻
      （accepted <= terminal <= committed <= confirmed 的等号合法）；
    - scope = 单节点终止（scope_kind=node / cascade=none / independent）；
    - shard = 当前真实 active lease 的 shard（无 lease 行则 null，不猜）；
    - 调用方已提供的真值一律保留（只填缺失键）。
    """
    session_id = env["aggregate_id"]
    iso = _iso_ms(appended_at_ms)
    lease_row = conn.execute(
        "SELECT shard_id FROM aep_lease WHERE session_id = ?", (session_id,)
    ).fetchone()
    if not data.get("transaction_id"):
        data["transaction_id"] = "txn_" + uuid.uuid4().hex
    if not data.get("terminal_id"):
        data["terminal_id"] = "term_" + uuid.uuid4().hex
    if not data.get("idempotency_key"):
        data["idempotency_key"] = "idem_" + uuid.uuid4().hex
    if not data.get("cause"):
        data["cause"] = _terminal_cause(
            data.get("reason"), data.get("interrupt_id"), data.get("error_code")
        )
    if not isinstance(data.get("forced"), bool):
        data["forced"] = data.get("reason") == "interrupted"
    if data.get("scope_kind") is None:
        data["scope_kind"] = "node"
    if data.get("scope_digest") is None:
        data["scope_digest"] = _scope_digest_for(session_id)
    if data.get("cascade_policy") is None:
        data["cascade_policy"] = "none"
    if data.get("cascade_ordering") is None:
        data["cascade_ordering"] = "independent"
    # 同步 durable 终止：accepted_at 取网关受理真实时刻（若已提供且 <= append），其余三相取真实 append 时刻。
    accepted = data.get("accepted_at")
    if not (isinstance(accepted, str) and accepted and accepted <= iso):
        accepted = iso
    data["accepted_at"] = accepted
    data["terminal_at"] = iso
    data["committed_at"] = iso
    data["confirmed_at"] = iso
    if not data.get("lease_id"):
        data["lease_id"] = f"lease_{session_id}_{int(env['fencing_token'])}"
    if data.get("executor_shard_id") is None and lease_row is not None:
        data["executor_shard_id"] = lease_row["shard_id"]
    data.setdefault("payload", None)


def _row_to_envelope(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "event_id": row["event_id"],
        "aggregate_id": row["aggregate_id"],
        "seq": row["seq"],
        "type": row["type"],
        "data": json.loads(row["data"]),
        "durable": bool(row["durable"]),
        "causation_id": row["causation_id"],
        "correlation_id": row["correlation_id"],
        "fencing_token": row["fencing_token"],
        "schema_version": row["schema_version"],
        "appended_at_ms": row["appended_at_ms"],
    }


def _validate_envelope(event: Mapping[str, Any]) -> dict[str, Any]:
    """§二 信封校验 + §四 step 1。任何越界 → EUREKA_BAD_REQUEST（不落账）。"""
    if not isinstance(event, Mapping):
        raise _bad("event must be a mapping")

    unknown = set(event) - _ALLOWED_KEYS
    if unknown:
        raise _bad("unknown envelope field(s)", {"fields": sorted(unknown)})

    missing = [name for name in _REQUIRED_FIELDS if name not in event]
    if missing:
        raise _bad("missing required envelope field(s)", {"fields": missing})

    event_id = event["event_id"]
    if not isinstance(event_id, str) or not EVENT_ID_RE.match(event_id):
        raise _bad("event_id must match ^evt_[a-z0-9]{20,32}$", {"event_id": event_id})

    aggregate_id = event["aggregate_id"]
    if not isinstance(aggregate_id, str) or not AGGREGATE_ID_RE.match(aggregate_id):
        raise _bad(
            "aggregate_id must match ^ses_[a-z0-9]{20,32}$ (A0 aggregate = session_id)",
            {"aggregate_id": aggregate_id},
        )

    event_type = event["type"]
    if not isinstance(event_type, str) or not TYPE_RE.match(event_type):
        raise _bad("type must be dotted lowercase (e.g. session.terminal)", {"type": event_type})

    data = event["data"]
    if not isinstance(data, dict):
        raise _bad("data must be a JSON object", {"data_type": type(data).__name__})

    fencing_token = event["fencing_token"]
    if not _is_int(fencing_token) or fencing_token < 1:
        raise _bad("fencing_token must be an integer >= 1", {"fencing_token": fencing_token})

    durable = event.get("durable", True)
    if durable is not True:
        raise _bad(
            "durable must be true: only durable events are persisted "
            "(volatile SSE frames are never written to the ledger)",
            {"durable": durable},
        )

    schema_version = event.get("schema_version", 1)
    if not _is_int(schema_version) or schema_version < 1:
        raise _bad("schema_version must be an integer >= 1", {"schema_version": schema_version})

    seq = event.get("seq")
    if seq is not None and (not _is_int(seq) or seq < 0):
        raise _bad("seq must be an integer >= 0 when supplied", {"seq": seq})

    appended_at_ms = event.get("appended_at_ms")
    if appended_at_ms is not None and (not _is_int(appended_at_ms) or appended_at_ms < 0):
        raise _bad(
            "appended_at_ms must be an integer epoch-ms >= 0 when supplied",
            {"appended_at_ms": appended_at_ms},
        )

    causation_id = event.get("causation_id")
    if causation_id is not None:
        if not isinstance(causation_id, str) or not EVENT_ID_RE.match(causation_id):
            raise _bad(
                "causation_id must be null or an existing event_id",
                {"causation_id": causation_id},
            )
        if causation_id == event_id:
            raise _bad("causation_id must not point to itself", {"causation_id": causation_id})

    correlation_id = event.get("correlation_id")
    if correlation_id is not None:
        if not isinstance(correlation_id, str) or not correlation_id:
            raise _bad(
                "correlation_id must be null or a non-empty string",
                {"correlation_id": correlation_id},
            )

    return {
        "event_id": event_id,
        "aggregate_id": aggregate_id,
        "seq": seq,
        "type": event_type,
        "data": data,
        "durable": True,
        "causation_id": causation_id,
        "correlation_id": correlation_id,
        "fencing_token": fencing_token,
        "schema_version": schema_version,
        "appended_at_ms": appended_at_ms,
    }


# ---------------------------------------------------------------------------
# EventStore
# ---------------------------------------------------------------------------


class EventStore:
    """真相热面 append-only 账本（单写者）。

    参数
    ----
    db_path
        SQLite 文件路径；``":memory:"`` 亦可（测试用，无持久化）。
    init_schema
        ``True``（默认）= 启动时执行 ``ddl.sql``（全部 ``CREATE ... IF NOT EXISTS``）；
        ``False`` = 只做启动守卫（§八：缺表 / 缺唯一索引 → ``EUREKA_NOT_READY``）。
    ensure_lease_table
        ``True``（默认）= 若 ``aep_lease`` 不存在则建同文镜像（见 ``ddl.sql`` 的
        SHARED-DB MIRROR 注记）；``False`` = 由 aep/ 负责建表，缺失时 append 一律
        ``EUREKA_FENCING_STALE``（无 lease 行）。
    busy_timeout_ms / journal_mode
        §一：WAL + ``busy_timeout=5000``。
    """

    def __init__(
        self,
        db_path: str,
        *,
        init_schema: bool = True,
        ensure_lease_table: bool = True,
        busy_timeout_ms: int = 5000,
        journal_mode: str = "WAL",
    ) -> None:
        self.db_path = db_path
        self._lock = threading.RLock()
        self._closed = False

        self._conn = sqlite3.connect(
            db_path,
            timeout=busy_timeout_ms / 1000.0,
            check_same_thread=False,
            isolation_level=None,  # 显式事务控制（BEGIN IMMEDIATE）
        )
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(f"PRAGMA busy_timeout = {int(busy_timeout_ms)}")
        self._conn.execute("PRAGMA foreign_keys = ON")
        try:
            self._conn.execute(f"PRAGMA journal_mode = {journal_mode}")
        except sqlite3.DatabaseError:
            pass  # :memory: 或只读挂载时 WAL 不可用；不影响单写者语义

        if init_schema:
            with self._lock:
                # 既有 event / event_sequence / aep_lease 段（ddl.sql）+ 追加 outbox 段
                # （单一来源 = event/outbox.py::OUTBOX_DDL，避免双份 DDL 漂移）。
                self._conn.executescript(
                    _read_ddl(include_lease_table=ensure_lease_table) + "\n" + OUTBOX_DDL
                )
                self._migrate_terminal_scope_locked()

        self._assert_ready()
        # D2（L-FixP）：append-only 单点计数缓存。启动时 seed 一次真实行数，之后由
        # ``append`` 在**新行成功提交后**维护；``/healthz`` 不再每探针全表 COUNT（O(N)）。
        # append-only（生产对 event 仅 INSERT，见 H13）保证单写者下不漂移。
        with self._lock:
            row = self._conn.execute("SELECT COUNT(*) AS n FROM event").fetchone()
            self._event_count = int(row["n"])
            row = self._conn.execute(
                "SELECT COUNT(*) AS n FROM event WHERE type = ?", (TERMINAL_TYPE,)
            ).fetchone()
            self._terminal_count = int(row["n"])

    # -- 生命周期 ----------------------------------------------------------

    def close(self) -> None:
        with self._lock:
            if not self._closed:
                self._conn.close()
                self._closed = True

    def __enter__(self) -> "EventStore":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def _same_writer(self) -> tuple[sqlite3.Connection, threading.RLock]:
        """同库 lease 通道共用本实例的**唯一写连接 + 锁**（``event/**`` 内部）。

        **连接归属（本轮冻结）**：gateway 进程持有唯一 ``sqlite3`` 写连接（本类）；
        :class:`event.lease.LeaseStore` 不另开连接，经本方法借用同一连接与同一把
        ``RLock``，因此 ``event`` / ``event_sequence`` / ``aep_lease`` 三表的所有写
        都排在同一条串行化路径上。**不是公开写 API**，不外泄到 ``event/**`` 之外。
        """
        return self._conn, self._lock

    # -- 启动守卫（T-HOT-10） ---------------------------------------------

    def _migrate_terminal_scope_locked(self) -> None:
        """旧库一次性迁移：session 级终态唯一索引 → run 级载体（R15 W1-E7）。

        - 只动**索引**，不动任何 ``event`` 数据行（append-only 语义不变）；
        - 新库（ddl.sql 已不再创建旧索引）为 no-op；
        - 迁移失败即上抛（启动失败），不得带着 session 级封口继续服务。
        """
        row = self._conn.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'index' AND name = ?",
            (_LEGACY_TERMINAL_INDEX,),
        ).fetchone()
        if row is None:
            return
        # 旧定义必然引用 event 表；若已被人工改成 run 级同名索引则保留（不误删）。
        definition = str(row["sql"] or "")
        if "event_run_terminal" in definition:
            return
        self._conn.execute(f"DROP INDEX IF EXISTS {_LEGACY_TERMINAL_INDEX}")

    def _assert_ready(self) -> None:
        with self._lock:
            names = {
                row["name"]
                for row in self._conn.execute(
                    "SELECT name FROM sqlite_master WHERE type IN ('table','index')"
                )
            }
        missing_tables = [
            name for name in (_REQUIRED_TABLE, _REQUIRED_OUTBOX_TABLE) if name not in names
        ]
        if missing_tables:
            raise EventStoreError(
                "EUREKA_NOT_READY",
                "required table(s) missing; refusing to start",
                {"db_path": self.db_path, "missing": missing_tables},
            )
        missing_idx = [name for name in _REQUIRED_INDEXES if name not in names]
        if missing_idx:
            raise EventStoreError(
                "EUREKA_NOT_READY",
                "required unique index(es) missing; refusing to start (append-only / terminal-once unenforced)",
                {"db_path": self.db_path, "missing": missing_idx},
            )

    # -- 写：append（§四） -------------------------------------------------

    def append(self, event: Mapping[str, Any]) -> dict[str, Any]:
        """按 §四 协议追加一条 durable 事件。

        返回信封（11 字段）+ ``deduped``：``False`` = 本次新落账；``True`` = 同 id 同载荷
        幂等重放（不增行、不改 ``seq``）。

        异常（错误码见 :data:`ERROR_CODES`）：

        * ``EUREKA_BAD_REQUEST`` — 信封非法 / ``causation_id`` 指向不存在事件
        * ``EUREKA_FENCING_STALE`` — 无 active lease 行或 token 不匹配
        * ``EUREKA_EVENT_ID_CONFLICT`` — 同 ``event_id`` 异载荷
        * ``EUREKA_SESSION_TERMINAL`` — 当前 run 已终态（二次 terminal / 关闭态非 opener 追加）
        * ``EUREKA_SEQ_GAP`` — 显式 ``seq`` 与 per-aggregate 下一序号不符
        """
        env = _validate_envelope(event)

        with self._lock:
            if self._closed:
                raise RuntimeError("EventStore is closed")
            conn = self._conn
            conn.execute("BEGIN IMMEDIATE")
            try:
                # step 3: fencing 门（显式失败，禁止静默）
                self._assert_lease_active(env["aggregate_id"], env["fencing_token"])

                # step 4: latest = per-aggregate 最大 seq（无行 = -1）
                latest = self._latest_seq_locked(env["aggregate_id"])

                # step 5: event_id 去重
                existing_row = conn.execute(
                    "SELECT * FROM event WHERE event_id = ?", (env["event_id"],)
                ).fetchone()
                if existing_row is not None:
                    existing = _row_to_envelope(existing_row)
                    conflicts = self._payload_conflicts(existing, env)
                    if not conflicts:
                        conn.rollback()
                        deduped = dict(existing)
                        deduped["deduped"] = True
                        return deduped
                    conn.rollback()
                    raise EventStoreError(
                        "EUREKA_EVENT_ID_CONFLICT",
                        "event_id already exists with a different payload",
                        {"event_id": env["event_id"], "conflict_fields": conflicts},
                    )

                # step 6: run 级终态门（R15 W1-E7）。
                # 关闭态（最新事件 = 上一条 session.terminal）只允许新 run 的 opener
                # （message.user）；二次 terminal / 迟到 part/tool 仍 409。
                last_terminal_seq = self._last_terminal_seq_locked(env["aggregate_id"])
                if last_terminal_seq is not None and latest == last_terminal_seq \
                        and env["type"] != RUN_OPENER_TYPE:
                    conn.rollback()
                    raise EventStoreError(
                        "EUREKA_SESSION_TERMINAL",
                        "current run is terminal; only a new-run prompt opener is accepted",
                        {"aggregate_id": env["aggregate_id"], "type": env["type"]},
                    )

                # step 7: seq 连续
                new_seq = latest + 1
                if env["seq"] is not None and env["seq"] != new_seq:
                    conn.rollback()
                    raise EventStoreError(
                        "EUREKA_SEQ_GAP",
                        "explicit seq does not match the next per-aggregate seq",
                        {
                            "aggregate_id": env["aggregate_id"],
                            "expected_seq": new_seq,
                            "supplied_seq": env["seq"],
                        },
                    )

                # causation 必须指向已存在事件（不得指向未来 / 自身）
                if env["causation_id"] is not None:
                    cause = conn.execute(
                        "SELECT 1 FROM event WHERE event_id = ?", (env["causation_id"],)
                    ).fetchone()
                    if cause is None:
                        conn.rollback()
                        raise _bad(
                            "causation_id must reference an existing event",
                            {
                                "event_id": env["event_id"],
                                "causation_id": env["causation_id"],
                            },
                        )

                appended_at_ms = self._next_appended_at_locked(
                    env["aggregate_id"], env["appended_at_ms"]
                )
                data = dict(env["data"])
                if env["type"] == "session.status":
                    _assert_session_status_contract(data)
                if env["type"] == TERMINAL_TYPE:
                    # 唯一强制点（与 terminal() 共用 helper）：封堵绕过 terminal() 直写
                    # `append(session.terminal, failed+null/非法码)` 的旁路——failed 必有合法码。
                    _assert_terminal_error_code_contract(data.get("reason"), data.get("error_code"))
                    _assert_terminal_resumable_contract(
                        data.get("reason"), data.get("resumable"))
                    _assert_terminal_optional_fields(data)
                    if data.get("terminal_seq") is None:
                        # 终态事实自引用 seq（§七 data_schema.terminal_seq 冗余便于外部校验）
                        data["terminal_seq"] = new_seq
                    # F701-a Fork-D=A：补全 V2 终止生命周期字段（真实值；仅填缺失键）。
                    _enrich_terminal_v2(conn, env, data, appended_at_ms)

                # step 8: INSERT + UPSERT event_sequence
                conn.execute(
                    "INSERT INTO event (event_id, aggregate_id, seq, type, data, durable,"
                    " causation_id, correlation_id, fencing_token, schema_version, appended_at_ms)"
                    " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        env["event_id"],
                        env["aggregate_id"],
                        new_seq,
                        env["type"],
                        _canonical_json(data),
                        1,
                        env["causation_id"],
                        env["correlation_id"],
                        env["fencing_token"],
                        env["schema_version"],
                        appended_at_ms,
                    ),
                )
                conn.execute(
                    "INSERT INTO event_sequence (aggregate_id, seq, fencing_token,"
                    " schema_version, updated_at_ms) VALUES (?,?,?,?,?)"
                    " ON CONFLICT(aggregate_id) DO UPDATE SET"
                    "   seq = excluded.seq,"
                    "   fencing_token = excluded.fencing_token,"
                    "   schema_version = excluded.schema_version,"
                    "   updated_at_ms = excluded.updated_at_ms",
                    (
                        env["aggregate_id"],
                        new_seq,
                        env["fencing_token"],
                        env["schema_version"],
                        appended_at_ms,
                    ),
                )
                # step 8b: 事务性 outbox（同一 BEGIN IMMEDIATE 事务；写失败 → 整笔回滚）
                insert_outbox_row(
                    conn,
                    {
                        "event_id": env["event_id"],
                        "aggregate_id": env["aggregate_id"],
                        "seq": new_seq,
                        "type": env["type"],
                        "data": data,
                        "durable": True,
                        "causation_id": env["causation_id"],
                        "correlation_id": env["correlation_id"],
                        "fencing_token": env["fencing_token"],
                        "schema_version": env["schema_version"],
                        "appended_at_ms": appended_at_ms,
                    },
                )
                # step 8c: 终态恰好一次（**按 run**）。run 键 = 上一条 terminal 的 seq
                # （run 1 = 0）；PK 冲突 = 本 run 已有 terminal → 整笔回滚。
                if env["type"] == TERMINAL_TYPE:
                    run_start_seq = last_terminal_seq if last_terminal_seq is not None else 0
                    try:
                        conn.execute(
                            "INSERT INTO event_run_terminal (aggregate_id, run_start_seq,"
                            " terminal_seq, terminal_event_id) VALUES (?,?,?,?)",
                            (env["aggregate_id"], int(run_start_seq), int(new_seq),
                             env["event_id"]),
                        )
                    except sqlite3.IntegrityError:
                        conn.rollback()
                        raise EventStoreError(
                            "EUREKA_SESSION_TERMINAL",
                            "run already has a session.terminal (exactly-once per run)",
                            {"aggregate_id": env["aggregate_id"],
                             "run_start_seq": int(run_start_seq), "seq": int(new_seq)},
                        ) from None
                # step 9: COMMIT（step 10 的 SSE 通知不属本包，见 README「下游」）
                conn.commit()
            except BaseException:
                if conn.in_transaction:
                    conn.rollback()
                raise

            # D2（L-FixP）：仅在**新行成功提交后**维护缓存（dedupe 早退不增）。
            self._event_count += 1
            if env["type"] == TERMINAL_TYPE:
                self._terminal_count += 1

            return {
                "event_id": env["event_id"],
                "aggregate_id": env["aggregate_id"],
                "seq": new_seq,
                "type": env["type"],
                "data": data,
                "durable": True,
                "causation_id": env["causation_id"],
                "correlation_id": env["correlation_id"],
                "fencing_token": env["fencing_token"],
                "schema_version": env["schema_version"],
                "appended_at_ms": appended_at_ms,
                "deduped": False,
            }

    # -- 写：终态事实（§七） ----------------------------------------------

    def terminal(
        self,
        aggregate_id: str,
        *,
        reason: str,
        fencing_token: int,
        interrupt_id: Optional[str] = None,
        final_message_id: Optional[str] = None,
        failed_shard_id: Optional[str] = None,
        error_code: Optional[str] = None,
        error_details: Optional[Mapping[str, Any]] = None,
        causation_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
        event_id: Optional[str] = None,
        appended_at_ms: Optional[int] = None,
        terminal_id: Optional[str] = None,
        accepted_at_ms: Optional[int] = None,
        resumable: Optional[bool] = None,
        run_opener_seq: Optional[int] = None,
    ) -> dict[str, Any]:
        """写入**当前 run 唯一** ``session.terminal``（每 run 恰好一次；R15 W1-E7）。

        与 §七 一致：``data`` =
        ``{session_id, reason, terminal_seq, fencing_token, interrupt_id,
        final_message_id, failed_shard_id}``；模块17 add-only：``interrupted`` 可带
        ``resumable: bool``（仅该 reason；completed/failed 不得携带）。

        第二次同 run terminal → ``EUREKA_SESSION_TERMINAL``（``event_run_terminal`` 主键兜底）；
        新 run（其前已有 ``message.user`` opener）的 terminal 允许落账，历史 terminal 行不改写。
        """
        if reason not in TERMINAL_REASONS:
            raise _bad("invalid terminal reason", {"reason": reason, "allowed": list(TERMINAL_REASONS)})
        if error_code is not None and not isinstance(error_code, str):
            raise _bad("error_code must be null or a string", {"error_code": error_code})
        # failed 终态必须携带非空且合法形态的 error_code（单一强制点，与 append() 共用同一 helper；
        # 不再产出 null error_code 的 failed 终态，也不让 _terminal_cause 的 run_failed 兜底掩盖缺码）。
        _assert_terminal_error_code_contract(reason, error_code)
        # 模块17 四轴：resumable 仅 interrupted 终态可携带（add-only；None = 不落键，legacy 兼容）。
        _assert_terminal_resumable_contract(reason, resumable)
        if run_opener_seq is not None and (
                not _is_int(run_opener_seq) or run_opener_seq < 0):
            raise _bad("run_opener_seq 必须是非负整数",
                       {"run_opener_seq": run_opener_seq})
        if error_details is not None and not isinstance(error_details, Mapping):
            raise _bad("error_details must be null or an object",
                       {"error_details_type": type(error_details).__name__})

        data = {
            "session_id": aggregate_id,
            "reason": reason,
            "terminal_seq": None,
            "terminal_id": terminal_id,
            "fencing_token": fencing_token,
            "interrupt_id": interrupt_id,
            "final_message_id": final_message_id,
            "failed_shard_id": failed_shard_id,
            "error_code": error_code,
            "error_details": dict(error_details) if error_details else None,
        }
        if resumable is not None:
            data["resumable"] = bool(resumable)
        if run_opener_seq is not None:
            data["run_opener_seq"] = int(run_opener_seq)
        if accepted_at_ms is not None:
            # F701-a Fork-D=A：accepted_at = 受理终止请求的真实时刻（由网关入口提供；< append）。
            data["accepted_at"] = _iso_ms(accepted_at_ms)
        return self.append(
            {
                "event_id": event_id or _new_event_id(),
                "aggregate_id": aggregate_id,
                "seq": None,
                "type": TERMINAL_TYPE,
                "data": data,
                "durable": True,
                "causation_id": causation_id,
                "correlation_id": correlation_id,
                "fencing_token": fencing_token,
                "schema_version": 1,
                "appended_at_ms": appended_at_ms,
            }
        )

    # -- 写：受控回滚（人类裁决 2026-12-09；唯一删除入口） -----------------
    def rewind(self, aggregate_id: str, before_seq: int) -> dict[str, Any]:
        """撤回 ``aggregate_id`` 中 ``seq >= before_seq`` 的全部事件及其派生行。

        **单 ``BEGIN IMMEDIATE`` 事务**：删 ``outbox`` / ``event_run_terminal`` /
        ``event``（本类唯一删除路径，实际 SQL 在 :mod:`event.rewind`）/ 回退
        ``event_sequence`` / 收敛 ``rm_*`` 与 ``rm_watermark``。失败整体回滚，不得半删。

        成功返回 ``{removed_events, new_head_seq}``；目标非法 → ``EUREKA_BAD_REQUEST``
        （面向用户的 404 / 409 分类由执行面 ``ExecutionService.rewind`` 完成）。
        """
        with self._lock:
            if self._closed:
                raise RuntimeError("EventStore is closed")
            conn = self._conn
            conn.execute("BEGIN IMMEDIATE")
            try:
                result = rewind_events(conn, aggregate_id, before_seq)
                conn.commit()
            except RewindTargetError as exc:
                if conn.in_transaction:
                    conn.rollback()
                raise _bad(
                    f"invalid rewind target: {exc}",
                    {"aggregate_id": aggregate_id, "before_seq": before_seq},
                ) from None
            except BaseException:
                if conn.in_transaction:
                    conn.rollback()
                raise
            # 受控删除后重算 O(1) 缓存计数（append-only 单点计数在删除后会漂移）。
            row = conn.execute("SELECT COUNT(*) AS n FROM event").fetchone()
            self._event_count = int(row["n"])
            row = conn.execute(
                "SELECT COUNT(*) AS n FROM event WHERE type = ?", (TERMINAL_TYPE,)
            ).fetchone()
            self._terminal_count = int(row["n"])
            return result

    # -- 写：整会话物理硬删（人类裁决 2026-12-14；受控第二删除落点） --------
    def purge_session(self, aggregate_id: str) -> dict[str, Any]:
        """物理抹除 ``aggregate_id`` 的整会话热真相 + 派生读模型行。

        **单 ``BEGIN IMMEDIATE`` 事务**；实际删除 SQL 在 :mod:`event.purge`（本类不写任何
        event 行删除语句）。失败整体回滚（无半删）；提交后按全表重算
        ``_event_count/_terminal_count``，并 ``wal_checkpoint(TRUNCATE)``。

        本方法是整会话物理删除的**受控入口**，不是通用删除能力（与 ``rewind`` 并列的
        另一受控删除路径）。返回 ``{removed_events}``；目标不存在 → ``removed_events=0``。
        """
        with self._lock:
            if self._closed:
                raise RuntimeError("EventStore is closed")
            conn = self._conn
            # secure_delete：物理抹除路径**持锁期间**启用；finally 一律复位 OFF
            # （成功/异常都复位，避免后续 append/rewind 持续承担写放大）。
            conn.execute("PRAGMA secure_delete = ON")
            try:
                conn.execute("BEGIN IMMEDIATE")
                try:
                    result = _purge_module.purge_session(conn, aggregate_id)
                    conn.commit()
                except _purge_module.PurgeTargetError as exc:
                    if conn.in_transaction:
                        conn.rollback()
                    raise _bad(
                        f"invalid purge target: {exc}", {"aggregate_id": aggregate_id}
                    ) from None
                except BaseException:
                    if conn.in_transaction:
                        conn.rollback()
                    raise
                # 受控删除后重算 O(1) 缓存计数（与 rewind 同口径）。
                row = conn.execute("SELECT COUNT(*) AS n FROM event").fetchone()
                self._event_count = int(row["n"])
                row = conn.execute(
                    "SELECT COUNT(*) AS n FROM event WHERE type = ?", (TERMINAL_TYPE,)
                ).fetchone()
                self._terminal_count = int(row["n"])
                try:
                    # 物理抹除后回收 WAL，尽力减少文件系统残留（失败不阻断已提交删除）。
                    conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
                except sqlite3.DatabaseError:
                    pass
                return result
            finally:
                try:
                    conn.execute("PRAGMA secure_delete = OFF")
                except sqlite3.DatabaseError:
                    pass

    # -- 读（只读，不得反向写） -------------------------------------------
    def latest_seq(self, aggregate_id: str) -> int:
        """已见最大 ``seq``；无事件 = ``-1``（§read_api.latest_seq）。"""
        with self._lock:
            return self._latest_seq_locked(aggregate_id)

    def get_event(self, event_id: str) -> Optional[dict[str, Any]]:
        with self._lock:
            row = self._conn.execute("SELECT * FROM event WHERE event_id = ?", (event_id,)).fetchone()
        return _row_to_envelope(row) if row is not None else None

    def list_events(self, aggregate_id: str, since_seq: int = 0) -> list[dict[str, Any]]:
        """按 ``seq`` 升序返回某 aggregate 的事件；``since_seq`` **含**（默认 0 = 全量）。"""
        if not _is_int(since_seq) or since_seq < 0:
            raise _bad("since_seq must be an integer >= 0", {"since_seq": since_seq})
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM event WHERE aggregate_id = ? AND seq >= ? ORDER BY seq ASC",
                (aggregate_id, since_seq),
            ).fetchall()
        return [_row_to_envelope(row) for row in rows]

    def read_aggregate(
        self, aggregate_id: str, after_seq: int = -1, limit: int = 1000
    ) -> list[dict[str, Any]]:
        """§read_api.read_aggregate：``after_seq`` **不含**，``seq`` 升序。"""
        if not _is_int(after_seq) or after_seq < -1:
            raise _bad("after_seq must be an integer >= -1", {"after_seq": after_seq})
        if not _is_int(limit) or limit < 1:
            raise _bad("limit must be an integer >= 1", {"limit": limit})
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM event WHERE aggregate_id = ? AND seq > ?"
                " ORDER BY seq ASC LIMIT ?",
                (aggregate_id, after_seq, limit),
            ).fetchall()
        return [_row_to_envelope(row) for row in rows]

    def latest_by_types(self, aggregate_id: str, types: Iterable[str]) -> list[dict[str, Any]]:
        """每个 type 取该 aggregate 下 seq 最大的 1 条（走 type 索引），按 seq 升序合并。"""
        type_list = _normalize_types(types, allow_empty=True)
        if not type_list:
            return []
        with self._lock:
            rows = []
            for event_type in type_list:
                row = self._conn.execute(
                    "SELECT * FROM event WHERE aggregate_id = ? AND type = ?"
                    " ORDER BY seq DESC LIMIT 1",
                    (aggregate_id, event_type),
                ).fetchone()
                if row is not None:
                    rows.append(row)
        events = [_row_to_envelope(row) for row in rows]
        events.sort(key=lambda item: int(item["seq"]))
        return events

    def head(self, aggregate_id: str) -> Optional[dict[str, Any]]:
        """该 aggregate 的 seq 最大一条事件；无事件 = ``None``。"""
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM event WHERE aggregate_id = ? ORDER BY seq DESC LIMIT 1",
                (aggregate_id,),
            ).fetchone()
        return _row_to_envelope(row) if row is not None else None

    def read_types(
        self,
        aggregate_id: str,
        types: Iterable[str],
        after_seq: int = -1,
        limit: int = 200,
    ) -> list[dict[str, Any]]:
        """按 type 集合读取 ``seq > after_seq`` 的事件（``seq`` 升序，最多 ``limit`` 条）。"""
        type_list = _normalize_types(types, allow_empty=False)
        if not _is_int(after_seq) or after_seq < -1:
            raise _bad("after_seq must be an integer >= -1", {"after_seq": after_seq})
        if not _is_int(limit) or limit < 1 or limit > 5000:
            raise _bad("limit must be an integer in 1..5000", {"limit": limit})
        placeholders = ",".join("?" for _ in type_list)
        sql = (
            "SELECT * FROM event WHERE aggregate_id = ?"
            f" AND type IN ({placeholders}) AND seq > ?"
            " ORDER BY seq ASC LIMIT ?"
        )
        params: list[Any] = [aggregate_id, *type_list, after_seq, limit]
        with self._lock:
            rows = self._conn.execute(sql, params).fetchall()
        return [_row_to_envelope(row) for row in rows]

    def list_all(self, limit: int = 1000) -> list[dict[str, Any]]:
        """跨 aggregate 近似全局序：``appended_at_ms`` asc, ``event_id`` asc。"""
        if not _is_int(limit) or limit < 1:
            raise _bad("limit must be an integer >= 1", {"limit": limit})
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM event ORDER BY appended_at_ms ASC, event_id ASC LIMIT ?",
                (limit,),
            ).fetchall()
        return [_row_to_envelope(row) for row in rows]

    def read_since(
        self,
        after_event_id: Optional[str] = None,
        after_seq: int = -1,
        limit: int = 1000,
    ) -> list[dict[str, Any]]:
        """§read_api.read_since：``appended_at_ms`` asc, ``event_id`` asc（按 event_id 去重）。"""
        if not _is_int(limit) or limit < 1:
            raise _bad("limit must be an integer >= 1", {"limit": limit})
        with self._lock:
            if after_event_id is not None:
                anchor = self._conn.execute(
                    "SELECT appended_at_ms, event_id FROM event WHERE event_id = ?",
                    (after_event_id,),
                ).fetchone()
                if anchor is None:
                    raise _bad(
                        "after_event_id does not exist",
                        {"after_event_id": after_event_id},
                    )
                rows = self._conn.execute(
                    "SELECT * FROM event WHERE appended_at_ms > ?"
                    " OR (appended_at_ms = ? AND event_id > ?)"
                    " ORDER BY appended_at_ms ASC, event_id ASC LIMIT ?",
                    (anchor["appended_at_ms"], anchor["appended_at_ms"], anchor["event_id"], limit),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT * FROM event WHERE appended_at_ms >= 0"
                    " ORDER BY appended_at_ms ASC, event_id ASC LIMIT ?",
                    (limit,),
                ).fetchall()
        seen: set[str] = set()
        result: list[dict[str, Any]] = []
        for row in rows:
            if row["event_id"] in seen:
                continue
            seen.add(row["event_id"])
            result.append(_row_to_envelope(row))
        if after_seq > -1:
            result = [item for item in result if item["seq"] > after_seq]
        return result

    def replay(self, aggregate_id: str) -> list[dict[str, Any]]:
        """确定性重放：``(aggregate_id, seq)`` 升序全量（§五 replay / T-HOT-9）。"""
        return self.list_events(aggregate_id, 0)

    def replay_bytes(self, aggregate_id: str) -> bytes:
        """重放的规范化字节形式——同一事件集两次调用必须逐字节一致。"""
        return self.serialize(self.replay(aggregate_id))

    @staticmethod
    def serialize(events: Iterable[Mapping[str, Any]]) -> bytes:
        return _canonical_json([dict(item) for item in events]).encode("utf-8")

    # -- 查询辅助 ----------------------------------------------------------

    def terminal_event(self, aggregate_id: str) -> Optional[dict[str, Any]]:
        with self._lock:
            row = self._terminal_row_locked(aggregate_id)
        return _row_to_envelope(row) if row is not None else None

    def is_terminal(self, aggregate_id: str) -> bool:
        """当前 run 是否已关闭（最新事件 = 最后一条 ``session.terminal``）。

        run 级语义（R15 W1-E7）：新 run 打开后返回 ``False``；历史 terminal 行仍保留。
        """
        with self._lock:
            last_terminal = self._last_terminal_seq_locked(aggregate_id)
            if last_terminal is None:
                return False
            return self._latest_seq_locked(aggregate_id) == last_terminal

    def count_events(self, aggregate_id: Optional[str] = None, type: Optional[str] = None) -> int:
        sql = "SELECT COUNT(*) AS n FROM event WHERE 1 = 1"
        params: list[Any] = []
        if aggregate_id is not None:
            sql += " AND aggregate_id = ?"
            params.append(aggregate_id)
        if type is not None:
            sql += " AND type = ?"
            params.append(type)
        with self._lock:
            return int(self._conn.execute(sql, params).fetchone()["n"])

    def count_events_cached(self) -> int:
        """O(1) 缓存计数（D2）：与 :meth:`count_events` 无参口径一致。

        启动 seed 一次 + ``append`` 新行 +1；append-only 单写者下与真实行数一致。
        外部直写 event 表（正常路径不存在）会使其滞后，权威值仍用 :meth:`count_events`。
        """
        with self._lock:
            return int(self._event_count)

    def count_terminals_cached(self) -> int:
        """O(1) 缓存终态计数（D2）：等价 ``count_events(type=TERMINAL_TYPE)``。"""
        with self._lock:
            return int(self._terminal_count)

    # -- 事务性 outbox 读取面（FULL-BUILD 组 B；只读，不提供删除/改写入口） --
    #
    # 写入口只有 ``append`` / ``terminal`` 内部那一次 INSERT（同事务）；
    # 状态推进由 ``event.outbox.OutboxPublisher`` 负责（CAS UPDATE status/attempts）。
    # 本读取面暴露 ``rowid`` 作为断点续发游标（= 提交序）。

    def list_outbox(
        self,
        *,
        status: Optional[str] = None,
        after_rowid: int = 0,
        limit: int = 1000,
    ) -> list[dict[str, Any]]:
        """按 ``rowid`` 升序读取 outbox 行（``after_rowid`` 不含）。"""
        if status is not None and status not in OUTBOX_STATUSES:
            raise _bad("status must be pending|published|failed", {"status": status})
        if not _is_int(after_rowid) or after_rowid < 0:
            raise _bad("after_rowid must be an integer >= 0", {"after_rowid": after_rowid})
        if not _is_int(limit) or limit < 1:
            raise _bad("limit must be an integer >= 1", {"limit": limit})
        sql = "SELECT rowid AS row_key, * FROM outbox WHERE rowid > ?"
        params: list[Any] = [after_rowid]
        if status is not None:
            sql += " AND status = ?"
            params.append(status)
        sql += " ORDER BY rowid ASC LIMIT ?"
        params.append(limit)
        with self._lock:
            rows = self._conn.execute(sql, params).fetchall()
        return [row_to_outbox(row) for row in rows]

    def outbox_count(self, status: Optional[str] = None) -> int:
        if status is not None and status not in OUTBOX_STATUSES:
            raise _bad("status must be pending|published|failed", {"status": status})
        sql = "SELECT COUNT(*) AS n FROM outbox WHERE 1 = 1"
        params: list[Any] = []
        if status is not None:
            sql += " AND status = ?"
            params.append(status)
        with self._lock:
            return int(self._conn.execute(sql, params).fetchone()["n"])

    def outbox_latest_rowid(self) -> int:
        with self._lock:
            row = self._conn.execute("SELECT MAX(rowid) AS mx FROM outbox").fetchone()
        value = row["mx"] if row is not None else None
        return int(value) if value is not None else 0

    def get_outbox(self, outbox_id: str) -> Optional[dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                "SELECT rowid AS row_key, * FROM outbox WHERE outbox_id = ?", (outbox_id,)
            ).fetchone()
        return row_to_outbox(row) if row is not None else None

    # -- 内部 --------------------------------------------------------------

    def _assert_lease_active(self, session_id: str, fencing_token: int) -> None:
        row = self._conn.execute(
            "SELECT state, fencing_token, expires_at_ms FROM aep_lease WHERE session_id = ?",
            (session_id,),
        ).fetchone()
        now_ms = int(time.time() * 1000)
        actual_token = int(row["fencing_token"]) if row is not None else None
        state = str(row["state"]) if row is not None else None
        expired = row is not None and int(row["expires_at_ms"]) <= now_ms
        if row is None or state != "active" or actual_token != fencing_token or expired:
            lease_state = "expired" if (expired and state == "active") else (state or "missing")
            raise EventStoreError(
                "EUREKA_FENCING_STALE",
                "lease is missing, not active, expired, or fencing_token is stale; append rejected",
                {
                    "aggregate_id": session_id,
                    "expected_token": fencing_token,
                    "actual_token": actual_token,
                    "lease_state": lease_state,
                },
            )

    def _latest_seq_locked(self, aggregate_id: str) -> int:
        row = self._conn.execute(
            "SELECT seq FROM event_sequence WHERE aggregate_id = ?", (aggregate_id,)
        ).fetchone()
        return int(row["seq"]) if row is not None else -1

    def _terminal_row_locked(self, aggregate_id: str) -> Optional[sqlite3.Row]:
        """最后一条 ``session.terminal``（run 级；多 run 时取最新，历史行不改写）。"""
        return self._conn.execute(
            "SELECT * FROM event WHERE aggregate_id = ? AND type = ? ORDER BY seq DESC LIMIT 1",
            (aggregate_id, TERMINAL_TYPE),
        ).fetchone()

    def _last_terminal_seq_locked(self, aggregate_id: str) -> Optional[int]:
        row = self._conn.execute(
            "SELECT MAX(seq) AS mx FROM event WHERE aggregate_id = ? AND type = ?",
            (aggregate_id, TERMINAL_TYPE),
        ).fetchone()
        value = row["mx"] if row is not None else None
        return int(value) if value is not None else None

    def _next_appended_at_locked(self, aggregate_id: str, supplied: Optional[int]) -> int:
        row = self._conn.execute(
            "SELECT MAX(appended_at_ms) AS mx FROM event WHERE aggregate_id = ?",
            (aggregate_id,),
        ).fetchone()
        last = row["mx"] if row is not None else None
        last_ms = int(last) if last is not None else None
        if supplied is not None:
            if last_ms is not None and supplied <= last_ms:
                raise _bad(
                    "appended_at_ms must be strictly increasing per aggregate",
                    {
                        "aggregate_id": aggregate_id,
                        "supplied_at_ms": supplied,
                        "last_at_ms": last_ms,
                    },
                )
            return supplied
        now_ms = int(time.time() * 1000)
        return now_ms if last_ms is None else max(now_ms, last_ms + 1)

    @staticmethod
    def _payload_conflicts(existing: Mapping[str, Any], env: Mapping[str, Any]) -> list[str]:
        conflicts: list[str] = []
        for field in _DEDUPE_FIELDS:
            left = existing.get(field)
            right = env.get(field)
            if field == "data":
                left = _canonical_json(left)
                right = _canonical_json(right)
            if left != right:
                conflicts.append(field)
        if env.get("seq") is not None and env["seq"] != existing.get("seq"):
            conflicts.append("seq")
        return conflicts


def new_event_id() -> str:
    """生成契约合规的 ``event_id``（``evt_`` + 24 位小写 hex/digits）。"""
    return "evt_" + uuid.uuid4().hex[:24]


def _new_event_id() -> str:
    return new_event_id()


def _read_ddl(include_lease_table: bool = True) -> str:
    with open(_DDL_FILE, "r", encoding="utf-8") as handle:
        sql = handle.read()
    if include_lease_table:
        return sql
    # 只保留 event / event_sequence 段（跳过 SHARED-DB MIRROR 注记之后的 aep_lease）
    marker = "-- SHARED-DB MIRROR"
    index = sql.find(marker)
    if index == -1:
        return sql
    head = sql[:index]
    # 保留注记块之前的最后一个完整语句边界
    return head.rsplit(";", 1)[0] + ";\n"
