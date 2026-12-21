"""readmodel.query · 读模型**只读**查询 API（§五 读接口的进程内实现）。

唯一依据：``contracts/readmodel_contract@0.md`` §五 + ``execution_contract@0`` §2.4 / §2.6 / §2.7。

只读边界（结构性 + 运行期双重）：

* 连接以 ``file:<db>?mode=ro`` 打开，并立即 ``PRAGMA query_only = ON``；
* 本模块**没有任何**写 ``rm_*`` 的方法，**没有任何**对账本（``event``）的访问路径；
* 不得用于治理裁决 / 闭合 / 锚点写入（§六-5，I-5）。

未投影字段（rm_* 表无对应列，故本 API 显式标注 ``not_projected``，**不臆造**）：
``fencing_token`` / ``executor_shard_id`` / ``executor_pid`` / ``active_message_id``
—— 它们来自 lease / 执行面，读模型不承载（见 README「字段覆盖对照」）。
"""

from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from typing import Any, Optional

__all__ = ["ReadModelNotReady", "ReadModelQuery"]

VALID_STATES = ("idle", "busy", "terminal")
NOT_PROJECTED_FIELDS = (
    "fencing_token",
    "executor_shard_id",
    "executor_pid",
    "active_message_id",
)
_MAX_LIMIT = 200
_DEFAULT_LIMIT = 50
_RM_REQUIRED_TABLES = ("rm_session", "rm_message", "rm_part", "rm_terminal", "rm_watermark")


class ReadModelNotReady(RuntimeError):
    """读模型不可用（DB 缺失 / ``rm_*`` 未建）——对应契约 §四 的 ``503 EUREKA_NOT_READY`` 语义。"""


