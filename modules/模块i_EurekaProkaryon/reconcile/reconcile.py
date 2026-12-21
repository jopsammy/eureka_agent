"""reconcile.reconcile · 三方对账（热面 / 事务性 outbox / 冷面）+ 读模型逐字段对账。

**输出（机判 JSON，键集冻结）**::

    {"ok": bool,
     "seq_gap": [...],
     "missing_event_ids": [...],
     "extra_event_ids": [...],
     "terminal_mismatch": [...],
     "readmodel_mismatch": [...],
     "checked_counts": {...}}

判据（任一非空 → ``ok = False``，即「缺口必须红」）：

1. **seq 连续无洞**：三个来源各自 per-aggregate ``seq`` 必须覆盖 ``0..max`` 无洞；
   且 outbox / cold 的 ``(aggregate_id, seq)`` 集合与热面一致（缺失/多余分列）。
2. **event_id 集合相等**：``missing_event_ids`` = 热面有、outbox 或 cold 缺；
   ``extra_event_ids`` = outbox 或 cold 有、热面无。
3. **terminal 一致**：每会话恰一次；``reason`` / ``terminal_seq`` / ``event_id`` 三源匹配。
4. **读模型逐字段一致**：由热面重建的 ``rm_*`` 与由冷面重建的 ``rm_*`` 逐表逐主键逐字段相等。

只读：本模块以 ``file:...?mode=ro`` + ``PRAGMA query_only = ON`` 打开所有 DB；
**不写任何库**，不依赖执行面，不参与裁决（对账报告是证据，不是权威）。
"""

from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional

__all__ = [
    "READMODEL_PRIMARY_KEYS",
    "READMODEL_TABLES",
    "ReconcileError",
    "reconcile",
    "snapshot_diff",
]

TERMINAL_TYPE = "session.terminal"

READMODEL_TABLES: tuple[str, ...] = (
    "rm_session",
    "rm_message",
    "rm_part",
    "rm_terminal",
    "rm_watermark",
)

READMODEL_PRIMARY_KEYS = {
    "rm_session": "session_id",
    "rm_message": "message_id",
    "rm_part": "part_id",
    # rm_terminal 复合键 (session_id, run_id)：多 run 保留历史行。
    "rm_terminal": "session_id, run_id",
    "rm_watermark": "aggregate_id",
}


class ReconcileError(Exception):
    """对账前置错误（DB 不存在 / 不可读 / 参数非法）。"""

    def __init__(self, code: str, message: str, details: Optional[Mapping[str, Any]] = None):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.details: dict[str, Any] = dict(details or {})


# ---------------------------------------------------------------------------
# 只读加载
# ---------------------------------------------------------------------------


def _db_path(target: Any, *, role: str) -> str:
    if isinstance(target, (str, os.PathLike)):
        path = str(target)
    else:
        path = getattr(target, "db_path", None)
        if not path:
            raise ReconcileError(
                "RECONCILE_BAD_SOURCE", f"{role} must be a db path or expose .db_path"
            )
        path = str(path)
    if not os.path.exists(path):
        raise ReconcileError("RECONCILE_DB_MISSING", f"{role} db not found", {"db_path": path})
    return path


def _open_ro(path: str, *, busy_timeout_ms: int = 5000) -> sqlite3.Connection:
    conn = sqlite3.connect(
        Path(path).resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=busy_timeout_ms / 1000.0,
        check_same_thread=False,
    )
    conn.row_factory = sqlite3.Row
    conn.execute(f"PRAGMA busy_timeout = {int(busy_timeout_ms)}")
    conn.execute("PRAGMA query_only = ON")
    return conn


def _table_names(conn: sqlite3.Connection) -> set[str]:
    return {
        str(row["name"])
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
    }


def _load_ledger(conn: sqlite3.Connection, table: str) -> list[dict[str, Any]]:
    if table not in _table_names(conn):
        return []
    rows = conn.execute(f'SELECT * FROM "{table}" ORDER BY aggregate_id ASC, seq ASC').fetchall()
    out = []
    for row in rows:
        keys = set(row.keys())
        out.append(
            {
                "event_id": str(row["event_id"]),
                "aggregate_id": str(row["aggregate_id"]),
                "seq": int(row["seq"]),
                "type": str(row["type"]),
                "data": json.loads(row["data"]),
                "appended_at_ms": int(row["appended_at_ms"]) if "appended_at_ms" in keys else None,
            }
        )
    return out


