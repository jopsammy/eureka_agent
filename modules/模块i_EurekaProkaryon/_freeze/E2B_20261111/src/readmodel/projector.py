"""readmodel.projector · A0-READ 读模型投影器（派生 / 只读 / 可重建 / **非权威**）。

唯一依据：``contracts/readmodel_contract@0.md``

    §二 表结构（rm_session / rm_message / rm_part / rm_terminal / rm_watermark）
    §三 投影规则（事件 type → 投影动作；幂等 + 乱序防护）
    §四 重建协议（删除全部 rm_* 后按 (aggregate_id, seq) 全量重放 + rebuild_hash）
    §六 禁止清单（读模型写回 event / event_sequence / aep_lease）

**A1 增量映射（additive；legacy handler 全保留）**

执行面（``session/execution.py``）实际落账的会话事实是
``message.user`` / ``message.assistant`` / ``part.text`` / ``tool.call`` / ``tool.result``，
而非旧链路的 ``message.created`` / ``part.created``。本投影器对两套 type **同时**投影：

    message.user       → rm_message(role='user',      content=data.text)
    message.assistant  → rm_message(role='assistant', content=data.text, data=摘要)
    part.text          → rm_part(type='text',          data={'text': ...})
    tool.call          → rm_part(type='tool_call',     data={name,arguments,tool_call_id})
    tool.result        → rm_part(type='tool_result',   data={ok,content,tool_call_id})

为此 ``rm_message`` **追加两个可空列** ``content`` / ``data``（纯 additive：不改既有列、
不删列；旧库由 :meth:`ReadModelProjector._ensure_rm_message_columns` 就地补列）。
投影仍严格「只写 rm_*、账本只读、可整表重建」。

硬边界（本文件的结构性约束）：

* 写连接**只写** ``rm_*``：所有写语句经 :meth:`ReadModelProjector._write`，
  它按 SQL 词法拒绝任何非 ``rm_`` 目标表（运行期拦截，不只靠自觉）。
* 账本侧**只读**：读连接恒 ``PRAGMA query_only = ON``（运行期物理保障），
  且 :class:`LedgerReadConnection` 只暴露读方法（无 ``append`` / ``terminal`` / lease 写口）。
* 不 import ``event`` 包：投影器与真相面解耦，只经 SQL 读 + :class:`EventReadPort` 注入。
  测试侧用真实 ``event.store.EventStore`` 写入账本，再用 :class:`StoreReadAdapter`
  以**读侧方法**适配（证明「从 event 包读侧派生」）。
* 重建只删 ``rm_*``；绝不对 ``event`` 执行任何 DELETE / UPDATE / DROP。
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Iterable, Iterator, Mapping, Optional, Protocol, runtime_checkable

__all__ = [
    "DEFAULT_REBUILD_LOG_NAME",
    "RM_DDL",
    "RM_TABLES",
    "EventReadPort",
    "LedgerReadConnection",
    "ProjectionError",
    "ReadModelProjector",
    "StoreReadAdapter",
]

# ---------------------------------------------------------------------------
# 契约常量（§二 / §三）
# ---------------------------------------------------------------------------

#: rebuild_hash 计算与重建删除使用的表规格（主键升序）
RM_TABLES: tuple[str, ...] = (
    "rm_session",
    "rm_message",
    "rm_part",
    "rm_terminal",
    "rm_watermark",
)

RM_PRIMARY_KEYS: dict[str, str] = {
    "rm_session": "session_id",
    "rm_message": "message_id",
    "rm_part": "part_id",
    "rm_terminal": "session_id",
    "rm_watermark": "aggregate_id",
}

#: §四 step 3 的删除顺序（子结构先删）
RM_DELETE_ORDER: tuple[str, ...] = (
    "rm_part",
    "rm_message",
    "rm_terminal",
    "rm_session",
    "rm_watermark",
)

VALID_STATES = ("idle", "busy", "terminal")
TERMINAL_REASONS = ("interrupted", "completed", "failed")
MESSAGE_ROLES = ("user", "assistant", "tool")

EVENT_SESSION_CREATED = "session.created"
EVENT_STATE_CHANGED = "session.state_changed"
EVENT_MESSAGE_CREATED = "message.created"
EVENT_PART_CREATED = "part.created"
EVENT_PART_UPDATED = "part.updated"
EVENT_TERMINAL = "session.terminal"

#: A1 执行面实际落账 type（additive；与上面 legacy type 并存投影）
EVENT_MESSAGE_USER = "message.user"
EVENT_MESSAGE_ASSISTANT = "message.assistant"
EVENT_PART_TEXT = "part.text"
EVENT_TOOL_CALL = "tool.call"
EVENT_TOOL_RESULT = "tool.result"

#: ``rm_message`` 上的 additive 可空列（旧库就地补齐；不删不改既有列）
RM_MESSAGE_EXTRA_COLUMNS: tuple[tuple[str, str], ...] = (
    ("content", "TEXT"),
    ("data", "TEXT"),
)

#: §二 表结构（逐字；只含 rm_*，不含真相面任何表）
RM_DDL = """
CREATE TABLE IF NOT EXISTS rm_session (
  session_id       TEXT PRIMARY KEY,
  state            TEXT NOT NULL CHECK (state IN ('idle','busy','terminal')),
  version          INTEGER NOT NULL DEFAULT 0 CHECK (version >= 0),
  seq              INTEGER NOT NULL DEFAULT -1 CHECK (seq >= -1),
  agent            TEXT,
  created_at_ms    INTEGER NOT NULL,
  updated_at_ms    INTEGER NOT NULL,
  terminal_reason  TEXT CHECK (terminal_reason IN ('interrupted','completed','failed')),
  terminal_event_id TEXT
);

