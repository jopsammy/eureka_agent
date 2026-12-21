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
import inspect
import itertools
import json
import os
import re
import sqlite3
import threading
import time
from typing import Any, Iterable, Iterator, Mapping, Optional, Protocol, runtime_checkable

from .readonly import ReadOnlyConnection, ReadOnlyViolation, open_readonly, wrap_readonly

__all__ = [
    "DEFAULT_REBUILD_LOG_NAME",
    "REBUILD_SOURCES",
    "RM_DDL",
    "RM_TABLES",
    "EventReadPort",
    "LedgerReadConnection",
    "ProjectionError",
    "ReadOnlyViolation",
    "ReadModelProjector",
    "StoreReadAdapter",
    "migrate_session_axes",
]

#: 可重建来源：热面（``event``）/ 冷面（组 B ``cold_event``，经 duck-typed 只读端口）
REBUILD_SOURCES: tuple[str, ...] = ("hot", "cold")

# ---------------------------------------------------------------------------
# 契约常量（§二 / §三）
# ---------------------------------------------------------------------------

#: rebuild_hash 计算与重建删除使用的表规格（主键升序）
RM_TABLES: tuple[str, ...] = (
    "rm_session",
    "rm_message",
    "rm_part",
    "rm_terminal",
    "rm_terminal_quarantine",
    "rm_watermark",
)

RM_PRIMARY_KEYS: dict[str, str] = {
    "rm_session": "session_id",
    "rm_message": "message_id",
    "rm_part": "part_id",
    # 2.0.0：rm_terminal 复合唯一键 (session_id, run_id)（可保留历史 run 行）。
    "rm_terminal": "session_id, run_id",
    # L1（2026-12-14）：不可归属终态的隔离表（可观测，不静默丢弃）。
    "rm_terminal_quarantine": "session_id, terminal_event_id",
    "rm_watermark": "aggregate_id",
}

#: §四 step 3 的删除顺序（子结构先删）
RM_DELETE_ORDER: tuple[str, ...] = (
    "rm_part",
    "rm_message",
    "rm_terminal",
    "rm_terminal_quarantine",
    "rm_session",
    "rm_watermark",
)

VALID_STATES = ("idle", "busy", "terminal")
TERMINAL_REASONS = ("interrupted", "completed", "failed")
MESSAGE_ROLES = ("user", "assistant", "tool")

#: 模块17 四正交轴（`20261213_模块17_会话状态机四轴reducer设计.md` §三 / 组级包 §0.1）。
#: 本投影器只承载会话 run 骨架 `lifecycle` + 进度子轴 `liveness` + 等待种类 `suspend_kind`；
#: `transport`（链路）不属会话轴，不由本投影器落 rm_session。
LIFECYCLE_VALUES = ("starting", "running", "completed", "failed", "interrupted")
LIVENESS_VALUES = ("active", "suspended", "stalled")
SUSPEND_KINDS = ("task", "question", "io", "phase")

EVENT_SESSION_CREATED = "session.created"
EVENT_STATE_CHANGED = "session.state_changed"
#: 执行面**真实**生命周期事实（模块17 #4）：``session.status``（busy/idle，add-only reason）。
#: 全库无 ``session.state_changed``（C3 取证：0 条）；后者仅保留兼容。
EVENT_SESSION_STATUS = "session.status"
EVENT_MESSAGE_CREATED = "message.created"
EVENT_PART_CREATED = "part.created"
EVENT_PART_UPDATED = "part.updated"
EVENT_TERMINAL = "session.terminal"

#: A1 执行面实际落账 type（additive；与上面 legacy type 并存投影）
EVENT_MESSAGE_USER = "message.user"
EVENT_MESSAGE_ASSISTANT = "message.assistant"
EVENT_PART_TEXT = "part.text"
EVENT_PART_TEXT_DELTA = "part.text.delta"
# E2 / G06（additive）：流式文本生命周期两端。
EVENT_PART_TEXT_STARTED = "part.text.started"
EVENT_PART_TEXT_ENDED = "part.text.ended"
# 思考链（reasoning）投影（additive）：单条全量 + 生命周期两端/增量。
EVENT_PART_REASONING = "part.reasoning"
EVENT_PART_REASONING_STARTED = "part.reasoning.started"
EVENT_PART_REASONING_DELTA = "part.reasoning.delta"
EVENT_PART_REASONING_ENDED = "part.reasoning.ended"
EVENT_TOOL_CALL = "tool.call"
EVENT_TOOL_RESULT = "tool.result"

#: ``rm_message`` 上的 additive 可空列（旧库就地补齐；不删不改既有列）
RM_MESSAGE_EXTRA_COLUMNS: tuple[tuple[str, str], ...] = (
    ("content", "TEXT"),
    ("data", "TEXT"),
)

#: ``rm_session`` 上的模块17 四轴 additive 列（旧库就地补齐；不删不改既有列）。
#: 列类型对齐 Geass 已冻结 `public/schema/session/rm_session_columns.schema.json` 1.0.0：
#: `run_id` = 整数 run 计数（NOT NULL DEFAULT 0）；`lifecycle` NOT NULL DEFAULT 'starting'。
RM_SESSION_AXES_COLUMNS: tuple[tuple[str, str], ...] = (
    ("lifecycle", "TEXT NOT NULL DEFAULT 'starting'"),
    ("liveness", "TEXT"),
    ("suspend_kind", "TEXT"),
    ("run_id", "INTEGER NOT NULL DEFAULT 0"),
    # L1（2026-12-14）：当前 run 起点（开 run 的 user 事件 seq）；终态按此归属，避免缺 run_id 丢终态。
    ("run_start_seq", "INTEGER NOT NULL DEFAULT 0"),
    ("terminal_locked", "INTEGER NOT NULL DEFAULT 0 CHECK (terminal_locked IN (0,1))"),
    ("terminal_resumable", "INTEGER CHECK (terminal_resumable IN (0,1))"),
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
  terminal_event_id TEXT,
  lifecycle        TEXT NOT NULL DEFAULT 'starting',
  liveness         TEXT,
  suspend_kind     TEXT,
  run_id           INTEGER NOT NULL DEFAULT 0,
  run_start_seq    INTEGER NOT NULL DEFAULT 0,
  terminal_locked  INTEGER NOT NULL DEFAULT 0 CHECK (terminal_locked IN (0,1)),
  terminal_resumable INTEGER CHECK (terminal_resumable IN (0,1))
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
  session_id       TEXT NOT NULL,
  run_id           INTEGER NOT NULL DEFAULT 0,
  reason           TEXT NOT NULL CHECK (reason IN ('interrupted','completed','failed')),
  terminal_seq     INTEGER NOT NULL,
  terminal_event_id TEXT NOT NULL,
  interrupt_id     TEXT,
  final_message_id TEXT,
  PRIMARY KEY (session_id, run_id)
);

CREATE TABLE IF NOT EXISTS rm_watermark (
  aggregate_id  TEXT PRIMARY KEY,
  projected_seq INTEGER NOT NULL DEFAULT -1
);

-- Leaf K（2026-12-15）：全局追加游标（单行，id=1）。event append-only 且 rowid 单调，
-- 增量投影只扫 rowid > last_rowid 的新增行；per-aggregate 幂等/乱序语义仍由 rm_watermark 承担。
-- HK 加固（2026-12-15）：锚点 = event_id + seq + type + data_hash；rewind/rowid 复用即使
-- 复用同一 event_id（内容不同）也能识别为锚点失效并重扫，避免 skip 新事件。
CREATE TABLE IF NOT EXISTS rm_projection_cursor (
  id             INTEGER PRIMARY KEY CHECK (id = 1),
  last_rowid     INTEGER NOT NULL DEFAULT 0 CHECK (last_rowid >= 0),
  last_event_id  TEXT,
  last_seq       INTEGER,
  last_type      TEXT,
  last_data_hash TEXT
);

