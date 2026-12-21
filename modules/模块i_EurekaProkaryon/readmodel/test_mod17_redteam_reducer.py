"""模块17 · 四轴 reducer 红队剧本（攻击不变量 / 找潜在漏洞缺口）。

依据（唯一契约）
---------------
- `.trae/documents/20261213_模块17_会话状态机四轴reducer设计.md`
  §五 转移表 / §六 硬不变量 / §八 终态判定口径 / §十 迁移；
- `.trae/documents/20261213_模块17_状态机联动点与接线改造.md` §四「路1」；
- `.trae/documents/20261213_模块17_红队六漏洞修复.md`（组级修复口径 §一/§二）；
- `public/schema/session/session_lifecycle.schema.json` **2.0.0** +
  `rm_session_columns.schema.json` 1.1.0（run 维隔离 / rm_terminal 复合键）。

剧本类型
--------
1) **保护型攻击（GREEN）**：产品当前已守住的不变量 —— 用 RED 反事实子类证明判据「能红」，
   GREEN 正向证明产品「能绿」。确定性复算，不依赖环境开关。
2) **已修复漏洞（GREEN，2.0.0）**：原 RT-V1/V2/V3/V4/GF1/GF2 六条 FINDING 已由叶A 修复；
   本文件已把它们从「断言缺陷 + pytest.raises」翻转为「断言修复后正确行为」。
   非恒真保障：每条 GREEN 断言在「未修复」产品上会失败（改前语义见各用例 docstring），
   并保留 `RT-G1-red` 反事实子类持续证明判据能红。

时间墙：本文件纯 sqlite（无进程 / 网络 / 长循环）。模块内自建代码级时间墙（单案 ≤30s /
整轮 ≤110s，`os._exit` 兜底），与 adapter 外部墙叠加。单案实测 < 1s。
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import tempfile
import threading
import time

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

_SID = "ses_rt_mod17"


# ---------------------------------------------------------------------------
# 代码级时间墙（readmodel 目录无 conftest，故本文件自建）
# ---------------------------------------------------------------------------
_PROCESS_START = time.monotonic()
_CASE_WALL_S = float(os.environ.get("EUREKA_TEST_CASE_WALL_S", "30"))
_WHOLE_WALL_S = float(os.environ.get("EUREKA_TEST_WHOLE_WALL_S", "110"))


def _arm(seconds: float, label: str, exit_code: int) -> threading.Timer:
    def _fire() -> None:
        sys.stderr.write(f"\n[WALL] {label} exceeded {seconds:.1f}s -> abort (code-level wall)\n")
        sys.stderr.flush()
        os._exit(exit_code)

    timer = threading.Timer(max(0.5, seconds), _fire)
    timer.daemon = True
    timer.start()
    return timer


if os.environ.get("EUREKA_RT_RM_WHOLE_WALL_ARMED") != "1":
    os.environ["EUREKA_RT_RM_WHOLE_WALL_ARMED"] = "1"
    _arm(_WHOLE_WALL_S, "redteam-readmodel whole-round", 98)


@pytest.fixture(autouse=True)
def _case_wall(request):
    elapsed = time.monotonic() - _PROCESS_START
    seconds = max(0.5, min(_CASE_WALL_S, _WHOLE_WALL_S - elapsed))
    timer = _arm(seconds, f"case {request.node.name}", 97)
    try:
        yield
    finally:
        timer.cancel()


# ---------------------------------------------------------------------------
# 公共工具
# ---------------------------------------------------------------------------
_STATE_DERIVATION = {
    "starting": "idle",
    "running": "busy",
    "completed": "terminal",
    "failed": "terminal",
    "interrupted": "terminal",
}


def _ev(seq, etype, data, appended_at_ms, sid=_SID):
    return {
        "event_id": f"evt_rt_{sid}_{seq}",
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


def _terminal_rows(projector: ReadModelProjector, sid: str = _SID) -> list[dict]:
    return [r for r in projector.snapshot()["rm_terminal"] if r["session_id"] == sid]


def _terminal_row(projector: ReadModelProjector, run_id: int | None = None) -> dict | None:
    rows = _terminal_rows(projector)
    if run_id is not None:
        rows = [r for r in rows if int(r["run_id"]) == int(run_id)]
    return rows[0] if rows else None


def _assert_terminal_latched(row: dict, reason: str) -> None:
    """严格判据（§六-1 终端单调锁存）：终态一旦写入不得复活。"""
    assert row["state"] == "terminal", row
    assert row["lifecycle"] == reason, row
    assert row["terminal_reason"] == reason, row
    assert int(row["terminal_locked"]) == 1, row


def _assert_no_running_idle_gap(row: dict) -> None:
    """严格判据（§五 / 1.0.2 裁决 A）：禁止 lifecycle=running + state=idle。"""
    assert not (row["state"] == "idle" and row["lifecycle"] == "running"), row
    assert _STATE_DERIVATION.get(row["lifecycle"]) == row["state"], row


class _UnguardedStatusProjector(ReadModelProjector):
    """反事实（改前）：`session.status` 无 terminal_locked 守卫，终态可被回退。"""

    def _on_session_status(self, event):  # noqa: ANN001 - 反事实桩
        data = event.get("data") or {}
        sid = event["aggregate_id"]
        row = self._read("SELECT version, lifecycle FROM rm_session WHERE session_id = ?", (sid,))
        version = int(row["version"]) + 1
        if data.get("status") in ("busy", "running"):
            state, lifecycle = "busy", "running"
        else:
            state, lifecycle = "idle", row["lifecycle"] or "starting"
        self._write(
            "UPDATE rm_session SET state = ?, lifecycle = ?, version = ?, seq = ?,"
            " updated_at_ms = ? WHERE session_id = ?",
            (state, lifecycle, version, int(event["seq"]),
             int(event.get("appended_at_ms") or 0), sid),
        )


def _seed_to_terminal(projector: ReadModelProjector, sid: str = _SID,
                      reason: str = "interrupted", resumable=True) -> None:
    for event in (
        _ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 1000, sid),
        _ev(1, "session.status", {"sessionID": sid, "status": "busy"}, 2000, sid),
        _ev(2, "session.terminal",
            {"reason": reason, "resumable": resumable, "terminal_seq": 2}, 3000, sid),
    ):
        projector.apply(event)


# ===========================================================================
# RT-V1 · 重复 session.created 在终态后「复活」会话（终端单调锁存被绕过）
# ===========================================================================
def test_rt_v1_duplicate_session_created_resurrects_terminal():
    """GREEN RT-V1（修复后 2.0.0）：终态后到达 seq 更大的 `session.created` 不得复活会话。

    叶A 修复：`_on_session_created` ON CONFLICT DO UPDATE 加守卫
    `WHERE terminal_locked = 0 AND run_id = 0`。已锁存终态的重放 created 不改四轴。
    改前 RED：无条件复位 → state=idle / lifecycle=starting / terminal_locked=0 →
    `_assert_terminal_latched` 抛 AssertionError（判据非恒真）。
    """
    db_path = _tmp_db("rt_v1_")
    projector = ReadModelProjector(db_path)
    try:
        _seed_to_terminal(projector)
        before = _row(projector)
        assert int(before["terminal_locked"]) == 1

        # 攻击：一条 seq 更大的重复 created（同 session_id）。
        projector.apply(_ev(9, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 9000))
        after = _row(projector)

        # 修复后正确行为：终态 / 锁存 / lifecycle / terminal_reason 全部保持。
        _assert_terminal_latched(after, "interrupted")
        assert after["terminal_reason"] == "interrupted", after
    finally:
        projector.close()
        _cleanup(db_path)


# ===========================================================================
# RT-V2 · 重复 session.created 在 resume 后把 run_id 回退（run_id 回退攻击）
# ===========================================================================
def test_rt_v2_duplicate_created_after_resume_regresses_run_id():
    """GREEN RT-V2（修复后 2.0.0）：resume(run=1) 后重放 created 不得回退 run_id / 复位 lifecycle、state。

    守卫 `run_id = 0` 条件使已开 run 的重放 created 不触发（run_id 已 =1）。
    为让「lifecycle / state 不被复位」可判（否则复位值恰与 resume 初值同为 idle/starting），
    先经 busy 把会话推到 running 再攻击：改前会把 busy/running 打回 idle/starting + run_id=0。
    """
    db_path = _tmp_db("rt_v2_")
    projector = ReadModelProjector(db_path)
    try:
        _seed_to_terminal(projector)
        projector.apply(_ev(3, "message.user",
                            {"message_id": "msg_rt_resume", "role": "user", "text": "go"}, 4000))
        assert int(_row(projector)["run_id"]) == 1
        projector.apply(_ev(4, "session.status", {"sessionID": _SID, "status": "busy"}, 5000))
        assert _row(projector)["lifecycle"] == "running"

        projector.apply(_ev(10, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 10000))
        after = _row(projector)

        # 修复后正确行为：run 单调非降；lifecycle/state 不被复位到 starting/idle。
        assert int(after["run_id"]) >= 1, after
        assert after["lifecycle"] == "running", after
        assert after["state"] == "busy", after
        assert int(after["terminal_locked"]) == 0, after
        assert after["terminal_reason"] is None, after
    finally:
        projector.close()
        _cleanup(db_path)


# ===========================================================================
# RT-V3 · 迟到旧 run terminal 在新 run 上「误锁」（按 run_id 去重缺失）
# ===========================================================================
def test_rt_v3_late_old_run_terminal_corrupts_new_run():
    """GREEN RT-V3（修复后 2.0.0）：resume(run=1) 后旧 run0 迟到 terminal 不得误锁新 run。

    `_on_terminal` run 维隔离：event_run_id(0) != current_run_id(1) ⇒ 只入 rm_terminal
    历史行（首义胜 `ON CONFLICT DO NOTHING`），不改 rm_session 锁存四轴。
    改前 RED：忽略事件 run_id，旧 run 迟到 completed 把新 run 误锁成 completed + 两表矛盾。
    """
    db_path = _tmp_db("rt_v3_")
    projector = ReadModelProjector(db_path)
    try:
        _seed_to_terminal(projector)  # run0 terminal(interrupted, resumable=true)
        projector.apply(_ev(3, "message.user",
                            {"message_id": "msg_rt_resume2", "role": "user", "text": "go"}, 4000))
        projector.apply(_ev(4, "session.status", {"sessionID": _SID, "status": "busy"}, 5000))
        row_before = _row(projector)
        assert int(row_before["run_id"]) == 1
        assert row_before["lifecycle"] == "running"
        assert int(row_before["terminal_locked"]) == 0

        # 旧 run（run_id=0）的迟到终态完成（2.0.0：迟到旧 run 显式 run_id=0）。
        projector.apply(_ev(5, "session.terminal",
                            {"reason": "completed", "terminal_seq": 2, "run_id": 0}, 2500))
        row = _row(projector)

        # 修复后正确行为：新 run 不被误锁 —— 仍 running / unlocked / run_id=1。
        assert row["lifecycle"] == "running", row
        assert int(row["terminal_locked"]) == 0, row
        assert int(row["run_id"]) == 1, row
        # rm_terminal run0 行保留首义 interrupted（迟到 completed 被 DO NOTHING 丢弃）。
        run0 = _terminal_row(projector, run_id=0)
        assert run0 is not None and run0["reason"] == "interrupted", run0
    finally:
        projector.close()
        _cleanup(db_path)


# ===========================================================================
# RT-V4 · rm_terminal 无法承载 run>0 终态（resume 后陈旧终态）
# ===========================================================================
def test_rt_v4_rm_terminal_diverges_from_rm_session_after_resume():
    """GREEN RT-V4（修复后 2.0.0）：合法 resume + completed(run_id=1) → rm_terminal 落 run1 行，
    与 rm_session 指出的一致（复合键 (session_id, run_id) 可承载 run>0 终态）。

    2.0.0 新事件必带 run_id：completed 显式 run_id=1。改前 rm_terminal 单键 ON CONFLICT
    DO NOTHING → 新 run 终态永不落账，读面把 run0 interrupted 错当成当前 run 终态。
    """
    db_path = _tmp_db("rt_v4_")
    projector = ReadModelProjector(db_path)
    try:
        _seed_to_terminal(projector)  # run0 interrupted
        projector.apply(_ev(3, "message.user",
                            {"message_id": "msg_rt_ok", "role": "user", "text": "go"}, 4000))
        projector.apply(_ev(4, "session.status", {"sessionID": _SID, "status": "busy"}, 5000))
        projector.apply(_ev(5, "session.terminal",
                            {"reason": "completed", "terminal_seq": 5, "run_id": 1}, 6000))
        row = _row(projector)

        assert row["lifecycle"] == "completed", row
        assert int(row["run_id"]) == 1, row
        assert int(row["terminal_locked"]) == 1, row

        terms = _terminal_rows(projector)
        # 共 2 行：run0 interrupted + run1 completed（每 run 恰一次）。
        assert len(terms) == 2, terms
        run0 = _terminal_row(projector, run_id=0)
        run1 = _terminal_row(projector, run_id=1)
        assert run0 is not None and run0["reason"] == "interrupted", terms
        assert run1 is not None and run1["reason"] == "completed", terms
        # rm_session 当前 run（run1）与 rm_terminal 对齐，无矛盾。
        assert run1["reason"] == row["lifecycle"], (run1, row)
    finally:
        projector.close()
        _cleanup(db_path)


# ===========================================================================
# RT-GF1 · 宽容校验：非 suspended 携带 suspend_kind 被静默吞掉（契约应拒）
# ===========================================================================
@pytest.mark.parametrize("payload", [
    {"status": "idle", "suspend_kind": "task"},
    {"status": "busy", "liveness": "active", "suspend_kind": "task"},
    {"status": "busy", "liveness": "stalled", "suspend_kind": "io"},
])
def test_rt_gf1_non_suspended_suspend_kind_is_accepted_and_dropped(payload):
    """GREEN RT-GF1（修复后）：非 suspended 携 suspend_kind → ProjectionError PROJECTION_BAD_PAYLOAD。

    schema `allOf`：suspend_kind 非空 ⇒ liveness=suspended。叶A 修复后反向（idle+kind /
    active+kind / stalled+kind）一律拒绝，不静默归一 None（掩盖上游写者缺陷）。
    改前 RED：非法载荷被接受并静默丢 kind。
    """
    db_path = _tmp_db("rt_gf1_")
    projector = ReadModelProjector(db_path)
    try:
        projector.apply(_ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 1000))
        with pytest.raises(ProjectionError) as ei:
            projector.apply(_ev(1, "session.status", {"sessionID": _SID, **payload}, 2000))
        assert ei.value.code == "PROJECTION_BAD_PAYLOAD", ei.value
    finally:
        projector.close()
        _cleanup(db_path)


# ===========================================================================
# RT-GF2 · 迁移：未知旧 state / terminal 无 reason 不可恢复 ⇒ BLOCKED；可恢复 ⇒ 归正自洽
# ===========================================================================
_OLD_RM_DDL = """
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


