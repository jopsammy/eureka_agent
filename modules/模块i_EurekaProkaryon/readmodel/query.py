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
from typing import Any, Optional

from .readonly import ReadOnlyConnection, ReadOnlyViolation, open_readonly, wrap_readonly

__all__ = ["ReadModelNotReady", "ReadModelQuery", "ReadOnlyViolation"]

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


def _close_streaming_parts(parts: list[dict[str, Any]],
                           terminal_reason: Optional[str]) -> list[dict[str, Any]]:
    """读时防御性归一：会话终态时把仍 streaming 的 text/reasoning part 收口（C2）。

    兼容「修复前已投影」的旧会话：那些 rm_part 行已 ``streaming:true`` 且终态已落，
    投影器不会重跑 terminal。此处仅在**读面**把仍 streaming 的 text/reasoning part 改为
    ``streaming:false`` / ``aborted=(terminal_reason!='completed')`` /
    ``closed_by_terminal:true``，保留已累积文本；非终态 / 非流式 / 已完成 part 原样返回。
    不写回任何存储（只改返回视图），幂等。
    """
    if terminal_reason is None:
        return parts
    aborted = terminal_reason != "completed"
    out: list[dict[str, Any]] = []
    for part in parts:
        if isinstance(part, dict) and part.get("type") in ("text", "reasoning"):
            data = part.get("data")
            if isinstance(data, dict) and data.get("streaming") is True:
                new_data = dict(data)
                new_data["streaming"] = False
                new_data["aborted"] = bool(aborted)
                new_data["closed_by_terminal"] = True
                new_part = dict(part)
                new_part["data"] = new_data
                out = out + [new_part]
                continue
        out = out + [part]
    return out


class ReadModelNotReady(RuntimeError):
    """读模型不可用（DB 缺失 / ``rm_*`` 未建）——对应契约 §四 的 ``503 EUREKA_NOT_READY`` 语义。"""


