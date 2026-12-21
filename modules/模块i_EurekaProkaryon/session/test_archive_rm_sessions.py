# -*- coding: utf-8 -*-
"""会话老化裁剪 / 归档脚本的先红后绿测试（模块17 §八-#2/#3）。

不变量：
- 只归档「终态 + 已投影 + 龄期达标」的热 ``rm_session`` 行；
- ``recent_guard`` 硬下限内（近期/活跃）永不归档；
- truth ledger ``event`` 一字节不动（归档可逆 = 只删热读模型行）；
- ``--restore`` 可原样回灌。
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import time

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
for _path in (_HERE, os.path.join(_MODULE_DIR, "aep"), os.path.join(_MODULE_DIR, "tools")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from archive_rm_sessions import (  # noqa: E402
    archive_terminal_sessions,
    restore_archived,
)


_SCHEMA = """
CREATE TABLE rm_session (
  session_id TEXT PRIMARY KEY, state TEXT, version INTEGER, seq INTEGER, agent TEXT,
  created_at_ms INTEGER, updated_at_ms INTEGER, terminal_reason TEXT, terminal_event_id TEXT);
CREATE TABLE rm_watermark (aggregate_id TEXT PRIMARY KEY, projected_seq INTEGER);
CREATE TABLE event (
  event_id TEXT PRIMARY KEY, aggregate_id TEXT, seq INTEGER, type TEXT, data TEXT,
  durable INTEGER, causation_id TEXT, correlation_id TEXT, fencing_token INTEGER,
  schema_version TEXT, appended_at_ms INTEGER);