def _build_old_db(db_path: str, rows, events=()) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript(_OLD_RM_DDL)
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


def test_rt_gf2_migration_unknown_state_blocked():
    """GREEN RT-GF2（修复后）：未知旧 state ⇒ ProjectionError PROJECTION_MIGRATION_BLOCKED。

    改前 RED：静默归 lifecycle='starting'（state=weird 与 starting 派生矛盾）。
    修复后：扫描 `state NOT IN ('idle','busy','terminal')` → 抛 BLOCKED + 附 session_id 清单。
    """
    db_path = _tmp_db("rt_gf2_unknown_")
    conn = _build_old_db(db_path, (("s_weird", "weird", 0, 0, 1000, 1000, None),))
    try:
        with pytest.raises(ProjectionError) as ei:
            migrate_session_axes(conn)
        assert ei.value.code == "PROJECTION_MIGRATION_BLOCKED", ei.value
        assert "s_weird" in ei.value.details.get("unknown_state", []), ei.value.details
    finally:
        conn.close()
        _cleanup(db_path)


def test_rt_gf2_migration_terminal_without_reason_unrecoverable_blocked():
    """GREEN RT-GF2（修复后）：terminal 无 reason 且不可恢复 ⇒ PROJECTION_MIGRATION_BLOCKED。

    改前 RED：留下 state=terminal + lifecycle='starting' + locked=0 自相矛盾行。
    修复后：无可信来源恢复 reason → 计入 BLOCKED（人工核实），不臆测。
    """
    db_path = _tmp_db("rt_gf2_unrec_")
    conn = _build_old_db(db_path, (("s_termnull", "terminal", 1, 1, 1000, 2000, None),))
    try:
        with pytest.raises(ProjectionError) as ei:
            migrate_session_axes(conn)
        assert ei.value.code == "PROJECTION_MIGRATION_BLOCKED", ei.value
        assert "s_termnull" in ei.value.details.get("terminal_missing_reason", []), ei.value.details
    finally:
        conn.close()
        _cleanup(db_path)


