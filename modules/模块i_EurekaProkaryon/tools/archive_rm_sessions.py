#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""会话老化裁剪 / 归档（2026-12-12 累积超载修复，模块17 §八-#2/#3 配套）。

背景
----
核 ``GET /session/status`` 与 ``GET /session`` 列表都读热读模型 ``rm_session``。
会话无限累积（现场 1587 行 / 1422 eureka 作用域）导致：
- ``/session/status`` 单响应 ~74KB，小通道上每 30s 触发 ``IncompleteRead``；
- F34 守卫 inventory 预算（limit）对超额会话「盲」。

本脚本把**老的、已终态、且已完整投影**的会话行从热读模型 ``rm_session`` **归档**：
先导出到 run-scoped 冷档（JSONL + manifest）→ 再在单事务内删除这些热行。

保守不变量（不可让渡）
----------------------
1. **不删 truth ledger 原始事件**：只动 ``rm_session``；``event`` / ``outbox`` / ``rm_watermark``
   一字节不改（归档后仍可由账本 ``_durable_state_frame`` 逐会话重建 / 读取）。
2. **不碰活跃/近期会话**：只归档 ``state='terminal'`` 且 ``updated_at_ms`` 早于阈值的行；
   ``recent_guard_hours``（缺省 1h）是硬下限，任何模式下都不归档更近的行。
3. **归档可逆**：冷档 JSONL 逐行保留原字段，``--restore`` 可原样 ``INSERT OR REPLACE`` 回
   ``rm_session``。
4. **只归档已投影行**：``rm_watermark.projected_seq >= rm_session.seq``，避免下次
   ``catch_up`` 立即重投影回来。

