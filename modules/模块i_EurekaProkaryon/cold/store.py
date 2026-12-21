"""cold.store · 真相冷面账本副本（``cold.db``，**append-only**、只读可查、可重放）。

性质（build_b 冻结口径）：

* **append-only 副本**：``cold_event`` 只 INSERT；本模块本体**不提供** ``delete()/update()
  /purge()/drop()`` 通用入口。结构性写守卫（:meth:`ColdStore._write`）按 SQL 词法只放行
  对 ``cold_*`` 表的 INSERT（含 cursor 的 upsert）。整会话物理删除是**独立受控落点**
  :meth:`ColdStore.purge_aggregate`（委托 :mod:`cold.purge`，本文件不含 ``DELETE`` SQL）。
* **只读校验**：:class:`ColdQuery` 以 ``file:...?mode=ro`` 打开并 ``PRAGMA query_only = ON``；
  :meth:`ColdQuery.query_only` 返回 1 是运行期证据。
* **幂等**：同一 ``event_id`` 同载荷重复 ingest → ``duplicate``（不增行）；异载荷 →
  ``COLD_EVENT_ID_CONFLICT``（显式失败，不覆盖）。``INSERT`` 之外不做任何改写。
* **terminal 恰一次（终态幂等 / 首条为准）**：部分唯一索引 ``cold_terminal_once`` + 应用层检查。
  同一 aggregate 的**首条** terminal 落库（append-only，不覆盖）；其后任何 terminal：
  * **同一终态**（同 ``reason``/``error_code``/``error_details``/``failed_shard_id``/
    ``interrupt_id``；仅 ``fencing_token``/``final_message_id``/``terminal_seq`` 等 epoch 不同）
    重复投递 → 幂等 ``duplicate``；
  * **不同终态**（会话续跑后再次终结，如 completed→failed/interrupted）→
    ``skipped_terminal_conflict``（**不抛错**，防消费游标在 ``cold_terminal_once`` 上永久卡死成
    error 环；账本保留首条、不覆盖；由消费者计数 + 服务日志告警，不静默吞掉）。
  两者都不增行、不抛 ``ColdStoreError``。
* **可并行**：多 consumer 按 aggregate 分片写同一 ``cold.db``（不同 aggregate 无逻辑写冲突；
  SQLite WAL + busy_timeout 负责物理串行）。
* **零执行路径依赖**：本模块不被 ``session/**`` / ``aep/**`` / ``event/store.py`` 导入。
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
from typing import Any, Iterable, Iterator, Mapping, Optional

from . import purge as _purge_module

__all__ = [
    "COLD_DDL",
    "COLD_EVENT_COLUMNS",
    "COLD_STATUS_IMPLEMENTED",
    "COLD_TABLES",
    "TERMINAL_TYPE",
    "ColdQuery",
    "ColdReadPort",
    "ColdStore",
    "ColdStoreError",
]

#: 冷面实现态标记（COLD_NA_DECLARATION.md 的 `N/A → IMPLEMENTED` 事实源之一）
COLD_STATUS_IMPLEMENTED = "IMPLEMENTED"

TERMINAL_TYPE = "session.terminal"

COLD_TABLES: tuple[str, ...] = ("cold_event", "cold_cursor")

COLD_EVENT_COLUMNS: tuple[str, ...] = (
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
    "outbox_id",
    "received_at_ms",
)

_ENVELOPE_REQUIRED = (
    "event_id",
    "aggregate_id",
    "seq",
    "type",
    "data",
    "fencing_token",
    "schema_version",
    "appended_at_ms",
)

COLD_DDL = """
CREATE TABLE IF NOT EXISTS cold_event (
  event_id       TEXT PRIMARY KEY,
  aggregate_id   TEXT NOT NULL,
  seq            INTEGER NOT NULL CHECK (seq >= 0),
  type           TEXT NOT NULL,
  data           TEXT NOT NULL,
  durable        INTEGER NOT NULL CHECK (durable IN (0,1)),
  causation_id   TEXT,
  correlation_id TEXT,
  fencing_token  INTEGER NOT NULL CHECK (fencing_token >= 1),
  schema_version INTEGER NOT NULL CHECK (schema_version >= 1),
  appended_at_ms INTEGER NOT NULL,
  outbox_id      TEXT,
  received_at_ms INTEGER NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS cold_aggregate_seq_uidx ON cold_event(aggregate_id, seq);
CREATE UNIQUE INDEX IF NOT EXISTS cold_terminal_once
  ON cold_event(aggregate_id) WHERE type = 'session.terminal';
CREATE INDEX IF NOT EXISTS cold_type_seq_idx ON cold_event(type, aggregate_id, seq);
CREATE INDEX IF NOT EXISTS cold_outbox_idx ON cold_event(outbox_id);

-- 游标是**投递元数据**（不是账本事实）：允许 upsert，但只由 consumer 写。
CREATE TABLE IF NOT EXISTS cold_cursor (
  consumer_id   TEXT PRIMARY KEY,
  last_rowid    INTEGER NOT NULL DEFAULT 0 CHECK (last_rowid >= 0),
  updated_at_ms INTEGER NOT NULL DEFAULT 0
);
"""

_WRITE_TABLE_RE = re.compile(
    r"\b(?:INTO|UPDATE|FROM)\s+[\"'`\[]?([A-Za-z_][A-Za-z0-9_]*)", re.IGNORECASE
)
_ALLOWED_WRITE_KEYWORDS = frozenset({"INSERT"})
_MAX_EVENTS_PER_READ = 1_000_000


class ColdStoreError(Exception):
    """冷面错误（显式失败；错误码闭集见 :data:`COLD_ERROR_CODES`）。"""

    def __init__(self, code: str, message: str, details: Optional[Mapping[str, Any]] = None):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.details: dict[str, Any] = dict(details or {})

    def as_dict(self) -> dict[str, Any]:
        return {"code": self.code, "message": self.message, "details": dict(self.details)}


COLD_ERROR_CODES = (
    "COLD_BAD_EVENT",
    "COLD_EVENT_ID_CONFLICT",
    "COLD_SEQ_CONFLICT",
    "COLD_TERMINAL_DUPLICATE",
    "COLD_NON_COLD_WRITE",
    "COLD_NOT_READY",
    "COLD_SOURCE_UNAVAILABLE",
    "COLD_ARCHIVE_CORRUPT",
    "COLD_ROTATE_BUSY",
    "COLD_ROTATE_FAILED",
)


def _now_ms() -> int:
    return int(time.time() * 1000)


def _canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


#: 判定「同一终态」的结局字段（epoch 元数据：fencing_token / final_message_id /
#: terminal_seq / terminal_id 不参与——它们随后续续跑变化，但结局可能不变）。
_TERMINAL_STATE_FIELDS: tuple[str, ...] = (
    "reason",
    "error_code",
    "error_details",
    "failed_shard_id",
    "interrupt_id",
)


def _terminal_state_signature(data: Any) -> str:
    """terminal ``data`` 的**结局签名**（仅结局字段，稳定、可复算）。

    两个 terminal 事件结局签名相同 ⇒ 视为**同一终态**（同一结局的重复投递，如会话
    ``completed`` 后续跑再 ``completed``）；结局不同（如 completed vs errored）⇒ **真实冲突**，
    不得幂等吞掉。
    """
    if not isinstance(data, Mapping):
        return _canonical_json(data)
    return _canonical_json({name: data.get(name) for name in _TERMINAL_STATE_FIELDS})


def _extract_envelope(message: Mapping[str, Any]) -> tuple[dict[str, Any], Optional[str]]:
    """接受投递消息 ``{outbox_id, payload}`` 或裸信封；返回 (信封, outbox_id)。"""
    if not isinstance(message, Mapping):
        raise ColdStoreError("COLD_BAD_EVENT", "delivery message must be a mapping")
    payload = message.get("payload")
    if isinstance(payload, Mapping):
        envelope = dict(payload)
        outbox_id = message.get("outbox_id")
    else:
        envelope = dict(message)
        outbox_id = envelope.pop("outbox_id", None)
        envelope.pop("rowid", None)
        envelope.pop("row_key", None)
        envelope.pop("status", None)
        envelope.pop("attempts", None)
        envelope.pop("published_at_ms", None)
        envelope.pop("created_at_ms", None)
        envelope.pop("received_at_ms", None)

    missing = [name for name in _ENVELOPE_REQUIRED if name not in envelope]
    if missing:
        raise ColdStoreError(
            "COLD_BAD_EVENT", "envelope missing required field(s)", {"fields": missing}
        )
    if not isinstance(envelope["data"], Mapping):
        raise ColdStoreError(
            "COLD_BAD_EVENT",
            "envelope.data must be a JSON object",
            {"data_type": type(envelope["data"]).__name__},
        )
    if not _is_int(envelope["seq"]) or envelope["seq"] < 0:
        raise ColdStoreError("COLD_BAD_EVENT", "seq must be an integer >= 0")
    if envelope.get("durable", True) is not True:
        raise ColdStoreError("COLD_BAD_EVENT", "cold plane only copies durable events")
    if outbox_id is not None and not isinstance(outbox_id, str):
        raise ColdStoreError("COLD_BAD_EVENT", "outbox_id must be a string or null")
    return envelope, outbox_id


def _row_to_envelope(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "event_id": row["event_id"],
        "aggregate_id": row["aggregate_id"],
        "seq": int(row["seq"]),
        "type": row["type"],
        "data": json.loads(row["data"]),
        "durable": bool(row["durable"]),
        "causation_id": row["causation_id"],
        "correlation_id": row["correlation_id"],
        "fencing_token": int(row["fencing_token"]),
        "schema_version": int(row["schema_version"]),
        "appended_at_ms": int(row["appended_at_ms"]),
    }


def _row_to_cold_row(row: sqlite3.Row) -> dict[str, Any]:
    record = _row_to_envelope(row)
    record["outbox_id"] = row["outbox_id"]
    record["received_at_ms"] = int(row["received_at_ms"])
    return record


class ColdStore:
    """``cold.db`` 的写/读实现（单实例单连接 + RLock；多实例靠 SQLite WAL 串行化）。"""

    def __init__(
        self,
        db_path: str,
        *,
        init_schema: bool = True,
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
            isolation_level=None,
        )
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(f"PRAGMA busy_timeout = {int(busy_timeout_ms)}")
        try:
            self._conn.execute(f"PRAGMA journal_mode = {journal_mode}")
        except sqlite3.DatabaseError:
            pass
        if init_schema:
            with self._lock:
                self._conn.executescript(COLD_DDL)
        self._assert_ready()

    # -- 生命周期 ----------------------------------------------------------

    def close(self) -> None:
        with self._lock:
            if not self._closed:
                self._conn.close()
                self._closed = True

    def __enter__(self) -> "ColdStore":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    @property
    def connection(self) -> sqlite3.Connection:
        """写连接（仅供自检 / 取证；业务读走 :class:`ColdQuery`）。"""
        return self._conn

    @classmethod
    def open_archive(cls, path: str, *, workdir: Optional[str] = None) -> Any:
        """显式打开历史归档（``.db.gz`` 自动解压到临时文件）→ 只读视图。

        ``with ColdStore.open_archive(".../archive/cold-20261123T010203.db.gz") as arc:
            arc.count_events()``
        """
        from .archive import ColdArchive

        return ColdArchive(path, workdir=workdir)

    def checkpoint(self, mode: str = "TRUNCATE") -> None:
        """WAL checkpoint（切库前把 ``-wal`` 内容并回主库并截断）。"""
        with self._lock:
            if self._closed:
                raise RuntimeError("ColdStore is closed")
            self._conn.execute(f"PRAGMA wal_checkpoint({mode})")

    def cursor_rows(self) -> dict[str, int]:
        """``cold_cursor`` 全量（``consumer_id -> last_rowid``）。"""
        with self._lock:
            rows = self._conn.execute(
                "SELECT consumer_id, last_rowid FROM cold_cursor ORDER BY consumer_id"
            ).fetchall()
        return {str(row["consumer_id"]): int(row["last_rowid"]) for row in rows}

    def _assert_ready(self) -> None:
        names = {
            row["name"]
            for row in self._conn.execute(
                "SELECT name FROM sqlite_master WHERE type IN ('table','index')"
            )
        }
        if "cold_event" not in names:
            raise ColdStoreError(
                "COLD_NOT_READY", "cold_event table is missing", {"db_path": self.db_path}
            )
        for index in ("cold_aggregate_seq_uidx", "cold_terminal_once"):
            if index not in names:
                raise ColdStoreError(
                    "COLD_NOT_READY",
                    "required unique index missing (append-only / terminal-once unenforced)",
                    {"db_path": self.db_path, "missing": index},
                )

    # -- 写：append-only ingest -------------------------------------------

    def ingest(
        self,
        message: Mapping[str, Any],
        *,
        received_at_ms: Optional[int] = None,
    ) -> str:
        """投递消息 → ``cold_event``；返回 ``inserted`` / ``duplicate`` /
        ``skipped_terminal_conflict``（幂等，不覆盖、不抛终态冲突）。"""
        envelope, outbox_id = _extract_envelope(message)
        received = int(received_at_ms if received_at_ms is not None else _now_ms())
        data_json = _canonical_json(dict(envelope["data"]))
        aggregate_id = str(envelope["aggregate_id"])
        seq = int(envelope["seq"])
        event_id = str(envelope["event_id"])
        event_type = str(envelope["type"])

        with self._lock:
            if self._closed:
                raise RuntimeError("ColdStore is closed")
            conn = self._conn
            conn.execute("BEGIN IMMEDIATE")
            try:
                # 墓碑优先：整会话已物理删除 → 迟到 ingest 不复活、不抛出、游标可前进。
                if _purge_module.is_purged(conn, aggregate_id):
                    conn.rollback()
                    return "skipped_purged"
                existing = conn.execute(
                    "SELECT * FROM cold_event WHERE event_id = ?", (event_id,)
                ).fetchone()
                if existing is not None:
                    conflicts = []
                    if existing["aggregate_id"] != aggregate_id:
                        conflicts.append("aggregate_id")
                    if int(existing["seq"]) != seq:
                        conflicts.append("seq")
                    if existing["type"] != event_type:
                        conflicts.append("type")
                    if existing["data"] != data_json:
                        conflicts.append("data")
                    conn.rollback()
                    if conflicts:
                        raise ColdStoreError(
                            "COLD_EVENT_ID_CONFLICT",
                            "event_id already exists in cold ledger with a different payload",
                            {"event_id": event_id, "conflict_fields": conflicts},
                        )
                    return "duplicate"

                if event_type == TERMINAL_TYPE:
                    terminal = conn.execute(
                        "SELECT event_id, data FROM cold_event WHERE aggregate_id = ? AND type = ?",
                        (aggregate_id, TERMINAL_TYPE),
                    ).fetchone()
                    if terminal is not None:
                        # F702 冷面终态幂等（2026-11-26）：会话 completed 后续跑再终止，event_id/
                        # fencing/seq/final_message 变、结局可能同或不同。cold_terminal_once 只能存
                        # 一条 terminal；一律「首条为准、不覆盖、不抛」（否则消费者游标在
                        # cold_terminal_once 上永久卡死成 ~5s error 环）：
                        #   同结局 → duplicate；异结局 → skipped_terminal_conflict（计数告警，不静默吞）。
                        existing_sig = _terminal_state_signature(json.loads(terminal["data"]))
                        incoming_sig = _terminal_state_signature(envelope["data"])
                        conn.rollback()
                        if existing_sig == incoming_sig:
                            # 同一终态：幂等重复投递（不增行、不抛）。
                            return "duplicate"
                        # 不同终态：会话续跑后的再次终结（如 completed→failed/interrupted）。
                        # append-only 保留**首条**、不覆盖；归类为 ``skipped_terminal_conflict``
                        # （不抛错），由消费者计数 + 服务日志告警 ⇒ 不静默吞掉。
                        return "skipped_terminal_conflict"

                try:
                    self._write(
                        "INSERT INTO cold_event (event_id, aggregate_id, seq, type, data,"
                        " durable, causation_id, correlation_id, fencing_token, schema_version,"
                        " appended_at_ms, outbox_id, received_at_ms)"
                        " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (
                            event_id,
                            aggregate_id,
                            seq,
                            event_type,
                            data_json,
                            1 if envelope.get("durable", True) else 0,
                            envelope.get("causation_id"),
                            envelope.get("correlation_id"),
                            int(envelope["fencing_token"]),
                            int(envelope["schema_version"]),
                            int(envelope["appended_at_ms"]),
                            outbox_id,
                            received,
                        ),
                    )
                except sqlite3.IntegrityError as exc:
                    conn.rollback()
                    raise ColdStoreError(
                        "COLD_SEQ_CONFLICT",
                        "cold_event unique constraint violated (aggregate,seq / terminal-once)",
                        {
                            "event_id": event_id,
                            "aggregate_id": aggregate_id,
                            "seq": seq,
                            "type": event_type,
                            "error": str(exc),
                        },
                    ) from exc
                conn.commit()
                return "inserted"
            except BaseException:
                if conn.in_transaction:
                    conn.rollback()
                raise

    def ingest_many(self, deliveries: Iterable[Mapping[str, Any]]) -> dict[str, int]:
        counts: dict[str, int] = {"inserted": 0, "duplicate": 0, "skipped_terminal_conflict": 0,
                                  "skipped_purged": 0}
        for delivery in deliveries:
            outcome = self.ingest(delivery)
            counts[outcome] = counts.get(outcome, 0) + 1
        return counts

    # -- 写：整会话物理硬删（人类裁决 2026-12-14；受控落点） ----------------
    def purge_aggregate(self, aggregate_id: str) -> dict[str, int]:
        """物理删除 ``aggregate_id`` 的 ``cold_event`` 行并写墓碑（``cold_cursor`` 不动）。

        单 ``BEGIN IMMEDIATE`` 事务；实际删除 SQL 在 :mod:`cold.purge`（本文件
        **不含** cold_event 行删除语句）。返回 ``{removed_events}``；重复 purge 幂等。
        """
        if not isinstance(aggregate_id, str) or not aggregate_id:
            raise ColdStoreError("COLD_BAD_EVENT", "aggregate_id must be a non-empty string")
        with self._lock:
            if self._closed:
                raise RuntimeError("ColdStore is closed")
            conn = self._conn
            conn.execute("BEGIN IMMEDIATE")
            try:
                result = _purge_module.purge_cold_aggregate(conn, aggregate_id)
                conn.commit()
            except BaseException:
                if conn.in_transaction:
                    conn.rollback()
                raise
            return result

    # -- 游标（投递元数据，非账本） ---------------------------------------

    def get_cursor(self, consumer_id: str) -> int:
        with self._lock:
            row = self._conn.execute(
                "SELECT last_rowid FROM cold_cursor WHERE consumer_id = ?", (consumer_id,)
            ).fetchone()
        return int(row["last_rowid"]) if row is not None else 0

    def set_cursor(self, consumer_id: str, last_rowid: int) -> None:
        if not _is_int(last_rowid) or last_rowid < 0:
            raise ColdStoreError("COLD_BAD_EVENT", "last_rowid must be an integer >= 0")
        with self._lock:
            self._write(
                "INSERT INTO cold_cursor (consumer_id, last_rowid, updated_at_ms)"
                " VALUES (?,?,?)"
                " ON CONFLICT(consumer_id) DO UPDATE SET"
                "   last_rowid = excluded.last_rowid, updated_at_ms = excluded.updated_at_ms",
                (consumer_id, int(last_rowid), _now_ms()),
            )

    # -- 结构性写守卫：只允许 INSERT cold_* --------------------------------

    @staticmethod
    def _write_target(sql: str) -> str:
        head = sql.lstrip().split(None, 1)[0].upper() if sql.strip() else ""
        if head not in _ALLOWED_WRITE_KEYWORDS:
            raise ColdStoreError(
                "COLD_NON_COLD_WRITE", "cold plane only INSERTs", {"sql_head": head}
            )
        match = _WRITE_TABLE_RE.search(sql)
        if match is None:
            raise ColdStoreError("COLD_NON_COLD_WRITE", "cannot resolve write target table")
        return match.group(1)

    def _write(self, sql: str, params: Iterable[Any] = ()) -> sqlite3.Cursor:
        target = self._write_target(sql)
        if not target.startswith("cold_"):
            raise ColdStoreError(
                "COLD_NON_COLD_WRITE",
                "cold plane refuses to write outside cold_* tables",
                {"target": target},
            )
        return self._conn.execute(sql, tuple(params))

    # -- 读 ---------------------------------------------------------------

    def count_events(self, aggregate_id: Optional[str] = None, type: Optional[str] = None) -> int:
        sql = "SELECT COUNT(*) AS n FROM cold_event WHERE 1 = 1"
        params: list[Any] = []
        if aggregate_id is not None:
            sql += " AND aggregate_id = ?"
            params.append(aggregate_id)
        if type is not None:
            sql += " AND type = ?"
            params.append(type)
        with self._lock:
            return int(self._conn.execute(sql, params).fetchone()["n"])

    def latest_seq(self, aggregate_id: str) -> int:
        with self._lock:
            row = self._conn.execute(
                "SELECT MAX(seq) AS mx FROM cold_event WHERE aggregate_id = ?", (aggregate_id,)
            ).fetchone()
        value = row["mx"] if row is not None else None
        return int(value) if value is not None else -1

    def event_ids(self) -> set[str]:
        with self._lock:
            rows = self._conn.execute("SELECT event_id FROM cold_event").fetchall()
        return {str(row["event_id"]) for row in rows}

    def list_events(self, aggregate_id: str, since_seq: int = 0) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM cold_event WHERE aggregate_id = ? AND seq >= ? ORDER BY seq ASC",
                (aggregate_id, int(since_seq)),
            ).fetchall()
        return [_row_to_envelope(row) for row in rows]

    def iter_events(
        self,
        *,
        from_seq: int = 0,
        aggregate_id: Optional[str] = None,
    ) -> Iterator[dict[str, Any]]:
        """``(aggregate_id, seq)`` 升序全量/过滤读取（重放与读模型重建的输入）。"""
        if not _is_int(from_seq) or from_seq < 0:
            raise ColdStoreError("COLD_BAD_EVENT", "from_seq must be an integer >= 0")
        sql = "SELECT * FROM cold_event WHERE seq >= ?"
        params: list[Any] = [int(from_seq)]
        if aggregate_id is not None:
            sql += " AND aggregate_id = ?"
            params.append(aggregate_id)
        sql += " ORDER BY aggregate_id ASC, seq ASC"
        with self._lock:
            rows = self._conn.execute(sql, params).fetchall()
        if len(rows) > _MAX_EVENTS_PER_READ:
            raise ColdStoreError(
                "COLD_BAD_EVENT",
                "read exceeds safety bound",
                {"events": len(rows), "bound": _MAX_EVENTS_PER_READ},
            )
        return iter([_row_to_envelope(row) for row in rows])

    def terminals(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM cold_event WHERE type = ? ORDER BY aggregate_id ASC",
                (TERMINAL_TYPE,),
            ).fetchall()
        return [_row_to_envelope(row) for row in rows]

    def snapshot(self) -> dict[str, list[dict[str, Any]]]:
        """``cold_event`` / ``cold_cursor`` 的规范化快照（按主键升序）——重放幂等比较用。"""
        out: dict[str, list[dict[str, Any]]] = {}
        with self._lock:
            out["cold_event"] = [
                _row_to_cold_row(row)
                for row in self._conn.execute(
                    "SELECT * FROM cold_event ORDER BY event_id ASC"
                ).fetchall()
            ]
            out["cold_cursor"] = [
                dict(row)
                for row in self._conn.execute(
                    "SELECT * FROM cold_cursor ORDER BY consumer_id ASC"
                ).fetchall()
            ]
        return out

    def digest(self) -> str:
        return hashlib.sha256(_canonical_json(self.snapshot()).encode("utf-8")).hexdigest()


class ColdQuery:
    """冷面**只读**查询（``mode=ro`` + ``PRAGMA query_only = ON``）。"""

    def __init__(self, db_path: str, *, busy_timeout_ms: int = 5000) -> None:
        if not os.path.exists(db_path):
            raise ColdStoreError(
                "COLD_NOT_READY", "cold db not found", {"db_path": db_path}
            )
        self.db_path = db_path
        self._conn = sqlite3.connect(
            Path(db_path).resolve().as_uri() + "?mode=ro",
            uri=True,
            timeout=busy_timeout_ms / 1000.0,
            check_same_thread=False,
        )
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(f"PRAGMA busy_timeout = {int(busy_timeout_ms)}")
        self._conn.execute("PRAGMA query_only = ON")

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "ColdQuery":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    @property
    def connection(self) -> sqlite3.Connection:
        return self._conn

    def query_only(self) -> int:
        return int(self._conn.execute("PRAGMA query_only").fetchone()[0])

    def count_events(self, aggregate_id: Optional[str] = None) -> int:
        sql = "SELECT COUNT(*) AS n FROM cold_event WHERE 1 = 1"
        params: list[Any] = []
        if aggregate_id is not None:
            sql += " AND aggregate_id = ?"
            params.append(aggregate_id)
        return int(self._conn.execute(sql, params).fetchone()["n"])

    def list_events(self, aggregate_id: str) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT * FROM cold_event WHERE aggregate_id = ? ORDER BY seq ASC", (aggregate_id,)
        ).fetchall()
        return [_row_to_envelope(row) for row in rows]

    def cursor(self, consumer_id: str) -> int:
        row = self._conn.execute(
            "SELECT last_rowid FROM cold_cursor WHERE consumer_id = ?", (consumer_id,)
        ).fetchone()
        return int(row["last_rowid"]) if row is not None else 0


class ColdReadPort:
    """把 :class:`ColdStore` 适配为读模型 ``EventReadPort``（``iter_events`` / ``max_seq``）。

    只暴露读方法；不提供任何写口。读模型经此从**冷面**重建投影，与在线（热面）投影逐字段比较。
    """

    def __init__(self, store: ColdStore) -> None:
        self._store = store

    def iter_events(self) -> Iterator[dict[str, Any]]:
        return self._store.iter_events()

    def max_seq(self, aggregate_id: str) -> int:
        return self._store.latest_seq(aggregate_id)
