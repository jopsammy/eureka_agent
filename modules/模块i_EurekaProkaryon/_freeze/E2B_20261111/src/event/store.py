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

import json
import os
import re
import sqlite3
import threading
import time
import uuid
from typing import Any, Iterable, Mapping, Optional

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
_REQUIRED_INDEXES = ("event_aggregate_seq_uidx", "event_session_terminal_once")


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


def _canonical_json(value: Any) -> str:
    """规范化 JSON（键序固定 + 无多余空白）——重放逐字节一致的前提。"""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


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
                self._conn.executescript(_read_ddl(include_lease_table=ensure_lease_table))

        self._assert_ready()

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

    def _assert_ready(self) -> None:
        with self._lock:
            names = {
                row["name"]
                for row in self._conn.execute(
                    "SELECT name FROM sqlite_master WHERE type IN ('table','index')"
                )
            }
        if _REQUIRED_TABLE not in names:
            raise EventStoreError(
                "EUREKA_NOT_READY",
                "event table is missing; refusing to start",
                {"db_path": self.db_path, "missing": [_REQUIRED_TABLE]},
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
        * ``EUREKA_SESSION_TERMINAL`` — 已终态（含二次 terminal）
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

                # step 6: 终态后一律拒绝（含二次 session.terminal）
                if self._terminal_row_locked(env["aggregate_id"]) is not None:
                    conn.rollback()
                    raise EventStoreError(
                        "EUREKA_SESSION_TERMINAL",
                        "aggregate is terminal; no further append is accepted",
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
                if env["type"] == TERMINAL_TYPE and data.get("terminal_seq") is None:
                    # 终态事实自引用 seq（§七 data_schema.terminal_seq 冗余便于外部校验）
                    data["terminal_seq"] = new_seq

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
                # step 9: COMMIT（step 10 的 SSE 通知不属本包，见 README「下游」）
                conn.commit()
            except BaseException:
                if conn.in_transaction:
                    conn.rollback()
                raise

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
    ) -> dict[str, Any]:
        """写入**唯一** ``session.terminal``（终态恰好一次）。

        与 §七 一致：``data`` =
        ``{session_id, reason, terminal_seq, fencing_token, interrupt_id,
        final_message_id, failed_shard_id}``。

        第二次同 aggregate terminal → ``EUREKA_SESSION_TERMINAL``（数据库部分唯一索引兜底）。
        """
        if reason not in TERMINAL_REASONS:
            raise _bad("invalid terminal reason", {"reason": reason, "allowed": list(TERMINAL_REASONS)})
        if error_code is not None and not isinstance(error_code, str):
            raise _bad("error_code must be null or a string", {"error_code": error_code})
        if error_details is not None and not isinstance(error_details, Mapping):
            raise _bad("error_details must be null or an object",
                       {"error_details_type": type(error_details).__name__})

        data = {
            "session_id": aggregate_id,
            "reason": reason,
            "terminal_seq": None,
            "fencing_token": fencing_token,
            "interrupt_id": interrupt_id,
            "final_message_id": final_message_id,
            "failed_shard_id": failed_shard_id,
            "error_code": error_code,
            "error_details": dict(error_details) if error_details else None,
        }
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
        return self.terminal_event(aggregate_id) is not None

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

    # -- 内部 --------------------------------------------------------------

    def _assert_lease_active(self, session_id: str, fencing_token: int) -> None:
        row = self._conn.execute(
            "SELECT state, fencing_token FROM aep_lease WHERE session_id = ?",
            (session_id,),
        ).fetchone()
        actual_token = int(row["fencing_token"]) if row is not None else None
        state = str(row["state"]) if row is not None else None
        if row is None or state != "active" or actual_token != fencing_token:
            raise EventStoreError(
                "EUREKA_FENCING_STALE",
                "lease is missing, not active, or fencing_token is stale; append rejected",
                {
                    "aggregate_id": session_id,
                    "expected_token": fencing_token,
                    "actual_token": actual_token,
                    "lease_state": state or "missing",
                },
            )

    def _latest_seq_locked(self, aggregate_id: str) -> int:
        row = self._conn.execute(
            "SELECT seq FROM event_sequence WHERE aggregate_id = ?", (aggregate_id,)
        ).fetchone()
        return int(row["seq"]) if row is not None else -1

    def _terminal_row_locked(self, aggregate_id: str) -> Optional[sqlite3.Row]:
        return self._conn.execute(
            "SELECT * FROM event WHERE aggregate_id = ? AND type = ?",
            (aggregate_id, TERMINAL_TYPE),
        ).fetchone()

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