CREATE TABLE IF NOT EXISTS rm_message (
  message_id    TEXT PRIMARY KEY,
  session_id    TEXT NOT NULL,
  role          TEXT NOT NULL CHECK (role IN ('user','assistant','tool')),
  seq           INTEGER NOT NULL,
  created_at_ms INTEGER NOT NULL,
  content       TEXT,
  data          TEXT,
  UNIQUE(session_id, seq)
);
CREATE INDEX IF NOT EXISTS rm_message_session_seq_idx ON rm_message(session_id, seq);

CREATE TABLE IF NOT EXISTS rm_part (
  part_id    TEXT PRIMARY KEY,
  message_id TEXT NOT NULL,
  session_id TEXT NOT NULL,
  seq        INTEGER NOT NULL,
  type       TEXT NOT NULL,
  data       TEXT NOT NULL,
  UNIQUE(message_id, part_id)
);
CREATE INDEX IF NOT EXISTS rm_part_message_idx ON rm_part(message_id);

CREATE TABLE IF NOT EXISTS rm_terminal (
  session_id       TEXT PRIMARY KEY,
  reason           TEXT NOT NULL CHECK (reason IN ('interrupted','completed','failed')),
  terminal_seq     INTEGER NOT NULL,
  terminal_event_id TEXT NOT NULL,
  interrupt_id     TEXT,
  final_message_id TEXT
);