def test_rt_gf2_migration_terminal_recoverable_normalized():
    """GREEN RT-GF2（修复后）：terminal 无 reason 但事件可恢复 ⇒ 归正为自洽终态、幂等。"""
    db_path = _tmp_db("rt_gf2_rec_")
    event = (
        "evt_rt_rec", "s_termok", "session.terminal", 0,
        json.dumps({"session_id": "s_termok", "reason": "completed"}),
    )
    conn = _build_old_db(
        db_path,
        (("s_termok", "terminal", 1, 1, 1000, 2000, None),),
        events=(event,),
    )
    try:
        first = migrate_session_axes(conn)
        conn.commit()
        snap1 = [dict(r) for r in conn.execute("SELECT * FROM rm_session ORDER BY session_id")]
        second = migrate_session_axes(conn)
        conn.commit()
        snap2 = [dict(r) for r in conn.execute("SELECT * FROM rm_session ORDER BY session_id")]

        # 幂等（第二跑 0 改动，快照一致）。
        assert second == 0, second
        assert snap1 == snap2

        row = snap1[0]
        # 归正为自洽终态：lifecycle=completed / 派生 state=terminal / 锁存=1 / 无进度子轴。
        assert row["state"] == "terminal", row
        assert row["lifecycle"] == "completed", row
        assert row["terminal_reason"] == "completed", row
        assert int(row["terminal_locked"]) == 1, row
        assert row["liveness"] is None and row["suspend_kind"] is None, row
        assert _STATE_DERIVATION.get(row["lifecycle"]) == row["state"], row
        assert first >= 0
    finally:
        conn.close()
        _cleanup(db_path)


