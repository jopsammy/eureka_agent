"""wire.trace · 双向追溯（hot → outbox → cold → readmodel 及其反向）。

用途：给 ``event_id`` / ``(session_id, seq)`` 或 readmodel 行（``message_id`` /
``part_id`` / ``session_id``），一次查齐「真相热面 → 事务性 outbox → 冷面副本 →
读模型」，并显式列出缺口（``gaps``）。缺口必须红——不得把「查不到」写成空数组。

边界：

* **只读**：所有连接 ``file:...?mode=ro`` + ``PRAGMA query_only = ON``；
* **零业务 import**：只按表名/SQL 读取（``event`` / ``outbox`` / ``cold_event`` /
  ``rm_*``），不 import 模块 i 的 projector / cold / event 实现；
* **可缺省**：任一 DB 未提供或不存在 → 该阶段 ``found=False`` + ``gaps`` 记录原因，
  不静默用其它阶段顶替。

返回结构（冻结）::

    {"found": bool,
     "direction": "forward" | "reverse",
     "query": {...},
     "chain": [{"stage": ..., "found": bool, "ref": {...}, ...}],
     "gaps": [{"stage": ..., "reason": ...}]}
"""

from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from typing import Any, Mapping, Optional

__all__ = ["STAGES", "Tracer"]

STAGES: tuple[str, ...] = ("hot", "outbox", "cold", "readmodel")
_TERMINAL_TYPE = "session.terminal"


