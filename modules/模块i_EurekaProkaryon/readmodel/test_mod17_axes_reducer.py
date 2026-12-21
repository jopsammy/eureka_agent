"""模块17 · 四轴 reducer 投影器（红先证套件：终止守卫 / 终态恰一次 / 迁移归正 / resume 解锁 / status 别名）。

对应设计档 `.trae/documents/20261213_模块17_会话状态机四轴reducer设计.md`
  §五 resume(new run) / §六-1 终端单调锁存 / §六-2 终态恰一次 / §十 迁移幂等 + 矛盾行归正 /
  §十一 1·2·7；Geass 冻结契约 `session_lifecycle.schema.json` / `rm_session_columns.schema.json`。

两跑制（同文件 RED+GREEN，确定性复算，不依赖环境开关）：
1. 终止守卫：terminal 后迟到 ``session.status(busy)`` 不得回退 lifecycle / 清 terminal_reason；
   RED 用反事实子类覆写无守卫旧实现，并以 ``pytest.raises(AssertionError)`` 证明判据能红。
2. 终态恰一次：首义胜（``rm_terminal`` DO NOTHING + ``WHERE terminal_locked=0``）；
   RED 用反事实子类把两处改回「后者覆盖」（DO UPDATE + 无 WHERE 守卫）。
7. 迁移幂等 + 矛盾行归正：旧结构 DB 连续两次 ``migrate_session_axes`` 后逐字段一致、第二次 0 改动；
   矛盾行 ``terminal_resumable`` 保持 NULL（legacy 不臆测）；RED 不跑迁移直接断言矛盾未归正。
8. resume 新 run：锁存终态后真实 ``message.user`` = 新 run（run_id+1 / 解锁 / starting→running）；
   RED 用反事实子类跳过 user-message 解锁（旧守卫）证明判据能红。
9. 协议别名：``session.status(status='running')`` 归一投影为 state='busy'/lifecycle='running'；
   RED 用旧校验（仅 idle|busy）证明别名接受是承重的。

时间墙：本文件纯 sqlite 操作（无进程/网络/长循环），单案远低于 30s。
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

_SID = "ses_mod17_axes"


def _ev(seq, etype, data, appended_at_ms):
    return {
        "event_id": f"evt_mod17_axes_{seq}",
        "aggregate_id": _SID,
        "seq": int(seq),
        "type": etype,
        "data": data,
        "appended_at_ms": int(appended_at_ms),
    }


def _guard_events():
    """created → busy → terminal(interrupted,resumable=true) → 迟到 busy。"""
    return [
        _ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 1000),
        _ev(1, "session.status", {"sessionID": _SID, "status": "busy"}, 2000),
        _ev(2, "session.terminal",
            {"reason": "interrupted", "resumable": True, "terminal_seq": 2}, 3000),
        _ev(3, "session.status", {"sessionID": _SID, "status": "busy"}, 4000),
    ]


def _twice_terminal_events():
    """created → busy → terminal(interrupted) → terminal(completed)：后者必须幂等丢弃。"""
    return [
        _ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 1000),
        _ev(1, "session.status", {"sessionID": _SID, "status": "busy"}, 2000),
        _ev(2, "session.terminal",
            {"reason": "interrupted", "resumable": True, "terminal_seq": 2}, 3000),
        _ev(3, "session.terminal", {"reason": "completed", "terminal_seq": 3}, 4000),
    ]


def _resume_events():
    """created → busy → terminal(interrupted) → message.user（新 run）→ status(busy)。"""
    return [
        _ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 1000),
        _ev(1, "session.status", {"sessionID": _SID, "status": "busy"}, 2000),
        _ev(2, "session.terminal",
            {"reason": "interrupted", "resumable": True, "terminal_seq": 2}, 3000),
        _ev(3, "message.user",
            {"message_id": "msg_resume", "role": "user", "text": "continue"}, 4000),
        _ev(4, "session.status", {"sessionID": _SID, "status": "busy"}, 5000),
    ]


def _running_alias_events():
    """created → status(running)：协议别名（running 归一 busy/running）。"""
    return [
        _ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 1000),
        _ev(1, "session.status", {"sessionID": _SID, "status": "running"}, 2000),
    ]


def _idle_gap_events():
    """created → busy → idle(lease_expired) → busy → terminal → 迟到 idle。

    裁决 §4.2-2 A：idle ⇒ lifecycle='starting'（无 running+idle 缝隙），可再 busy。
    """
    return [
        _ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 1000),
        _ev(1, "session.status", {"sessionID": _SID, "status": "busy"}, 2000),
        _ev(2, "session.status",
            {"sessionID": _SID, "status": "idle", "reason": "lease_expired"}, 3000),
        _ev(3, "session.status", {"sessionID": _SID, "status": "busy"}, 4000),
        _ev(4, "session.terminal",
            {"reason": "interrupted", "resumable": True, "terminal_seq": 4}, 5000),
        _ev(5, "session.status", {"sessionID": _SID, "status": "idle"}, 6000),
    ]


class _LegacyIdleLifecycleProjector(ReadModelProjector):
    """反事实（旧行为）：idle 保持 lifecycle=running → 产出 running+idle 缝隙。"""

    def _on_session_status(self, event):  # noqa: ANN001 - 反事实桩（旧实现）
        data = event.get("data") or {}
        sid = event["aggregate_id"]
        status = data.get("status")
        row = self._read(
            "SELECT version, terminal_locked, lifecycle FROM rm_session WHERE session_id = ?",
            (sid,),
        )
        version = int(row["version"]) + 1
        updated = int(event.get("appended_at_ms") or 0)
        if int(row["terminal_locked"]) == 1:
            self._write(
                "UPDATE rm_session SET version = ?, seq = ?, updated_at_ms = ?"
                " WHERE session_id = ?",
                (version, int(event["seq"]), updated, sid),
            )
            return
        if status in ("busy", "running"):
            state, lifecycle, liveness, suspend = "busy", "running", "active", None
        else:
            state = "idle"
            lifecycle = row["lifecycle"] or "starting"  # 旧：不归一，保留 running
            liveness = None
            suspend = None
        self._write(
            "UPDATE rm_session SET state = ?, lifecycle = ?, liveness = ?, suspend_kind = ?,"
            " version = ?, seq = ?, updated_at_ms = ? WHERE session_id = ?",
            (state, lifecycle, liveness, suspend, version, int(event["seq"]), updated, sid),
        )


class _NoRunUnlockProjector(ReadModelProjector):
    """反事实（旧守卫）：``message.user`` 不解锁终态 → resume 不能开新 run。"""

    def _open_new_run_for_user_message(self, aggregate_id):  # noqa: ANN001 - 反事实桩
        return None


class _LegacyStatusValueProjector(ReadModelProjector):
    """反事实（旧校验）：``session.status`` 只接受 idle|busy，running 被拒。"""

    def _on_session_status(self, event):  # noqa: ANN001 - 反事实桩
        status = (event.get("data") or {}).get("status")
        if status not in ("idle", "busy"):
            raise ProjectionError(
                "PROJECTION_BAD_PAYLOAD",
                "session.status.status must be idle|busy (legacy)",
                {"status": status},
            )
        return super()._on_session_status(event)


class _UnguardedStatusProjector(ReadModelProjector):
    """反事实（改前）：``session.status`` 无 ``terminal_locked`` 守卫，终态可被回退。"""

    def _on_session_status(self, event):  # noqa: ANN001 - 反事实桩（旧实现）
        data = event.get("data") or {}
        sid = event["aggregate_id"]
        row = self._read("SELECT version, lifecycle FROM rm_session WHERE session_id = ?", (sid,))
        version = int(row["version"]) + 1
        state = "busy" if data.get("status") == "busy" else "idle"
        if state == "busy":
            lifecycle = "running"
        else:
            lifecycle = row["lifecycle"] or "starting"
        self._write(
            "UPDATE rm_session SET state = ?, lifecycle = ?, version = ?, seq = ?,"
            " updated_at_ms = ? WHERE session_id = ?",
            (state, lifecycle, version, int(event["seq"]),
             int(event.get("appended_at_ms") or 0), sid),
        )


class _OverwriteTerminalProjector(ReadModelProjector):
    """反事实（改前）：终态非恰一次——rm_terminal DO UPDATE + 无 WHERE 锁存守卫。"""

    def _on_terminal(self, event):  # noqa: ANN001 - 反事实桩（旧实现）
        data = event.get("data") or {}
        sid = event["aggregate_id"]
        reason = data.get("reason")
        terminal_seq = data.get("terminal_seq")
        terminal_seq = int(terminal_seq) if terminal_seq is not None else int(event["seq"])
        if reason == "interrupted":
            explicit = data.get("resumable")
            resumable = int(bool(explicit)) if isinstance(explicit, bool) else 1
        else:
            resumable = None
        self._write(
            "INSERT INTO rm_terminal (session_id, reason, terminal_seq, terminal_event_id,"
            " interrupt_id, final_message_id) VALUES (?, ?, ?, ?, ?, ?)"
            " ON CONFLICT(session_id, run_id) DO UPDATE SET reason = excluded.reason,"
            " terminal_seq = excluded.terminal_seq, terminal_event_id = excluded.terminal_event_id,"
            " interrupt_id = excluded.interrupt_id, final_message_id = excluded.final_message_id",
            (sid, reason, terminal_seq, str(event["event_id"]),
             data.get("interrupt_id"), data.get("final_message_id")),
        )
        self._write(
            "UPDATE rm_session SET state = 'terminal', terminal_reason = ?,"
            " terminal_event_id = ?, lifecycle = ?, terminal_locked = 1, terminal_resumable = ?,"
            " seq = ?, updated_at_ms = ? WHERE session_id = ?",
            (reason, str(event["event_id"]), reason, resumable,
             int(event["seq"]), int(event.get("appended_at_ms") or 0), sid),
        )


def _session_row(projector: ReadModelProjector) -> dict:
    rows = projector.snapshot()["rm_session"]
    return next(row for row in rows if row["session_id"] == _SID)


def _assert_terminal_guard(row: dict) -> None:
    """判据（GREEN）。RED 下对同一判据调 ``pytest.raises(AssertionError)`` 证明能红。"""
    assert row["lifecycle"] == "interrupted", row
    assert row["state"] == "terminal", row
    assert row["terminal_reason"] == "interrupted", row
    assert int(row["terminal_locked"]) == 1, row
    assert int(row["version"]) == 2, row
    assert int(row["seq"]) == 3, row
    assert int(row["updated_at_ms"]) == 4000, row


def _assert_first_terminal_wins(snapshot: dict) -> None:
    """判据（GREEN）：reason/lifecycle/resumable 均首义胜，重复 terminal 幂等丢弃。"""
    terminals = snapshot["rm_terminal"]
    assert len(terminals) == 1, terminals
    assert terminals[0]["reason"] == "interrupted", terminals
    row = snapshot["rm_session"][0]
    assert row["state"] == "terminal", row
    assert row["terminal_reason"] == "interrupted", row
    assert row["lifecycle"] == "interrupted", row
    assert int(row["terminal_locked"]) == 1, row
    assert int(row["terminal_resumable"]) == 1, row


def _assert_resumed_run(row: dict) -> None:
    """判据（GREEN）：锁存终态后 user 消息开新 run，随后 busy 归一 running。"""
    assert int(row["run_id"]) == 1, row
    assert int(row["terminal_locked"]) == 0, row
    assert row["lifecycle"] == "running", row
    assert row["state"] == "busy", row
    assert row["terminal_reason"] is None, row
    assert row["terminal_resumable"] is None, row


def _assert_running_alias(row: dict) -> None:
    """判据（GREEN）：status='running' 归一为 state='busy'/lifecycle='running'。"""
    assert row["state"] == "busy", row
    assert row["lifecycle"] == "running", row
    assert row["liveness"] == "active", row
    assert row["terminal_reason"] is None, row


def _assert_idle_gap_closed(row: dict) -> None:
    """判据（GREEN）：idle ⇒ lifecycle='starting'，无 running+idle 缝隙 / 无进度子轴。"""
    assert row["state"] == "idle", row
    assert row["lifecycle"] == "starting", row
    assert row["liveness"] is None, row
    assert row["suspend_kind"] is None, row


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


# ---------------------------------------------------------------------------
# 1. 终止守卫
# ---------------------------------------------------------------------------
def test_green_terminal_guard_rejects_late_status_busy():
    """GREEN：terminal 后迟到 busy 只推进水位，不回退 lifecycle / 不清 reason。"""
    db_path = _tmp_db("mod17_axes_guard_green_")
    projector = ReadModelProjector(db_path)
    try:
        for event in _guard_events():
            projector.apply(event)
        _assert_terminal_guard(_session_row(projector))
    finally:
        projector.close()
        _cleanup(db_path)


def test_red_unguarded_status_regresses_terminal():
    """RED：无守卫旧实现下同一场景 lifecycle 回退 running（判据实际 AssertionError）。"""
    db_path = _tmp_db("mod17_axes_guard_red_")
    projector = _UnguardedStatusProjector(db_path)
    try:
        for event in _guard_events():
            projector.apply(event)
        row = _session_row(projector)
        # 缺陷本体：终态被回退成 busy/running，与 terminal_reason 自相矛盾。
        assert row["state"] == "busy", row
        assert row["lifecycle"] == "running", row
        assert row["terminal_reason"] == "interrupted", row
        # 判据能红：把 GREEN 判据套到反事实产物上必须真的抛 AssertionError。
        with pytest.raises(AssertionError):
            _assert_terminal_guard(row)
    finally:
        projector.close()
        _cleanup(db_path)


# ---------------------------------------------------------------------------
# 2. 终态恰一次
# ---------------------------------------------------------------------------
def test_green_duplicate_terminal_is_idempotent_first_wins():
    """GREEN：interrupted 后迟到的 completed 不得覆盖首义终态。"""
    db_path = _tmp_db("mod17_axes_once_green_")
    projector = ReadModelProjector(db_path)
    try:
        for event in _twice_terminal_events():
            projector.apply(event)
        _assert_first_terminal_wins(projector.snapshot())
    finally:
        projector.close()
        _cleanup(db_path)


def test_red_overwrite_terminal_last_wins():
    """RED：DO UPDATE + 无守卫下 completed 覆盖 interrupted（判据实际 AssertionError）。"""
    db_path = _tmp_db("mod17_axes_once_red_")
    projector = _OverwriteTerminalProjector(db_path)
    try:
        for event in _twice_terminal_events():
            projector.apply(event)
        snapshot = projector.snapshot()
        terminals = snapshot["rm_terminal"]
        assert len(terminals) == 1, terminals
        assert terminals[0]["reason"] == "completed", terminals  # 后者覆盖
        row = snapshot["rm_session"][0]
        assert row["lifecycle"] == "completed", row
        assert row["terminal_reason"] == "completed", row
        assert row["terminal_resumable"] is None, row
        with pytest.raises(AssertionError):
            _assert_first_terminal_wins(snapshot)
    finally:
        projector.close()
        _cleanup(db_path)


# ---------------------------------------------------------------------------
# 8. resume 新 run 解锁
# ---------------------------------------------------------------------------
def test_green_user_message_after_terminal_opens_new_run():
    """GREEN：锁存终态后的真实 user 消息 = 新 run；随后的 busy 归一 running。"""
    db_path = _tmp_db("mod17_axes_resume_green_")
    projector = ReadModelProjector(db_path)
    try:
        events = _resume_events()
        for event in events[:4]:  # 到 message.user 为止
            projector.apply(event)
        mid = _session_row(projector)
        # user 消息开新 run：计数 +1、解锁、进入 starting/idle、终态列清空。
        assert int(mid["run_id"]) == 1, mid
        assert int(mid["terminal_locked"]) == 0, mid
        assert mid["lifecycle"] == "starting", mid
        assert mid["state"] == "idle", mid
        assert mid["terminal_reason"] is None, mid
        assert mid["terminal_resumable"] is None, mid

        projector.apply(events[4])  # status(busy) → running
        _assert_resumed_run(_session_row(projector))
    finally:
        projector.close()
        _cleanup(db_path)


def test_red_without_run_unlock_stays_terminal():
    """RED：旧守卫（user 消息不解锁）下 resume 仍锁在终态（判据实际 AssertionError）。"""
    db_path = _tmp_db("mod17_axes_resume_red_")
    projector = _NoRunUnlockProjector(db_path)
    try:
        for event in _resume_events():
            projector.apply(event)
        row = _session_row(projector)
        # 缺陷本体：run_id 不加、锁存不解除，迟到 busy 被守卫吞掉。
        assert int(row["run_id"]) == 0, row
        assert int(row["terminal_locked"]) == 1, row
        assert row["lifecycle"] == "interrupted", row
        assert row["state"] == "terminal", row
        assert row["terminal_reason"] == "interrupted", row
        assert int(row["terminal_resumable"]) == 1, row
        with pytest.raises(AssertionError):
            _assert_resumed_run(row)
    finally:
        projector.close()
        _cleanup(db_path)


# ---------------------------------------------------------------------------
# 9. status 协议别名：running → busy/running
# ---------------------------------------------------------------------------
def test_green_status_running_alias_projects_busy():
    """GREEN：``session.status(status='running')`` 被接受并归一为 busy/running。"""
    db_path = _tmp_db("mod17_axes_running_green_")
    projector = ReadModelProjector(db_path)
    try:
        for event in _running_alias_events():
            projector.apply(event)
        _assert_running_alias(_session_row(projector))
    finally:
        projector.close()
        _cleanup(db_path)


def test_red_status_running_rejected_by_legacy_validator():
    """RED：旧校验仅接受 idle|busy → running 被拒（证明别名接受是承重的）。"""
    db_path = _tmp_db("mod17_axes_running_red_")
    projector = _LegacyStatusValueProjector(db_path)
    try:
        projector.apply(_running_alias_events()[0])
        with pytest.raises(ProjectionError):
            projector.apply(_running_alias_events()[1])
    finally:
        projector.close()
        _cleanup(db_path)


# ---------------------------------------------------------------------------
# 11. idle ⇒ starting（裁决 §4.2-2 A：state 派生自洽，无 running+idle 缝隙）
# ---------------------------------------------------------------------------
def test_green_idle_projects_starting_and_is_resumable():
    """GREEN：idle ⇒ starting（消缝隙）；可再 busy；终态后迟到 idle 不回退。"""
    db_path = _tmp_db("mod17_axes_idle_green_")
    projector = ReadModelProjector(db_path)
    try:
        events = _idle_gap_events()
        for event in events[:3]:  # created → busy → idle(lease_expired)
            projector.apply(event)
        _assert_idle_gap_closed(_session_row(projector))
        # 显式证「无 running+idle 缝隙」。
        row = _session_row(projector)
        assert not (row["state"] == "idle" and row["lifecycle"] == "running"), row

        projector.apply(events[3])  # 再 busy → running
        row = _session_row(projector)
        assert row["state"] == "busy", row
        assert row["lifecycle"] == "running", row
        assert row["liveness"] == "active", row

        projector.apply(events[4])  # terminal(interrupted) 锁存
        projector.apply(events[5])  # 迟到 idle：守卫生效，不回退
        row = _session_row(projector)
        assert row["state"] == "terminal", row
        assert row["lifecycle"] == "interrupted", row
        assert row["terminal_reason"] == "interrupted", row
        assert int(row["terminal_locked"]) == 1, row
    finally:
        projector.close()
        _cleanup(db_path)


def test_red_legacy_idle_keeps_running_leaves_gap():
    """RED：旧行为 idle 保持 lifecycle=running → running+idle 缝隙（判据实际 AssertionError）。"""
    db_path = _tmp_db("mod17_axes_idle_red_")
    projector = _LegacyIdleLifecycleProjector(db_path)
    try:
        for event in _idle_gap_events()[:3]:
            projector.apply(event)
        row = _session_row(projector)
        # 缺陷本体：state=idle 却 lifecycle=running。
        assert row["state"] == "idle", row
        assert row["lifecycle"] == "running", row
        with pytest.raises(AssertionError):
            _assert_idle_gap_closed(row)
    finally:
        projector.close()
        _cleanup(db_path)


# ---------------------------------------------------------------------------
# 7. 迁移幂等 + 矛盾行归正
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

_OLD_ROWS = (
    # sid, state, version, seq, created_at, updated_at, terminal_reason
    ("ses_idle", "idle", 0, 0, 1000, 1000, None),
    ("ses_busy", "busy", 1, 1, 1000, 2000, None),
    ("ses_terminal", "terminal", 2, 2, 1000, 3000, "completed"),
    ("ses_conflict", "busy", 3, 3, 1000, 4000, "interrupted"),
)


def _build_old_db(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript(_OLD_RM_SESSION_DDL)
    conn.executemany(
        "INSERT INTO rm_session (session_id, state, version, seq, created_at_ms,"
        " updated_at_ms, terminal_reason) VALUES (?, ?, ?, ?, ?, ?, ?)",
        _OLD_ROWS,
    )
    conn.commit()
    return conn


def _snapshot_rows(conn: sqlite3.Connection) -> list[dict]:
    return [dict(row) for row in conn.execute(
        "SELECT * FROM rm_session ORDER BY session_id ASC")]


def _row_for(conn: sqlite3.Connection, sid: str) -> dict:
    return dict(conn.execute(
        "SELECT * FROM rm_session WHERE session_id = ?", (sid,)).fetchone())


def _assert_conflict_normalized(row: dict) -> None:
    """判据（GREEN）：矛盾行按 terminal_reason 归正为终态并锁存；legacy 不臆测可续。"""
    assert row["state"] == "terminal", row
    assert row["lifecycle"] == "interrupted", row
    assert int(row["terminal_locked"]) == 1, row
    assert row["terminal_resumable"] is None, row


def test_green_migration_idempotent_and_normalizes_conflict():
    """GREEN：两次迁移后快照逐字段一致、第二次 0 改动、矛盾行归正。"""
    db_path = _tmp_db("mod17_axes_migrate_green_")
    conn = _build_old_db(db_path)
    try:
        first = migrate_session_axes(conn)
        conn.commit()
        snapshot1 = _snapshot_rows(conn)
        second = migrate_session_axes(conn)
        conn.commit()
        snapshot2 = _snapshot_rows(conn)

        assert first > 0, first
        assert second == 0, second
        assert snapshot1 == snapshot2, "迁移非幂等：两次快照不一致"

        _assert_conflict_normalized(_row_for(conn, "ses_conflict"))
        assert _row_for(conn, "ses_idle")["lifecycle"] == "starting"
        assert _row_for(conn, "ses_busy")["lifecycle"] == "running"
        assert _row_for(conn, "ses_terminal")["lifecycle"] == "completed"
    finally:
        conn.close()
        _cleanup(db_path)


def test_red_unmigrated_conflict_stays_normalizable():
    """RED：不跑迁移，矛盾行仍 busy+interrupted（判据能红）。"""
    db_path = _tmp_db("mod17_axes_migrate_red_")
    conn = _build_old_db(db_path)
    try:
        row = _row_for(conn, "ses_conflict")
        assert row["state"] == "busy", row
        assert row["terminal_reason"] == "interrupted", row
        # 判据能红：未归正的行套 GREEN 判据必须实际 AssertionError。
        with pytest.raises(AssertionError):
            _assert_conflict_normalized(row)
    finally:
        conn.close()
        _cleanup(db_path)


# ---------------------------------------------------------------------------
# 10. migration cause-based 回填（存量 interrupted 的 terminal_resumable）
# ---------------------------------------------------------------------------
_CAUSE_EVENT_DDL = """
CREATE TABLE event (
  event_id     TEXT PRIMARY KEY,
  aggregate_id TEXT NOT NULL,
  type         TEXT NOT NULL,
  seq          INTEGER NOT NULL,
  data         TEXT
);
"""

_CAUSE_RM_TERMINAL_DDL = """
CREATE TABLE rm_terminal (
  session_id        TEXT PRIMARY KEY,
  terminal_event_id TEXT
);
"""

#: (session_id, cause, 期望 terminal_resumable, 是否建 rm_terminal 直指事件)
_CAUSE_CASES = (
    ("ses_cause_stream", "model_stream_interrupted", 1, True),
    ("ses_cause_tx", "TX_UNAVAILABLE", 1, True),
    ("ses_cause_timeout", "TX_STOP_TIMEOUT", 1, True),
    ("ses_cause_user", "user_interrupt", 0, False),   # 走 aggregate 回退路径
    ("ses_cause_unknown", "interrupt", None, False),  # 无传输/超时证据 → 保持 NULL
)


def _build_cause_db(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript(_OLD_RM_SESSION_DDL)
    conn.executescript(_CAUSE_EVENT_DDL)
    conn.executescript(_CAUSE_RM_TERMINAL_DDL)
    for sid, cause, _expected, direct in _CAUSE_CASES:
        conn.execute(
            "INSERT INTO rm_session (session_id, state, version, seq, created_at_ms,"
            " updated_at_ms, terminal_reason) VALUES (?, 'terminal', 1, 0, 1000, 2000,"
            " 'interrupted')",
            (sid,),
        )
        event_id = f"evt_{sid}"
        conn.execute(
            "INSERT INTO event (event_id, aggregate_id, type, seq, data)"
            " VALUES (?, ?, 'session.terminal', 0, ?)",
            (event_id, sid, json.dumps(
                {"session_id": sid, "reason": "interrupted", "cause": cause})),
        )
        if direct:
            conn.execute(
                "INSERT INTO rm_terminal (session_id, terminal_event_id) VALUES (?, ?)",
                (sid, event_id),
            )
    conn.commit()
    return conn


def _add_axes_columns_only(conn: sqlite3.Connection) -> None:
    """只补 additive 列（不跑映射/回填），用于构造「未迁移」反事实。"""
    for column, decl in (
        ("lifecycle", "TEXT NOT NULL DEFAULT 'starting'"),
        ("liveness", "TEXT"),
        ("suspend_kind", "TEXT"),
        ("run_id", "INTEGER NOT NULL DEFAULT 0"),
        ("terminal_locked", "INTEGER NOT NULL DEFAULT 0"),
        ("terminal_resumable", "INTEGER"),
    ):
        conn.execute(f'ALTER TABLE "rm_session" ADD COLUMN "{column}" {decl}')


def _cause_rows(conn: sqlite3.Connection) -> dict[str, dict]:
    return {sid: _row_for(conn, sid) for sid, _cause, _exp, _direct in _CAUSE_CASES}


def _assert_cause_backfill(rows: dict[str, dict]) -> None:
    """判据（GREEN）：按终态事件 cause 回填 1/1/1/0/NULL。"""
    for sid, _cause, expected, _direct in _CAUSE_CASES:
        actual = rows[sid]["terminal_resumable"]
        if expected is None:
            assert actual is None, (sid, actual)
        else:
            assert actual is not None and int(actual) == expected, (sid, actual, expected)


def test_green_migration_backfills_interrupted_resumable_by_cause():
    """GREEN：两次迁移按 cause 回填 1/1/1/0/NULL，第二次 0 改动、快照一致。"""
    db_path = _tmp_db("mod17_axes_cause_green_")
    conn = _build_cause_db(db_path)
    try:
        first = migrate_session_axes(conn)
        conn.commit()
        snapshot1 = _snapshot_rows(conn)
        rows1 = _cause_rows(conn)
        second = migrate_session_axes(conn)
        conn.commit()
        snapshot2 = _snapshot_rows(conn)

        assert first > 0, first
        assert second == 0, second
        assert snapshot1 == snapshot2, "迁移非幂等：两次快照不一致"
        _assert_cause_backfill(rows1)
        _assert_cause_backfill(_cause_rows(conn))
    finally:
        conn.close()
        _cleanup(db_path)


def test_red_unmigrated_cause_backfill_stays_null():
    """RED：只补列不跑迁移 → 全为 NULL，GREEN 判据实际 AssertionError。"""
    db_path = _tmp_db("mod17_axes_cause_red_")
    conn = _build_cause_db(db_path)
    try:
        _add_axes_columns_only(conn)
        conn.commit()
        rows = _cause_rows(conn)
        for sid, _cause, _expected, _direct in _CAUSE_CASES:
            assert rows[sid]["terminal_resumable"] is None, (sid, rows[sid])
        with pytest.raises(AssertionError):
            _assert_cause_backfill(rows)
    finally:
        conn.close()
        _cleanup(db_path)


# ---------------------------------------------------------------------------
# 12. migration 归正存量 idle+running 缝隙 → starting（裁决 §4.2-2 A）
# ---------------------------------------------------------------------------
def _build_idle_gap_db(db_path: str) -> sqlite3.Connection:
    """旧库 + 四轴列，含一条 state='idle' + lifecycle='running' + liveness='active' 缝隙行。"""
    conn = _build_old_db(db_path)
    _add_axes_columns_only(conn)
    conn.execute(
        "UPDATE rm_session SET lifecycle = 'running', liveness = 'active'"
        " WHERE session_id = 'ses_idle'"
    )
    conn.commit()
    return conn


def _idle_running_gap_count(conn: sqlite3.Connection) -> int:
    return int(conn.execute(
        "SELECT COUNT(*) FROM rm_session"
        " WHERE state = 'idle' AND lifecycle = 'running'"
    ).fetchone()[0])


def _assert_no_idle_running_gap(conn: sqlite3.Connection) -> None:
    """判据（GREEN）：无 running+idle 缝隙，且缝隙行归正为 starting / 无进度子轴。"""
    assert _idle_running_gap_count(conn) == 0, _idle_running_gap_count(conn)
    row = _row_for(conn, "ses_idle")
    assert row["lifecycle"] == "starting", row
    assert row["liveness"] is None, row
    assert row["suspend_kind"] is None, row


def test_green_migration_normalizes_idle_running_gap():
    """GREEN：迁移把 idle+running 缝隙归正为 starting；第二次 0 改动、快照一致。"""
    db_path = _tmp_db("mod17_axes_idle_migrate_green_")
    conn = _build_idle_gap_db(db_path)
    try:
        assert _idle_running_gap_count(conn) == 1, "前置：缝隙行应存在"
        first = migrate_session_axes(conn)
        conn.commit()
        snapshot1 = _snapshot_rows(conn)
        second = migrate_session_axes(conn)
        conn.commit()
        snapshot2 = _snapshot_rows(conn)

        assert first > 0, first
        assert second == 0, second
        assert snapshot1 == snapshot2, "迁移非幂等：两次快照不一致"
        _assert_no_idle_running_gap(conn)
    finally:
        conn.close()
        _cleanup(db_path)


def test_red_unmigrated_idle_running_gap_remains():
    """RED：不跑迁移，idle+running 缝隙仍在（判据实际 AssertionError）。"""
    db_path = _tmp_db("mod17_axes_idle_migrate_red_")
    conn = _build_idle_gap_db(db_path)
    try:
        row = _row_for(conn, "ses_idle")
        assert row["state"] == "idle", row
        assert row["lifecycle"] == "running", row
        assert _idle_running_gap_count(conn) == 1
        with pytest.raises(AssertionError):
            _assert_no_idle_running_gap(conn)
    finally:
        conn.close()
        _cleanup(db_path)


if __name__ == "__main__":
    raise SystemExit(pytest.main([os.path.abspath(__file__), "-q", "-p", "no:cacheprovider"]))