class ReadModelQuery:
    """读模型查询门面（**只读**；无写回账本/读模型的路径）。"""

    def __init__(self, db_path: str, *, busy_timeout_ms: int = 5000) -> None:
        if not os.path.exists(db_path):
            raise ReadModelNotReady(f"read model db not found: {db_path}")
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
        self._assert_schema()
        self._message_columns = {
            row["name"] for row in self._conn.execute("PRAGMA table_info(rm_message)")
        }

    # -- 生命周期 ----------------------------------------------------------

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "ReadModelQuery":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    @property
    def connection(self) -> sqlite3.Connection:
        """只读连接（仅供自检 / 取证）。"""
        return self._conn

    def query_only(self) -> int:
        """运行期自检：``1`` = 连接只读（INSERT 会被 SQLite 拒绝）。"""
        return int(self._conn.execute("PRAGMA query_only").fetchone()[0])

    def _assert_schema(self) -> None:
        names = {
            row["name"]
            for row in self._conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        missing = [table for table in _RM_REQUIRED_TABLES if table not in names]
        if missing:
            raise ReadModelNotReady(
                f"read model tables missing ({', '.join(missing)}); run ReadModelProjector.rebuild_all()"
            )

    # -- GET /session（§2.6） ---------------------------------------------

    def list_sessions(
        self,
        *,
        state: Optional[str] = None,
        limit: int = _DEFAULT_LIMIT,
        cursor: Optional[str] = None,
    ) -> dict[str, Any]:
        """按 ``created_at_ms`` 降序、``session_id`` 升序分页（稳定序）。"""
        _check_limit(limit)
        if state is not None and state not in VALID_STATES:
            raise ValueError(f"state must be one of {VALID_STATES}, got {state!r}")
        anchor = _decode_cursor(cursor)

        sql = (
            "SELECT session_id, state, version, seq, agent, created_at_ms, updated_at_ms,"
            " terminal_reason, terminal_event_id FROM rm_session WHERE 1 = 1"
        )
        params: list[Any] = []
        if state is not None:
            sql += " AND state = ?"
            params += [state]
        if anchor is not None:
            created_at_ms, session_id = anchor
            sql += " AND (created_at_ms < ? OR (created_at_ms = ? AND session_id > ?))"
            params.extend([created_at_ms, created_at_ms, session_id])
        sql += " ORDER BY created_at_ms DESC, session_id ASC LIMIT ?"
        params += [int(limit)]

        rows = self._conn.execute(sql, params).fetchall()
        sessions = [
            {
                "session_id": row["session_id"],
                "state": row["state"],
                "version": int(row["version"]),
                "seq": int(row["seq"]),
                "agent": row["agent"],
                "created_at_ms": int(row["created_at_ms"]),
                "updated_at_ms": int(row["updated_at_ms"]),
                "terminal_reason": row["terminal_reason"],
                # 未投影字段（§2.6 列出但 rm_* 无列）——显式 null，不臆造
                "executor_shard_id": None,
            }
            for row in rows
        ]
        next_cursor = (
            _encode_cursor(rows[-1]["created_at_ms"], rows[-1]["session_id"])
            if len(rows) == limit
            else None
        )
        return {"sessions": sessions, "next_cursor": next_cursor}

    # -- GET /session/{id}/state（§2.4） ----------------------------------

    def get_state(self, session_id: str) -> Optional[dict[str, Any]]:
        """单会话状态；未知 session 返回 ``None``（调用方映射 404）。"""
        row = self._conn.execute(
            "SELECT * FROM rm_session WHERE session_id = ?", (session_id,)
        ).fetchone()
        if row is None:
            return None
        terminal = self._conn.execute(
            "SELECT * FROM rm_terminal WHERE session_id = ?", (session_id,)
        ).fetchone()
        watermark = self._conn.execute(
            "SELECT projected_seq FROM rm_watermark WHERE aggregate_id = ?", (session_id,)
        ).fetchone()
        state = row["state"]
        return {
            "session_id": row["session_id"],
            "state": state,
            "version": int(row["version"]),
            "seq": int(row["seq"]),  # 已见最大 seq（无事件 = -1）
            "agent": row["agent"],
            "created_at_ms": int(row["created_at_ms"]),
            "updated_at_ms": int(row["updated_at_ms"]),
            "terminal_reason": row["terminal_reason"],
            "terminal_event_id": row["terminal_event_id"],
            "terminal_seq": int(terminal["terminal_seq"]) if terminal is not None else None,
            "interrupt_id": terminal["interrupt_id"] if terminal is not None else None,
            "final_message_id": terminal["final_message_id"] if terminal is not None else None,
            # rm_* 无独立终态时间列：terminal 时 updated_at_ms 即终态写入时刻（§三）
            "terminal_at_ms": int(row["updated_at_ms"]) if state == "terminal" else None,
            "watermark_seq": int(watermark["projected_seq"]) if watermark is not None else -1,
            "not_projected": list(NOT_PROJECTED_FIELDS),
        }

    # -- GET /session/{id}/message（§2.7） --------------------------------

    def list_messages(
        self,
        session_id: str,
        *,
        after_seq: int = -1,
        limit: int = _DEFAULT_LIMIT,
    ) -> Optional[dict[str, Any]]:
        """按 ``seq`` 升序返回 ``seq > after_seq`` 的消息及 parts；未知 session → ``None``。"""
        if isinstance(after_seq, bool) or not isinstance(after_seq, int) or after_seq < -1:
            raise ValueError("after_seq must be an integer >= -1")
        _check_limit(limit)
        if self._conn.execute(
            "SELECT 1 FROM rm_session WHERE session_id = ?", (session_id,)
        ).fetchone() is None:
            return None

        content_expr = "content" if "content" in self._message_columns else "NULL AS content"
        data_expr = "data" if "data" in self._message_columns else "NULL AS data"
        rows = self._conn.execute(
            f"SELECT message_id, role, seq, created_at_ms, {content_expr}, {data_expr}"
            " FROM rm_message WHERE session_id = ? AND seq > ? ORDER BY seq ASC LIMIT ?",
            (session_id, int(after_seq), int(limit)),
        ).fetchall()
        messages = [
            {
                "message_id": row["message_id"],
                "role": row["role"],
                "seq": int(row["seq"]),
                "created_at_ms": int(row["created_at_ms"]),
                "content": row["content"],
                "data": _decode_json_text(row["data"]),
                "parts": self.list_parts(row["message_id"]),
            }
            for row in rows
        ]
        next_cursor = int(rows[-1]["seq"]) if len(rows) == limit else None
        return {"session_id": session_id, "messages": messages, "next_cursor": next_cursor}

    def list_parts(self, message_id: str) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT part_id, type, seq, data FROM rm_part WHERE message_id = ?"
            " ORDER BY seq ASC, part_id ASC",
            (message_id,),
        ).fetchall()
        return [_decode_part(row) for row in rows]

    # -- 最小检索（便利面，非权威） ---------------------------------------

    def search_min(
        self,
        query: str,
        *,
        session_id: Optional[str] = None,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """对 ``rm_part.data`` 做子串匹配的最小检索（**不参与裁决**，仅查询便利）。"""
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query must be a non-empty string")
        _check_limit(limit)
        sql = (
            "SELECT session_id, message_id, part_id, type, seq, data FROM rm_part"
            " WHERE data LIKE ?"
        )
        params: list[Any] = [f"%{query}%"]
        if session_id is not None:
            sql += " AND session_id = ?"
            params += [session_id]
        sql += " ORDER BY session_id ASC, seq ASC, part_id ASC LIMIT ?"
        params += [int(limit)]
        return [_search_hit(row, query) for row in self._conn.execute(sql, params).fetchall()]

    # -- 水位 --------------------------------------------------------------

    def watermarks(self) -> dict[str, int]:
        rows = self._conn.execute(
            "SELECT aggregate_id, projected_seq FROM rm_watermark ORDER BY aggregate_id ASC"
        ).fetchall()
        return {row["aggregate_id"]: int(row["projected_seq"]) for row in rows}

    def projected_seq(self, aggregate_id: str) -> int:
        row = self._conn.execute(
            "SELECT projected_seq FROM rm_watermark WHERE aggregate_id = ?", (aggregate_id,)
        ).fetchone()
        return int(row["projected_seq"]) if row is not None else -1


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------


def _check_limit(limit: int) -> None:
    if isinstance(limit, bool) or not isinstance(limit, int) or not (1 <= limit <= _MAX_LIMIT):
        raise ValueError(f"limit must be an integer in 1..{_MAX_LIMIT}, got {limit!r}")


def _decode_json_text(value: Any) -> Any:
    if value is None:
        return None
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return value


def _decode_part(row: sqlite3.Row) -> dict[str, Any]:
    try:
        payload: Any = json.loads(row["data"])
    except (TypeError, ValueError):
        payload = row["data"]
    return {
        "part_id": row["part_id"],
        "type": row["type"],
        "seq": int(row["seq"]),
        "data": payload,
    }


def _search_hit(row: sqlite3.Row, query: str) -> dict[str, Any]:
    text = row["data"]
    index = text.find(query)
    start = max(0, index - 40) if index >= 0 else 0
    return {
        "session_id": row["session_id"],
        "message_id": row["message_id"],
        "part_id": row["part_id"],
        "type": row["type"],
        "seq": int(row["seq"]),
        "snippet": text[start : start + 120],
    }


def _encode_cursor(created_at_ms: int, session_id: str) -> str:
    return f"{int(created_at_ms)}:{session_id}"


def _decode_cursor(cursor: Optional[str]) -> Optional[tuple[int, str]]:
    if cursor is None:
        return None
    if not isinstance(cursor, str) or ":" not in cursor:
        raise ValueError("cursor must be formatted as '<created_at_ms>:<session_id>'")
    head, _, tail = cursor.partition(":")
    try:
        created_at_ms = int(head)
    except ValueError as exc:
        raise ValueError("cursor created_at_ms must be an integer") from exc
    if not tail:
        raise ValueError("cursor session_id must be non-empty")
    return created_at_ms, tail