# ===========================================================================
# RT-G1 · status 扫描：永不出现 running+idle 缝隙（GREEN + RED 反事实）
# ===========================================================================
def test_rt_g1_status_sweep_never_running_idle_gap():
    """GREEN：一串 busy/idle 过渡中始终 state 派生自洽（无 running+idle 缝隙）。"""
    db_path = _tmp_db("rt_g1_")
    projector = ReadModelProjector(db_path)
    try:
        projector.apply(_ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 1000))
        seq = 1
        for status in ("busy", "idle", "busy", "idle", "busy"):
            projector.apply(_ev(seq, "session.status",
                                {"sessionID": _SID, "status": status}, 1000 + seq * 100))
            _assert_no_running_idle_gap(_row(projector))  # 每一步都自洽
            seq += 1
        # terminal 后迟到 idle 不回退。
        projector.apply(_ev(seq, "session.terminal",
                            {"reason": "interrupted", "resumable": True, "terminal_seq": seq},
                            1000 + seq * 100))
        projector.apply(_ev(seq + 1, "session.status", {"sessionID": _SID, "status": "idle"},
                            1000 + (seq + 1) * 100))
        _assert_terminal_latched(_row(projector), "interrupted")
    finally:
        projector.close()
        _cleanup(db_path)


def test_rt_g1_red_counterfactual_unguarded_status_creates_gap():
    """RED：无守卫反事实下迟到 idle 把终态回退 → 判据能红。"""
    db_path = _tmp_db("rt_g1_red_")
    projector = _UnguardedStatusProjector(db_path)
    try:
        _seed_to_terminal(projector)
        projector.apply(_ev(3, "session.status", {"sessionID": _SID, "status": "idle"}, 4000))
        row = _row(projector)
        assert row["state"] == "idle", row
        assert row["lifecycle"] == "interrupted", row  # 反事实：idle 保留旧 lifecycle
        with pytest.raises(AssertionError):
            _assert_terminal_latched(row, "interrupted")
    finally:
        projector.close()
        _cleanup(db_path)