"""


def _make_db(path: str, now_ms: int) -> None:
    conn = sqlite3.connect(path)
    try:
        conn.executescript(_SCHEMA)
        rows = []
        # 3 老终态（已投影，>0.5h）
        for i in range(3):
            sid = "ses_old_%d" % i
            rows.append((sid, "terminal", 1, 10 + i, "eureka",
                         now_ms - 6 * 3600 * 1000,
                         now_ms - (5 - i) * 3600 * 1000, "completed", "evt_%d" % i))
        # 1 近期终态（10min，recent guard 内 → 不归档）
        rows.append(("ses_recent_term", "terminal", 1, 20, "eureka",
                     now_ms - 3600 * 1000, now_ms - 10 * 60 * 1000, "completed", "evt_r"))
        # 1 老 idle（非终态 → 不归档）
        rows.append(("ses_idle", "idle", 0, 0, "eureka",
                     now_ms - 10 * 3600 * 1000, now_ms - 10 * 3600 * 1000, None, None))
        # 1 老终态但未投影（无 watermark → 不归档，防 catch_up 重投影）
        rows.append(("ses_unproj", "terminal", 1, 30, "eureka",
                     now_ms - 9 * 3600 * 1000, now_ms - 9 * 3600 * 1000, "completed", "evt_u"))
        conn.executemany(
            "INSERT INTO rm_session VALUES (?,?,?,?,?,?,?,?,?)", rows)
        conn.executemany(
            "INSERT INTO rm_watermark VALUES (?,?)",
            [("ses_old_%d" % i, 10 + i) for i in range(3)]
            + [("ses_recent_term", 20), ("ses_idle", 0)])  # 不给 ses_unproj
        conn.executemany(
            "INSERT INTO event (event_id, aggregate_id, seq, type, data, durable, "
            "appended_at_ms) VALUES (?,?,?,?,?,?,?)",
            [("evt_%d" % i, "ses_old_%d" % i, 10 + i, "session.terminal", "{}", 1,
              now_ms) for i in range(3)])
        conn.commit()
    finally:
        conn.close()


def _count(path: str, table: str) -> int:
    conn = sqlite3.connect(path)
    try:
        return int(conn.execute("SELECT COUNT(*) FROM %s" % table).fetchone()[0])
    finally:
        conn.close()


def _ids(path: str) -> set[str]:
    conn = sqlite3.connect(path)
    try:
        return {r[0] for r in conn.execute("SELECT session_id FROM rm_session")}
    finally:
        conn.close()


def test_archive_only_old_projected_terminal_keeps_events(tmp_path):
    db = str(tmp_path / "truth.db")
    now_ms = int(time.time() * 1000)
    _make_db(db, now_ms)
    events_before = _count(db, "event")
    hot_before = _count(db, "rm_session")
    assert hot_before == 6

    res = archive_terminal_sessions(
        db, archive_dir=str(tmp_path / "archive"),
        older_than_hours=1, recent_guard_hours=0.5, max_hot=None)

    print("ARCHIVE res=%s" % json.dumps({k: res.get(k) for k in (
        "hot_before", "hot_after", "archived_count", "selected", "eligible")}))
    assert res["archived_count"] == 3
    assert res["hot_after"] == 3
    remaining = _ids(db)
    assert remaining == {"ses_recent_term", "ses_idle", "ses_unproj"}, remaining
    # truth ledger 不动
    assert _count(db, "event") == events_before
    # 冷档存在且行数一致
    with open(res["jsonl"], "r", encoding="utf-8") as fh:
        lines = [ln for ln in fh.read().splitlines() if ln.strip()]
    assert len(lines) == 3
    manifest = json.loads(open(res["manifest"], "r", encoding="utf-8").read())
    assert manifest["count"] == 3
    assert manifest["kind"] == "rm_session_archive"


def test_archive_is_reversible_via_restore(tmp_path):
    db = str(tmp_path / "truth.db")
    now_ms = int(time.time() * 1000)
    _make_db(db, now_ms)
    hot_before = _count(db, "rm_session")

    res = archive_terminal_sessions(
        db, archive_dir=str(tmp_path / "archive"),
        older_than_hours=1, recent_guard_hours=0.5)
    assert res["archived_count"] == 3
    assert _count(db, "rm_session") == hot_before - 3

    restored = restore_archived(db, res["jsonl"])
    assert restored["restored"] == 3
    assert _count(db, "rm_session") == hot_before
    assert "ses_old_0" in _ids(db)


def test_max_hot_prunes_oldest_within_recent_guard(tmp_path):
    db = str(tmp_path / "truth.db")
    now_ms = int(time.time() * 1000)
    conn = sqlite3.connect(db)
    try:
        conn.executescript(_SCHEMA)
        # 5 老终态（1h..5h，均 > recent guard 0.5h）+ 1 idle
        for i in range(5):
            sid = "ses_t_%d" % i
            conn.execute("INSERT INTO rm_session VALUES (?,?,?,?,?,?,?,?,?)",
                         (sid, "terminal", 1, i, "eureka",
                          now_ms - 6 * 3600 * 1000,
                          now_ms - (i + 1) * 3600 * 1000, "completed", "e%d" % i))
            conn.execute("INSERT INTO rm_watermark VALUES (?,?)", (sid, i))
        conn.execute("INSERT INTO rm_session VALUES (?,?,?,?,?,?,?,?,?)",
                     ("ses_live", "idle", 0, 0, "eureka",
                      now_ms - 3600 * 1000, now_ms - 3600 * 1000, None, None))
        conn.commit()
    finally:
        conn.close()

    res = archive_terminal_sessions(
        db, archive_dir=str(tmp_path / "archive"),
        older_than_hours=0, recent_guard_hours=0.5, max_hot=2)
    print("MAX_HOT res=%s" % json.dumps({k: res.get(k) for k in (
        "hot_before", "hot_after", "archived_count", "target_met")}))
    # hot_before=6 -> target 2 -> archive 4（最老优先）
    assert res["archived_count"] == 4
    assert res["hot_after"] == 2
    assert res["target_met"] is True
    assert "ses_live" in _ids(db)  # idle 永不归档
    # 最老的 ses_t_4（5h）应被归档
    assert "ses_t_4" not in _ids(db)


def test_dry_run_writes_archive_but_does_not_delete(tmp_path):
    db = str(tmp_path / "truth.db")
    now_ms = int(time.time() * 1000)
    _make_db(db, now_ms)
    before = _count(db, "rm_session")
    res = archive_terminal_sessions(
        db, archive_dir=str(tmp_path / "archive"),
        older_than_hours=1, recent_guard_hours=0.5, dry_run=True)
    assert res["archived_count"] == 0
    assert res["would_archive"] == 3
    assert _count(db, "rm_session") == before
    assert os.path.isfile(res["jsonl"])