CREATE TABLE IF NOT EXISTS rm_watermark (
  aggregate_id  TEXT PRIMARY KEY,
  projected_seq INTEGER NOT NULL DEFAULT -1
);
"""

#: 重建记录默认文件名（落在 DB 同目录；契约 §四 step 7 要求落盘）
DEFAULT_REBUILD_LOG_NAME = "readmodel_rebuild.jsonl"

_WRITE_TABLE_RE = re.compile(
    r"\b(?:INTO|UPDATE|FROM)\s+[\"'`\[]?([A-Za-z_][A-Za-z0-9_]*)", re.IGNORECASE
)
_ALLOWED_WRITE_KEYWORDS = frozenset({"INSERT", "UPDATE", "DELETE"})
_MAX_REBUILD_EVENTS = 1_000_000


# ---------------------------------------------------------------------------
# 错误
# ---------------------------------------------------------------------------


class ProjectionError(Exception):
    """投影错误（结构性 / 数据性）。

    读模型是**派生**的：遇到无法投影的事件应显式失败（并由 §四 重建修复），
    **不得**静默丢弃或反向修改账本。
    """

    def __init__(self, code: str, message: str, details: Optional[Mapping[str, Any]] = None):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.details: dict[str, Any] = dict(details or {})

    def as_dict(self) -> dict[str, Any]:
        return {"code": self.code, "message": self.message, "details": dict(self.details)}


# ---------------------------------------------------------------------------
# 账本只读侧（运行期无写回保障）
# ---------------------------------------------------------------------------


@runtime_checkable
class EventReadPort(Protocol):
    """投影器依赖的账本**读侧**协议（只读；无任何写方法）。"""

    def iter_events(self) -> Iterator[dict[str, Any]]:
        """按 ``(aggregate_id, seq)`` 升序产出全部 durable 事件信封。"""

    def max_seq(self, aggregate_id: str) -> int:
        """该 aggregate 已落账的最大 ``seq``；无事件 = ``-1``。"""


def _row_to_event(row: sqlite3.Row) -> dict[str, Any]:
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


class LedgerReadConnection:
    """账本**只读**连接：``file:...?mode=ro`` + ``PRAGMA query_only = ON``。

    只暴露读方法（``iter_events`` / ``max_seq`` / ``query_only``）；没有 ``execute`` 写口封装，
    也没有任何 append / terminal 入口。``connection`` 属性仅用于取证（PRAGMA 自检 / 反例注入）。
    """

    def __init__(self, db_path: str, *, busy_timeout_ms: int = 5000) -> None:
        if not os.path.exists(db_path):
            raise FileNotFoundError(f"ledger db not found: {db_path}")
        self.db_path = db_path
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(
            Path(db_path).resolve().as_uri() + "?mode=ro",
            uri=True,
            timeout=busy_timeout_ms / 1000.0,
            check_same_thread=False,
        )
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(f"PRAGMA busy_timeout = {int(busy_timeout_ms)}")
        self._conn.execute("PRAGMA query_only = ON")

    @property
    def connection(self) -> sqlite3.Connection:
        return self._conn

    def query_only(self) -> int:
        """运行期自检：``1`` = 该连接只能读。"""
        return int(self._conn.execute("PRAGMA query_only").fetchone()[0])

    def iter_events(self, page_size: int = 1000) -> Iterator[dict[str, Any]]:
        """``(aggregate_id, seq)`` 升序 keyset 分页全量读取（不反正序、不跳过）。"""
        anchor: Optional[tuple[str, int]] = None
        while True:
            with self._lock:
                if anchor is None:
                    rows = self._conn.execute(
                        "SELECT * FROM event ORDER BY aggregate_id ASC, seq ASC LIMIT ?",
                        (int(page_size),),
                    ).fetchall()
                else:
                    rows = self._conn.execute(
                        "SELECT * FROM event WHERE aggregate_id > ?"
                        " OR (aggregate_id = ? AND seq > ?)"
                        " ORDER BY aggregate_id ASC, seq ASC LIMIT ?",
                        (anchor[0], anchor[0], anchor[1], int(page_size)),
                    ).fetchall()
                if not rows:
                    return
                anchor = (rows[-1]["aggregate_id"], int(rows[-1]["seq"]))
                done = len(rows) < page_size
            for row in rows:
                yield _row_to_event(row)
            if done:
                return

    def max_seq(self, aggregate_id: str) -> int:
        with self._lock:
            row = self._conn.execute(
                "SELECT MAX(seq) AS mx FROM event WHERE aggregate_id = ?", (aggregate_id,)
            ).fetchone()
        value = row["mx"] if row is not None else None
        return int(value) if value is not None else -1

    def close(self) -> None:
        with self._lock:
            self._conn.close()


class StoreReadAdapter:
    """把真实 ``event.store.EventStore`` 的**读侧**适配为 :class:`EventReadPort`。

    只调用 ``read_since`` / ``latest_seq``（读方法）；不持有也不需要写口。
    用于测试与同进程集成：证明投影确实可由 event 包的读侧派生。
    """

    def __init__(self, store: Any, *, page_size: int = 500) -> None:
        self._store = store
        self._page_size = int(page_size)

    def iter_events(self) -> Iterator[dict[str, Any]]:
        after: Optional[str] = None
        while True:
            batch = self._store.read_since(after_event_id=after, limit=self._page_size)
            if not batch:
                return
            for event in batch:
                yield event
            if len(batch) < self._page_size:
                return
            next_after = batch[-1]["event_id"]
            if after is not None and next_after == after:
                return  # stall 防护：游标未推进，终止而非死循环
            after = next_after

    def max_seq(self, aggregate_id: str) -> int:
        return int(self._store.latest_seq(aggregate_id))


# ---------------------------------------------------------------------------
# 投影器
# ---------------------------------------------------------------------------


class ReadModelProjector:
    """从账本派生 ``rm_*`` 只读投影（§三），并支持整表重建（§四）。

    参数
    ----
    db_path
        SQLite 文件路径（与真相面同库，A0 单库）。
    event_source
        账本只读侧（:class:`EventReadPort`）；缺省 = :class:`LedgerReadConnection`（query_only）。
    rebuild_log_path
        重建记录 JSONL 落点；缺省 = DB 同目录 ``readmodel_rebuild.jsonl``。
    """

    def __init__(
        self,
        db_path: str,
        *,
        event_source: Optional[EventReadPort] = None,
        busy_timeout_ms: int = 5000,
        rebuild_log_path: Optional[str] = None,
        journal_mode: str = "WAL",
    ) -> None:
        self.db_path = db_path
        self._lock = threading.RLock()
        self._closed = False
        self.stats: dict[str, int] = {"applied": 0, "skipped_out_of_order": 0}

        self._conn = sqlite3.connect(
            db_path,
            timeout=busy_timeout_ms / 1000.0,
            check_same_thread=False,
            isolation_level=None,
        )
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(f"PRAGMA busy_timeout = {int(busy_timeout_ms)}")
        try:
            self._conn.execute(f"PRAGMA journal_mode = {journal_mode}")
        except sqlite3.DatabaseError:
            pass  # :memory:/只读挂载等场景；不影响 rm_* 投影语义
        self._conn.executescript(RM_DDL)
        self._ensure_rm_message_columns()

        self._source: EventReadPort = (
            event_source
            if event_source is not None
            else LedgerReadConnection(db_path, busy_timeout_ms=busy_timeout_ms)
        )
        self.rebuild_log_path = rebuild_log_path or os.path.join(
            os.path.dirname(os.path.abspath(db_path)) or ".", DEFAULT_REBUILD_LOG_NAME
        )

    # -- 生命周期 ----------------------------------------------------------

    def close(self) -> None:
        with self._lock:
            if self._closed:
                return
            close_source = getattr(self._source, "close", None)
            if callable(close_source):
                close_source()
            self._conn.close()
            self._closed = True

    def __enter__(self) -> "ReadModelProjector":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    # -- 只读边界自检（运行期） -------------------------------------------

    @property
    def source(self) -> EventReadPort:
        return self._source

    def ledger_query_only(self) -> Optional[int]:
        """账本读侧是否为只读连接；非 SQL 连接适配器返回 ``None``。"""
        probe = getattr(self._source, "query_only", None)
        return int(probe()) if callable(probe) else None

    @property
    def connection(self) -> sqlite3.Connection:
        """``rm_*`` 写连接（仅供自检 / 取证；业务读走 :class:`~.query.ReadModelQuery`）。"""
        return self._conn

    # -- 结构性写守卫：只允许 rm_* ----------------------------------------

    def _ensure_rm_message_columns(self) -> None:
        """旧库就地补 ``rm_message`` 的 additive 可空列（``content`` / ``data``）。

        纯 additive：不删列、不改既有列类型；新库由 :data:`RM_DDL` 直接建出。
        """
        existing = {row["name"] for row in self._conn.execute("PRAGMA table_info(rm_message)")}
        for column, decl in RM_MESSAGE_EXTRA_COLUMNS:
            if column not in existing:
                self._conn.execute(f'ALTER TABLE "rm_message" ADD COLUMN "{column}" {decl}')

    @staticmethod
    def _write_target(sql: str) -> str:
        head = sql.lstrip().split(None, 1)[0].upper() if sql.strip() else ""
        if head not in _ALLOWED_WRITE_KEYWORDS:
            raise ProjectionError(
                "READMODEL_NON_RM_WRITE",
                "read model may only INSERT/UPDATE/DELETE rm_* tables",
                {"sql_head": head},
            )
        match = _WRITE_TABLE_RE.search(sql)
        if match is None:
            raise ProjectionError("READMODEL_NON_RM_WRITE", "cannot resolve write target table")
        return match.group(1)

    def _write(self, sql: str, params: Iterable[Any] = ()) -> sqlite3.Cursor:
        target = self._write_target(sql)
        if not target.startswith("rm_"):
            raise ProjectionError(
                "READMODEL_NON_RM_WRITE",
                "read model refuses to write outside rm_* tables",
                {"target": target},
            )
        return self._conn.execute(sql, tuple(params))

    def _read(self, sql: str, params: Iterable[Any] = ()) -> sqlite3.Row:
        return self._conn.execute(sql, tuple(params)).fetchone()

    # -- 增量投影（§三） ---------------------------------------------------

    def apply(self, event: Mapping[str, Any]) -> str:
        """投影单条事件；返回 ``applied`` / ``skipped_out_of_order``（§三 乱序防护）。"""
        validated = _validate_event(event)
        with self._lock:
            if self._closed:
                raise RuntimeError("ReadModelProjector is closed")
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                status = self._apply_locked(validated)
                self._conn.execute("COMMIT")
            except BaseException:
                if self._conn.in_transaction:
                    self._conn.execute("ROLLBACK")
                raise
            self.stats[status] += 1
            return status

    def apply_many(self, events: Iterable[Mapping[str, Any]]) -> dict[str, int]:
        result = {"applied": 0, "skipped_out_of_order": 0}
        for event in events:
            result[self.apply(event)] += 1
        return result

    def catch_up(self) -> dict[str, int]:
        """从账本读侧把尚未投影的事件补齐（按 ``(aggregate_id, seq)`` 升序）。"""
        result = {"applied": 0, "skipped_out_of_order": 0}
        for event in self._source.iter_events():
            result[self.apply(event)] += 1
        return result

    def _apply_locked(self, event: Mapping[str, Any]) -> str:
        aggregate_id = event["aggregate_id"]
        seq = int(event["seq"])
        if seq <= self._projected_seq(aggregate_id):
            return "skipped_out_of_order"

        event_type = event["type"]
        if event_type == EVENT_SESSION_CREATED:
            self._on_session_created(event)
        elif event_type == EVENT_STATE_CHANGED:
            self._on_state_changed(event)
        elif event_type == EVENT_MESSAGE_CREATED:
            self._on_message_created(event)
        elif event_type in (EVENT_PART_CREATED, EVENT_PART_UPDATED):
            self._on_part(event)
        elif event_type == EVENT_TERMINAL:
            self._on_terminal(event)
        elif event_type == EVENT_MESSAGE_USER:
            self._on_conversation_message(event, role="user")
        elif event_type == EVENT_MESSAGE_ASSISTANT:
            self._on_conversation_message(event, role="assistant")
        elif event_type == EVENT_PART_TEXT:
            self._on_part_text(event)
        elif event_type == EVENT_TOOL_CALL:
            self._on_tool_call(event)
        elif event_type == EVENT_TOOL_RESULT:
            self._on_tool_result(event)
        # 其它 type：§三 只推进水位，不建表

        self._advance_watermark(aggregate_id, seq)
        return "applied"

    def _projected_seq(self, aggregate_id: str) -> int:
        row = self._read(
            "SELECT projected_seq FROM rm_watermark WHERE aggregate_id = ?", (aggregate_id,)
        )
        return int(row["projected_seq"]) if row is not None else -1

    def _advance_watermark(self, aggregate_id: str, seq: int) -> None:
        self._write(
            "INSERT INTO rm_watermark (aggregate_id, projected_seq) VALUES (?, ?)"
            " ON CONFLICT(aggregate_id) DO UPDATE SET projected_seq = excluded.projected_seq"
            " WHERE excluded.projected_seq > rm_watermark.projected_seq",
            (aggregate_id, int(seq)),
        )

    # -- §三 各事件投影动作 ------------------------------------------------

    def _on_session_created(self, event: Mapping[str, Any]) -> None:
        data = _event_data(event)
        aggregate_id = event["aggregate_id"]
        created = _opt_int(data.get("created_at_ms")) or _opt_int(event.get("appended_at_ms")) or 0
        agent = data.get("agent")
        if agent is not None and not isinstance(agent, str):
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD", "session.created agent must be string", {"agent": agent}
            )
        self._write(
            "INSERT INTO rm_session (session_id, state, version, seq, agent, created_at_ms,"
            " updated_at_ms, terminal_reason, terminal_event_id)"
            " VALUES (?, 'idle', 0, ?, ?, ?, ?, NULL, NULL)"
            " ON CONFLICT(session_id) DO UPDATE SET"
            "   state = 'idle', version = 0, seq = excluded.seq, agent = excluded.agent,"
            "   created_at_ms = excluded.created_at_ms, updated_at_ms = excluded.updated_at_ms,"
            "   terminal_reason = NULL, terminal_event_id = NULL",
            (aggregate_id, int(event["seq"]), agent, int(created), int(created)),
        )

    def _on_state_changed(self, event: Mapping[str, Any]) -> None:
        data = _event_data(event)
        aggregate_id = event["aggregate_id"]
        state = data.get("state")
        if state not in VALID_STATES:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD",
                "session.state_changed.state must be idle|busy|terminal",
                {"state": state},
            )
        row = self._read("SELECT version FROM rm_session WHERE session_id = ?", (aggregate_id,))
        if row is None:
            raise ProjectionError(
                "PROJECTION_ORPHAN_EVENT",
                "session.state_changed without rm_session row",
                {"aggregate_id": aggregate_id, "seq": int(event["seq"])},
            )
        current_version = int(row["version"])
        supplied_version = _opt_int(data.get("version"))
        version = supplied_version if supplied_version is not None else current_version + 1
        if version < current_version:
            # §三：version 单调，回退即投影错误
            raise ProjectionError(
                "PROJECTION_VERSION_REGRESSION",
                "session version must be monotonic non-decreasing",
                {
                    "aggregate_id": aggregate_id,
                    "current_version": current_version,
                    "incoming_version": version,
                },
            )
        terminal_reason = data.get("terminal_reason")
        if terminal_reason is not None and terminal_reason not in TERMINAL_REASONS:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD",
                "terminal_reason must be interrupted|completed|failed",
                {"terminal_reason": terminal_reason},
            )
        updated = _opt_int(event.get("appended_at_ms")) or 0
        self._write(
            "UPDATE rm_session SET state = ?, version = ?, seq = ?, updated_at_ms = ?,"
            " terminal_reason = COALESCE(?, terminal_reason) WHERE session_id = ?",
            (state, int(version), int(event["seq"]), int(updated), terminal_reason, aggregate_id),
        )

    def _on_message_created(self, event: Mapping[str, Any]) -> None:
        data = _event_data(event)
        aggregate_id = event["aggregate_id"]
        message_id = data.get("message_id")
        role = data.get("role")
        if not isinstance(message_id, str) or not message_id:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD", "message.created.message_id required", {"data": data}
            )
        if role not in MESSAGE_ROLES:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD",
                "message.created.role must be user|assistant|tool",
                {"role": role, "message_id": message_id},
            )
        self._require_session(aggregate_id, "message.created", int(event["seq"]))
        message_seq = _opt_int(data.get("seq"))
        message_seq = message_seq if message_seq is not None else int(event["seq"])
        created = _opt_int(data.get("created_at_ms"))
        created = created if created is not None else (_opt_int(event.get("appended_at_ms")) or 0)
        try:
            self._write(
                "INSERT INTO rm_message (message_id, session_id, role, seq, created_at_ms)"
                " VALUES (?, ?, ?, ?, ?)"
                " ON CONFLICT(message_id) DO UPDATE SET"
                "   session_id = excluded.session_id, role = excluded.role,"
                "   seq = excluded.seq, created_at_ms = excluded.created_at_ms",
                (message_id, aggregate_id, role, int(message_seq), int(created)),
            )
        except sqlite3.IntegrityError as exc:
            raise ProjectionError(
                "PROJECTION_UNIQUE_SEQ",
                "rm_message UNIQUE(session_id, seq) violated (duplicate message seq)",
                {"aggregate_id": aggregate_id, "message_id": message_id, "seq": int(message_seq)},
            ) from exc

    def _on_part(self, event: Mapping[str, Any]) -> None:
        data = _event_data(event)
        part_id = data.get("part_id")
        message_id = data.get("message_id")
        part_type = data.get("type", data.get("part_type"))
        if not isinstance(part_id, str) or not part_id:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD", "part event requires part_id", {"data": data}
            )
        if not isinstance(message_id, str) or not message_id:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD", "part event requires message_id", {"data": data}
            )
        if not isinstance(part_type, str) or not part_type:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD", "part event requires type", {"data": data}
            )
        part_seq = _opt_int(data.get("seq"))
        part_seq = part_seq if part_seq is not None else int(event["seq"])
        payload = data.get("data", {})
        self._upsert_part(
            event,
            part_id=part_id,
            message_id=message_id,
            part_type=part_type,
            part_seq=part_seq,
            payload=payload,
        )

    # -- A1 实际事件投影（additive；legacy handler 不变） ------------------

    def _on_conversation_message(self, event: Mapping[str, Any], *, role: str) -> None:
        """``message.user`` / ``message.assistant`` → ``rm_message``（content 摘要）。"""
        data = _event_data(event)
        aggregate_id = event["aggregate_id"]
        message_id = data.get("message_id")
        if not isinstance(message_id, str) or not message_id:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD",
                f"{event['type']}.message_id required",
                {"data": data},
            )
        self._require_session(aggregate_id, str(event["type"]), int(event["seq"]))
        message_seq = _opt_int(data.get("seq"))
        message_seq = message_seq if message_seq is not None else int(event["seq"])
        created = _opt_int(data.get("created_at_ms"))
        created = created if created is not None else (_opt_int(event.get("appended_at_ms")) or 0)
        text = data.get("text")
        content = text if isinstance(text, str) else None
        summary = _conversation_message_summary(data, role)
        try:
            self._write(
                "INSERT INTO rm_message (message_id, session_id, role, seq, created_at_ms,"
                " content, data) VALUES (?, ?, ?, ?, ?, ?, ?)"
                " ON CONFLICT(message_id) DO UPDATE SET"
                "   session_id = excluded.session_id, role = excluded.role,"
                "   seq = excluded.seq, created_at_ms = excluded.created_at_ms,"
                "   content = excluded.content, data = excluded.data",
                (
                    message_id,
                    aggregate_id,
                    role,
                    int(message_seq),
                    int(created),
                    content,
                    _canonical_json(summary),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise ProjectionError(
                "PROJECTION_UNIQUE_SEQ",
                "rm_message UNIQUE(session_id, seq) violated (duplicate message seq)",
                {"aggregate_id": aggregate_id, "message_id": message_id, "seq": int(message_seq)},
            ) from exc

    def _on_part_text(self, event: Mapping[str, Any]) -> None:
        """``part.text`` → ``rm_part(type='text')``；``data={'text': ...}``。"""
        data = _event_data(event)
        part_id = data.get("part_id")
        message_id = data.get("message_id")
        if not isinstance(part_id, str) or not part_id:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD", "part.text requires part_id", {"data": data}
            )
        if not isinstance(message_id, str) or not message_id:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD", "part.text requires message_id", {"data": data}
            )
        part_type = data.get("type")
        part_type = part_type if isinstance(part_type, str) and part_type else "text"
        nested = data.get("data")
        payload = nested if isinstance(nested, dict) else {"text": data.get("text")}
        self._upsert_part(
            event,
            part_id=part_id,
            message_id=message_id,
            part_type=part_type,
            part_seq=int(event["seq"]),
            payload=payload,
        )

    def _on_tool_call(self, event: Mapping[str, Any]) -> None:
        """``tool.call`` → ``rm_part(type='tool_call')``（message_id 缺省取最近 assistant）。"""
        data = _event_data(event)
        message_id = self._resolve_tool_message_id(event, data)
        tool_call_id = data.get("tool_call_id")
        part_id = data.get("part_id")
        if not isinstance(part_id, str) or not part_id:
            suffix = tool_call_id if isinstance(tool_call_id, str) and tool_call_id else int(
                event["seq"]
            )
            part_id = f"{message_id}:tool_call:{suffix}"
        payload = {
            "name": data.get("name"),
            "arguments": data.get("arguments"),
            "tool_call_id": tool_call_id,
        }
        self._upsert_part(
            event,
            part_id=part_id,
            message_id=message_id,
            part_type="tool_call",
            part_seq=int(event["seq"]),
            payload=payload,
        )

    def _on_tool_result(self, event: Mapping[str, Any]) -> None:
        """``tool.result`` → ``rm_part(type='tool_result')``。"""
        data = _event_data(event)
        message_id = self._resolve_tool_message_id(event, data)
        tool_call_id = data.get("tool_call_id")
        part_id = data.get("part_id")
        if not isinstance(part_id, str) or not part_id:
            suffix = tool_call_id if isinstance(tool_call_id, str) and tool_call_id else int(
                event["seq"]
            )
            part_id = f"{message_id}:tool_result:{suffix}"
        payload = {
            "ok": data.get("ok"),
            "content": data.get("content"),
            "tool_call_id": tool_call_id,
        }
        self._upsert_part(
            event,
            part_id=part_id,
            message_id=message_id,
            part_type="tool_result",
            part_seq=int(event["seq"]),
            payload=payload,
        )

    def _resolve_tool_message_id(
        self, event: Mapping[str, Any], data: Mapping[str, Any]
    ) -> str:
        message_id = data.get("message_id")
        if isinstance(message_id, str) and message_id:
            return message_id
        aggregate_id = event["aggregate_id"]
        row = self._read(
            "SELECT message_id FROM rm_message WHERE session_id = ? AND role = 'assistant'"
            " ORDER BY seq DESC LIMIT 1",
            (aggregate_id,),
        )
        if row is None:
            raise ProjectionError(
                "PROJECTION_ORPHAN_EVENT",
                f"{event['type']} without assistant message",
                {"aggregate_id": aggregate_id, "seq": int(event["seq"])},
            )
        return str(row["message_id"])

    def _upsert_part(
        self,
        event: Mapping[str, Any],
        *,
        part_id: str,
        message_id: str,
        part_type: str,
        part_seq: int,
        payload: Any,
    ) -> None:
        aggregate_id = event["aggregate_id"]
        message_row = self._read(
            "SELECT session_id FROM rm_message WHERE message_id = ?", (message_id,)
        )
        if message_row is None:
            raise ProjectionError(
                "PROJECTION_ORPHAN_EVENT",
                "part event without rm_message row",
                {"aggregate_id": aggregate_id, "message_id": message_id, "seq": int(event["seq"])},
            )
        if message_row["session_id"] != aggregate_id:
            raise ProjectionError(
                "PROJECTION_CROSS_AGGREGATE",
                "part belongs to a message of another aggregate",
                {"aggregate_id": aggregate_id, "message_session_id": message_row["session_id"]},
            )
        self._write(
            "INSERT INTO rm_part (part_id, message_id, session_id, seq, type, data)"
            " VALUES (?, ?, ?, ?, ?, ?)"
            " ON CONFLICT(part_id) DO UPDATE SET"
            "   message_id = excluded.message_id, session_id = excluded.session_id,"
            "   seq = excluded.seq, type = excluded.type, data = excluded.data",
            (
                part_id,
                message_id,
                aggregate_id,
                int(part_seq),
                part_type,
                _canonical_json(payload),
            ),
        )

    def _on_terminal(self, event: Mapping[str, Any]) -> None:
        data = _event_data(event)
        aggregate_id = event["aggregate_id"]
        reason = data.get("reason")
        if reason not in TERMINAL_REASONS:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD",
                "session.terminal.reason must be interrupted|completed|failed",
                {"reason": reason},
            )
        self._require_session(aggregate_id, "session.terminal", int(event["seq"]))
        terminal_seq = _opt_int(data.get("terminal_seq"))
        terminal_seq = terminal_seq if terminal_seq is not None else int(event["seq"])
        interrupt_id = data.get("interrupt_id")
        final_message_id = data.get("final_message_id")
        updated = _opt_int(event.get("appended_at_ms")) or 0
        self._write(
            "INSERT INTO rm_terminal (session_id, reason, terminal_seq, terminal_event_id,"
            " interrupt_id, final_message_id) VALUES (?, ?, ?, ?, ?, ?)"
            " ON CONFLICT(session_id) DO UPDATE SET"
            "   reason = excluded.reason, terminal_seq = excluded.terminal_seq,"
            "   terminal_event_id = excluded.terminal_event_id,"
            "   interrupt_id = excluded.interrupt_id,"
            "   final_message_id = excluded.final_message_id",
            (
                aggregate_id,
                reason,
                int(terminal_seq),
                str(event["event_id"]),
                interrupt_id,
                final_message_id,
            ),
        )
        self._write(
            "UPDATE rm_session SET state = 'terminal', terminal_reason = ?,"
            " terminal_event_id = ?, seq = ?, updated_at_ms = ? WHERE session_id = ?",
            (reason, str(event["event_id"]), int(event["seq"]), int(updated), aggregate_id),
        )

    def _require_session(self, aggregate_id: str, event_type: str, seq: int) -> None:
        if self._read("SELECT 1 FROM rm_session WHERE session_id = ?", (aggregate_id,)) is None:
            raise ProjectionError(
                "PROJECTION_ORPHAN_EVENT",
                f"{event_type} without rm_session row (session.created must come first)",
                {"aggregate_id": aggregate_id, "seq": seq},
            )

    # -- 快照 / 哈希 / 重建（§四） ----------------------------------------

    def snapshot(self) -> dict[str, list[dict[str, Any]]]:
        """全部 ``rm_*`` 行的规范化快照（按主键升序）——重建前后逐字段比较用。"""
        out: dict[str, list[dict[str, Any]]] = {}
        with self._lock:
            for table in RM_TABLES:
                pk = RM_PRIMARY_KEYS[table]
                rows = self._conn.execute(
                    f'SELECT * FROM "{table}" ORDER BY "{pk}" ASC'
                ).fetchall()
                out[table] = [dict(row) for row in rows]
        return out

    def rebuild_hash(self) -> str:
        """§四：对每张 ``rm_*`` 表按主键排序后规范化 JSON 求 sha256 并合并。"""
        payload = _canonical_json(self.snapshot())
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def rebuild_all(self) -> dict[str, Any]:
        """§四 重建协议：删全部 ``rm_*`` → 按 ``(aggregate_id, seq)`` 全量重放 → 哈希比对 + 记录。"""
        started_at_ms = int(time.time() * 1000)
        before = self.rebuild_hash()
        events = list(self._source.iter_events())
        if len(events) > _MAX_REBUILD_EVENTS:
            raise ProjectionError(
                "READMODEL_REBUILD_TOO_LARGE",
                "rebuild event count exceeds safety bound",
                {"events": len(events), "bound": _MAX_REBUILD_EVENTS},
            )

        with self._lock:
            if self._closed:
                raise RuntimeError("ReadModelProjector is closed")
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                for table in RM_DELETE_ORDER:
                    self._write(f'DELETE FROM "{table}"')
                for event in events:
                    self._apply_locked(event)
                self._conn.execute("COMMIT")
            except BaseException:
                if self._conn.in_transaction:
                    self._conn.execute("ROLLBACK")
                raise

        after = self.rebuild_hash()
        record = {
            "started_at_ms": started_at_ms,
            "duration_ms": int(time.time() * 1000) - started_at_ms,
            "events_replayed": len(events),
            "rebuild_hash_before": before,
            "rebuild_hash_after": after,
            "equal": before == after,
        }
        self._append_rebuild_record(record)
        return record

    def _append_rebuild_record(self, record: Mapping[str, Any]) -> None:
        path = self.rebuild_log_path
        if not path:
            return
        parent = os.path.dirname(os.path.abspath(path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(_canonical_json(dict(record)) + "\n")


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------


def _canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _opt_int(value: Any) -> Optional[int]:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    return None


def _conversation_message_summary(data: Mapping[str, Any], role: str) -> dict[str, Any]:
    """``rm_message.data`` 摘要（确定性键集；增量与重建逐字段一致）。"""
    if role == "user":
        return {
            "parts": data.get("parts"),
            "delivery": data.get("delivery"),
        }
    return {
        "model": data.get("model"),
        "usage": data.get("usage"),
        "latency_ms": data.get("latency_ms"),
        "http_status": data.get("http_status"),
        "tool_calls": data.get("tool_calls"),
        "tool_intent": data.get("tool_intent"),
    }


def _event_data(event: Mapping[str, Any]) -> dict[str, Any]:
    data = event.get("data")
    if not isinstance(data, dict):
        raise ProjectionError(
            "PROJECTION_BAD_PAYLOAD",
            "event.data must be a JSON object",
            {"event_id": event.get("event_id"), "type": event.get("type")},
        )
    return data


def _validate_event(event: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(event, Mapping):
        raise ProjectionError("READMODEL_BAD_EVENT", "event must be a mapping")
    for key in ("event_id", "aggregate_id", "seq", "type", "data"):
        if key not in event:
            raise ProjectionError(
                "READMODEL_BAD_EVENT", "missing required event field", {"field": key}
            )
    aggregate_id = event["aggregate_id"]
    if not isinstance(aggregate_id, str) or not aggregate_id:
        raise ProjectionError(
            "READMODEL_BAD_EVENT", "aggregate_id must be a non-empty string"
        )
    seq = event["seq"]
    if isinstance(seq, bool) or not isinstance(seq, int) or seq < 0:
        raise ProjectionError("READMODEL_BAD_EVENT", "seq must be an integer >= 0", {"seq": seq})
    if not isinstance(event["type"], str) or not event["type"]:
        raise ProjectionError("READMODEL_BAD_EVENT", "type must be a non-empty string")
    if not isinstance(event["event_id"], str) or not event["event_id"]:
        raise ProjectionError("READMODEL_BAD_EVENT", "event_id must be a non-empty string")
    return dict(event)
