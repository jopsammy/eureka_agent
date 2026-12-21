"""cold.purge · 冷面整会话**物理硬删** + 墓碑防复活（受控落点）。

背景（人类 2026-12-14 裁决）::

    直接删热面后，冷面消费者可能把迟到 outbox 重新 ingest，导致「删了又复活」。
    需要墓碑防复活。

边界（承重）：

* **冷面唯一删除落点**：``cold/store.py`` 的 append-only 写守卫**不允许**出现
  ``DELETE FROM cold_event``；冷面物理删除 SQL 只在本文件。
* **单事务**：本模块只执行 SQL，不开事务；由 :meth:`cold.store.ColdStore.purge_aggregate`
  在一个 ``BEGIN IMMEDIATE`` 内调用。
* **墓碑**：``cold_purged(aggregate_id PRIMARY KEY, purged_at_ms)`` 标记载荷已物理删除；
  :meth:`ColdStore.ingest` 命中墓碑 → ``skipped_purged``（不复活、不抛、游标可前进）。
* **游标不动**：``cold_cursor`` 是投递元数据（非账本事实），本文件不触碰。
"""

from __future__ import annotations

import sqlite3
import time

__all__ = ["PURGED_DDL", "ensure_purged_table", "purge_cold_aggregate", "is_purged"]

PURGED_DDL = """
CREATE TABLE IF NOT EXISTS cold_purged (
    aggregate_id TEXT PRIMARY KEY,
    purged_at_ms INTEGER NOT NULL
);
"""


def ensure_purged_table(conn: sqlite3.Connection) -> None:
    conn.execute(PURGED_DDL)


def is_purged(conn: sqlite3.Connection, aggregate_id: str) -> bool:
    """聚合是否已墓碑（表不存在视为未墓碑——旧库兼容）。"""
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'cold_purged'"
    ).fetchone()
    if row is None:
        return False
    hit = conn.execute(
        "SELECT 1 FROM cold_purged WHERE aggregate_id = ?", (aggregate_id,)
    ).fetchone()
    return hit is not None


def purge_cold_aggregate(conn: sqlite3.Connection, aggregate_id: str) -> dict[str, int]:
    """删除 ``aggregate_id`` 的 ``cold_event`` 行并写墓碑（调用方已开事务）。

    返回 ``{"removed_events": int}``；``cold_cursor`` 不动；重复 purge 幂等
    （第二次 ``removed_events=0``，墓碑刷新时间）。
    """
    if not isinstance(aggregate_id, str) or not aggregate_id:
        raise ValueError("aggregate_id must be a non-empty string")

    ensure_purged_table(conn)
    row = conn.execute(
        "SELECT COUNT(*) AS n FROM cold_event WHERE aggregate_id = ?", (aggregate_id,)
    ).fetchone()
    removed_events = int(row["n"])
    conn.execute("DELETE FROM cold_event WHERE aggregate_id = ?", (aggregate_id,))
    conn.execute(
        "INSERT INTO cold_purged (aggregate_id, purged_at_ms) VALUES (?, ?)"
        " ON CONFLICT(aggregate_id) DO UPDATE SET purged_at_ms = excluded.purged_at_ms",
        (aggregate_id, int(time.time() * 1000)),
    )
    return {"removed_events": removed_events}