class ReadModelQuery:
    """读模型查询门面（**只读**；无写回账本/读模型的路径）。"""

    def __init__(self, db_path: str, *, busy_timeout_ms: int = 5000) -> None:
        if not os.path.exists(db_path):
            raise ReadModelNotReady(f"read model db not found: {db_path}")
        self.db_path = db_path
        # mode=ro + PRAGMA query_only=ON 由 readonly.open_readonly 统一施加
        self._conn = open_readonly(db_path, busy_timeout_ms=busy_timeout_ms)
        self._guard = wrap_readonly(self._conn, mode="ro")
        self._assert_schema()
        self._message_columns = {
            row["name"] for row in self._conn.execute("PRAGMA table_info(rm_message)")
        }
        #: 模块17 四轴 additive 列（旧库缺失时按 NULL 直出，不臆造）。
        self._session_columns = {
            row["name"] for row in self._conn.execute("PRAGMA table_info(rm_session)")
        }

    # -- 生命周期 ----------------------------------------------------------

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "ReadModelQuery":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    @property
    def connection(self) -> ReadOnlyConnection:
        """只读连接门面（仅供自检 / 取证）：写语句抛 :class:`ReadOnlyViolation`。"""
        return self._guard

    def query_only(self) -> int:
        """运行期自检：``1`` = 连接只读（写语句被结构性 + SQLite 双重拒绝）。"""
        return int(self._conn.execute("PRAGMA query_only").fetchone()[0])

    def readonly_proof(self) -> dict[str, Any]:
        """只读证据（``mode=ro`` + ``PRAGMA query_only=1`` + 写拒绝实测）。"""
        proof = self._guard.proof()
        try:
            self._guard.execute("UPDATE rm_session SET state = state")
        except ReadOnlyViolation as exc:
            proof["write_rejected"] = True
            proof["write_rejected_code"] = exc.code
        else:  # pragma: no cover - 若未拒绝即为缺陷
            proof["write_rejected"] = False
        return proof

    def _session_col_expr(self, column: str) -> str:
        """旧库缺四轴列时按 ``NULL AS <col>`` 直出（additive，不炸既有 DB）。"""
        if column in self._session_columns:
            return column
        return f"NULL AS {column}"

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
        start: Optional[int] = None,
    ) -> dict[str, Any]:
        """按 ``created_at_ms`` 降序、``session_id`` 升序分页（稳定序）。

        ``start``（R-3，additive）= ``updated_at_ms`` **下界**（含，毫秒）——与 EAS
        ``EurekaAgentService`` 已发的增量参数同义（``?limit=200&start=<time_updated>``，
        仅返回「更新方向」的子集，取不回更旧会话）。它**不改**排序契约、**不改**
        ``limit`` 上限（仍 ≤200）、不做无界查询：过滤后仍按同一稳定序取前 ``limit`` 行。

        不带 ``start`` 时行为与历史**逐字不变**（无 updated 过滤）。
        """
        _check_limit(limit)
        if state is not None and state not in VALID_STATES:
            raise ValueError(f"state must be one of {VALID_STATES}, got {state!r}")
        if start is not None and (isinstance(start, bool) or not isinstance(start, int) or start < 0):
            raise ValueError(f"start must be an integer epoch-ms >= 0, got {start!r}")
        anchor = _decode_cursor(cursor)

        sql = (
            "SELECT session_id, state, version, seq, agent, created_at_ms, updated_at_ms,"
            " terminal_reason, terminal_event_id,"
            f" {self._session_col_expr('lifecycle')}, {self._session_col_expr('liveness')},"
            f" {self._session_col_expr('suspend_kind')},"
            f" {self._session_col_expr('run_id')},"
            f" {self._session_col_expr('run_start_seq')},"
            f" {self._session_col_expr('terminal_locked')},"
            f" {self._session_col_expr('terminal_resumable')}"
            " FROM rm_session WHERE 1 = 1"
        )
        params: list[Any] = []
        if state is not None:
            sql += " AND state = ?"
            params += [state]
        if start is not None:
            sql += " AND updated_at_ms >= ?"
            params += [int(start)]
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
                # 模块17 四轴（additive 只读直出，不做语义推断）
                "lifecycle": row["lifecycle"],
                "liveness": row["liveness"],
                "suspend_kind": row["suspend_kind"],
                "run_id": _int_default_zero(row["run_id"]),
                "run_start_seq": _int_default_zero(row["run_start_seq"]),
                "terminal_locked": _opt_int(row["terminal_locked"]),
                "terminal_resumable": _opt_int(row["terminal_resumable"]),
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
        current_run_id = _opt_int(_row_get(row, "run_id"))
        current_run_id = 0 if current_run_id is None else current_run_id
        # 2.0.0 read-side alignment：按 (session_id, run_id) 取当前 run 的终态行，
        # 不得用旧 run 的 rm_terminal 行解释当前 run 的 rm_session（x-rm-terminal-consistency）。
        # 旧库（无 run_id 列）退回单键查询，保持向后兼容。
        term_cols = {r[1] for r in self._conn.execute("PRAGMA table_info(rm_terminal)")}
        if "run_id" in term_cols:
            terminal = self._conn.execute(
                "SELECT * FROM rm_terminal WHERE session_id = ? AND run_id = ?",
                (session_id, current_run_id),
            ).fetchone()
        else:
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
            # 模块17 四轴（additive 只读直出；旧库缺列 → None）
            "run_id": current_run_id,
            "run_start_seq": _int_default_zero(_row_get(row, "run_start_seq")),
            "lifecycle": _row_get(row, "lifecycle"),
            "liveness": _row_get(row, "liveness"),
            "suspend_kind": _row_get(row, "suspend_kind"),
            "terminal_locked": _opt_int(_row_get(row, "terminal_locked")),
            "terminal_resumable": _opt_int(_row_get(row, "terminal_resumable")),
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
        """按 ``seq`` 升序返回 ``seq > after_seq`` 的消息及 parts；未知 session → ``None``。

        ``seq`` 为消息首次创建 seq（投影 upsert 首义胜，不再被晚到合并事件覆盖）。
        存量库若历史 seq 已被覆盖：仍保持本读面既有 ``seq`` 升序 / ``after_seq`` 分页契约
        （不破坏既有读面）；仅在新写入与重建后保证严格创建序。
        """
        if isinstance(after_seq, bool) or not isinstance(after_seq, int) or after_seq < -1:
            raise ValueError("after_seq must be an integer >= -1")
        _check_limit(limit)
        session_row = self._conn.execute(
            "SELECT state, terminal_reason FROM rm_session WHERE session_id = ?", (session_id,)
        ).fetchone()
        if session_row is None:
            return None
        terminal_reason = (
            session_row["terminal_reason"] if session_row["state"] == "terminal" else None
        )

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
                "parts": _close_streaming_parts(self.list_parts(row["message_id"]), terminal_reason),
            }
            for row in rows
        ]
        next_cursor = int(rows[-1]["seq"]) if len(rows) == limit else None
        return {"session_id": session_id, "messages": messages, "next_cursor": next_cursor}

    def list_parts(self, message_id: str) -> list[dict[str, Any]]:
        """按**首次创建序**返回消息内 parts。

        - 新库：``rm_part.seq`` 在 upsert 时首义胜（不再被流式更新覆盖），seq 即首次创建 seq；
        - 存量库兼容：旧库 seq 可能已被历史缺陷覆盖，SQLite 隐式 ``rowid`` 在首次 INSERT
          时分配且冲突 UPDATE 不变 ⇒ ``ORDER BY rowid ASC`` 对旧数据同样恢复首次创建序。
          返回的 ``seq`` 字段仍原样透出存储值（不伪造/不改写；旧库中可能非单调）。
        """
        rows = self._conn.execute(
            "SELECT part_id, type, seq, data FROM rm_part WHERE message_id = ?"
            " ORDER BY rowid ASC",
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


def _opt_int(value: Any) -> Optional[int]:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    return None


def _int_default_zero(value: Any) -> int:
    """``run_id`` / ``run_start_seq`` 读取：旧库缺列或 NULL 按契约 payload 省略解释为 0。"""
    parsed = _opt_int(value)
    return 0 if parsed is None else int(parsed)


def _row_get(row: sqlite3.Row, column: str) -> Any:
    """可选列直出：旧库缺列（``SELECT *`` 不含）→ ``None``，不抛。"""
    try:
        return row[column]
    except (IndexError, KeyError):
        return None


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