# ===========================================================================
# RT-G2 · 非法 liveness / suspend_kind 取值被拒；suspended 缺 kind 被拒（GREEN）
# ===========================================================================
@pytest.mark.parametrize("payload", [
    {"status": "busy", "liveness": "weird"},
    {"status": "busy", "suspend_kind": "bogus"},
    {"status": "busy", "liveness": "suspended"},  # 缺 suspend_kind
])
def test_rt_g2_invalid_suspension_payloads_rejected(payload):
    """GREEN：越域 liveness / 越域 suspend_kind / suspended 缺 kind 一律 ProjectionError。"""
    db_path = _tmp_db("rt_g2_")
    projector = ReadModelProjector(db_path)
    try:
        projector.apply(_ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 1000))
        data = {"sessionID": _SID, **payload}
        with pytest.raises(ProjectionError) as ei:
            projector.apply(_ev(1, "session.status", data, 2000))
        assert ei.value.code == "PROJECTION_BAD_PAYLOAD", ei.value
    finally:
        projector.close()
        _cleanup(db_path)


# ===========================================================================
# RT-G3 · 终态后 terminal_resumable / terminal_reason 不可被篡改（GREEN）
# ===========================================================================
def test_rt_g3_terminal_resumable_not_tampered_after_latch():
    """GREEN：锁存后 state_changed / 重复 terminal / status 均不能改 resumable 或 reason。"""
    db_path = _tmp_db("rt_g3_")
    projector = ReadModelProjector(db_path)
    try:
        _seed_to_terminal(projector, reason="interrupted", resumable=True)
        # 1) 伪 state_changed(terminal, completed) 试图翻案。
        projector.apply(_ev(3, "session.state_changed",
                            {"state": "terminal", "terminal_reason": "completed",
                             "resumable": False, "version": 3}, 4000))
        # 2) 重复 terminal(failed) 试图覆盖。
        projector.apply(_ev(4, "session.terminal",
                            {"reason": "failed", "error_code": "boom", "terminal_seq": 4}, 5000))
        # 3) 迟到 status(busy)。
        projector.apply(_ev(5, "session.status", {"sessionID": _SID, "status": "busy"}, 6000))
        row = _row(projector)
        term = _terminal_row(projector)
        assert row["lifecycle"] == "interrupted", row
        assert row["terminal_reason"] == "interrupted", row
        assert int(row["terminal_resumable"]) == 1, row  # true 未被 false 篡改
        assert int(row["terminal_locked"]) == 1, row
        assert term is not None and term["reason"] == "interrupted", term
    finally:
        projector.close()
        _cleanup(db_path)