-- L1（2026-12-14）：不可归属终态隔离表。事件缺 run 标识 / 归属不到当前 run 时落此，
-- 可观测、可追责；水位照常前进（不回滚、免毒丸）。
CREATE TABLE IF NOT EXISTS rm_terminal_quarantine (
  session_id        TEXT NOT NULL,
  terminal_event_id TEXT NOT NULL,
  reason            TEXT,
  run_id_raw        INTEGER,
  observed_at_ms    INTEGER NOT NULL DEFAULT 0,
  detail            TEXT,
  PRIMARY KEY (session_id, terminal_event_id)
);
"""

#: ``rm_terminal`` 复合键 DDL（与 :data:`RM_DDL` 内的 rm_terminal 定义逐字一致）。
#: 旧库（单键 ``session_id``）升级用：见 :func:`_ensure_rm_terminal_composite_key`。
_RM_TERMINAL_DDL = """
CREATE TABLE IF NOT EXISTS rm_terminal (
  session_id       TEXT NOT NULL,
  run_id           INTEGER NOT NULL DEFAULT 0,
  reason           TEXT NOT NULL CHECK (reason IN ('interrupted','completed','failed')),
  terminal_seq     INTEGER NOT NULL,
  terminal_event_id TEXT NOT NULL,
  interrupt_id     TEXT,
  final_message_id TEXT,
  PRIMARY KEY (session_id, run_id)
);
"""

#: 重建记录默认文件名（落在 DB 同目录；契约 §四 step 7 要求落盘）
DEFAULT_REBUILD_LOG_NAME = "readmodel_rebuild.jsonl"

_WRITE_TABLE_RE = re.compile(
    r"\b(?:INTO|UPDATE|FROM)\s+[\"'`\[]?([A-Za-z_][A-Za-z0-9_]*)", re.IGNORECASE
)
_ALLOWED_WRITE_KEYWORDS = frozenset({"INSERT", "UPDATE", "DELETE"})
_MAX_REBUILD_EVENTS = 1_000_000

#: 增量投影读侧单页上限（把 ``catch_up`` 峰值内存钉在 O(page) 而非 O(事件总数)）。
DEFAULT_CATCHUP_PAGE_SIZE = 2000

#: ``_apply_batch`` 空输入哨兵（区分"无事件"与"首个事件恰为 None"）。
_MISSING = object()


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


class _LedgerEvent(dict):
    """事件信封 dict + 账本 rowid 附件（不污染信封键集）。"""

    __slots__ = ("ledger_rowid",)

    def __init__(self, payload: Mapping[str, Any], ledger_rowid: int) -> None:
        super().__init__(payload)
        self.ledger_rowid = int(ledger_rowid)


def _anchor_data_hash(raw_data: Any) -> str:
    """事件 data 的规范化 sha256；SQL 原始字符串与已解析 dict 得到同一 hash。"""
    if isinstance(raw_data, str):
        try:
            parsed = json.loads(raw_data)
        except Exception:  # noqa: BLE001 - 非法 JSON 按原文 hash（仍可比对）
            parsed = raw_data
    else:
        parsed = raw_data
    try:
        canonical = _canonical_json(parsed)
    except Exception:  # noqa: BLE001
        canonical = repr(parsed)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _build_event_anchor(
    event_id: Any, seq: Any, event_type: Any, data: Any
) -> Optional[dict[str, Any]]:
    if event_id is None or not isinstance(event_id, str) or not event_id:
        return None
    seq_int = int(seq) if isinstance(seq, int) and not isinstance(seq, bool) else None
    return {
        "event_id": str(event_id),
        "seq": seq_int,
        "type": str(event_type) if event_type is not None else None,
        "data_hash": _anchor_data_hash(data),
    }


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
        self.db_path = db_path
        self._lock = threading.RLock()
        # mode=ro + PRAGMA query_only=ON 由 readonly.open_readonly 统一施加
        self._conn = open_readonly(db_path, busy_timeout_ms=busy_timeout_ms)
        self._guard = wrap_readonly(self._conn, mode="ro")

    @property
    def connection(self) -> ReadOnlyConnection:
        """只读门面：写语句抛 :class:`ReadOnlyViolation`（结构性拒绝）。"""
        return self._guard

    def query_only(self) -> int:
        """运行期自检：``1`` = 该连接只能读。"""
        return int(self._conn.execute("PRAGMA query_only").fetchone()[0])

    def readonly_proof(self) -> dict[str, Any]:
        """只读证据（``mode=ro`` + ``PRAGMA query_only=1`` + 写拒绝实测）。"""
        proof = self._guard.proof()
        try:
            # 探针语句被结构性拒绝（ReadOnlyViolation），不会落任何行。
            self._guard.execute("UPDATE rm_session SET state = state")
        except ReadOnlyViolation as exc:
            proof["write_rejected"] = True
            proof["write_rejected_code"] = exc.code
        else:  # pragma: no cover - 若未拒绝即为缺陷
            proof["write_rejected"] = False
        return proof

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

    def max_rowid(self) -> int:
        """账本全局行号上界（``MAX(rowid)``）。

        ``event`` 为 append-only（H13 已验证），``rowid`` 单调；该值可作为"账本是否
        前进"的 O(1) 前进信号（供 :meth:`ReadModelProjector.catch_up` 无新增时短路）。
        """
        with self._lock:
            row = self._conn.execute("SELECT COALESCE(MAX(rowid), 0) FROM event").fetchone()
        return int(row[0]) if row is not None else 0

    def projection_cursor(self) -> int:
        """读持久化全局游标（``rm_projection_cursor.last_rowid``）；表/行缺失 = 0。"""
        with self._lock:
            if not _table_exists(self._conn, "rm_projection_cursor"):
                return 0
            row = self._conn.execute(
                "SELECT last_rowid FROM rm_projection_cursor WHERE id = 1"
            ).fetchone()
        return int(row[0]) if row is not None else 0

    def event_id_at_rowid(self, rowid: int) -> Optional[str]:
        """取指定 rowid 的事件 id（游标锚点自检）；无该行 / 无 event 表 = None。"""
        with self._lock:
            if not _table_exists(self._conn, "event"):
                return None
            row = self._conn.execute(
                "SELECT event_id FROM event WHERE rowid = ?", (int(rowid),)
            ).fetchone()
        if row is None or row[0] is None:
            return None
        return str(row[0])

    def event_anchor_at_rowid(self, rowid: int) -> Optional[dict[str, Any]]:
        """取指定 rowid 的完整游标锚点（event_id + seq + type + data hash）。"""
        with self._lock:
            if not _table_exists(self._conn, "event"):
                return None
            row = self._conn.execute(
                "SELECT event_id, seq, type, data FROM event WHERE rowid = ?",
                (int(rowid),),
            ).fetchone()
        if row is None:
            return None
        return _build_event_anchor(
            row["event_id"], row["seq"], row["type"], row["data"]
        )

    def iter_unprojected(
        self,
        page_size: int = DEFAULT_CATCHUP_PAGE_SIZE,
        after_rowid: Optional[int] = None,
    ) -> Iterator[dict[str, Any]]:
        """按全局 rowid 游标产出**尚未被增量游标看过**的事件。

        Leaf K（2026-12-15）：``event`` append-only、rowid 单调；新增事件只追加在尾部，
        因此增量扫描只需 ``WHERE e.rowid > ? ORDER BY e.rowid ASC LIMIT ?``（keyset by
        rowid，O(新增)）。per-aggregate 的幂等 / 乱序跳过语义仍由 :meth:`_apply_locked`
        查询 ``rm_watermark`` 承担，不在此 SQL 侧 JOIN 水位（旧 ``LEFT JOIN`` 无法用
        ``(aggregate_id, seq)`` 索引跳过任何已投影前缀，715k 事件 0 未投影仍全索引扫描）。

        ``after_rowid`` 缺省时读本库 ``rm_projection_cursor``（无表/行 = 0）。
        event-only / 冷重建源（无 ``rm_watermark`` 表）保持**全量** keyset 语义：
        忽略游标从 rowid 0 起全量产出，不因游标跳过任何事件。只读账本，不写账本。
        """
        has_watermark = _table_exists(self._conn, "rm_watermark")
        if not has_watermark:
            cursor = 0
        elif after_rowid is None:
            cursor = self.projection_cursor()
        else:
            cursor = max(0, int(after_rowid))
        anchor = int(cursor)
        select_sql = (
            "SELECT e.rowid AS _rm_rowid, e.* FROM event e"
            " WHERE e.rowid > ? ORDER BY e.rowid ASC LIMIT ?"
        )
        while True:
            with self._lock:
                rows = self._conn.execute(
                    select_sql, (anchor, int(page_size))
                ).fetchall()
                if not rows:
                    return
                anchor = int(rows[-1]["_rm_rowid"])
                done = len(rows) < page_size
            for row in rows:
                yield _LedgerEvent(_row_to_event(row), int(row["_rm_rowid"]))
            if done:
                return

    def iter_unprojected_legacy(
        self, page_size: int = DEFAULT_CATCHUP_PAGE_SIZE
    ) -> Iterator[dict[str, Any]]:
        """老库一次性迁移用：旧 ``LEFT JOIN rm_watermark`` 只产出真正未投影事件。

        仅当 ``rm_projection_cursor`` 尚未建立且库已有水位时由投影器调用一次；
        全量索引扫描在 SQL 侧完成（0 未投影时 ~0.5–1.7s，不进入 Python 逐条 JSON 解析），
        之后落到全局 rowid 游标 O(新增) 路径。语义与旧 D1 增量查询一致。
        """
        has_watermark = _table_exists(self._conn, "rm_watermark")
        if has_watermark:
            select_head = (
                "SELECT e.* FROM event e"
                " LEFT JOIN rm_watermark w ON e.aggregate_id = w.aggregate_id"
                " WHERE e.seq > COALESCE(w.projected_seq, -1)"
            )
        else:
            select_head = "SELECT e.* FROM event e WHERE 1 = 1"
        anchor: Optional[tuple[str, int]] = None
        while True:
            with self._lock:
                if anchor is None:
                    rows = self._conn.execute(
                        select_head + " ORDER BY e.aggregate_id ASC, e.seq ASC LIMIT ?",
                        (int(page_size),),
                    ).fetchall()
                else:
                    rows = self._conn.execute(
                        select_head
                        + " AND (e.aggregate_id > ? OR (e.aggregate_id = ? AND e.seq > ?))"
                        " ORDER BY e.aggregate_id ASC, e.seq ASC LIMIT ?",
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
        cold_source: Optional[EventReadPort] = None,
        busy_timeout_ms: int = 5000,
        rebuild_log_path: Optional[str] = None,
        journal_mode: str = "WAL",
    ) -> None:
        self.db_path = db_path
        self._lock = threading.RLock()
        self._closed = False
        self.stats: dict[str, int] = {"applied": 0, "skipped_out_of_order": 0}
        #: C2 / G14：批事务观测（additive；不改 ``stats`` 形状 / 语义）。
        self.catch_up_rounds = 0
        self.last_batch: dict[str, int] = {"applied": 0, "skipped_out_of_order": 0}
        #: D1 增量投影：上次成功 catch_up 时的账本 ``MAX(rowid)``（无新增时 O(1) 短路）。
        self._last_ledger_rowid: Optional[int] = None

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
        self._ensure_rm_session_axes_columns()
        self._ensure_rm_terminal_composite_key()
        self._ensure_projection_cursor_columns()
        self._ensure_projection_cursor()
        # 旧库 → 新四轴映射（幂等；只改本次映射需要的行）。先补列、再跑迁移。
        migrate_session_axes(self._conn)

        self._source: EventReadPort = (
            event_source
            if event_source is not None
            else LedgerReadConnection(db_path, busy_timeout_ms=busy_timeout_ms)
        )
        #: 冷面只读端口（duck-typed：只需 ``iter_events`` / ``max_seq``）。
        #: 本包**不 import** ``cold`` 实现细节；由装配方注入（组 B ``ColdReadPort`` 即可）。
        self._cold_source: Optional[EventReadPort] = cold_source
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

    @property
    def cold_source(self) -> Optional[EventReadPort]:
        return self._cold_source

    def attach_cold_source(self, cold_source: EventReadPort) -> None:
        """注入冷面只读端口（duck-typed：``iter_events`` / ``max_seq``）。"""
        if not (callable(getattr(cold_source, "iter_events", None))
                and callable(getattr(cold_source, "max_seq", None))):
            raise ProjectionError(
                "READMODEL_BAD_COLD_PORT",
                "cold source must expose iter_events()/max_seq() (duck-typed EventReadPort)",
            )
        self._cold_source = cold_source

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

    def _ensure_rm_session_axes_columns(self) -> None:
        """旧库就地补 ``rm_session`` 的模块17 四轴 additive 列（仿 ``_ensure_rm_message_columns``）。

        纯 additive：不删列、不改既有列类型；新库由 :data:`RM_DDL` 直接建出。
        """
        _ensure_session_axes_columns(self._conn)

    def _ensure_rm_terminal_composite_key(self) -> None:
        """旧库 ``rm_terminal`` 单键 → 复合键 ``(session_id, run_id)``（2.0.0 对齐）。"""
        _ensure_rm_terminal_composite_key(self._conn)

    def _ensure_projection_cursor_columns(self) -> None:
        """老库 ``rm_projection_cursor`` additive 补列（HK 完整锚点字段）。"""
        existing = {
            row["name"]
            for row in self._conn.execute("PRAGMA table_info(rm_projection_cursor)")
        }
        for column, decl in (
            ("last_seq", "INTEGER"),
            ("last_type", "TEXT"),
            ("last_data_hash", "TEXT"),
        ):
            if column not in existing:
                self._conn.execute(
                    f'ALTER TABLE "rm_projection_cursor" ADD COLUMN "{column}" {decl}'
                )

    def _ensure_projection_cursor(self) -> None:
        """确保单行游标存在（老库迁移入口）：初始 0，首次 catch_up 全量一次后推进。"""
        self._write(
            "INSERT OR IGNORE INTO rm_projection_cursor (id, last_rowid, last_event_id)"
            " VALUES (1, 0, NULL)"
        )

    def migrate_session_axes(self) -> int:
        """旧库 → 四轴映射（幂等、可重跑）；返回本次实际改动的行数合计。"""
        return migrate_session_axes(self._conn)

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
        """批量投影（**单事务**；与 :meth:`catch_up` 同语义）。"""
        return self._apply_batch(events)

    def catch_up(self) -> dict[str, int]:
        """从账本读侧**增量**补齐尚未投影的事件。

        Leaf K（2026-12-15）：SQL 读侧走**全局 rowid 追加游标**
        （``rm_projection_cursor`` + ``WHERE e.rowid > ? ORDER BY e.rowid ASC``）：
        - 已追平时读取 ``MAX(rowid)`` 与游标（+锚点 event_id）O(1) 短路；
        - 新增 N 条只读 N 条（O(新增)），不再对全历史 ``LEFT JOIN rm_watermark`` 全扫；
        - 游标推进与投影在**同一 ``BEGIN IMMEDIATE`` 写事务**内原子提交/回滚；异常时
          水位与游标一起回滚，重启从头重做不丢不重；
        - per-aggregate 幂等/乱序语义仍由 ``_apply_locked`` 的 ``rm_watermark`` 承担；
        - 无 ``iter_unprojected`` 的通用 EventReadPort（冷面 / StoreReadAdapter）保持
          旧的水位过滤全量语义（:meth:`_catch_up_generic`）。
        """
        probe = getattr(self._source, "iter_unprojected", None)
        if callable(probe):
            return self._catch_up_sql(probe)
        return self._catch_up_generic()

    def _catch_up_generic(self) -> dict[str, int]:
        """通用 EventReadPort 回退（无 SQL 游标）：保持旧 MAX(rowid) 内存短路语义。"""
        signal = self._ledger_rowid_signal()
        if (
            signal is not None
            and self._last_ledger_rowid is not None
            and signal == self._last_ledger_rowid
        ):
            self.catch_up_rounds += 1
            self.last_batch = {"applied": 0, "skipped_out_of_order": 0}
            return {"applied": 0, "skipped_out_of_order": 0}
        result = self._apply_batch(self._iter_unprojected())
        self._last_ledger_rowid = signal
        return result

    @staticmethod
    def _empty_cursor_state() -> dict[str, Any]:
        return {
            "rowid": 0, "event_id": None, "seq": None,
            "type": None, "data_hash": None,
        }

    def _projection_cursor_state_locked(self) -> dict[str, Any]:
        row = self._conn.execute(
            "SELECT last_rowid, last_event_id, last_seq, last_type, last_data_hash"
            " FROM rm_projection_cursor WHERE id = 1"
        ).fetchone()
        if row is None:
            return self._empty_cursor_state()

        def _col(name: str, index: int):
            return row[name] if isinstance(row, sqlite3.Row) else row[index]

        last_rowid = _col("last_rowid", 0)
        last_event_id = _col("last_event_id", 1)
        last_seq = _col("last_seq", 2)
        last_type = _col("last_type", 3)
        last_data_hash = _col("last_data_hash", 4)
        return {
            "rowid": int(last_rowid) if last_rowid is not None else 0,
            "event_id": str(last_event_id) if last_event_id is not None else None,
            "seq": (int(last_seq)
                    if isinstance(last_seq, int) and not isinstance(last_seq, bool)
                    else None),
            "type": str(last_type) if last_type is not None else None,
            "data_hash": str(last_data_hash) if last_data_hash is not None else None,
        }

    def _set_projection_cursor_locked(
        self, last_rowid: int, last_event_id: Optional[str],
        last_seq: Optional[int] = None, last_type: Optional[str] = None,
        last_data_hash: Optional[str] = None,
    ) -> None:
        self._write(
            "INSERT INTO rm_projection_cursor"
            " (id, last_rowid, last_event_id, last_seq, last_type, last_data_hash)"
            " VALUES (1, ?, ?, ?, ?, ?)"
            " ON CONFLICT(id) DO UPDATE SET"
            "   last_rowid = excluded.last_rowid,"
            "   last_event_id = excluded.last_event_id,"
            "   last_seq = excluded.last_seq,"
            "   last_type = excluded.last_type,"
            "   last_data_hash = excluded.last_data_hash",
            (max(0, int(last_rowid)), last_event_id, last_seq, last_type,
             last_data_hash),
        )

    def _write_cursor_anchor_locked(
        self, last_rowid: int, anchor: Optional[Mapping[str, Any]]
    ) -> None:
        data = anchor if isinstance(anchor, Mapping) else {}
        seq = data.get("seq")
        if not isinstance(seq, int) or isinstance(seq, bool):
            seq = None
        event_id = data.get("event_id")
        event_type = data.get("type")
        data_hash = data.get("data_hash")
        self._set_projection_cursor_locked(
            int(last_rowid),
            str(event_id) if isinstance(event_id, str) and event_id else None,
            seq,
            str(event_type) if isinstance(event_type, str) and event_type else None,
            str(data_hash) if isinstance(data_hash, str) and data_hash else None,
        )

    def _ledger_event_id_at_rowid(self, rowid: int) -> Optional[str]:
        """按 rowid 取事件 id（source 优先，否则本地 event 表；无则 None）。"""
        probe = getattr(self._source, "event_id_at_rowid", None)
        if callable(probe):
            try:
                return probe(int(rowid))
            except Exception:  # noqa: BLE001 - 锚点探测失败按不匹配保守处理
                return None
        if _table_exists(self._conn, "event"):
            row = self._conn.execute(
                "SELECT event_id FROM event WHERE rowid = ?", (int(rowid),)
            ).fetchone()
            if row is not None and row[0] is not None:
                return str(row[0])
        return None

    def _ledger_event_anchor_at_rowid(self, rowid: int) -> Optional[dict[str, Any]]:
        """完整锚点：source.event_anchor_at_rowid 优先，否则本地 event 表回退。"""
        probe = getattr(self._source, "event_anchor_at_rowid", None)
        if callable(probe):
            try:
                anchor = probe(int(rowid))
            except Exception:  # noqa: BLE001 - 锚点探测失败按不匹配保守处理
                return None
            if isinstance(anchor, Mapping):
                return dict(anchor)
            return None
        if _table_exists(self._conn, "event"):
            try:
                row = self._conn.execute(
                    "SELECT event_id, seq, type, data FROM event WHERE rowid = ?",
                    (int(rowid),),
                ).fetchone()
            except Exception:  # noqa: BLE001
                return None
            if row is not None:
                return _build_event_anchor(
                    row["event_id"], row["seq"], row["type"], row["data"]
                )
        return None

    def _cursor_state_is_valid(self, cursor_state: Mapping[str, Any]) -> bool:
        """游标锚点自检：每轮 catch_up 都必须成立，否则视为 rewind/重写并重置。

        - ``rowid <= 0`` 且锚点字段全空 = 未初始化 / 无事件，合法；
        - ``rowid > 0`` 必须能在账本同 rowid 上取到**完全相同**的
          ``event_id + seq + type + data_hash``：缺行 / rowid 复用 / 同 event_id
          但内容不同 / 旧库缺锚点字段均为不匹配 → 触发重扫。
        """
        rowid = int(cursor_state.get("rowid") or 0)
        event_id = cursor_state.get("event_id")
        seq = cursor_state.get("seq")
        event_type = cursor_state.get("type")
        data_hash = cursor_state.get("data_hash")
        if rowid <= 0:
            return (
                event_id is None and seq is None
                and event_type is None and data_hash is None
            )
        if not isinstance(event_id, str) or not event_id:
            return False
        if not isinstance(seq, int) or isinstance(seq, bool):
            return False
        if not isinstance(event_type, str) or not event_type:
            return False
        if not isinstance(data_hash, str) or not data_hash:
            return False
        current = self._ledger_event_anchor_at_rowid(rowid)
        if not isinstance(current, Mapping):
            return False
        return (
            current.get("event_id") == event_id
            and current.get("seq") == seq
            and current.get("type") == event_type
            and current.get("data_hash") == data_hash
        )

    def _rm_has_watermarks_locked(self) -> bool:
        row = self._conn.execute("SELECT 1 FROM rm_watermark LIMIT 1").fetchone()
        return row is not None

    @staticmethod
    def _probe_accepts_after_rowid(probe) -> bool:
        try:
            params = inspect.signature(probe).parameters
        except (TypeError, ValueError):
            return False
        return "after_rowid" in params or any(
            p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()
        )

    def _iter_unprojected_sql(self, probe, after_rowid: int) -> Iterator[Mapping[str, Any]]:
        """调用 source.iter_unprojected；兼容不接受 after_rowid 的旧包装器。"""
        if self._probe_accepts_after_rowid(probe):
            yield from probe(after_rowid=int(after_rowid))
            return
        yield from probe()

    def _catch_up_sql(self, probe) -> dict[str, int]:
        signal = self._ledger_rowid_signal()
        result = {"applied": 0, "skipped_out_of_order": 0}
        probe_accepts_after_rowid = self._probe_accepts_after_rowid(probe)
        with self._lock:
            if self._closed:
                raise RuntimeError("ReadModelProjector is closed")
            cursor_state = self._projection_cursor_state_locked()
            cursor_rowid = int(cursor_state["rowid"])
            if (
                signal is not None
                and cursor_rowid == signal
                and self._cursor_state_is_valid(cursor_state)
            ):
                # 账本未前进 + 游标锚点匹配 ⇒ O(1) 短路（不读 event 行、不开写事务）。
                self.catch_up_rounds += 1
                self.last_batch = dict(result)
                self._last_ledger_rowid = signal
                return result
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                cursor_state = self._projection_cursor_state_locked()
                cursor_rowid = int(cursor_state["rowid"])
                cursor_event_id = cursor_state.get("event_id")
                tx_signal = self._ledger_rowid_signal()
                if tx_signal is None:
                    tx_signal = signal
                # 每轮都校验完整锚点：rewind/purge 删尾后新事件复用旧 rowid（缺行 /
                # 不同 event_id / 同 event_id 但 seq/type/data 不同）或 MAX(rowid)
                # 回退时，旧游标不再安全 → 重置为 0 重扫补齐。
                anchor_valid = self._cursor_state_is_valid(cursor_state)
                needs_rescan = (not anchor_valid) or (
                    tx_signal is not None and cursor_rowid > tx_signal
                )
                is_fresh = cursor_rowid == 0 and cursor_event_id is None
                legacy_probe = getattr(self._source, "iter_unprojected_legacy", None)
                use_legacy_rescan = (
                    callable(legacy_probe)
                    and getattr(self._source, "db_path", None) == self.db_path
                    and tx_signal is not None
                    and tx_signal > 0
                    and self._rm_has_watermarks_locked()
                    and (is_fresh or needs_rescan)
                )
                # R2-B：包装 source 不支持 after_rowid 且无 legacy 时，游标重置/失效
                # （含 rewind 归零后已有水位）不得调用无参 probe()（其内部持久化游标
                # 不可信）→ 经 iter_events 全量重放（按 rm_watermark 过滤已投影前缀）。
                fresh_with_existing_watermarks = (
                    is_fresh and self._rm_has_watermarks_locked()
                )
                full_replay_fallback = (
                    (needs_rescan or fresh_with_existing_watermarks)
                    and not use_legacy_rescan
                    and not probe_accepts_after_rowid
                )
                if needs_rescan:
                    after_rowid = 0
                    last_rowid = 0
                    last_anchor: dict[str, Any] = {}
                else:
                    after_rowid = cursor_rowid
                    last_rowid = cursor_rowid
                    last_anchor = {
                        "event_id": cursor_event_id,
                        "seq": cursor_state.get("seq"),
                        "type": cursor_state.get("type"),
                        "data_hash": cursor_state.get("data_hash"),
                    }
                if use_legacy_rescan:
                    # 老库一次性迁移 或 rewind/重写后的补齐：旧 LEFT JOIN 水位过滤扫描
                    # （SQL 侧过滤已投影前缀；应用完后游标落到当前 MAX(rowid) 锚点）。
                    for raw in legacy_probe():
                        status = self._apply_locked(_validate_event(raw))
                        result[status] += 1
                    anchor = self._ledger_event_anchor_at_rowid(int(tx_signal))
                    if isinstance(anchor, Mapping):
                        last_rowid = int(tx_signal)
                        last_anchor = dict(anchor)
                    else:
                        last_rowid = 0
                        last_anchor = {}
                elif full_replay_fallback:
                    # 全量重放（按 rm_watermark 过滤已投影前缀）：不假定包装器支持
                    # 增量/游标语义；rewind 已回退水位、purge 已删该聚合水位，故不漏。
                    for raw in self._iter_unprojected():
                        status = self._apply_locked(_validate_event(raw))
                        result[status] += 1
                    if tx_signal is not None and tx_signal > 0:
                        anchor = self._ledger_event_anchor_at_rowid(int(tx_signal))
                        if isinstance(anchor, Mapping):
                            last_rowid = int(tx_signal)
                            last_anchor = dict(anchor)
                        else:
                            last_rowid = 0
                            last_anchor = {}
                    else:
                        last_rowid = 0
                        last_anchor = {}
                else:
                    for raw in self._iter_unprojected_sql(probe, after_rowid):
                        validated = _validate_event(raw)
                        rowid_raw = getattr(raw, "ledger_rowid", None)
                        if isinstance(rowid_raw, int) and not isinstance(rowid_raw, bool):
                            anchor = _build_event_anchor(
                                raw.get("event_id"), raw.get("seq"), raw.get("type"),
                                raw.get("data"),
                            )
                            if anchor is not None:
                                last_rowid = int(rowid_raw)
                                last_anchor = anchor
                        status = self._apply_locked(validated)
                        result[status] += 1
                self._write_cursor_anchor_locked(last_rowid, last_anchor)
                self._conn.execute("COMMIT")
            except BaseException:
                if self._conn.in_transaction:
                    self._conn.execute("ROLLBACK")
                raise
            self.stats["applied"] += result["applied"]
            self.stats["skipped_out_of_order"] += result["skipped_out_of_order"]
            self._last_ledger_rowid = signal
            self.catch_up_rounds += 1
            self.last_batch = dict(result)
            return result

    def _ledger_rowid_signal(self) -> Optional[int]:
        """账本前进信号（``MAX(rowid)``）；源不支持 / 失败 → ``None``（退回正常增量）。"""
        probe = getattr(self._source, "max_rowid", None)
        if not callable(probe):
            return None
        try:
            return int(probe())
        except Exception:
            return None

    def _iter_unprojected(self) -> Iterator[Mapping[str, Any]]:
        """通用 EventReadPort 未投影过滤（按已提交水位；O(全量) 回退路径）。"""
        watermarks = self._watermark_map()
        for event in self._source.iter_events():
            aggregate_id = event.get("aggregate_id")
            seq = event.get("seq")
            if (
                isinstance(aggregate_id, str)
                and isinstance(seq, int)
                and not isinstance(seq, bool)
                and seq <= watermarks.get(aggregate_id, -1)
            ):
                continue
            yield event

    def _watermark_map(self) -> dict[str, int]:
        rows = self._conn.execute(
            "SELECT aggregate_id, projected_seq FROM rm_watermark"
        ).fetchall()
        return {str(row["aggregate_id"]): int(row["projected_seq"]) for row in rows}

    def _apply_batch(self, events: Iterable[Mapping[str, Any]]) -> dict[str, int]:
        """增量 + 流式单事务批量 ``_apply_locked``（有界内存）。

        与旧实现差异：不再 ``validated = [_validate_event(e) for e in events]``
        **全量物化**；改为逐条「校验 → 应用」在同一写事务内流式完成，峰值内存 ≈
        单条事件 + 读侧单页（页大小由 :meth:`LedgerReadConnection.iter_unprojected`
        钉住），与账本总事件数解耦。空输入不进入写事务（no-op O(1)）。
        """
        result = {"applied": 0, "skipped_out_of_order": 0}
        iterator = iter(events)
        first = next(iterator, _MISSING)
        with self._lock:
            if self._closed:
                raise RuntimeError("ReadModelProjector is closed")
            if first is _MISSING:
                self.catch_up_rounds += 1
                self.last_batch = dict(result)
                return result
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                for raw in itertools.chain((first,), iterator):
                    status = self._apply_locked(_validate_event(raw))
                    result[status] += 1
                self._conn.execute("COMMIT")
            except BaseException:
                if self._conn.in_transaction:
                    self._conn.execute("ROLLBACK")
                raise
            self.stats["applied"] += result["applied"]
            self.stats["skipped_out_of_order"] += result["skipped_out_of_order"]
        self.catch_up_rounds += 1
        self.last_batch = dict(result)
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
        elif event_type == EVENT_SESSION_STATUS:
            self._on_session_status(event)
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
        elif event_type == EVENT_PART_TEXT_DELTA:
            self._on_part_text_delta(event)
        elif event_type == EVENT_PART_TEXT_STARTED:
            self._on_part_text_started(event)
        elif event_type == EVENT_PART_TEXT_ENDED:
            self._on_part_text_ended(event)
        elif event_type == EVENT_PART_REASONING:
            self._on_part_reasoning(event)
        elif event_type == EVENT_PART_REASONING_STARTED:
            self._on_part_reasoning_started(event)
        elif event_type == EVENT_PART_REASONING_DELTA:
            self._on_part_reasoning_delta(event)
        elif event_type == EVENT_PART_REASONING_ENDED:
            self._on_part_reasoning_ended(event)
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
            " updated_at_ms, terminal_reason, terminal_event_id, lifecycle, liveness,"
            " suspend_kind, run_id, run_start_seq, terminal_locked, terminal_resumable)"
            " VALUES (?, 'idle', 0, ?, ?, ?, ?, NULL, NULL, 'starting', NULL, NULL, 0, 0, 0, NULL)"
            " ON CONFLICT(session_id) DO UPDATE SET"
            "   state = 'idle', lifecycle = 'starting', liveness = NULL, suspend_kind = NULL,"
            "   run_id = 0, run_start_seq = 0, terminal_locked = 0, terminal_resumable = NULL,"
            "   version = 0, seq = excluded.seq, agent = excluded.agent,"
            "   created_at_ms = excluded.created_at_ms, updated_at_ms = excluded.updated_at_ms,"
            "   terminal_reason = NULL, terminal_event_id = NULL"
            # V1/V2：仅「原始未启动态」才复位；已锁存终态或已开 run 的重放 created 不得
            # 复位 lifecycle/terminal_locked/run_id/terminal_reason（终端单调锁存 + run 单调）。
            " WHERE rm_session.terminal_locked = 0 AND rm_session.run_id = 0",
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
        row = self._read(
            "SELECT version, terminal_locked FROM rm_session WHERE session_id = ?",
            (aggregate_id,),
        )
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
        if int(row["terminal_locked"]) == 1:
            # 终端单调锁存：仅推进水位，绝不改 state/terminal_reason/四轴列。
            self._write(
                "UPDATE rm_session SET version = ?, seq = ?, updated_at_ms = ?"
                " WHERE session_id = ?",
                (int(version), int(event["seq"]), int(updated), aggregate_id),
            )
            return
        if state == "terminal":
            effective_reason = terminal_reason or "interrupted"
            resumable = _terminal_resumable_cell(data, effective_reason)
            self._write(
                "UPDATE rm_session SET state = 'terminal', lifecycle = ?, terminal_locked = 1,"
                " terminal_resumable = ?, terminal_reason = COALESCE(?, terminal_reason),"
                " liveness = NULL, suspend_kind = NULL, version = ?, seq = ?, updated_at_ms = ?"
                " WHERE session_id = ?",
                (
                    effective_reason,
                    resumable,
                    terminal_reason,
                    int(version),
                    int(event["seq"]),
                    int(updated),
                    aggregate_id,
                ),
            )
            return
        lifecycle = "starting" if state == "idle" else "running"
        self._write(
            "UPDATE rm_session SET state = ?, lifecycle = ?, version = ?, seq = ?, updated_at_ms = ?,"
            " terminal_reason = COALESCE(?, terminal_reason) WHERE session_id = ?",
            (state, lifecycle, int(version), int(event["seq"]), int(updated), terminal_reason,
             aggregate_id),
        )

    def _on_session_status(self, event: Mapping[str, Any]) -> None:
        """``session.status`` → 更新 ``rm_session`` 的真实生命周期（模块17 #4 / C3）。

        执行面实际落账的是 ``session.status``（``busy`` / ``idle``[+reason]），旧投影器只认
        ``session.state_changed``（全库 0 条），导致 ``rm_session.state`` 冻结、``updated_at_ms``
        不前进。本处理器消费真实状态：

        - ``busy`` → ``state='busy'``（对应 SessionLifecycle ``running``）；
        - ``idle`` → ``state='idle'``（含 ``reason=lease_expired`` 的回收；**非终态**，
          不写 ``terminal``——传输/租约永不写会话终态，B1）；
        - ``version``：status 事件不携 version → 取 ``current+1``（单调，重建确定性一致）；
        - ``updated_at_ms`` = 事件 ``appended_at_ms``（修「不更新」）。

        ``terminal`` 只能由 ``session.terminal`` 写；本处理器拒绝把 ``terminal`` 当 status 投影。
        """
        data = _event_data(event)
        aggregate_id = event["aggregate_id"]
        status = data.get("status")
        if status not in ("idle", "busy", "running"):
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD",
                "session.status.status must be idle|busy|running",
                {"status": status},
            )
        liveness = data.get("liveness")
        if liveness is not None and liveness not in LIVENESS_VALUES:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD",
                "session.status.liveness must be active|suspended|stalled",
                {"liveness": liveness},
            )
        suspend_kind = data.get("suspend_kind")
        if suspend_kind is not None and suspend_kind not in SUSPEND_KINDS:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD",
                "session.status.suspend_kind must be task|question|io|phase",
                {"suspend_kind": suspend_kind},
            )
        # liveness 取值域外的 suspended 必带合法 suspend_kind（组级包 §0.2）。
        if liveness == "suspended" and suspend_kind is None:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD",
                "session.status liveness=suspended requires suspend_kind",
                {"aggregate_id": aggregate_id, "seq": int(event["seq"])},
            )
        # GF1：suspend_kind 非空 ⇒ liveness=suspended（schema allOf）。反向（idle+kind /
        # active+kind / stalled+kind）一律拒绝，不静默归一 None（掩盖上游写者缺陷）。
        if suspend_kind is not None and liveness != "suspended":
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD",
                "session.status suspend_kind requires liveness=suspended",
                {
                    "aggregate_id": aggregate_id,
                    "seq": int(event["seq"]),
                    "status": status,
                    "liveness": liveness,
                    "suspend_kind": suspend_kind,
                },
            )
        # GF1 收紧（schema allOf：status=idle ⇒ liveness 必须 null）：idle 携非空 liveness
        # 一律拒绝（busy/running 才允许进度子轴），不静默丢弃。
        if status not in ("busy", "running") and liveness is not None:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD",
                "session.status status=idle forbids liveness",
                {
                    "aggregate_id": aggregate_id,
                    "seq": int(event["seq"]),
                    "status": status,
                    "liveness": liveness,
                },
            )
        self._require_session(aggregate_id, EVENT_SESSION_STATUS, int(event["seq"]))
        row = self._read(
            "SELECT version, terminal_locked, lifecycle FROM rm_session WHERE session_id = ?",
            (aggregate_id,),
        )
        current_version = int(row["version"])
        version = current_version + 1
        updated = _opt_int(event.get("appended_at_ms")) or 0
        if int(row["terminal_locked"]) == 1:
            # 终端单调锁存：status 绝不回退终态；仅水位前进（version/seq/updated_at）。
            self._write(
                "UPDATE rm_session SET version = ?, seq = ?, updated_at_ms = ?"
                " WHERE session_id = ?",
                (int(version), int(event["seq"]), int(updated), aggregate_id),
            )
            return
        if status in ("busy", "running"):
            state = "busy"
            lifecycle = "running"
            liveness_effective = "active" if liveness is None else liveness
            suspend_effective = suspend_kind if liveness_effective == "suspended" else None
        else:
            # idle ⇒ lifecycle='starting'（裁决 §4.2-2 A）：使 state 派生自洽
            # （starting→idle），消除 lifecycle=running + state=idle 缝隙；无进度子轴。
            state = "idle"
            lifecycle = "starting"
            liveness_effective = None
            suspend_effective = None
        self._write(
            "UPDATE rm_session SET state = ?, lifecycle = ?, liveness = ?, suspend_kind = ?,"
            " version = ?, seq = ?, updated_at_ms = ? WHERE session_id = ?",
            (
                state,
                lifecycle,
                liveness_effective,
                suspend_effective,
                int(version),
                int(event["seq"]),
                int(updated),
                aggregate_id,
            ),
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
                # 首义胜：重复 message_id 不得改写首次创建 seq/created_at_ms（排序按创建序）。
                " ON CONFLICT(message_id) DO UPDATE SET"
                "   session_id = excluded.session_id, role = excluded.role",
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
        # 隐藏压缩 opener（compaction=True）：不建 rm_message（UI 读面不可见），也不触发 resume。
        if data.get("compaction"):
            return
        aggregate_id = event["aggregate_id"]
        message_id = data.get("message_id")
        if not isinstance(message_id, str) or not message_id:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD",
                f"{event['type']}.message_id required",
                {"data": data},
            )
        self._require_session(aggregate_id, str(event["type"]), int(event["seq"]))
        # 新 run 起点：真实 user 消息（非 compaction opener）在锁存终态之后出现 = resume/新 prompt。
        if role == "user":
            self._open_new_run_for_user_message(aggregate_id)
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
                # 首义胜：stub→message.assistant 合并只更新内容/元数据，不得改写首次创建
                # seq / created_at_ms（否则流式消息会被推到轮末事件位置，破坏消息顺序）。
                " ON CONFLICT(message_id) DO UPDATE SET"
                "   session_id = excluded.session_id, role = excluded.role,"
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

    def _open_new_run_for_user_message(self, aggregate_id: str) -> None:
        """真实 user 消息 = run opener：锁存终态之后的 user 消息开启新 run。

        resume / 新 prompt：``run_id+1``、解锁、``lifecycle='starting'``、``state='idle'``、
        终态列清空；随后 ``session.status(busy|running)`` 走正常 running 映射。
        未锁存但 ``lifecycle`` 为 NULL（旧库异常）时回填 ``starting``。仅 user 角色调用
        （assistant / compaction opener 不触发，调用点已排除）。
        """
        row = self._read(
            "SELECT terminal_locked, lifecycle, seq, run_id FROM rm_session"
            " WHERE session_id = ?",
            (aggregate_id,),
        )
        if row is None:
            return
        if int(row["terminal_locked"]) == 1:
            # canonical 边界制：新 run 的 run_start_seq = 上一个终态事件 seq（与
            # event_run_terminal.run_start_seq 同源）。终态后若有 locked status 推进
            # rm_session.seq，仍以 rm_terminal.terminal_seq 为准；无终态行时回退 seq。
            boundary = int(row["seq"])
            terminal_row = self._read(
                "SELECT terminal_seq FROM rm_terminal WHERE session_id = ? AND run_id = ?",
                (aggregate_id, int(row["run_id"])),
            )
            if terminal_row is not None:
                boundary = int(terminal_row["terminal_seq"])
            self._write(
                "UPDATE rm_session SET run_id = run_id + 1, terminal_locked = 0,"
                " lifecycle = 'starting', state = 'idle', terminal_reason = NULL,"
                " terminal_resumable = NULL, liveness = NULL, suspend_kind = NULL,"
                " run_start_seq = ?"
                " WHERE session_id = ?",
                (int(boundary), aggregate_id),
            )
        elif row["lifecycle"] is None:
            self._write(
                "UPDATE rm_session SET lifecycle = 'starting' WHERE session_id = ?",
                (aggregate_id,),
            )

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

    def _ensure_message_stub(self, event: Mapping[str, Any], message_id: str,
                             *, role: str = "assistant") -> None:
        """为「先于 message.assistant 到达」的流式 part 事件建骨架 rm_message 行。

        E2 / G06：delta_sink 为拿到首可见把 ``part.text.started/delta/ended`` 先落账，
        而 ``message.assistant`` 在轮末（携 usage/latency）才落；投影需先有 message 行，
        否则 ``_upsert_part`` 的 orphan 守卫会拒绝。骨架仅补 (message_id, session_id,
        role, seq, created_at_ms)；随后 ``message.assistant`` 按 message_id upsert 覆盖
        role/content/data/seq，不留重复行。已存在则 no-op（幂等）。
        """
        existing = self._read(
            "SELECT session_id FROM rm_message WHERE message_id = ?", (message_id,))
        if existing is not None:
            return
        self._require_session(event["aggregate_id"], str(event["type"]), int(event["seq"]))
        created = _opt_int(event.get("appended_at_ms")) or 0
        try:
            self._write(
                "INSERT INTO rm_message (message_id, session_id, role, seq, created_at_ms)"
                " VALUES (?, ?, ?, ?, ?)"
                " ON CONFLICT(message_id) DO NOTHING",
                (message_id, event["aggregate_id"], role, int(event["seq"]), int(created)),
            )
        except sqlite3.IntegrityError as exc:
            raise ProjectionError(
                "PROJECTION_UNIQUE_SEQ",
                "rm_message UNIQUE(session_id, seq) violated while stubbing streaming part",
                {"aggregate_id": event["aggregate_id"], "message_id": message_id,
                 "seq": int(event["seq"])},
            ) from exc

    def _read_text_part(self, part_id: str, part_type: str = "text") -> dict:
        row = self._read("SELECT type, data FROM rm_part WHERE part_id = ?", (part_id,))
        if row is None or row["type"] != part_type:
            return {"text": "", "deltas": 0, "last_index": None, "ended": False}
        try:
            prev = json.loads(row["data"])
        except (TypeError, ValueError):
            prev = None
        out = {"text": "", "deltas": 0, "last_index": None, "ended": False}
        if isinstance(prev, dict):
            if isinstance(prev.get("text"), str):
                out["text"] = prev["text"]
            if isinstance(prev.get("deltas"), int) and not isinstance(prev.get("deltas"), bool):
                out["deltas"] = prev["deltas"]
            if isinstance(prev.get("last_index"), int) and not isinstance(prev.get("last_index"), bool):
                out["last_index"] = prev["last_index"]
            out["ended"] = bool(prev.get("ended"))
        return out

    def _on_part_text_started(self, event: Mapping[str, Any]) -> None:
        """``part.text.started`` → 建 message 骨架 + 空 text part（幂等）。

        幂等键 (message_id, part_id)；已 ended 则忽略（双形互斥终态）。
        """
        data = _event_data(event)
        part_id = data.get("part_id")
        message_id = data.get("message_id")
        if not isinstance(part_id, str) or not part_id:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD", "part.text.started requires part_id", {"data": data})
        if not isinstance(message_id, str) or not message_id:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD", "part.text.started requires message_id", {"data": data})
        role = data.get("role") if isinstance(data.get("role"), str) else "assistant"
        self._ensure_message_stub(event, message_id, role=role)
        prev = self._read_text_part(part_id)
        if prev.get("ended"):
            return
        payload = {"text": prev.get("text") or "", "streaming": True, "started": True}
        self._upsert_part(
            event, part_id=part_id, message_id=message_id, part_type="text",
            part_seq=int(event["seq"]), payload=payload,
        )

    def _on_part_text_ended(self, event: Mapping[str, Any]) -> None:
        """``part.text.ended`` → 关闭该 part（携全文快照；幂等）。"""
        data = _event_data(event)
        part_id = data.get("part_id")
        message_id = data.get("message_id")
        if not isinstance(part_id, str) or not part_id:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD", "part.text.ended requires part_id", {"data": data})
        if not isinstance(message_id, str) or not message_id:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD", "part.text.ended requires message_id", {"data": data})
        role = data.get("role") if isinstance(data.get("role"), str) else "assistant"
        self._ensure_message_stub(event, message_id, role=role)
        prev = self._read_text_part(part_id)
        if prev.get("ended"):
            return
        full = data.get("text")
        if not isinstance(full, str):
            full = prev.get("text") or ""
        deltas = prev.get("deltas") or 0
        chunks = data.get("chunks")
        if isinstance(chunks, int) and not isinstance(chunks, bool):
            deltas = max(int(deltas), int(chunks))
        payload = {"text": full, "streaming": False, "ended": True, "deltas": int(deltas)}
        self._upsert_part(
            event, part_id=part_id, message_id=message_id, part_type="text",
            part_seq=int(event["seq"]), payload=payload,
        )

    def _on_part_text_delta(self, event: Mapping[str, Any]) -> None:
        """``part.text.delta`` → 累积到 ``rm_part(type='text')``。

        两形兼容：
        - 流式形（``part_id`` 在场）：按 ``(message_id, part_id)`` 累积；``index`` 在场时
          以 ``index<=last_index`` 幂等；``ended`` 之后不再接受（双形互斥终态）。
          message.assistant 若晚到，``_ensure_message_stub`` 先建骨架行防 orphan。
        - 合成旧形（``part_id`` 缺省，runner=None）：part_id = ``<message_id>:text``，
          行为与历史一致（合成路径 message_id = 用户消息，行已存在）。

        确定性：重建按 ``(aggregate_id, seq)`` 升序重放同样的 delta 序列，累积结果
        与在线增量逐字段一致；随后若有 ``part.text`` 全量事件，则按 upsert 覆盖。
        """
        data = _event_data(event)
        message_id = data.get("message_id")
        if not isinstance(message_id, str) or not message_id:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD", "part.text.delta requires message_id", {"data": data}
            )
        part_id_field = data.get("part_id")
        if isinstance(part_id_field, str) and part_id_field:
            part_id = part_id_field
            role = data.get("role") if isinstance(data.get("role"), str) else "assistant"
            self._ensure_message_stub(event, message_id, role=role)
        else:
            part_id = f"{message_id}:text"
        delta = data.get("text")
        delta_text = delta if isinstance(delta, str) else ""
        index = data.get("index")
        prev = self._read_text_part(part_id)
        if prev.get("ended"):
            return  # ended 之后不得再追加 delta
        if isinstance(index, int) and not isinstance(index, bool) \
                and prev.get("last_index") is not None and index <= prev["last_index"]:
            return  # 幂等：index 不推进
        payload = {
            "text": (prev.get("text") or "") + delta_text,
            "streaming": True,
            "deltas": int(prev.get("deltas") or 0) + 1,
        }
        if isinstance(index, int) and not isinstance(index, bool):
            payload["last_index"] = index
        self._upsert_part(
            event,
            part_id=part_id,
            message_id=message_id,
            part_type="text",
            part_seq=int(event["seq"]),
            payload=payload,
        )

    # -- 思考链（reasoning）投影：part.reasoning* → rm_part(type='reasoning') ----
    # 复用 text 的累积/收口语义，仅 part_type 与事件名不同；data={'text': ...}
    # 与桥 `_normalize_prokaryon_message` 的 reasoning 分支对齐（模块0 零改动）。

    def _on_part_reasoning(self, event: Mapping[str, Any]) -> None:
        """``part.reasoning``（单条全量）→ ``rm_part(type='reasoning')``。"""
        data = _event_data(event)
        part_id = data.get("part_id")
        message_id = data.get("message_id")
        if not isinstance(part_id, str) or not part_id:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD", "part.reasoning requires part_id", {"data": data})
        if not isinstance(message_id, str) or not message_id:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD", "part.reasoning requires message_id", {"data": data})
        payload = {"text": data.get("text")}
        self._upsert_part(
            event, part_id=part_id, message_id=message_id, part_type="reasoning",
            part_seq=int(event["seq"]), payload=payload,
        )

    def _on_part_reasoning_started(self, event: Mapping[str, Any]) -> None:
        """``part.reasoning.started`` → 建 message 骨架 + 空 reasoning part（幂等）。"""
        data = _event_data(event)
        part_id = data.get("part_id")
        message_id = data.get("message_id")
        if not isinstance(part_id, str) or not part_id:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD", "part.reasoning.started requires part_id",
                {"data": data})
        if not isinstance(message_id, str) or not message_id:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD", "part.reasoning.started requires message_id",
                {"data": data})
        role = data.get("role") if isinstance(data.get("role"), str) else "assistant"
        self._ensure_message_stub(event, message_id, role=role)
        prev = self._read_text_part(part_id, part_type="reasoning")
        if prev.get("ended"):
            return
        payload = {"text": prev.get("text") or "", "streaming": True, "started": True}
        self._upsert_part(
            event, part_id=part_id, message_id=message_id, part_type="reasoning",
            part_seq=int(event["seq"]), payload=payload,
        )

    def _on_part_reasoning_delta(self, event: Mapping[str, Any]) -> None:
        """``part.reasoning.delta`` → 按 part_id 累积到 ``rm_part(type='reasoning')``。"""
        data = _event_data(event)
        message_id = data.get("message_id")
        if not isinstance(message_id, str) or not message_id:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD", "part.reasoning.delta requires message_id",
                {"data": data})
        part_id_field = data.get("part_id")
        if isinstance(part_id_field, str) and part_id_field:
            part_id = part_id_field
            role = data.get("role") if isinstance(data.get("role"), str) else "assistant"
            self._ensure_message_stub(event, message_id, role=role)
        else:
            part_id = f"{message_id}:reasoning"
        delta = data.get("text")
        delta_text = delta if isinstance(delta, str) else ""
        index = data.get("index")
        prev = self._read_text_part(part_id, part_type="reasoning")
        if prev.get("ended"):
            return  # ended 之后不得再追加 delta
        if isinstance(index, int) and not isinstance(index, bool) \
                and prev.get("last_index") is not None and index <= prev["last_index"]:
            return  # 幂等：index 不推进
        payload = {
            "text": (prev.get("text") or "") + delta_text,
            "streaming": True,
            "deltas": int(prev.get("deltas") or 0) + 1,
        }
        if isinstance(index, int) and not isinstance(index, bool):
            payload["last_index"] = index
        self._upsert_part(
            event, part_id=part_id, message_id=message_id, part_type="reasoning",
            part_seq=int(event["seq"]), payload=payload,
        )

    def _on_part_reasoning_ended(self, event: Mapping[str, Any]) -> None:
        """``part.reasoning.ended`` → 关闭该 reasoning part（携全文快照；幂等）。"""
        data = _event_data(event)
        part_id = data.get("part_id")
        message_id = data.get("message_id")
        if not isinstance(part_id, str) or not part_id:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD", "part.reasoning.ended requires part_id",
                {"data": data})
        if not isinstance(message_id, str) or not message_id:
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD", "part.reasoning.ended requires message_id",
                {"data": data})
        role = data.get("role") if isinstance(data.get("role"), str) else "assistant"
        self._ensure_message_stub(event, message_id, role=role)
        prev = self._read_text_part(part_id, part_type="reasoning")
        if prev.get("ended"):
            return
        full = data.get("text")
        if not isinstance(full, str):
            full = prev.get("text") or ""
        deltas = prev.get("deltas") or 0
        chunks = data.get("chunks")
        if isinstance(chunks, int) and not isinstance(chunks, bool):
            deltas = max(int(deltas), int(chunks))
        payload = {"text": full, "streaming": False, "ended": True, "deltas": int(deltas)}
        self._upsert_part(
            event, part_id=part_id, message_id=message_id, part_type="reasoning",
            part_seq=int(event["seq"]), payload=payload,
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
            # 首义胜：流式 part 每次增量更新不得改写首次创建 seq（排序位置稳定）。
            " ON CONFLICT(part_id) DO UPDATE SET"
            "   message_id = excluded.message_id, session_id = excluded.session_id,"
            "   type = excluded.type, data = excluded.data",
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
        # resumable 三态：interrupted 显式 bool → 0/1；legacy 缺省/None → NULL（不可判定，
        # 不臆测 false/true）；非 interrupted 恒 NULL；显式非 bool 拒绝。
        resumable = _terminal_resumable_cell(data, reason)
        # B′（2026-12-14）：读模型严格按 seq 顺序投影，且真相库 event_run_terminal 保证每 run
        # 恰一次终态 ⇒ 终态到达时"当前 run"即其所属 run（canonical 边界制）。
        # 默认归当前 run；仅当事件显式携整数 run_id 且 != 当前 run 时隔离（防迟到/错归）；
        # 隔离不阻断水位（不回滚免毒丸）。
        event_run_id_raw = _opt_int(data.get("run_id"))
        current_row = self._read(
            "SELECT run_id FROM rm_session WHERE session_id = ?", (aggregate_id,)
        )
        current_run_id = int(current_row["run_id"]) if current_row is not None else 0
        if event_run_id_raw is not None and int(event_run_id_raw) != current_run_id:
            self._quarantine_terminal(
                aggregate_id, event, reason,
                detail=f"explicit run_id {int(event_run_id_raw)} != current {current_run_id}")
            return
        event_run_id = current_run_id
        # 终态恰一次（run 维首义胜）：每 (session_id, run_id) 只落一条；历史 run 行可保留。
        self._write(
            "INSERT INTO rm_terminal (session_id, run_id, reason, terminal_seq,"
            " terminal_event_id, interrupt_id, final_message_id)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)"
            " ON CONFLICT(session_id, run_id) DO NOTHING",
            (
                aggregate_id,
                int(event_run_id),
                reason,
                int(terminal_seq),
                str(event["event_id"]),
                interrupt_id,
                final_message_id,
            ),
        )
        if event_run_id != current_run_id:
            # run 维隔离：旧/未来 run 的迟到终态只入 rm_terminal 历史行，
            # 不改 rm_session.lifecycle/terminal_locked/terminal_resumable（不误锁新 run）。
            return
        # 终端单调锁存：仅首次（terminal_locked=0）写终态四轴；已锁存时 WHERE 使本语句 0 行。
        # run_id 是当前 run 计数，terminal 只作用于当前 run，不回写 run_id。
        self._write(
            "UPDATE rm_session SET state = 'terminal', terminal_reason = ?,"
            " terminal_event_id = ?, lifecycle = ?, terminal_locked = 1,"
            " terminal_resumable = ?, liveness = NULL, suspend_kind = NULL,"
            " seq = ?, updated_at_ms = ?"
            " WHERE session_id = ? AND terminal_locked = 0",
            (
                reason,
                str(event["event_id"]),
                reason,
                resumable,
                int(event["seq"]),
                int(updated),
                aggregate_id,
            ),
        )
        # C2：终态收口——把该会话所有仍 streaming 的 text/reasoning part 关闭，
        # 保留已累积文本；aborted=(reason!='completed')。幂等：只动 streaming==true 行，
        # 已闭合 / 已 ended part 不再改。解析 / 回写 data(JSON 字符串) 尽量而为（坏行跳过，
        # 不打断既有 terminal 语义）。
        self._close_streaming_parts(aggregate_id, aborted=reason != "completed")

    def _quarantine_terminal(self, aggregate_id: str, event: Mapping[str, Any],
                             reason: Any, *, detail: str) -> None:
        """L1：不可归属终态隔离（可观测、幂等；不改状态、不阻断水位推进）。"""
        data = _event_data(event)
        self._write(
            "INSERT INTO rm_terminal_quarantine (session_id, terminal_event_id, reason,"
            " run_id_raw, observed_at_ms, detail) VALUES (?, ?, ?, ?, ?, ?)"
            " ON CONFLICT(session_id, terminal_event_id) DO NOTHING",
            (
                aggregate_id,
                str(event["event_id"]),
                reason if reason in TERMINAL_REASONS else None,
                _opt_int(data.get("run_id")),
                _opt_int(event.get("appended_at_ms")) or 0,
                detail,
            ),
        )

    def _close_streaming_parts(self, aggregate_id: str, *, aborted: bool) -> None:
        """终态收口：关闭 ``rm_part`` 中仍 streaming 的 text/reasoning 行（幂等）。"""
        rows = self._conn.execute(
            "SELECT part_id, data FROM rm_part"
            " WHERE session_id = ? AND type IN ('text', 'reasoning')",
            (aggregate_id,),
        ).fetchall()
        for row in rows:
            try:
                payload = json.loads(row["data"]) if row["data"] else None
            except (TypeError, ValueError):
                payload = None
            if not isinstance(payload, dict) or payload.get("streaming") is not True:
                continue
            payload["streaming"] = False
            payload["aborted"] = bool(aborted)
            payload["closed_by_terminal"] = True
            self._write(
                "UPDATE rm_part SET data = ? WHERE part_id = ?",
                (_canonical_json(payload), row["part_id"]),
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
                pk_cols = [c.strip() for c in RM_PRIMARY_KEYS[table].split(",")]
                order = ", ".join(f'"{c}" ASC' for c in pk_cols)
                rows = self._conn.execute(
                    f'SELECT * FROM "{table}" ORDER BY {order}'
                ).fetchall()
                out[table] = [dict(row) for row in rows]
        return out

    def rebuild_hash(self) -> str:
        """§四：对每张 ``rm_*`` 表按主键排序后规范化 JSON 求 sha256 并合并。"""
        payload = _canonical_json(self.snapshot())
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def rebuild_all(
        self,
        *,
        source: str = "hot",
        event_source: Optional[EventReadPort] = None,
    ) -> dict[str, Any]:
        """§四 重建协议：删全部 ``rm_*`` → 按 ``(aggregate_id, seq)`` 全量重放 → 哈希比对 + 记录。

        参数
        ----
        source
            ``"hot"`` = 热面账本（默认）；``"cold"`` = 冷面副本（经 duck-typed
            :class:`EventReadPort` 注入，典型为组 B ``cold.ColdReadPort``）。
        event_source
            显式指定读侧端口（覆盖 ``source`` 的默认解析；同样只要求
            ``iter_events`` / ``max_seq``）。
        """
        if source not in REBUILD_SOURCES:
            raise ProjectionError(
                "READMODEL_BAD_REBUILD_SOURCE",
                "rebuild source must be 'hot' or 'cold'",
                {"source": source, "allowed": list(REBUILD_SOURCES)},
            )
        if event_source is None:
            if source == "hot":
                event_source = self._source
            else:
                event_source = self._cold_source
                if event_source is None:
                    raise ProjectionError(
                        "READMODEL_COLD_SOURCE_MISSING",
                        "rebuild(source='cold') requires a duck-typed cold read port",
                        {"hint": "projector = ReadModelProjector(db, cold_source=ColdReadPort(cold))"},
                    )
        if not (callable(getattr(event_source, "iter_events", None))
                and callable(getattr(event_source, "max_seq", None))):
            raise ProjectionError(
                "READMODEL_BAD_REBUILD_SOURCE",
                "rebuild source must expose iter_events()/max_seq()",
                {"source": source, "type": type(event_source).__name__},
            )

        started_at_ms = int(time.time() * 1000)
        before = self.rebuild_hash()
        hot_ledger_source = (
            source == "hot"
            and event_source is self._source
            and callable(getattr(self._source, "max_rowid", None))
        )
        events: list[Any]
        if hot_ledger_source:
            events = []
        else:
            events = list(event_source.iter_events())
            if len(events) > _MAX_REBUILD_EVENTS:
                raise ProjectionError(
                    "READMODEL_REBUILD_TOO_LARGE",
                    "rebuild event count exceeds safety bound",
                    {"events": len(events), "bound": _MAX_REBUILD_EVENTS},
                )

        cursor_rowid = 0
        cursor_anchor: Optional[Mapping[str, Any]] = None
        with self._lock:
            if self._closed:
                raise RuntimeError("ReadModelProjector is closed")
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                if hot_ledger_source:
                    # 热面重建：在同一写锁事务内取信号 + 读事件 + 落游标，避免并发
                    # append 落在「事件已读」与「游标推进」之间被永久跳过。
                    cursor_signal = self._ledger_rowid_signal()
                    events = list(event_source.iter_events())
                    if len(events) > _MAX_REBUILD_EVENTS:
                        raise ProjectionError(
                            "READMODEL_REBUILD_TOO_LARGE",
                            "rebuild event count exceeds safety bound",
                            {"events": len(events), "bound": _MAX_REBUILD_EVENTS},
                        )
                for table in RM_DELETE_ORDER:
                    self._write(f'DELETE FROM "{table}"')
                for event in events:
                    self._apply_locked(event)
                if hot_ledger_source and cursor_signal is not None and cursor_signal > 0:
                    anchor = self._ledger_event_anchor_at_rowid(int(cursor_signal))
                    if isinstance(anchor, Mapping):
                        cursor_rowid = int(cursor_signal)
                        cursor_anchor = dict(anchor)
                    else:
                        cursor_rowid = 0
                        cursor_anchor = None
                else:
                    # 冷面 / 外来端口重建：重建源与热面 rowid 无对应语义，游标必须
                    # 重置为 0；下一次热面 catch_up 经水位/legacy 过滤补齐热面独有事件。
                    cursor_rowid = 0
                    cursor_anchor = None
                self._write_cursor_anchor_locked(cursor_rowid, cursor_anchor)
                self._conn.execute("COMMIT")
            except BaseException:
                if self._conn.in_transaction:
                    self._conn.execute("ROLLBACK")
                raise
            self._last_ledger_rowid = cursor_rowid if hot_ledger_source else None

        after = self.rebuild_hash()
        record = {
            "source": source,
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


def _terminal_resumable_cell(data: Mapping[str, Any], reason: Any) -> Optional[int]:
    """终态载荷 ``resumable`` → ``rm_session.terminal_resumable`` 三态单元格。

    - ``reason != interrupted`` → ``None``（非 interrupted 必须 NULL）。
    - ``interrupted`` 显式 ``bool`` → ``1`` / ``0``（canonical 新事件必须显式 bool）。
    - ``interrupted`` 缺省 / ``None`` → ``None``（legacy 未回填/不可判定，不臆测 false/true）。
    - ``interrupted`` 显式非 bool → ``ProjectionError(PROJECTION_BAD_PAYLOAD)``。
    """
    if reason != "interrupted":
        return None
    if "resumable" not in data or data.get("resumable") is None:
        return None
    explicit = data.get("resumable")
    if isinstance(explicit, bool):
        return 1 if explicit else 0
    raise ProjectionError(
        "PROJECTION_BAD_PAYLOAD",
        "session.terminal.resumable must be boolean or null",
        {"reason": reason, "resumable": explicit},
    )


def _ensure_rm_terminal_composite_key(conn: sqlite3.Connection) -> None:
    """旧库 ``rm_terminal``（单键 ``session_id``）→ 复合键 ``(session_id, run_id)``。

    对齐 ``session_lifecycle.schema.json`` 2.0.0 / ``x-terminal-run-dedup``：旧行按
    ``run_id=0`` 保留（legacy 单 run 归一）；建表语义不变，仅升级唯一键。幂等：已是复合键
    （含 ``run_id`` 列）则不动。SQLite 无法 ``ALTER`` 主键，故做「改名 → 建新 → 搬迁 → 弃旧」。
    """
    cols = [row[1] for row in conn.execute("PRAGMA table_info(rm_terminal)")]
    if not cols or "run_id" in cols:
        return
    conn.execute("ALTER TABLE rm_terminal RENAME TO rm_terminal_legacy")
    conn.executescript(_RM_TERMINAL_DDL)
    legacy_cols = {row[1] for row in conn.execute("PRAGMA table_info(rm_terminal_legacy)")}
    copy_cols = [
        c for c in ("session_id", "reason", "terminal_seq", "terminal_event_id",
                    "interrupt_id", "final_message_id")
        if c in legacy_cols
    ]
    if copy_cols:
        target = ", ".join(copy_cols)
        conn.execute(
            f"INSERT INTO rm_terminal (run_id, {target})"
            f" SELECT 0, {target} FROM rm_terminal_legacy"
        )
    conn.execute("DROP TABLE rm_terminal_legacy")


def _ensure_session_axes_columns(conn: sqlite3.Connection) -> bool:
    """旧库就地补 ``rm_session`` 的四轴 additive 列（PRAGMA + ALTER ADD COLUMN）。

    返回是否命中 ``rm_session``（表不存在 → ``False``，迁移无操作）。纯 additive：
    不删列、不改既有列；``_write`` 的 rm_* 词法守卫不适用于 DDL，故直连执行。
    """
    existing = {row[1] for row in conn.execute("PRAGMA table_info(rm_session)")}
    if not existing:
        return False
    for column, decl in RM_SESSION_AXES_COLUMNS:
        if column not in existing:
            conn.execute(f'ALTER TABLE "rm_session" ADD COLUMN "{column}" {decl}')
    return True


def migrate_session_axes(conn: sqlite3.Connection) -> int:
    """旧库 → 四正交轴映射（幂等、可重跑）；返回本次实际改动行数合计。

    规则对齐 Geass 已冻结 `rm_session_columns.schema.json` 1.0.0 与组级包 §0.4-9
    （仅处理需要改的行）：

    - 矛盾行 ``state='busy' AND terminal_reason IS NOT NULL`` → ``state=terminal``、
      ``lifecycle=terminal_reason``、``terminal_locked=1``；``terminal_resumable`` **保持 NULL**
      （legacy 未回填/不可判定，不臆测 true）。
    - ``state='terminal' AND terminal_reason IS NOT NULL`` → ``lifecycle=terminal_reason``、
      ``locked=1``；``terminal_resumable`` 保持 NULL。
    - ``state='terminal' AND terminal_reason IS NULL`` → **不猜测**（保持原值），计入 blocked 告警。
    - ``state='busy' AND terminal_reason IS NULL AND terminal_locked=0`` → ``lifecycle='running'``；
      ``liveness='active'`` 仅当其为 NULL 时回填。
    - ``state='idle' AND terminal_locked=0 AND lifecycle IS NOT 'starting'`` → ``'starting'``
      （裁决 §4.2-2 A：消除存量 running+idle 缝隙，仅改不符行）。
    - ``run_id IS NULL`` → ``0``。
    - 非 interrupted 的 ``terminal_resumable`` → NULL；非 running 的 ``liveness`` → NULL；
      非 suspended 的 ``suspend_kind`` → NULL（仅处理不符的行）。blocked 行一律不碰。
    - 非终态行 ``terminal_locked`` 归 0（仅当不符时）。
    - **存量 interrupted 的 ``terminal_resumable`` 按终态事件 cause 启发式回填 0/1**
      （仅处理当前为 NULL 的行；未知 cause / 无 event 表 / 无匹配事件 → 保持 NULL）。

    UPDATE 顺序保证连续两次执行后快照逐字段一致（第二次全部 WHERE 落空 = 0 行改动、
    changed=0）。blocked 只告警不计数。
    """
    if not _ensure_session_axes_columns(conn):
        return 0
    # GF2 前置守卫：未知旧 state / terminal 无 reason 不可恢复 ⇒ BLOCKED（不静默归类 / 不猜）。
    unknown_state_ids = [str(r[0]) for r in conn.execute(
        "SELECT session_id FROM rm_session"
        " WHERE state NOT IN ('idle','busy','terminal')"
    ).fetchall()]
    changed = 0
    terminal_missing_reason_ids: list[str] = []
    for (sid,) in conn.execute(
        "SELECT session_id FROM rm_session"
        " WHERE state = 'terminal' AND terminal_reason IS NULL"
    ).fetchall():
        sid = str(sid)
        reason = _recover_terminal_reason(conn, sid)
        if reason is None:
            terminal_missing_reason_ids = terminal_missing_reason_ids + [sid]
            continue
        cursor = conn.execute(
            "UPDATE rm_session SET lifecycle = ?, terminal_reason = ?, terminal_locked = 1,"
            " liveness = NULL, suspend_kind = NULL WHERE session_id = ?",
            (reason, reason, sid),
        )
        if cursor.rowcount and cursor.rowcount > 0:
            changed += int(cursor.rowcount)
    blocked_ids = sorted(set(unknown_state_ids) | set(terminal_missing_reason_ids))
    if blocked_ids:
        raise ProjectionError(
            "PROJECTION_MIGRATION_BLOCKED",
            "migration blocked: unknown legacy state or terminal row without recoverable reason",
            {
                "session_ids": blocked_ids,
                "unknown_state": sorted(set(unknown_state_ids)),
                "terminal_missing_reason": sorted(set(terminal_missing_reason_ids)),
            },
        )
    _not_blocked = "NOT (state = 'terminal' AND terminal_reason IS NULL)"
    statements = (
        # 1. 非终态行：锁存位归 0（放在 busy/idle 映射之前，保证重跑稳定）。
        "UPDATE rm_session SET terminal_locked = 0"
        " WHERE terminal_locked IS NOT 0 AND state <> 'terminal'",
        # 2. 矛盾行归正为终态（先做，后续 busy 映射不再命中）；resumable 保持 NULL。
        "UPDATE rm_session"
        " SET state = 'terminal', lifecycle = terminal_reason, terminal_locked = 1,"
        "     liveness = NULL, suspend_kind = NULL, terminal_resumable = NULL"
        " WHERE state = 'busy' AND terminal_reason IS NOT NULL",
        # 3. 终态行（有 reason）：lifecycle 归正 + 锁存；不重置 terminal_resumable
        #    （interrupted 的 0/1 由下方 cause 启发式回填；非 interrupted 由 #8 归 NULL）。
        "UPDATE rm_session"
        " SET lifecycle = terminal_reason, terminal_locked = 1,"
        "     liveness = NULL, suspend_kind = NULL"
        " WHERE state = 'terminal' AND terminal_reason IS NOT NULL"
        "   AND (lifecycle IS NOT terminal_reason OR terminal_locked IS NOT 1"
        "        OR liveness IS NOT NULL OR suspend_kind IS NOT NULL)",
        # 4. idle ⇒ starting（裁决 §4.2-2 A）：仅改不符行，消除存量 running+idle 缝隙；
        #    liveness/suspend_kind 由下方 #9/#10 统一归 NULL。
        "UPDATE rm_session SET lifecycle = 'starting'"
        " WHERE state = 'idle' AND terminal_locked = 0 AND lifecycle IS NOT 'starting'",
        # 5. busy（无 reason、未锁存）→ running。
        "UPDATE rm_session SET lifecycle = 'running'"
        " WHERE state = 'busy' AND terminal_reason IS NULL AND terminal_locked = 0"
        "   AND lifecycle IS NOT 'running'",
        # 6. busy 回填 liveness='active'（仅当 NULL）。
        "UPDATE rm_session SET liveness = 'active'"
        " WHERE state = 'busy' AND terminal_reason IS NULL AND terminal_locked = 0"
        "   AND liveness IS NULL",
        # 7. run_id / run_start_seq 未回填 → 0（payload 省略按 0 解释）。
        "UPDATE rm_session SET run_id = 0 WHERE run_id IS NULL",
        "UPDATE rm_session SET run_start_seq = 0 WHERE run_start_seq IS NULL",
        # 8. 非 interrupted 的 terminal_resumable → NULL（blocked 不碰）。
        "UPDATE rm_session SET terminal_resumable = NULL"
        f" WHERE terminal_resumable IS NOT NULL AND {_not_blocked}"
        "   AND (lifecycle IS NOT 'interrupted' OR lifecycle IS NULL)",
        # 9. 非 running 的 liveness → NULL（blocked 不碰）。
        "UPDATE rm_session SET liveness = NULL"
        f" WHERE liveness IS NOT NULL AND {_not_blocked}"
        "   AND (lifecycle IS NOT 'running' OR lifecycle IS NULL)",
        # 10. 非 suspended 的 suspend_kind → NULL（blocked 不碰）。
        "UPDATE rm_session SET suspend_kind = NULL"
        f" WHERE suspend_kind IS NOT NULL AND {_not_blocked}"
        "   AND (liveness IS NOT 'suspended' OR liveness IS NULL)",
    )
    for sql in statements:
        cursor = conn.execute(sql)
        if cursor.rowcount and cursor.rowcount > 0:
            changed += int(cursor.rowcount)
    # 11. 存量 interrupted 的 terminal_resumable 按 cause 启发式回填（只写 0/1，未知保持 NULL）。
    changed += _backfill_interrupted_resumable(conn)
    return changed


def _backfill_interrupted_resumable(conn: sqlite3.Connection) -> int:
    """存量 ``lifecycle='interrupted' AND terminal_resumable IS NULL`` 行按终态事件 cause 回填 0/1。

    幂等：只处理当前为 NULL 的行，写入 0/1 后不再被本次命中；无法判定（未知 cause / 无
    event 表 / 无匹配事件 / 解析失败）保持 NULL、不写。返回实际改动行数。
    """
    has_event = _table_exists(conn, "event")
    has_rm_terminal = _table_exists(conn, "rm_terminal")
    if not has_event:
        return 0
    targets = conn.execute(
        "SELECT session_id FROM rm_session"
        " WHERE lifecycle = 'interrupted' AND terminal_resumable IS NULL"
    ).fetchall()
    changed = 0
    for (session_id,) in targets:
        data = _interrupted_terminal_data(
            conn, session_id, has_rm_terminal=has_rm_terminal)
        decision = _classify_terminal_resumable(data)
        if decision not in (0, 1):
            continue  # 未知 / 不可判定 → 保持 NULL（不猜测）
        cursor = conn.execute(
            "UPDATE rm_session SET terminal_resumable = ?"
            " WHERE session_id = ? AND terminal_resumable IS NULL",
            (int(decision), session_id),
        )
        if cursor.rowcount and cursor.rowcount > 0:
            changed += int(cursor.rowcount)
    return changed


def _table_exists(conn: sqlite3.Connection, name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)
    ).fetchone()
    return row is not None


def _parse_event_data(raw: Any) -> Optional[dict[str, Any]]:
    """``event.data``（JSON 字符串，容错 bytes）→ dict；解析失败 / 非对象 → ``None``。"""
    if isinstance(raw, (bytes, bytearray)):
        try:
            raw = raw.decode("utf-8")
        except (UnicodeDecodeError, AttributeError):
            return None
    if not isinstance(raw, str):
        return None
    try:
        obj = json.loads(raw)
    except (TypeError, ValueError):
        return None
    return obj if isinstance(obj, dict) else None


def _interrupted_terminal_data(
    conn: sqlite3.Connection, session_id: str, *, has_rm_terminal: bool
) -> Optional[dict[str, Any]]:
    """取该会话 interrupted 终态事件 ``data``（dict）；不可确定 → ``None``。

    口径（冻结）：优先 ``rm_terminal.terminal_event_id`` 对应的 ``event`` 行；否则取该
    aggregate 中 ``type='session.terminal'`` 且 ``data.reason='interrupted'`` 的**最早**
    一条（run 级首义）。``event.data`` 为 JSON 字符串；解析失败 / 无匹配 → ``None``。
    """
    # 1) rm_terminal.terminal_event_id 优先（容忍 rm_terminal 缺表/缺行）
    if has_rm_terminal:
        row = conn.execute(
            "SELECT terminal_event_id FROM rm_terminal WHERE session_id = ?",
            (session_id,),
        ).fetchone()
        if row is not None and row[0]:
            ev = conn.execute(
                "SELECT data FROM event WHERE event_id = ?", (row[0],)
            ).fetchone()
            if ev is not None:
                parsed = _parse_event_data(ev[0])
                if parsed is not None:
                    return parsed
    # 2) 回退：该 aggregate 中 reason=interrupted 的最早 session.terminal
    rows = conn.execute(
        "SELECT data FROM event WHERE aggregate_id = ? AND type = 'session.terminal'"
        " ORDER BY seq ASC",
        (session_id,),
    )
    for (raw,) in rows:
        parsed = _parse_event_data(raw)
        if parsed is not None and parsed.get("reason") == "interrupted":
            return parsed
    return None


def _recover_terminal_reason(
    conn: sqlite3.Connection, session_id: str
) -> Optional[str]:
    """为 ``state='terminal' AND terminal_reason IS NULL`` 的 legacy 行恢复终态 reason。

    口径：优先 ``rm_terminal`` 已落 reason（若该列存在，按 run_id 升序取首行）；否则经
    ``rm_terminal.terminal_event_id`` 指向的 ``event`` 行取 ``data.reason``；再回退该
    aggregate 中最早的 ``session.terminal`` 事件。返回 ``completed|failed|interrupted`` 之一；
    无任何可信来源 → ``None``（迁移侧据此计入 BLOCKED，不臆测）。
    """
    if _table_exists(conn, "rm_terminal"):
        cols = {row[1] for row in conn.execute("PRAGMA table_info(rm_terminal)")}
        if "reason" in cols:
            order = " ORDER BY run_id ASC" if "run_id" in cols else ""
            for (reason,) in conn.execute(
                f"SELECT reason FROM rm_terminal WHERE session_id = ?{order}", (session_id,)
            ).fetchall():
                if reason in TERMINAL_REASONS:
                    return reason
        if "terminal_event_id" in cols:
            for (event_id,) in conn.execute(
                "SELECT terminal_event_id FROM rm_terminal WHERE session_id = ?",
                (session_id,),
            ).fetchall():
                if not event_id:
                    continue
                ev = conn.execute(
                    "SELECT data FROM event WHERE event_id = ?", (event_id,)
                ).fetchone()
                if ev is None:
                    continue
                parsed = _parse_event_data(ev[0])
                if parsed is not None and parsed.get("reason") in TERMINAL_REASONS:
                    return parsed["reason"]
    if _table_exists(conn, "event"):
        rows = conn.execute(
            "SELECT data FROM event WHERE aggregate_id = ? AND type = 'session.terminal'"
            " ORDER BY seq ASC",
            (session_id,),
        )
        for (raw,) in rows:
            parsed = _parse_event_data(raw)
            if parsed is not None and parsed.get("reason") in TERMINAL_REASONS:
                return parsed["reason"]
    return None


#: cause 判 0（不可续 / 用户显式 stop）——优先于判 1。
_RESUMABLE_FALSE_CAUSES = frozenset(
    {"user_interrupt", "user_stop", "cancelled_by_user", "stop"}
)
#: cause 判 1（可续：传输瞬态 / 无进展墙 / 墙钟超时）。
_RESUMABLE_TRUE_CAUSES = frozenset(
    {"model_stream_interrupted", "TX_UNAVAILABLE", "TX_STOP_TIMEOUT", "no_progress", "wall_clock"}
)


def _classify_terminal_resumable(data: Optional[dict[str, Any]]) -> Optional[int]:
    """终态 data → ``terminal_resumable`` 判定：``0`` / ``1`` / ``None``（不猜）。

    判 0（优先）：``cause`` ∈ user-stop 族，或 ``interrupt_id`` 非空。
    判 1：``cause`` ∈ 传输瞬态/墙族，或 cause/error_code/error_details.source_code 命中
          ``model_stream_*``，或 cause 含 ``timeout``（不分大小写）。
    其它 / 未知（含 cause='interrupt' 且无传输/超时证据）→ ``None``。
    """
    if not isinstance(data, dict):
        return None
    # canonical 新事件优先：显式 bool resumable 即三态事实，不再由 cause 猜测。
    explicit = data.get("resumable")
    if isinstance(explicit, bool):
        return 1 if explicit else 0
    cause = data.get("cause")
    cause_s = cause if isinstance(cause, str) else None
    interrupt_id = data.get("interrupt_id")
    error_code = data.get("error_code")
    details = data.get("error_details")
    source_code = details.get("source_code") if isinstance(details, dict) else None
    # 判 0（优先）
    if cause_s in _RESUMABLE_FALSE_CAUSES:
        return 0
    if interrupt_id:
        return 0
    # 判 1
    if cause_s in _RESUMABLE_TRUE_CAUSES:
        return 1
    for value in (
        cause_s,
        error_code if isinstance(error_code, str) else None,
        source_code if isinstance(source_code, str) else None,
    ):
        if value and value.startswith("model_stream_"):
            return 1
    if cause_s and "timeout" in cause_s.lower():
        return 1
    return None


def _conversation_message_summary(data: Mapping[str, Any], role: str) -> dict[str, Any]:
    """``rm_message.data`` 摘要（确定性键集；增量与重建逐字段一致）。"""
    if role == "user":
        summary = {
            "parts": data.get("parts"),
            "delivery": data.get("delivery"),
        }
        # W1c（add-only）：带附件时才出现该键；旧 user 消息形状逐字不变。
        attachments = data.get("attachments")
        if isinstance(attachments, list) and attachments:
            summary["attachments"] = attachments
        return summary
    return {
        "model": data.get("model"),
        "usage": data.get("usage"),
        "latency_ms": data.get("latency_ms"),
        "http_status": data.get("http_status"),
        "tool_calls": data.get("tool_calls"),
        "tool_intent": data.get("tool_intent"),
        # A1 流式元数据（additive；事件粒度不变）
        "ttft_ms": data.get("ttft_ms"),
        "stream": data.get("stream"),
        "chunks": data.get("chunks"),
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
