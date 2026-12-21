"""叶A · 模块17 红队六漏洞 reducer 修复证据（两跑制：先 RED 后 GREEN）。

本文件是叶A（reducer 修复）自建的临时红先证套件，**不替代** leafC 对
``test_mod17_redteam_reducer.py`` 的 FINDING 翻转。每项在此先写「修复后正确行为」
断言：改前 RED（失败）→ 改后 GREEN（通过），证明判据非恒真。

覆盖：
- RT-V1 终态后重放 session.created 不复位锁存；
- RT-V2 resume(run=1) 后重放 created 不回退 run_id；
- RT-GF1 非 suspended 携 suspend_kind → PROJECTION_BAD_PAYLOAD；
- RT-GF2 未知旧 state / terminal 无 reason 不可恢复 → PROJECTION_MIGRATION_BLOCKED；
- RT-GF2(恢复) terminal 无 reason 但事件可恢复 → 归正自洽；
- RT-V3 迟到旧 run terminal 不误锁新 run；
- RT-V4 合法新 run 完成落 rm_terminal(run,current) 与 rm_session 一致；
- 单 run 向后兼容（无 run_id 的 terminal 按 run=0，仍恰一行）。
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import tempfile

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
if _MODULES_DIR not in sys.path:
    sys.path.insert(0, _MODULES_DIR)

from 模块i_EurekaProkaryon.readmodel.projector import (  # noqa: E402
    ProjectionError,
    ReadModelProjector,
    migrate_session_axes,
)
from 模块i_EurekaProkaryon.readmodel.query import ReadModelQuery  # noqa: E402

_SID = "ses_leafA_mod17"


def _ev(seq, etype, data, appended_at_ms, sid=_SID):
    return {
        "event_id": f"evt_leafA_{sid}_{seq}",
        "aggregate_id": sid,
        "seq": int(seq),
        "type": etype,
        "data": data,
        "appended_at_ms": int(appended_at_ms),
    }


def _tmp_db(prefix: str) -> str:
    tmpdir = tempfile.mkdtemp(prefix=prefix)
    return os.path.join(tmpdir, "rm.db")


def _cleanup(db_path: str) -> None:
    for suffix in ("", "-wal", "-shm"):
        try:
            os.remove(db_path + suffix)
        except OSError:
            pass
    try:
        os.rmdir(os.path.dirname(db_path))
    except OSError:
        pass


def _row(projector: ReadModelProjector, sid: str = _SID) -> dict:
    rows = projector.snapshot()["rm_session"]
    return next(r for r in rows if r["session_id"] == sid)


def _term_rows(projector: ReadModelProjector) -> list[dict]:
    return [r for r in projector.snapshot()["rm_terminal"] if r["session_id"] == _SID]


def _seed_to_terminal(projector: ReadModelProjector) -> None:
    for event in (
        _ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 1000),
        _ev(1, "session.status", {"sessionID": _SID, "status": "busy"}, 2000),
        _ev(2, "session.terminal",
            {"reason": "interrupted", "resumable": True, "terminal_seq": 2}, 3000),
    ):
        projector.apply(event)


# ---------------------------------------------------------------------------
# RT-V1
# ---------------------------------------------------------------------------
def test_leafA_v1_created_replay_keeps_terminal_latched():
    db_path = _tmp_db("leafA_v1_")
    projector = ReadModelProjector(db_path)
    try:
        _seed_to_terminal(projector)
        projector.apply(_ev(9, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 9000))
        row = _row(projector)
        assert row["state"] == "terminal", row
        assert row["lifecycle"] == "interrupted", row
        assert row["terminal_reason"] == "interrupted", row
        assert int(row["terminal_locked"]) == 1, row
    finally:
        projector.close()
        _cleanup(db_path)


# ---------------------------------------------------------------------------
# RT-V2
# ---------------------------------------------------------------------------
def test_leafA_v2_created_replay_after_resume_keeps_run_id():
    db_path = _tmp_db("leafA_v2_")
    projector = ReadModelProjector(db_path)
    try:
        _seed_to_terminal(projector)
        projector.apply(_ev(3, "message.user",
                            {"message_id": "msg_leafA_resume", "role": "user", "text": "go"}, 4000))
        assert int(_row(projector)["run_id"]) == 1
        projector.apply(_ev(10, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 10000))
        row = _row(projector)
        assert int(row["run_id"]) >= 1, row
        assert int(row["terminal_locked"]) == 0, row
        assert row["terminal_reason"] is None, row
    finally:
        projector.close()
        _cleanup(db_path)


# ---------------------------------------------------------------------------
# RT-GF1
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("payload", [
    {"status": "idle", "suspend_kind": "task"},
    {"status": "busy", "liveness": "active", "suspend_kind": "task"},
    {"status": "busy", "liveness": "stalled", "suspend_kind": "io"},
])
def test_leafA_gf1_non_suspended_suspend_kind_rejected(payload):
    db_path = _tmp_db("leafA_gf1_")
    projector = ReadModelProjector(db_path)
    try:
        projector.apply(_ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 1000))
        with pytest.raises(ProjectionError) as ei:
            projector.apply(_ev(1, "session.status", {"sessionID": _SID, **payload}, 2000))
        assert ei.value.code == "PROJECTION_BAD_PAYLOAD", ei.value
    finally:
        projector.close()
        _cleanup(db_path)


# ---------------------------------------------------------------------------
# RT-GF2 · 迁移 BLOCKED
# ---------------------------------------------------------------------------
_OLD_RM_SESSION_DDL = """
CREATE TABLE rm_session (
  session_id        TEXT PRIMARY KEY,
  state             TEXT NOT NULL,
  version           INTEGER NOT NULL DEFAULT 0,
  seq               INTEGER NOT NULL DEFAULT -1,
  agent             TEXT,
  created_at_ms     INTEGER NOT NULL,
  updated_at_ms     INTEGER NOT NULL,
  terminal_reason   TEXT,
  terminal_event_id TEXT
);
"""

_OLD_EVENT_DDL = """
CREATE TABLE event (
  event_id     TEXT PRIMARY KEY,
  aggregate_id TEXT NOT NULL,
  type         TEXT NOT NULL,
  seq          INTEGER NOT NULL,
  data         TEXT
);
"""


def _build_old_db(db_path, rows, events=()):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript(_OLD_RM_SESSION_DDL)
    conn.executemany(
        "INSERT INTO rm_session (session_id, state, version, seq, created_at_ms,"
        " updated_at_ms, terminal_reason) VALUES (?, ?, ?, ?, ?, ?, ?)",
        rows,
    )
    if events:
        conn.executescript(_OLD_EVENT_DDL)
        conn.executemany(
            "INSERT INTO event (event_id, aggregate_id, type, seq, data) VALUES (?, ?, ?, ?, ?)",
            events,
        )
    conn.commit()
    return conn


def test_leafA_gf2_unknown_state_blocked():
    db_path = _tmp_db("leafA_gf2_unknown_")
    conn = _build_old_db(db_path, (("s_weird", "weird", 0, 0, 1000, 1000, None),))
    try:
        with pytest.raises(ProjectionError) as ei:
            migrate_session_axes(conn)
        assert ei.value.code == "PROJECTION_MIGRATION_BLOCKED", ei.value
        assert "s_weird" in json.dumps(ei.value.details, ensure_ascii=False), ei.value.details
    finally:
        conn.close()
        _cleanup(db_path)


def test_leafA_gf2_terminal_without_reason_unrecoverable_blocked():
    db_path = _tmp_db("leafA_gf2_unrec_")
    conn = _build_old_db(db_path, (("s_termnull", "terminal", 1, 1, 1000, 2000, None),))
    try:
        with pytest.raises(ProjectionError) as ei:
            migrate_session_axes(conn)
        assert ei.value.code == "PROJECTION_MIGRATION_BLOCKED", ei.value
        assert "s_termnull" in json.dumps(ei.value.details, ensure_ascii=False), ei.value.details
    finally:
        conn.close()
        _cleanup(db_path)


def test_leafA_gf2_terminal_without_reason_recoverable_normalized():
    db_path = _tmp_db("leafA_gf2_rec_")
    event = (
        "evt_rec", "s_termnull", "session.terminal", 0,
        json.dumps({"session_id": "s_termnull", "reason": "completed"}),
    )
    conn = _build_old_db(
        db_path,
        (("s_termnull", "terminal", 1, 1, 1000, 2000, None),),
        events=(event,),
    )
    try:
        first = migrate_session_axes(conn)
        conn.commit()
        row = dict(conn.execute(
            "SELECT * FROM rm_session WHERE session_id = 's_termnull'").fetchone())
        assert row["lifecycle"] == "completed", row
        assert row["terminal_reason"] == "completed", row
        assert int(row["terminal_locked"]) == 1, row
        assert row["liveness"] is None and row["suspend_kind"] is None, row
        second = migrate_session_axes(conn)
        assert second == 0, second
        assert first >= 0
    finally:
        conn.close()
        _cleanup(db_path)


# ---------------------------------------------------------------------------
# RT-V3
# ---------------------------------------------------------------------------
def test_leafA_v3_late_old_run_terminal_does_not_lock_new_run():
    db_path = _tmp_db("leafA_v3_")
    projector = ReadModelProjector(db_path)
    try:
        _seed_to_terminal(projector)
        projector.apply(_ev(3, "message.user",
                            {"message_id": "msg_leafA_v3", "role": "user", "text": "go"}, 4000))
        assert int(_row(projector)["run_id"]) == 1
        projector.apply(_ev(4, "session.terminal",
                            {"reason": "completed", "terminal_seq": 2, "run_id": 0}, 2500))
        row = _row(projector)
        assert row["lifecycle"] != "completed", row
        assert int(row["terminal_locked"]) == 0, row
        # rm_terminal run0 历史行保留首义 interrupted
        run0 = [t for t in _term_rows(projector) if int(t["run_id"]) == 0]
        assert len(run0) == 1 and run0[0]["reason"] == "interrupted", run0
    finally:
        projector.close()
        _cleanup(db_path)


# ---------------------------------------------------------------------------
# RT-V4
# ---------------------------------------------------------------------------
def test_leafA_v4_new_run_terminal_lands_on_rm_terminal():
    db_path = _tmp_db("leafA_v4_")
    projector = ReadModelProjector(db_path)
    try:
        _seed_to_terminal(projector)
        projector.apply(_ev(3, "message.user",
                            {"message_id": "msg_leafA_v4", "role": "user", "text": "go"}, 4000))
        projector.apply(_ev(4, "session.status", {"sessionID": _SID, "status": "busy"}, 5000))
        projector.apply(_ev(5, "session.terminal",
                            {"reason": "completed", "terminal_seq": 5, "run_id": 1}, 6000))
        row = _row(projector)
        assert row["lifecycle"] == "completed", row
        assert int(row["run_id"]) == 1, row
        terms = _term_rows(projector)
        run1 = [t for t in terms if int(t["run_id"]) == 1]
        assert len(run1) == 1 and run1[0]["reason"] == "completed", terms
        run0 = [t for t in terms if int(t["run_id"]) == 0]
        assert len(run0) == 1 and run0[0]["reason"] == "interrupted", terms
    finally:
        projector.close()
        _cleanup(db_path)


def test_leafA_v4_read_side_aligns_current_run_terminal():
    """读面按 run_id 对齐：get_state 取当前 run 的 rm_terminal，不用旧 run 行解释。"""
    db_path = _tmp_db("leafA_v4_read_")
    projector = ReadModelProjector(db_path)
    query = ReadModelQuery(db_path)
    try:
        _seed_to_terminal(projector)
        projector.apply(_ev(3, "message.user",
                            {"message_id": "msg_leafA_v4r", "role": "user", "text": "go"}, 4000))
        projector.apply(_ev(4, "session.status", {"sessionID": _SID, "status": "busy"}, 5000))
        projector.apply(_ev(5, "session.terminal",
                            {"reason": "completed", "terminal_seq": 5, "run_id": 1}, 6000))
        state = query.get_state(_SID)
        assert state is not None, state
        assert state["run_id"] == 1, state
        assert state["lifecycle"] == "completed", state
        assert state["terminal_seq"] == 5, state
    finally:
        query.close()
        projector.close()
        _cleanup(db_path)


# ---------------------------------------------------------------------------
# 向后兼容：单 run legacy terminal（无 run_id）仍恰一行
# ---------------------------------------------------------------------------
def test_leafA_legacy_single_run_terminal_one_row():
    db_path = _tmp_db("leafA_compat_")
    projector = ReadModelProjector(db_path)
    try:
        _seed_to_terminal(projector)  # terminal 无 run_id → run=0
        rows = _term_rows(projector)
        assert len(rows) == 1, rows
        assert int(rows[0]["run_id"]) == 0, rows
        assert rows[0]["reason"] == "interrupted", rows
    finally:
        projector.close()
        _cleanup(db_path)


# ---------------------------------------------------------------------------
# 旧库 rm_terminal（单键 session_id）升级为复合键 (session_id, run_id)
# ---------------------------------------------------------------------------
_OLD_RM_TERMINAL_DDL = """
CREATE TABLE rm_terminal (
  session_id       TEXT PRIMARY KEY,
  reason           TEXT NOT NULL CHECK (reason IN ('interrupted','completed','failed')),
  terminal_seq     INTEGER NOT NULL,
  terminal_event_id TEXT NOT NULL,
  interrupt_id     TEXT,
  final_message_id TEXT
);
"""


def test_leafA_legacy_rm_terminal_upgrades_to_composite_key():
    db_path = _tmp_db("leafA_legacy_term_")
    conn = sqlite3.connect(db_path)
    conn.executescript(_OLD_RM_TERMINAL_DDL)
    conn.execute(
        "INSERT INTO rm_terminal (session_id, reason, terminal_seq, terminal_event_id)"
        " VALUES (?, 'interrupted', 2, 'evt_legacy')",
        (_SID,),
    )
    conn.commit()
    conn.close()

    projector = ReadModelProjector(db_path)
    try:
        rows = _term_rows(projector)
        assert len(rows) == 1, rows
        assert int(rows[0]["run_id"]) == 0, rows
        assert rows[0]["reason"] == "interrupted", rows
        # 升级后可承载新 run 终态。
        _seed_to_terminal(projector)  # created/status 对已存在行幂等或复位原始态
        projector.apply(_ev(3, "message.user",
                            {"message_id": "msg_leafA_legacy", "role": "user", "text": "go"}, 4000))
        projector.apply(_ev(4, "session.terminal",
                            {"reason": "completed", "terminal_seq": 4, "run_id": 1}, 5000))
        terms = _term_rows(projector)
        assert any(int(t["run_id"]) == 1 and t["reason"] == "completed" for t in terms), terms
    finally:
        projector.close()
        _cleanup(db_path)


if __name__ == "__main__":
    raise SystemExit(pytest.main([os.path.abspath(__file__), "-q", "-p", "no:cacheprovider"]))