# ===========================================================================
# RT-G4 · 首义胜：interrupted → failed → completed 全程只保留首义（GREEN）
# ===========================================================================
def test_rt_g4_duplicate_terminal_first_wins():
    """GREEN：三次 terminal 只落一条；reason/resumable 首义胜。"""
    db_path = _tmp_db("rt_g4_")
    projector = ReadModelProjector(db_path)
    try:
        _seed_to_terminal(projector, reason="interrupted", resumable=True)
        projector.apply(_ev(3, "session.terminal",
                            {"reason": "failed", "error_code": "x", "terminal_seq": 3}, 4000))
        projector.apply(_ev(4, "session.terminal", {"reason": "completed", "terminal_seq": 4}, 5000))
        row = _row(projector)
        terms = projector.snapshot()["rm_terminal"]
        assert len(terms) == 1, terms
        assert terms[0]["reason"] == "interrupted", terms
        assert row["lifecycle"] == "interrupted", row
        assert int(row["terminal_resumable"]) == 1, row
    finally:
        projector.close()
        _cleanup(db_path)


# ===========================================================================
# RT-G5 · DB busy 注入：原子失败 + 锁释放后重试成功（GREEN 边缘）
# ===========================================================================
def test_rt_g5_db_busy_is_atomic_fail_loud_then_retry_ok():
    """GREEN：另一连接持写锁时 apply 抛 OperationalError（fail-loud），不留半应用；释放后重试成功。"""
    db_path = _tmp_db("rt_g5_")
    projector = ReadModelProjector(db_path, busy_timeout_ms=80)
    blocker = sqlite3.connect(db_path, isolation_level=None)
    try:
        projector.apply(_ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 1000))
        blocker.execute("BEGIN IMMEDIATE")
        blocker.execute("INSERT INTO rm_watermark(aggregate_id, projected_seq) VALUES ('blk', 0)")

        with pytest.raises(sqlite3.OperationalError):
            projector.apply(_ev(1, "session.status", {"sessionID": _SID, "status": "busy"}, 2000))

        # 原子：失败事件未半应用。
        row = _row(projector)
        assert row["state"] == "idle", row
        assert int(row["version"]) == 0, row
        assert int(row["seq"]) == 0, row

        blocker.execute("ROLLBACK")
        blocker.close()
        # 锁释放后同一事件重试成功（fail-loud 而非静默丢弃）。
        projector.apply(_ev(1, "session.status", {"sessionID": _SID, "status": "busy"}, 2000))
        row = _row(projector)
        assert row["state"] == "busy", row
        assert row["lifecycle"] == "running", row
    finally:
        try:
            blocker.close()
        except Exception:  # noqa: BLE001
            pass
        projector.close()
        _cleanup(db_path)


if __name__ == "__main__":
    raise SystemExit(pytest.main([os.path.abspath(__file__), "-q", "-p", "no:cacheprovider"]))