def _open_ro(path: Optional[str]) -> Optional[sqlite3.Connection]:
    if not path or not os.path.exists(path):
        return None
    conn = sqlite3.connect(
        Path(path).resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=5.0,
        check_same_thread=False,
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 5000")
    conn.execute("PRAGMA query_only = ON")
    return conn


def _tables(conn: sqlite3.Connection) -> set[str]:
    return {
        str(row["name"])
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
    }


def _row(row: Optional[sqlite3.Row]) -> Optional[dict[str, Any]]:
    return dict(row) if row is not None else None


def _stage(stage: str, found: bool, **extra: Any) -> dict[str, Any]:
    node = {"stage": stage, "found": bool(found)}
    node.update(extra)
    return node


class Tracer:
    """双向追溯器（上下文管理器；``close()`` 关闭全部只读连接）。"""

    def __init__(
        self,
        *,
        hot_db: Optional[str] = None,
        outbox_db: Optional[str] = None,
        cold_db: Optional[str] = None,
        rm_db: Optional[str] = None,
    ) -> None:
        self.paths: dict[str, Optional[str]] = {
            "hot": hot_db,
            # outbox 与热面同库（FULL-BUILD 组 B：同事务写 outbox）
            "outbox": outbox_db or hot_db,
            "cold": cold_db,
            "readmodel": rm_db,
        }
        self._conns: dict[str, Optional[sqlite3.Connection]] = {}
        self._tables: dict[str, set[str]] = {}

    # -- 生命周期 ----------------------------------------------------------
    def __enter__(self) -> "Tracer":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def close(self) -> None:
        for conn in self._conns.values():
            if conn is not None:
                try:
                    conn.close()
                except sqlite3.Error:
                    pass
        self._conns.clear()

    def _conn(self, stage: str) -> Optional[sqlite3.Connection]:
        if stage not in self._conns:
            conn = _open_ro(self.paths.get(stage))
            self._conns[stage] = conn
            self._tables[stage] = _tables(conn) if conn is not None else set()
        return self._conns[stage]

    def _has(self, stage: str, table: str) -> bool:
        self._conn(stage)
        return table in self._tables.get(stage, set())

    def _query(self, stage: str, sql: str, params: tuple = ()) -> Optional[dict[str, Any]]:
        conn = self._conn(stage)
        if conn is None:
            return None
        try:
            return _row(conn.execute(sql, params).fetchone())
        except sqlite3.Error:
            return None

    # -- 前向：event → outbox → cold → readmodel --------------------------
    def trace_event(
        self,
        *,
        event_id: Optional[str] = None,
        seq: Optional[int] = None,
        session_id: Optional[str] = None,
    ) -> dict[str, Any]:
        if not event_id and not (isinstance(seq, int) and session_id):
            raise ValueError("trace_event requires event_id, or (session_id and seq)")

        chain: list[dict[str, Any]] = []
        gaps: list[dict[str, Any]] = []
        hot_row: Optional[dict[str, Any]] = None

        if self._conn("hot") is None:
            chain.append(_stage("hot", False))
            gaps.append({"stage": "hot", "reason": "db_missing"})
        elif not self._has("hot", "event"):
            chain.append(_stage("hot", False))
            gaps.append({"stage": "hot", "reason": "table_missing"})
        else:
            if event_id:
                hot_row = self._query("hot", "SELECT * FROM event WHERE event_id = ?",
                                      (event_id,))
            else:
                hot_row = self._query(
                    "hot", "SELECT * FROM event WHERE aggregate_id = ? AND seq = ?",
                    (session_id, int(seq)),
                )
            chain.append(_stage(
                "hot", hot_row is not None,
                event_id=(hot_row or {}).get("event_id", event_id),
                session_id=(hot_row or {}).get("aggregate_id", session_id),
                seq=(hot_row or {}).get("seq", seq),
                type=(hot_row or {}).get("type"),
            ))
            if hot_row is None:
                gaps.append({"stage": "hot", "reason": "missing_event"})

        resolved_event_id = event_id or (hot_row or {}).get("event_id")
        resolved_session = session_id or (hot_row or {}).get("aggregate_id")
        resolved_seq = seq if seq is not None else (hot_row or {}).get("seq")
        resolved_type = (hot_row or {}).get("type")

        # outbox
        outbox_row: Optional[dict[str, Any]] = None
        if self._conn("outbox") is None:
            chain.append(_stage("outbox", False))
            gaps.append({"stage": "outbox", "reason": "db_missing"})
        elif not self._has("outbox", "outbox"):
            chain.append(_stage("outbox", False))
            gaps.append({"stage": "outbox", "reason": "table_missing"})
        else:
            if resolved_event_id:
                outbox_row = self._query(
                    "outbox", "SELECT rowid AS row_key, * FROM outbox WHERE event_id = ?",
                    (resolved_event_id,),
                )
            elif resolved_session is not None and resolved_seq is not None:
                outbox_row = self._query(
                    "outbox",
                    "SELECT rowid AS row_key, * FROM outbox WHERE aggregate_id = ? AND seq = ?",
                    (resolved_session, int(resolved_seq)),
                )
            chain.append(_stage(
                "outbox", outbox_row is not None,
                outbox_id=(outbox_row or {}).get("outbox_id"),
                status=(outbox_row or {}).get("status"),
                attempts=(outbox_row or {}).get("attempts"),
            ))
            if outbox_row is None:
                gaps.append({"stage": "outbox", "reason": "missing_outbox_row"})

        # cold
        cold_row: Optional[dict[str, Any]] = None
        if self._conn("cold") is None:
            chain.append(_stage("cold", False))
            gaps.append({"stage": "cold", "reason": "db_missing"})
        elif not self._has("cold", "cold_event"):
            chain.append(_stage("cold", False))
            gaps.append({"stage": "cold", "reason": "table_missing"})
        else:
            if resolved_event_id:
                cold_row = self._query(
                    "cold", "SELECT * FROM cold_event WHERE event_id = ?",
                    (resolved_event_id,),
                )
            elif resolved_session is not None and resolved_seq is not None:
                cold_row = self._query(
                    "cold", "SELECT * FROM cold_event WHERE aggregate_id = ? AND seq = ?",
                    (resolved_session, int(resolved_seq)),
                )
            chain.append(_stage(
                "cold", cold_row is not None,
                event_id=(cold_row or {}).get("event_id"),
                outbox_id=(cold_row or {}).get("outbox_id"),
                received_at_ms=(cold_row or {}).get("received_at_ms"),
            ))
            if cold_row is None:
                gaps.append({"stage": "cold", "reason": "missing_cold_event"})

        # readmodel
        rm_node, rm_gap = self._readmodel_for_event(
            session_id=resolved_session,
            seq=resolved_seq,
            event_id=resolved_event_id,
            event_type=resolved_type,
            event_data=(hot_row or {}).get("data"),
        )
        chain.append(rm_node)
        if rm_gap is not None:
            gaps.append(rm_gap)

        return {
            "found": all(node["found"] for node in chain),
            "direction": "forward",
            "query": {"event_id": event_id, "session_id": session_id, "seq": seq},
            "chain": chain,
            "gaps": gaps,
        }

    def _readmodel_for_event(
        self,
        *,
        session_id: Optional[str],
        seq: Optional[int],
        event_id: Optional[str],
        event_type: Optional[str],
        event_data: Any,
    ) -> tuple[dict[str, Any], Optional[dict[str, Any]]]:
        if self._conn("readmodel") is None:
            return _stage("readmodel", False), {"stage": "readmodel", "reason": "db_missing"}
        if not self._has("readmodel", "rm_session"):
            return _stage("readmodel", False), {
                "stage": "readmodel", "reason": "table_missing"
            }
        if not session_id:
            return _stage("readmodel", False), {
                "stage": "readmodel", "reason": "session_unresolved"
            }

        session_row = self._query(
            "readmodel", "SELECT * FROM rm_session WHERE session_id = ?", (session_id,)
        )
        watermark_row = self._query(
            "readmodel", "SELECT projected_seq FROM rm_watermark WHERE aggregate_id = ?",
            (session_id,),
        )
        watermark = int(watermark_row["projected_seq"]) if watermark_row else -1
        watermark_ok = seq is not None and watermark >= int(seq)

        terminal_row = None
        if event_id and self._has("readmodel", "rm_terminal"):
            terminal_row = self._query(
                "readmodel", "SELECT * FROM rm_terminal WHERE terminal_event_id = ?",
                (event_id,),
            )

        refs: list[dict[str, str]] = []
        data = event_data
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except ValueError:
                data = {}
        if isinstance(data, Mapping):
            message_id = data.get("message_id")
            if isinstance(message_id, str) and message_id and self._has("readmodel", "rm_message"):
                if self._query("readmodel",
                               "SELECT 1 AS ok FROM rm_message WHERE message_id = ?",
                               (message_id,)) is not None:
                    refs.append({"table": "rm_message", "pk": message_id})
            part_id = data.get("part_id")
            if isinstance(part_id, str) and part_id and self._has("readmodel", "rm_part"):
                if self._query("readmodel", "SELECT 1 AS ok FROM rm_part WHERE part_id = ?",
                               (part_id,)) is not None:
                    refs.append({"table": "rm_part", "pk": part_id})
            tool_call_id = data.get("tool_call_id")
            if isinstance(tool_call_id, str) and tool_call_id and self._has("readmodel", "rm_part"):
                rows = self._conn("readmodel").execute(
                    "SELECT part_id FROM rm_part WHERE data LIKE ? ORDER BY part_id ASC LIMIT 1",
                    (f"%{tool_call_id}%",),
                ).fetchall()
                for row in rows:
                    refs.append({"table": "rm_part", "pk": str(row["part_id"])})

        found = bool(
            session_row is not None
            and (watermark_ok or terminal_row is not None or bool(refs))
        )
        node = _stage(
            "readmodel",
            found,
            session_state=(session_row or {}).get("state"),
            watermark_seq=watermark,
            terminal_event_id=(terminal_row or {}).get("terminal_event_id"),
            event_type=event_type,
            refs=refs,
        )
        if found:
            return node, None
        return node, {"stage": "readmodel", "reason": "row_not_projected"}

    # -- 反向：readmodel 行 → event → outbox → cold ------------------------
    def trace_readmodel(
        self,
        *,
        message_id: Optional[str] = None,
        part_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> dict[str, Any]:
        if not (message_id or part_id or session_id):
            raise ValueError("trace_readmodel requires message_id, part_id or session_id")

        chain: list[dict[str, Any]] = []
        gaps: list[dict[str, Any]] = []
        rm_row: Optional[dict[str, Any]] = None
        resolved_session = session_id
        resolved_message = message_id
        ref_label = ""

        if self._conn("readmodel") is None:
            chain.append(_stage("readmodel", False))
            gaps.append({"stage": "readmodel", "reason": "db_missing"})
        else:
            if message_id and self._has("readmodel", "rm_message"):
                rm_row = self._query(
                    "readmodel", "SELECT * FROM rm_message WHERE message_id = ?", (message_id,)
                )
                ref_label = "rm_message"
            elif part_id and self._has("readmodel", "rm_part"):
                rm_row = self._query(
                    "readmodel", "SELECT * FROM rm_part WHERE part_id = ?", (part_id,)
                )
                if rm_row is not None:
                    resolved_message = rm_row["message_id"]
                ref_label = "rm_part"
            elif session_id and self._has("readmodel", "rm_session"):
                rm_row = self._query(
                    "readmodel", "SELECT * FROM rm_session WHERE session_id = ?", (session_id,)
                )
                ref_label = "rm_session"
            if rm_row is not None:
                resolved_session = rm_row.get("session_id", resolved_session)
            chain.append(_stage(
                "readmodel", rm_row is not None,
                ref=ref_label,
                message_id=(rm_row or {}).get("message_id", resolved_message),
                session_id=resolved_session,
                state=(rm_row or {}).get("state"),
            ))
            if rm_row is None:
                gaps.append({"stage": "readmodel", "reason": "row_missing"})

        # 反向找 event：按 message_id / part_id / tool_call_id / session 过滤
        event_row = self._find_event(
            session_id=resolved_session,
            message_id=resolved_message,
            part_id=part_id,
        ) if self._conn("hot") is not None and self._has("hot", "event") else None
        if self._conn("hot") is None:
            chain.append(_stage("hot", False))
            gaps.append({"stage": "hot", "reason": "db_missing"})
        elif not self._has("hot", "event"):
            chain.append(_stage("hot", False))
            gaps.append({"stage": "hot", "reason": "table_missing"})
        else:
            chain.append(_stage(
                "hot", event_row is not None,
                event_id=(event_row or {}).get("event_id"),
                type=(event_row or {}).get("type"),
                seq=(event_row or {}).get("seq"),
            ))
            if event_row is None:
                gaps.append({"stage": "hot", "reason": "missing_event"})

        event_id = (event_row or {}).get("event_id")
        event_seq = (event_row or {}).get("seq")
        resolved_session = resolved_session or (event_row or {}).get("aggregate_id")

        outbox_row = None
        if self._conn("outbox") is None:
            chain.append(_stage("outbox", False))
            gaps.append({"stage": "outbox", "reason": "db_missing"})
        elif not self._has("outbox", "outbox"):
            chain.append(_stage("outbox", False))
            gaps.append({"stage": "outbox", "reason": "table_missing"})
        else:
            if event_id:
                outbox_row = self._query(
                    "outbox", "SELECT * FROM outbox WHERE event_id = ?", (event_id,)
                )
            if outbox_row is None and resolved_session is not None and event_seq is not None:
                outbox_row = self._query(
                    "outbox",
                    "SELECT * FROM outbox WHERE aggregate_id = ? AND seq = ?",
                    (resolved_session, int(event_seq)),
                )
            chain.append(_stage(
                "outbox", outbox_row is not None,
                outbox_id=(outbox_row or {}).get("outbox_id"),
                status=(outbox_row or {}).get("status"),
            ))
            if outbox_row is None:
                gaps.append({"stage": "outbox", "reason": "missing_outbox_row"})

        cold_row = None
        if self._conn("cold") is None:
            chain.append(_stage("cold", False))
            gaps.append({"stage": "cold", "reason": "db_missing"})
        elif not self._has("cold", "cold_event"):
            chain.append(_stage("cold", False))
            gaps.append({"stage": "cold", "reason": "table_missing"})
        else:
            if event_id:
                cold_row = self._query(
                    "cold", "SELECT * FROM cold_event WHERE event_id = ?", (event_id,)
                )
            if cold_row is None and resolved_session is not None and event_seq is not None:
                cold_row = self._query(
                    "cold", "SELECT * FROM cold_event WHERE aggregate_id = ? AND seq = ?",
                    (resolved_session, int(event_seq)),
                )
            chain.append(_stage(
                "cold", cold_row is not None,
                event_id=(cold_row or {}).get("event_id"),
            ))
            if cold_row is None:
                gaps.append({"stage": "cold", "reason": "missing_cold_event"})

        return {
            "found": all(node["found"] for node in chain),
            "direction": "reverse",
            "query": {
                "message_id": message_id,
                "part_id": part_id,
                "session_id": session_id,
            },
            "chain": chain,
            "gaps": gaps,
        }

    def _find_event(
        self,
        *,
        session_id: Optional[str],
        message_id: Optional[str],
        part_id: Optional[str],
    ) -> Optional[dict[str, Any]]:
        conn = self._conn("hot")
        if conn is None:
            return None
        needles: list[str] = []
        if part_id:
            needles.extend([part_id, part_id.split(":")[-1]])
        if message_id:
            needles.append(message_id)
        try:
            if needles:
                for needle in needles:
                    rows = conn.execute(
                        "SELECT * FROM event WHERE data LIKE ?"
                        " ORDER BY aggregate_id ASC, seq ASC LIMIT 20",
                        (f"%{needle}%",),
                    ).fetchall()
                    if rows:
                        rows = sorted(
                            rows,
                            key=lambda row: (
                                0 if row["type"] == _TERMINAL_TYPE else 1,
                                int(row["seq"]),
                            ),
                        )
                        return dict(rows[0])
            if session_id:
                row = conn.execute(
                    "SELECT * FROM event WHERE aggregate_id = ?"
                    " ORDER BY seq DESC LIMIT 1",
                    (session_id,),
                ).fetchone()
                return _row(row)
        except sqlite3.Error:
            return None
        return None