用法
----
```
python archive_rm_sessions.py --db <truth_eureka.db> --older-than-hours 24          # 干跑+落档+删除
python archive_rm_sessions.py --db <...> --older-than-hours 24 --dry-run            # 只统计
python archive_rm_sessions.py --db <...> --max-hot 500 --older-than-hours 0         # 主动修剪到 <=500
python archive_rm_sessions.py --db <...> --restore <archive.jsonl>                  # 回灌
```
"""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
import time
from datetime import datetime, timezone
from typing import Any, Optional

RM_SESSION_COLUMNS = (
    "session_id", "state", "version", "seq", "agent",
    "created_at_ms", "updated_at_ms", "terminal_reason", "terminal_event_id",
)

# 模块17 叶1：归档选取条件以 **terminal_locked=1**（真终态权威）为准，
# 不再按只读派生列 ``state='terminal'`` 判定——可正确纳入 `state=busy + 真终态`
# 的存量矛盾行。旧库缺列时回退 legacy ``state='terminal'``（幂等、可重跑）。
_SELECT_SQL_TEMPLATE = (
    "SELECT s.session_id, s.state, s.version, s.seq, s.agent, "
    "s.created_at_ms, s.updated_at_ms, s.terminal_reason, s.terminal_event_id "
    "FROM rm_session s "
    "LEFT JOIN rm_watermark w ON w.aggregate_id = s.session_id "
    "WHERE {terminal_predicate} "
    "  AND s.updated_at_ms < ? "
    "ORDER BY s.updated_at_ms ASC, s.session_id ASC"
)


def _has_column(conn: sqlite3.Connection, table: str, column: str) -> bool:
    """表是否存在指定列（旧库迁移前无 terminal_locked → 回退 legacy 判定）。"""
    try:
        return any(str(row[1]) == column
                   for row in conn.execute("PRAGMA table_info(%s)" % table))
    except sqlite3.Error:
        return False


def _build_select_sql(*, has_terminal_locked: bool) -> str:
    predicate = "s.terminal_locked = 1" if has_terminal_locked else "s.state = 'terminal'"
    return _SELECT_SQL_TEMPLATE.format(terminal_predicate=predicate)


def _utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _connect(db_path: str) -> sqlite3.Connection:
    if not os.path.isfile(db_path):
        raise FileNotFoundError("truth db 不存在: %s" % db_path)
    conn = sqlite3.connect(db_path, timeout=30.0)
    conn.execute("PRAGMA busy_timeout = 30000")
    conn.row_factory = sqlite3.Row
    return conn


def _count(conn: sqlite3.Connection) -> int:
    return int(conn.execute("SELECT COUNT(*) FROM rm_session").fetchone()[0])


def _fully_projected(row: sqlite3.Row, projected_seq: Optional[int]) -> bool:
    if projected_seq is None:
        return False
    try:
        return int(row["seq"]) <= int(projected_seq)
    except (TypeError, ValueError):
        return False


def _scan_candidates(conn: sqlite3.Connection, *, older_than_hours: float,
                     recent_guard_hours: float, max_hot: Optional[int],
                     now_ms: Optional[int] = None
                     ) -> tuple[list[dict], dict[str, Any]]:
    """返回待归档行 + 统计（纯读，不改库）。

    - ``older_than_hours > 0``：归档所有「终态 & 已投影 & 龄期超过该阈值」的行；
    - ``recent_guard_hours``（缺省 1h）：**硬下限**，任何模式都不归档更近的行；
    - ``max_hot``：在硬下限之外「最老优先」追加，使热面降到 ≤ max_hot（够不著时保留残差）。
    """
    now = int(now_ms if now_ms is not None else time.time() * 1000)
    age_cutoff = now - int(max(0.0, older_than_hours) * 3600 * 1000)
    if recent_guard_hours > 0:
        hard_cutoff = now - int(recent_guard_hours * 3600 * 1000)
    else:
        hard_cutoff = now + 1  # 无 recent guard：所有已终态行都属可归档窗
    watermark = {
        str(r[0]): int(r[1])
        for r in conn.execute("SELECT aggregate_id, projected_seq FROM rm_watermark")
    }
    has_terminal_locked = _has_column(conn, "rm_session", "terminal_locked")
    terminal_filter = "terminal_locked" if has_terminal_locked else "legacy_state"
    select_sql = _build_select_sql(has_terminal_locked=has_terminal_locked)
    eligible = [
        dict(r) for r in conn.execute(select_sql, (hard_cutoff,))
        if _fully_projected(r, watermark.get(str(r["session_id"])))
    ]  # 已按 updated_at 升序（最老在前）
    hot_before = _count(conn)

    if older_than_hours > 0:
        rows = [r for r in eligible if int(r["updated_at_ms"]) < age_cutoff]
    else:
        rows = []
    picked_ids = {r["session_id"] for r in rows}
    projected_after = hot_before - len(rows)
    target_met = max_hot is None or projected_after <= int(max_hot)
    if max_hot is not None and projected_after > int(max_hot):
        need = projected_after - int(max_hot)
        extra = [r for r in eligible if r["session_id"] not in picked_ids]
        rows.extend(extra[:need])
        target_met = (hot_before - len(rows)) <= int(max_hot)

    stats = {
        "now_ms": now,
        "hot_before": hot_before,
        "age_cutoff_ms": age_cutoff,
        "recent_guard_cutoff_ms": hard_cutoff,
        "eligible": len(eligible),
        "selected": len(rows),
        "max_hot": max_hot,
        "target_met": target_met,
        # 叶1：本次选取依据（terminal_locked=1 真终态 / 旧库回退 state=terminal）。
        "terminal_filter": terminal_filter,
    }
    return rows, stats


def _write_archive(rows: list[dict], archive_dir: str) -> dict[str, str]:
    os.makedirs(archive_dir, exist_ok=True)
    stamp = _utc_stamp()
    jsonl_path = os.path.join(archive_dir, "archived_rm_session-%s.jsonl" % stamp)
    manifest_path = os.path.join(archive_dir, "archive_manifest-%s.json" % stamp)
    with open(jsonl_path, "w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    manifest = {
        "kind": "rm_session_archive",
        "created_at_ms": int(time.time() * 1000),
        "count": len(rows),
        "columns": list(RM_SESSION_COLUMNS),
        "jsonl": os.path.basename(jsonl_path),
        "note": "hot-rm_session archival; truth ledger events retained (not deleted)",
    }
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
    return {"jsonl": jsonl_path, "manifest": manifest_path}


def archive_terminal_sessions(db_path: str, *, archive_dir: Optional[str] = None,
                              older_than_hours: float = 24.0,
                              recent_guard_hours: float = 1.0,
                              max_hot: Optional[int] = None,
                              dry_run: bool = False) -> dict[str, Any]:
    """归档老终态会话（导出冷档 + 从热 rm_session 删除；events 不动）。"""
    conn = _connect(db_path)
    try:
        rows, stats = _scan_candidates(
            conn, older_than_hours=older_than_hours,
            recent_guard_hours=recent_guard_hours, max_hot=max_hot)
        out_dir = archive_dir or os.path.join(
            os.path.dirname(os.path.abspath(db_path)), "session_archive")
        result: dict[str, Any] = dict(stats)
        result["dry_run"] = bool(dry_run)
        result["archive_dir"] = out_dir
        if not rows:
            result["archived_count"] = 0
            result["hot_after"] = stats["hot_before"]
            return result
        paths = _write_archive(rows, out_dir)
        result.update(paths)
        if dry_run:
            result["archived_count"] = 0
            result["would_archive"] = len(rows)
            result["hot_after"] = stats["hot_before"]
            return result
        ids = [str(r["session_id"]) for r in rows]
        with conn:  # 单事务；只 DELETE rm_session，绝不动 event
            conn.executemany(
                "DELETE FROM rm_session WHERE session_id = ?",
                [(sid,) for sid in ids],
            )
        result["archived_count"] = len(ids)
        result["hot_after"] = _count(conn)
        return result
    finally:
        conn.close()


def restore_archived(db_path: str, archive_jsonl: str) -> dict[str, Any]:
    """把冷档 JSONL 原样回灌 rm_session（可逆；INSERT OR REPLACE）。"""
    if not os.path.isfile(archive_jsonl):
        raise FileNotFoundError("归档文件不存在: %s" % archive_jsonl)
    placeholders = ",".join("?" for _ in RM_SESSION_COLUMNS)
    sql = "INSERT OR REPLACE INTO rm_session (%s) VALUES (%s)" % (
        ",".join(RM_SESSION_COLUMNS), placeholders)
    rows: list[tuple] = []
    with open(archive_jsonl, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            rows.append(tuple(obj.get(col) for col in RM_SESSION_COLUMNS))
    conn = _connect(db_path)
    try:
        with conn:
            conn.executemany(sql, rows)
        return {"restored": len(rows), "hot_after": _count(conn)}
    finally:
        conn.close()


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="archive old terminal rm_session rows (hot face pruner)")
    p.add_argument("--db", required=True, help="truth_eureka.db path")
    p.add_argument("--archive-dir", default=None)
    p.add_argument("--older-than-hours", type=float, default=24.0)
    p.add_argument("--recent-guard-hours", type=float, default=1.0)
    p.add_argument("--max-hot", type=int, default=None)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--restore", default=None, help="restore from archived JSONL")
    p.add_argument("--json", action="store_true")
    return p


def main(argv: Optional[list[str]] = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.restore:
        result = restore_archived(args.db, args.restore)
    else:
        result = archive_terminal_sessions(
            args.db, archive_dir=args.archive_dir,
            older_than_hours=args.older_than_hours,
            recent_guard_hours=args.recent_guard_hours,
            max_hot=args.max_hot, dry_run=args.dry_run)
    print(json.dumps(result, ensure_ascii=False, indent=2)
          if args.json else json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