def _load_outbox(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    if "outbox" not in _table_names(conn):
        return []
    rows = conn.execute("SELECT * FROM outbox ORDER BY rowid ASC").fetchall()
    out = []
    for row in rows:
        payload = json.loads(row["payload"])
        out.append(
            {
                "outbox_id": str(row["outbox_id"]),
                "event_id": str(row["event_id"]),
                "aggregate_id": str(row["aggregate_id"]),
                "seq": int(row["seq"]),
                "type": str(row["type"]),
                "data": payload.get("data"),
                "status": str(row["status"]),
                "attempts": int(row["attempts"]),
                "payload": payload,
            }
        )
    return out


def _rm_snapshot(target: Any) -> Optional[dict[str, list[dict[str, Any]]]]:
    if target is None:
        return None
    if isinstance(target, Mapping):
        return {str(table): [dict(row) for row in rows] for table, rows in target.items()}
    snapshot = getattr(target, "snapshot", None)
    if callable(snapshot):
        return snapshot()
    path = _db_path(target, role="readmodel")
    conn = _open_ro(path)
    try:
        tables = _table_names(conn)
        out: dict[str, list[dict[str, Any]]] = {}
        for table in READMODEL_TABLES:
            if table not in tables:
                continue
            pk_cols = [c.strip() for c in READMODEL_PRIMARY_KEYS[table].split(",")]
            order = ", ".join(f'"{c}" ASC' for c in pk_cols)
            out[table] = [
                dict(row)
                for row in conn.execute(
                    f'SELECT * FROM "{table}" ORDER BY {order}'
                ).fetchall()
            ]
        return out
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 对账
# ---------------------------------------------------------------------------


def reconcile(
    hot: Any,
    outbox: Any = None,
    cold: Any = None,
    *,
    hot_readmodel: Any = None,
    cold_readmodel: Any = None,
) -> dict[str, Any]:
    """热面 vs outbox vs 冷面三方对账（+ 可选读模型逐字段对账）。

    参数
    ----
    hot / outbox
        DB 路径或暴露 ``.db_path`` 的对象（``EventStore``）；缺省 ``outbox = hot``（同库）。
    cold
        DB 路径或暴露 ``.db_path`` 的对象（``ColdStore``）；``None`` = 冷面缺席
        （会被记为全量缺失，``ok=False``）。
    hot_readmodel / cold_readmodel
        ``rm_*`` 快照 dict、``ReadModelProjector``（有 ``snapshot()``）或 rm DB 路径。
        两者都给 → 逐字段比较；否则 ``readmodel_mismatch = []``（counts 记 0）。
    """
    hot_path = _db_path(hot, role="hot")
    outbox_path = _db_path(outbox, role="outbox") if outbox is not None else hot_path
    cold_path = _db_path(cold, role="cold") if cold is not None else None

    hot_conn = _open_ro(hot_path)
    outbox_conn = _open_ro(outbox_path)
    cold_conn = _open_ro(cold_path) if cold_path is not None else None
    try:
        hot_rows = _load_ledger(hot_conn, "event")
        outbox_rows = _load_outbox(outbox_conn)
        cold_rows = _load_ledger(cold_conn, "cold_event") if cold_conn is not None else []
    finally:
        hot_conn.close()
        outbox_conn.close()
        if cold_conn is not None:
            cold_conn.close()

    seq_gap = _seq_gaps(
        hot={"hot": hot_rows},
        outbox={"outbox": outbox_rows},
        cold={"cold": cold_rows},
    )

    hot_ids = {row["event_id"] for row in hot_rows}
    outbox_ids = {row["event_id"] for row in outbox_rows}
    cold_ids = {row["event_id"] for row in cold_rows}

    missing_in_outbox = sorted(hot_ids - outbox_ids)
    missing_in_cold = sorted(hot_ids - cold_ids)
    missing_event_ids = sorted(set(missing_in_outbox) | set(missing_in_cold))
    extra_in_outbox = sorted(outbox_ids - hot_ids)
    extra_in_cold = sorted(cold_ids - hot_ids)
    extra_event_ids = sorted(set(extra_in_outbox) | set(extra_in_cold))

    terminal_mismatch = _terminal_mismatches(hot_rows, outbox_rows, cold_rows)

    rm_hot = _rm_snapshot(hot_readmodel)
    rm_cold = _rm_snapshot(cold_readmodel)
    readmodel_mismatch = snapshot_diff(rm_hot, rm_cold) if (rm_hot is not None and rm_cold is not None) else []

    hot_terminals = [row for row in hot_rows if row["type"] == TERMINAL_TYPE]
    outbox_terminals = [row for row in outbox_rows if row["type"] == TERMINAL_TYPE]
    cold_terminals = [row for row in cold_rows if row["type"] == TERMINAL_TYPE]
    aggregates = {
        row["aggregate_id"] for row in hot_rows + outbox_rows + cold_rows
    }

    checked_counts = {
        "hot_events": len(hot_rows),
        "outbox_rows": len(outbox_rows),
        "outbox_pending": sum(1 for row in outbox_rows if row["status"] == "pending"),
        "outbox_published": sum(1 for row in outbox_rows if row["status"] == "published"),
        "outbox_failed": sum(1 for row in outbox_rows if row["status"] == "failed"),
        "cold_events": len(cold_rows),
        "aggregates": len(aggregates),
        "hot_terminals": len(hot_terminals),
        "outbox_terminals": len(outbox_terminals),
        "cold_terminals": len(cold_terminals),
        "missing_in_outbox": len(missing_in_outbox),
        "missing_in_cold": len(missing_in_cold),
        "extra_in_outbox": len(extra_in_outbox),
        "extra_in_cold": len(extra_in_cold),
        "readmodel_tables_compared": (
            len(set(rm_hot) | set(rm_cold)) if (rm_hot is not None and rm_cold is not None) else 0
        ),
        "readmodel_rows_compared": (
            sum(len(rows) for rows in rm_hot.values()) if rm_hot is not None else 0
        ),
    }

    ok = not (seq_gap or missing_event_ids or extra_event_ids or terminal_mismatch or readmodel_mismatch)
    return {
        "ok": bool(ok),
        "seq_gap": seq_gap,
        "missing_event_ids": missing_event_ids,
        "extra_event_ids": extra_event_ids,
        "terminal_mismatch": terminal_mismatch,
        "readmodel_mismatch": readmodel_mismatch,
        "checked_counts": checked_counts,
    }


# ---------------------------------------------------------------------------
# 判据实现
# ---------------------------------------------------------------------------


def _seq_gaps(
    *,
    hot: Mapping[str, list[dict[str, Any]]],
    outbox: Mapping[str, list[dict[str, Any]]],
    cold: Mapping[str, list[dict[str, Any]]],
) -> list[dict[str, Any]]:
    gaps: list[dict[str, Any]] = []
    sources = {"hot": hot["hot"], "outbox": outbox["outbox"], "cold": cold["cold"]}
    seq_sets: dict[str, dict[str, set[int]]] = {}
    for source, rows in sources.items():
        per_aggregate: dict[str, set[int]] = {}
        for row in rows:
            per_aggregate.setdefault(row["aggregate_id"], set()).add(int(row["seq"]))
        seq_sets[source] = per_aggregate
        for aggregate_id in sorted(per_aggregate):
            seen = per_aggregate[aggregate_id]
            maximum = max(seen)
            holes = sorted(set(range(0, maximum + 1)) - seen)
            if holes:
                gaps.append(
                    {
                        "source": source,
                        "aggregate_id": aggregate_id,
                        "kind": "hole",
                        "missing_seqs": holes,
                    }
                )

    hot_sets = seq_sets["hot"]
    for other in ("outbox", "cold"):
        other_sets = seq_sets[other]
        for aggregate_id in sorted(set(hot_sets) | set(other_sets)):
            hot_seqs = hot_sets.get(aggregate_id, set())
            other_seqs = other_sets.get(aggregate_id, set())
            missing = sorted(hot_seqs - other_seqs)
            extra = sorted(other_seqs - hot_seqs)
            if missing:
                gaps.append(
                    {
                        "source": f"hot_vs_{other}",
                        "aggregate_id": aggregate_id,
                        "kind": "missing_in_" + other,
                        "missing_seqs": missing,
                    }
                )
            if extra:
                gaps.append(
                    {
                        "source": f"{other}_vs_hot",
                        "aggregate_id": aggregate_id,
                        "kind": "extra_in_" + other,
                        "extra_seqs": extra,
                    }
                )
    return gaps


def _terminals_by_aggregate(rows: Iterable[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        if row["type"] == TERMINAL_TYPE:
            out.setdefault(row["aggregate_id"], []).append(row)
    return out


def _terminal_mismatches(
    hot_rows: list[dict[str, Any]],
    outbox_rows: list[dict[str, Any]],
    cold_rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    hot = _terminals_by_aggregate(hot_rows)
    outbox = _terminals_by_aggregate(outbox_rows)
    cold = _terminals_by_aggregate(cold_rows)
    mismatches: list[dict[str, Any]] = []
    for aggregate_id in sorted(set(hot) | set(outbox) | set(cold)):
        hot_terms = hot.get(aggregate_id, [])
        outbox_terms = outbox.get(aggregate_id, [])
        cold_terms = cold.get(aggregate_id, [])
        problems: list[str] = []
        if len(hot_terms) > 1:
            problems.append("hot_terminal_count>1")
        if len(cold_terms) > 1:
            problems.append("cold_terminal_count>1")
        if len(outbox_terms) > 1:
            problems.append("outbox_terminal_count>1")
        if hot_terms and not cold_terms:
            problems.append("cold_terminal_missing")
        if hot_terms and not outbox_terms:
            problems.append("outbox_terminal_missing")
        if cold_terms and not hot_terms:
            problems.append("cold_terminal_without_hot")
        if hot_terms and outbox_terms and not _same_terminal(hot_terms[0], outbox_terms[0]):
            problems.append("outbox_terminal_mismatch")
        if hot_terms and cold_terms and not _same_terminal(hot_terms[0], cold_terms[0]):
            problems.append("cold_terminal_mismatch")
        if problems:
            mismatches.append(
                {
                    "aggregate_id": aggregate_id,
                    "problems": problems,
                    "hot_terminal_count": len(hot_terms),
                    "outbox_terminal_count": len(outbox_terms),
                    "cold_terminal_count": len(cold_terms),
                    "hot": _terminal_fact(hot_terms[0]) if hot_terms else None,
                    "outbox": _terminal_fact(outbox_terms[0]) if outbox_terms else None,
                    "cold": _terminal_fact(cold_terms[0]) if cold_terms else None,
                }
            )
    return mismatches


def _terminal_fact(row: Mapping[str, Any]) -> dict[str, Any]:
    data = row.get("data") or {}
    return {
        "event_id": row["event_id"],
        "seq": int(row["seq"]),
        "reason": data.get("reason"),
        "terminal_seq": data.get("terminal_seq"),
    }


def _same_terminal(left: Mapping[str, Any], right: Mapping[str, Any]) -> bool:
    return _terminal_fact(left) == _terminal_fact(right)


# ---------------------------------------------------------------------------
# 读模型逐字段比较（与 cold.replay.snapshot_diff 同口径；避免对冷面包的硬依赖）
# ---------------------------------------------------------------------------


def snapshot_diff(
    left: Mapping[str, list[dict[str, Any]]],
    right: Mapping[str, list[dict[str, Any]]],
) -> list[dict[str, Any]]:
    mismatches: list[dict[str, Any]] = []
    for table in sorted(set(left) | set(right)):
        left_rows = {_pk(table, row): row for row in left.get(table, [])}
        right_rows = {_pk(table, row): row for row in right.get(table, [])}
        missing = sorted(set(left_rows) - set(right_rows))
        extra = sorted(set(right_rows) - set(left_rows))
        field_mismatch = []
        for key in sorted(set(left_rows) & set(right_rows)):
            diff_fields = sorted(
                name
                for name in set(left_rows[key]) | set(right_rows[key])
                if left_rows[key].get(name) != right_rows[key].get(name)
            )
            if diff_fields:
                field_mismatch.append({"pk": key, "fields": diff_fields})
        if missing or extra or field_mismatch:
            mismatches.append(
                {
                    "table": table,
                    "missing_in_right": missing,
                    "extra_in_right": extra,
                    "field_mismatch": field_mismatch,
                }
            )
    return mismatches


def _pk(table: str, row: Mapping[str, Any]) -> str:
    # rm_terminal 复合键 (session_id, run_id)：多 run 不得折叠为同一键（否则 snapshot_diff 漏行）。
    if table == "rm_terminal" and "session_id" in row:
        return f'{row["session_id"]}:{row.get("run_id", 0)}'
    for key in ("session_id", "message_id", "part_id", "aggregate_id"):
        if key in row:
            return str(row[key])
    return repr(sorted(row.items()))
