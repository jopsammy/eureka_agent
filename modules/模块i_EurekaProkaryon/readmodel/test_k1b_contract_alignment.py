"""K1b · 读模型投影/查询契约对齐红先证套件（anyaforger-full-wiring · FC3）。

覆盖：
1. rm_session.run_start_seq：DDL（NOT NULL DEFAULT 0）/ 新 run 边界 / 迁移幂等 / 读取路径；
2. rm_terminal 2.0.0 实际 7 列、rm_terminal_quarantine 1.0.0 6 列（DDL/INSERT/唯一键/幂等）；
3. terminal_resumable 三态 legacy NULL 保真（缺省不臆测 0/1）；
4. rm_session_columns 1.2.0 / session_lifecycle 2.0.0 / session_state_view 1.4.0 消费一致性；
5. rewind._derive_session_axes 与 projector 同序列对拍（四轴/run 身份/run_start_seq）。

隔离：每用例临时 DB；时间墙：module 级 watchdog（110s）+ 单案 watchdog（30s）。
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
_MODULES_DIR = os.path.dirname(os.path.dirname(_HERE))
_REPO_ROOT = os.path.dirname(_MODULES_DIR)
if _MODULES_DIR not in sys.path:
    sys.path.insert(0, _MODULES_DIR)

from 模块i_EurekaProkaryon.event.rewind import _derive_session_axes  # noqa: E402
from 模块i_EurekaProkaryon.readmodel.projector import (  # noqa: E402
    ProjectionError,
    ReadModelProjector,
    migrate_session_axes,
)
from 模块i_EurekaProkaryon.readmodel.query import ReadModelQuery  # noqa: E402

_SID = "ses_k1b_recon_00000001"
_TERMINAL_FIELDS = (
    "session_id",
    "run_id",
    "reason",
    "terminal_seq",
    "terminal_event_id",
    "interrupt_id",
    "final_message_id",
)
_QUARANTINE_FIELDS = (
    "session_id",
    "terminal_event_id",
    "reason",
    "run_id_raw",
    "observed_at_ms",
    "detail",
)

# ---------------------------------------------------------------------------
# 代码级时间墙
# ---------------------------------------------------------------------------
_PROCESS_START = time.monotonic()
_CASE_WALL_S = float(os.environ.get("EUREKA_TEST_CASE_WALL_S", "30"))
_WHOLE_WALL_S = float(os.environ.get("EUREKA_TEST_WHOLE_WALL_S", "110"))


def _arm(seconds: float, label: str, exit_code: int) -> threading.Timer:
    def _fire() -> None:
        sys.stderr.write(f"\n[WALL] {label} exceeded {seconds:.1f}s -> abort\n")
        sys.stderr.flush()
        os._exit(exit_code)

    timer = threading.Timer(max(0.5, seconds), _fire)
    timer.daemon = True
    timer.start()
    return timer


if os.environ.get("EUREKA_K1B_RM_WHOLE_WALL_ARMED") != "1":
    os.environ["EUREKA_K1B_RM_WHOLE_WALL_ARMED"] = "1"
    _arm(_WHOLE_WALL_S, "k1b-readmodel whole-round", 96)


@pytest.fixture(autouse=True)
def _case_wall(request):
    elapsed = time.monotonic() - _PROCESS_START
    seconds = max(0.5, min(_CASE_WALL_S, _WHOLE_WALL_S - elapsed))
    timer = _arm(seconds, f"case {request.node.name}", 95)
    try:
        yield
    finally:
        timer.cancel()


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------
def _ev(seq, etype, data, appended_at_ms, sid=_SID, event_id=None):
    return {
        "event_id": event_id or f"evt_k1b_{sid[-8:]}_{seq:03d}",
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
    return next(
        r for r in projector.snapshot()["rm_session"] if r["session_id"] == sid
    )


def _table_info(conn, table: str) -> list[tuple]:
    return [tuple(r) for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]


def _load_json(*parts: str) -> dict:
    path = os.path.join(_REPO_ROOT, "public", "schema", *parts)
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _validator_with_refs(schema: dict, refs: dict[str, dict]):
    jsonschema = pytest.importorskip("jsonschema")
    store_ = dict(refs)
    try:
        from jsonschema import RefResolver  # noqa: E402

        resolver = RefResolver(
            base_uri=schema["$id"], referrer=schema, store=store_
        )
        return jsonschema.Draft7Validator(schema, resolver=resolver)
    except TypeError:  # pragma: no cover - jsonschema>=4.18 无 resolver 形参
        from referencing import Registry, Resource  # type: ignore

        registry = Registry()
        for ref_id, ref_schema in store_.items():
            registry = registry.with_resource(
                ref_id, Resource.from_contents(ref_schema)
            )
        return jsonschema.Draft7Validator(schema, registry=registry)


def _rm_session_validator():
    lifecycle = _load_json("session", "session_lifecycle.schema.json")
    rows = _load_json("session", "rm_session_columns.schema.json")
    return _validator_with_refs(rows, {lifecycle["$id"]: lifecycle})


def _session_state_view_validator():
    jsonschema = pytest.importorskip("jsonschema")
    view = _load_json("terminal", "session_state_view.schema.json")
    terminal = _load_json("terminal", "terminal_view.schema.json")
    schema = json.loads(json.dumps(view))
    schema["definitions"]["terminal_view"] = terminal
    return jsonschema.Draft7Validator(schema)


# ---------------------------------------------------------------------------
# 1. DDL 列契约：rm_session / rm_terminal / rm_terminal_quarantine
# ---------------------------------------------------------------------------
def test_rm_session_run_start_seq_ddl_contract():
    db_path = _tmp_db("k1b_ddl_session_")
    projector = ReadModelProjector(db_path)
    try:
        info = {r[1]: r for r in _table_info(projector.connection, "rm_session")}
        assert "run_start_seq" in info, info
        col = info["run_start_seq"]
        assert col[2].upper() == "INTEGER", col
        assert int(col[3]) == 1, col  # NOT NULL
        assert str(col[4]) == "0", col  # DEFAULT 0
        # schema x-columns 同源
        schema = _load_json("session", "rm_session_columns.schema.json")
        assert schema["x-columns"]["new"]["run_start_seq"]["sql"] == (
            "INTEGER NOT NULL DEFAULT 0"
        )
        # CHECK(terminal_locked IN (0,1)) / CHECK(terminal_resumable IN (0,1))
        projector.apply(_ev(0, "session.created",
                            {"agent": "eureka", "created_at_ms": 1000}, 1000))
        with pytest.raises(sqlite3.IntegrityError):
            projector.connection.execute(
                "UPDATE rm_session SET terminal_locked = 2 WHERE session_id = ?",
                (_SID,),
            )
        with pytest.raises(sqlite3.IntegrityError):
            projector.connection.execute(
                "INSERT INTO rm_session (session_id, state, created_at_ms, updated_at_ms,"
                " terminal_resumable) VALUES (?, 'idle', 1, 1, 2)",
                ("ses_bad_resumable_00000001",),
            )
    finally:
        projector.close()
        _cleanup(db_path)


def test_rm_session_columns_validator_accepts_projected_rows():
    validator = _rm_session_validator()
    db_path = _tmp_db("k1b_schema_row_")
    projector = ReadModelProjector(db_path)
    try:
        sid_run = "ses_k1b_schema_run_0001"
        for event in (
            _ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 1000, sid_run),
            _ev(1, "session.status", {"sessionID": sid_run, "status": "busy"}, 2000, sid_run),
        ):
            projector.apply(event)
        row = _row(projector, sid_run)
        payload = {
            "session_id": row["session_id"],
            "run_id": int(row["run_id"]),
            "run_start_seq": int(row["run_start_seq"]),
            "lifecycle": row["lifecycle"],
            "liveness": row["liveness"],
            "suspend_kind": row["suspend_kind"],
            "terminal_locked": int(row["terminal_locked"]),
            "terminal_resumable": row["terminal_resumable"],
            "state": row["state"],
            "terminal_reason": row["terminal_reason"],
        }
        errors = list(validator.iter_errors(payload))
        assert not errors, [e.message for e in errors]

        sid_term = "ses_k1b_schema_term_001"
        for event in (
            _ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 1000, sid_term),
            _ev(1, "session.status", {"sessionID": sid_term, "status": "busy"}, 2000, sid_term),
            _ev(2, "session.terminal",
                {"reason": "interrupted", "resumable": True, "terminal_seq": 2}, 3000, sid_term),
        ):
            projector.apply(event)
        row = _row(projector, sid_term)
        payload = {
            "session_id": row["session_id"],
            "run_id": int(row["run_id"]),
            "run_start_seq": int(row["run_start_seq"]),
            "lifecycle": row["lifecycle"],
            "liveness": row["liveness"],
            "suspend_kind": row["suspend_kind"],
            "terminal_locked": int(row["terminal_locked"]),
            "terminal_resumable": row["terminal_resumable"],
            "state": row["state"],
            "terminal_reason": row["terminal_reason"],
        }
        errors = list(validator.iter_errors(payload))
        assert not errors, [e.message for e in errors]
    finally:
        projector.close()
        _cleanup(db_path)


def test_rm_terminal_ddl_and_insert_contract_7_columns():
    schema = _load_json("session", "rm_terminal_columns.schema.json")
    assert schema["version"] == "2.0.0"
    assert tuple(schema["required"]) == _TERMINAL_FIELDS, schema["required"]
    assert tuple(schema["x-columns"].keys()) == _TERMINAL_FIELDS
    assert schema["x-unique-key"] == ["session_id", "run_id"]

    db_path = _tmp_db("k1b_ddl_terminal_")
    projector = ReadModelProjector(db_path)
    try:
        info = _table_info(projector.connection, "rm_terminal")
        names = tuple(r[1] for r in info)
        assert names == _TERMINAL_FIELDS, names
        pk = [r[1] for r in sorted(info, key=lambda r: r[5]) if int(r[5]) > 0]
        assert pk == ["session_id", "run_id"], pk
        assert "resumable" not in names
        assert "error_code" not in names
        assert "fencing_token" not in names

        for event in (
            _ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 1000),
            _ev(1, "session.status", {"sessionID": _SID, "status": "busy"}, 2000),
            _ev(2, "session.terminal",
                {"reason": "interrupted", "resumable": True, "terminal_seq": 2,
                 "interrupt_id": "int_" + "a" * 20,
                 "final_message_id": "msg_" + "b" * 20}, 3000),
        ):
            projector.apply(event)
        rows = projector.snapshot()["rm_terminal"]
        assert len(rows) == 1, rows
        row = rows[0]
        assert tuple(row.keys()) == _TERMINAL_FIELDS, row.keys()
        assert row == {
            "session_id": _SID,
            "run_id": 0,
            "reason": "interrupted",
            "terminal_seq": 2,
            "terminal_event_id": "evt_k1b_00000001_002",
            "interrupt_id": "int_" + "a" * 20,
            "final_message_id": "msg_" + "b" * 20,
        }, row
        # 同 run 重复终态（不同 event/seq）幂等：首义胜、不新增行、不改写
        projector.apply(_ev(3, "session.terminal",
                            {"reason": "completed", "terminal_seq": 3}, 4000))
        rows = projector.snapshot()["rm_terminal"]
        assert len(rows) == 1 and rows[0]["reason"] == "interrupted", rows
        # 新 run（message.user 开 run）终态写第二行（复合键允许）
        for event in (
            _ev(4, "message.user",
                {"message_id": "msg_run1", "role": "user", "text": "again"}, 5000),
            _ev(5, "session.status", {"sessionID": _SID, "status": "busy"}, 6000),
            _ev(6, "session.terminal",
                {"reason": "completed", "terminal_seq": 6}, 7000),
        ):
            projector.apply(event)
        rows = projector.snapshot()["rm_terminal"]
        assert sorted((r["run_id"], r["reason"]) for r in rows) == [
            (0, "interrupted"), (1, "completed")
        ], rows
    finally:
        projector.close()
        _cleanup(db_path)


def test_rm_terminal_quarantine_ddl_and_insert_contract_6_columns():
    schema = _load_json("session", "rm_terminal_quarantine_columns.schema.json")
    assert schema["version"] == "1.0.0"
    assert tuple(schema["required"]) == _QUARANTINE_FIELDS
    assert schema["x-primary-key"] == ["session_id", "terminal_event_id"]

    db_path = _tmp_db("k1b_ddl_quarantine_")
    projector = ReadModelProjector(db_path)
    try:
        info = _table_info(projector.connection, "rm_terminal_quarantine")
        assert tuple(r[1] for r in info) == _QUARANTINE_FIELDS
        pk = [r[1] for r in sorted(info, key=lambda r: r[5]) if int(r[5]) > 0]
        assert pk == ["session_id", "terminal_event_id"], pk

        events = [
            _ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 1000),
            _ev(1, "session.terminal",
                {"reason": "interrupted", "resumable": True, "terminal_seq": 1}, 2000),
            _ev(2, "message.user",
                {"message_id": "msg_run1", "role": "user", "text": "continue"}, 3000),
            _ev(3, "session.status", {"sessionID": _SID, "status": "busy"}, 4000),
        ]
        for event in events:
            projector.apply(event)
        stale = _ev(4, "session.terminal",
                    {"reason": "interrupted", "run_id": 0, "terminal_seq": 4,
                     "final_message_id": "msg_stale"}, 5000,
                    event_id="evt_k1b_quarantine_0001")
        projector.apply(stale)
        rows = projector.snapshot()["rm_terminal_quarantine"]
        assert len(rows) == 1, rows
        row = rows[0]
        assert tuple(row.keys()) == _QUARANTINE_FIELDS
        assert row == {
            "session_id": _SID,
            "terminal_event_id": "evt_k1b_quarantine_0001",
            "reason": "interrupted",
            "run_id_raw": 0,
            "observed_at_ms": 5000,
            "detail": "explicit run_id 0 != current 1",
        }, row
        # 当前 run 不被旧 run 显式终态改写
        cur = _row(projector)
        assert cur["state"] == "busy" and cur["lifecycle"] == "running", cur
        assert int(cur["run_id"]) == 1 and int(cur["terminal_locked"]) == 0, cur
        # 隔离幂等：同 (session_id, terminal_event_id) 重复插入 DO NOTHING
        projector._quarantine_terminal(
            _SID, stale, "interrupted", detail="explicit run_id 0 != current 1"
        )
        rows = projector.snapshot()["rm_terminal_quarantine"]
        assert len(rows) == 1, rows
    finally:
        projector.close()
        _cleanup(db_path)


# ---------------------------------------------------------------------------
# 2. run_start_seq：边界 / 迁移 / 读取路径
# ---------------------------------------------------------------------------
def _run_start_seq_events(sid: str):
    return [
        _ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 1000, sid),
        _ev(1, "session.status", {"sessionID": sid, "status": "busy"}, 2000, sid),
        _ev(2, "session.terminal",
            {"reason": "interrupted", "resumable": True, "terminal_seq": 2}, 3000, sid),
        _ev(3, "message.user",
            {"message_id": "msg_r1", "role": "user", "text": "run2"}, 4000, sid),
        _ev(4, "session.status", {"sessionID": sid, "status": "busy"}, 5000, sid),
    ]


def test_run_start_seq_new_run_boundary_and_query_read():
    db_path = _tmp_db("k1b_run_start_seq_")
    projector = ReadModelProjector(db_path)
    try:
        for event in _run_start_seq_events(_SID):
            projector.apply(event)
        row = _row(projector)
        assert int(row["run_id"]) == 1, row
        assert int(row["run_start_seq"]) == 2, row

        with ReadModelQuery(db_path) as query:
            state = query.get_state(_SID)
            assert state is not None
            assert state["run_id"] == 1, state
            assert state["run_start_seq"] == 2, state
            listed = query.list_sessions(limit=10)["sessions"]
            assert listed and listed[0]["session_id"] == _SID, listed
            assert listed[0]["run_id"] == 1, listed[0]
            assert listed[0]["run_start_seq"] == 2, listed[0]
    finally:
        projector.close()
        _cleanup(db_path)


def test_run_start_seq_boundary_uses_terminal_event_not_late_locked_status():
    """终态后迟到的 locked status 推进 seq，但下一 run 的边界仍是上一终态事件 seq。"""
    db_path = _tmp_db("k1b_run_start_seq_late_")
    projector = ReadModelProjector(db_path)
    try:
        events = [
            _ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 1000),
            _ev(1, "session.status", {"sessionID": _SID, "status": "busy"}, 2000),
            _ev(2, "session.terminal",
                {"reason": "interrupted", "resumable": True, "terminal_seq": 2}, 3000),
            _ev(3, "session.status", {"sessionID": _SID, "status": "idle"}, 4000),
            _ev(4, "message.user",
                {"message_id": "msg_r1", "role": "user", "text": "run2"}, 5000),
            _ev(5, "session.status", {"sessionID": _SID, "status": "busy"}, 6000),
        ]
        for event in events:
            projector.apply(event)
        row = _row(projector)
        assert int(row["run_start_seq"]) == 2, row
        assert int(row["run_id"]) == 1, row
    finally:
        projector.close()
        _cleanup(db_path)


_OLD_RM_SESSION_NO_AXES = """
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


def test_migration_adds_run_start_seq_default_zero_and_is_idempotent():
    db_path = _tmp_db("k1b_migrate_run_start_seq_")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        conn.executescript(_OLD_RM_SESSION_NO_AXES)
        conn.execute(
            "INSERT INTO rm_session (session_id, state, version, seq, created_at_ms,"
            " updated_at_ms, terminal_reason) VALUES"
            " ('ses_old_idle_0000000001', 'busy', 0, 0, 1000, 1000, NULL)"
        )
        conn.commit()
        assert "run_start_seq" not in {
            r[1] for r in conn.execute("PRAGMA table_info(rm_session)")
        }
        first = migrate_session_axes(conn)
        conn.commit()
        snapshot1 = [dict(r) for r in conn.execute(
            "SELECT * FROM rm_session ORDER BY session_id")]
        second = migrate_session_axes(conn)
        conn.commit()
        snapshot2 = [dict(r) for r in conn.execute(
            "SELECT * FROM rm_session ORDER BY session_id")]
        assert first > 0, first
        assert second == 0, second
        assert snapshot1 == snapshot2
        row = dict(conn.execute(
            "SELECT * FROM rm_session WHERE session_id = 'ses_old_idle_0000000001'"
        ).fetchone())
        assert row["lifecycle"] == "running", row
        assert row["run_start_seq"] == 0, row
        info = {r[1]: r for r in _table_info(conn, "rm_session")}
        assert int(info["run_start_seq"][3]) == 1
        assert str(info["run_start_seq"][4]) == "0"
    finally:
        conn.close()
        _cleanup(db_path)


def test_query_reads_missing_run_start_seq_as_zero_on_legacy_db():
    db_path = _tmp_db("k1b_legacy_query_")
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript("""
        CREATE TABLE rm_session (
          session_id TEXT PRIMARY KEY,
          state TEXT NOT NULL,
          version INTEGER NOT NULL DEFAULT 0,
          seq INTEGER NOT NULL DEFAULT -1,
          agent TEXT,
          created_at_ms INTEGER NOT NULL,
          updated_at_ms INTEGER NOT NULL,
          terminal_reason TEXT,
          terminal_event_id TEXT,
          lifecycle TEXT NOT NULL DEFAULT 'starting',
          liveness TEXT,
          suspend_kind TEXT,
          run_id INTEGER NOT NULL DEFAULT 0,
          terminal_locked INTEGER NOT NULL DEFAULT 0,
          terminal_resumable INTEGER
        );
        CREATE TABLE rm_message (message_id TEXT PRIMARY KEY, session_id TEXT NOT NULL,
          role TEXT NOT NULL, seq INTEGER NOT NULL, created_at_ms INTEGER NOT NULL,
          content TEXT, data TEXT, UNIQUE(session_id, seq));
        CREATE TABLE rm_part (part_id TEXT PRIMARY KEY, message_id TEXT NOT NULL,
          session_id TEXT NOT NULL, seq INTEGER NOT NULL, type TEXT NOT NULL,
          data TEXT NOT NULL, UNIQUE(message_id, part_id));
        CREATE TABLE rm_terminal (session_id TEXT NOT NULL, run_id INTEGER NOT NULL DEFAULT 0,
          reason TEXT NOT NULL, terminal_seq INTEGER NOT NULL,
          terminal_event_id TEXT NOT NULL, interrupt_id TEXT, final_message_id TEXT,
          PRIMARY KEY (session_id, run_id));
        CREATE TABLE rm_watermark (aggregate_id TEXT PRIMARY KEY,
          projected_seq INTEGER NOT NULL DEFAULT -1);
        INSERT INTO rm_session (session_id, state, version, seq, agent, created_at_ms,
          updated_at_ms) VALUES ('ses_legacy_qa_00000001', 'idle', 0, 0, 'eureka', 1000, 1000);
        """)
        conn.commit()
    finally:
        conn.close()
    try:
        with ReadModelQuery(db_path) as query:
            state = query.get_state("ses_legacy_qa_00000001")
            assert state is not None and state["run_start_seq"] == 0, state
            listed = query.list_sessions(limit=10)["sessions"]
            assert listed[0]["run_start_seq"] == 0, listed
            assert listed[0]["run_id"] == 0, listed
    finally:
        _cleanup(db_path)


# ---------------------------------------------------------------------------
# 3. terminal_resumable 三态 + legacy NULL 保真
# ---------------------------------------------------------------------------
def test_terminal_resumable_tristate_and_legacy_null_not_flattened():
    db_path = _tmp_db("k1b_resumable_tristate_")
    projector = ReadModelProjector(db_path)
    try:
        cases = (
            ("ses_k1b_res_true_000001", True, 1),
            ("ses_k1b_res_false_00001", False, 0),
            ("ses_k1b_res_missing_01", "__MISSING__", None),
            ("ses_k1b_res_none_000001", None, None),
        )
        for sid, resumable, expected in cases:
            terminal_data = {"reason": "interrupted", "terminal_seq": 2}
            if resumable != "__MISSING__":
                terminal_data["resumable"] = resumable
            for event in (
                _ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 1000, sid),
                _ev(1, "session.status", {"sessionID": sid, "status": "busy"}, 2000, sid),
                _ev(2, "session.terminal", terminal_data, 3000, sid),
            ):
                projector.apply(event)
            row = _row(projector, sid)
            assert row["terminal_resumable"] == expected, (sid, row)
            # 非 interrupted 终态必须 NULL
        for sid, reason, resumable in (
            ("ses_k1b_res_comp_000001", "completed", True),
            ("ses_k1b_res_fail_0000001", "failed", True),
        ):
            data = {"reason": reason, "terminal_seq": 2, "resumable": resumable}
            for event in (
                _ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 1000, sid),
                _ev(1, "session.status", {"sessionID": sid, "status": "busy"}, 2000, sid),
                _ev(2, "session.terminal", data, 3000, sid),
            ):
                projector.apply(event)
            row = _row(projector, sid)
            assert row["terminal_resumable"] is None, (sid, row)
    finally:
        projector.close()
        _cleanup(db_path)


def test_interrupted_non_bool_resumable_rejected():
    db_path = _tmp_db("k1b_resumable_bad_")
    projector = ReadModelProjector(db_path)
    try:
        projector.apply(_ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 1000))
        with pytest.raises(ProjectionError) as ei:
            projector.apply(_ev(1, "session.terminal",
                                {"reason": "interrupted", "resumable": "yes",
                                 "terminal_seq": 1}, 2000))
        assert ei.value.code == "PROJECTION_BAD_PAYLOAD", ei.value
    finally:
        projector.close()
        _cleanup(db_path)


# ---------------------------------------------------------------------------
# 4. session_state_view 1.4.0 消费投影一致性
# ---------------------------------------------------------------------------
def _view_from_readmodel_state(state: dict) -> dict:
    lifecycle = state["lifecycle"]
    rs = int(state["run_start_seq"])
    terminal_resumable = state["terminal_resumable"]
    if terminal_resumable is not None:
        terminal_resumable = bool(terminal_resumable)
    view_state = {
        "starting": "idle",
        "running": "running",
        "completed": "terminal",
        "failed": "terminal",
        "interrupted": "terminal",
    }[lifecycle]
    ts = "2026-12-15T00:00:00.000Z"
    is_terminal = view_state == "terminal"
    term_view = {
        "schema_version": "1.2.0",
        "session_id": state["session_id"],
        "status": "confirmed" if is_terminal else "none",
        "transaction_id": "txn_k1b" if is_terminal else None,
        "terminal_id": "term_k1b" if is_terminal else None,
        "terminal_event_id": state["terminal_event_id"] if is_terminal else None,
        "reason": state["terminal_reason"] if is_terminal else None,
        "cause": "run_completed" if is_terminal else None,
        "error_code": None,
        "forced": bool(is_terminal),
        "accepted_at": ts if is_terminal else None,
        "terminal_at": ts if is_terminal else None,
        "confirmed_at": ts if is_terminal else None,
        "seq": int(state["seq"]) if is_terminal else None,
        "fencing_token": 1 if is_terminal else None,
        "scope": {
            "kind": "node",
            "digest": "sha256:00000000",
            "targets_total": 1,
            "confirmed": 1 if is_terminal else 0,
            "failed": 0,
            "missing": 0,
            "targets": [{
                "id": "node",
                "status": "confirmed" if is_terminal else "pending",
            }],
        },
        "cascade": {
            "policy": "none",
            "ordering": "independent",
            "complete": bool(is_terminal),
        },
        "integrity": "verified" if is_terminal else "unverified",
        "confirmed": bool(is_terminal),
        "source": "kernel",
        "stale": False,
        "observed_at": ts,
    }
    axes = {
        "lifecycle": lifecycle,
        "liveness": state["liveness"],
        "suspend_kind": state["suspend_kind"],
        "transport": "normal",
        "terminal_resumable": terminal_resumable,
        "observer": {
            "health": "healthy", "fault_domain": "kernel", "source": "k1b-test"
        },
        "coverage": {
            "status": "complete", "observed": ["kernel"],
            "expected": ["kernel"], "reason": None
        },
        "progress": {"epoch": 0, "age_ms": None, "observed_at_ms": None},
        "isolation": "attached",
        "generation": 1,
        "last_action": {
            "action": "run", "actor": "kernel", "reason": None, "generation": 1
        },
        "reason_code": None,
        "terminal": None,
    }
    return {
        "schema_version": "1.4.0",
        "session_id": state["session_id"],
        "state_seq": max(0, int(state["seq"])),
        "run_start_seq": rs,
        "lifecycle": lifecycle,
        "liveness": state["liveness"],
        "suspend_kind": state["suspend_kind"],
        "terminal_resumable": terminal_resumable,
        "run_id": f"rs{rs}",
        "resumable": terminal_resumable if lifecycle == "interrupted" else False,
        "state": view_state,
        "active": view_state == "running",
        "active_executor": None,
        "last_event_seq": max(0, int(state["seq"])),
        "last_event_id": None,
        "terminal": term_view,
        "terminal_confirmed": is_terminal,
        "accepted_at": ts if is_terminal else None,
        "confirmed_at": ts if is_terminal else None,
        "fencing_token": 1,
        "lease_valid": True,
        "unavailable_reason": None,
        "source": "kernel",
        "stale": False,
        "observed_at": ts,
        "axes": axes,
    }


def test_readmodel_state_maps_to_valid_session_state_view_1_4_0():
    validator = _session_state_view_validator()
    db_path = _tmp_db("k1b_state_view_")
    projector = ReadModelProjector(db_path)
    try:
        for event in _run_start_seq_events(_SID):
            projector.apply(event)
        projector.apply(_ev(5, "session.terminal",
                            {"reason": "interrupted", "resumable": True,
                             "terminal_seq": 5}, 6000))
        with ReadModelQuery(db_path) as query:
            state = query.get_state(_SID)
            assert state is not None
            assert state["run_start_seq"] == 2, state
            payload = _view_from_readmodel_state(state)
            errors = list(validator.iter_errors(payload))
            assert not errors, [e.message for e in errors]
    finally:
        projector.close()
        _cleanup(db_path)


# ---------------------------------------------------------------------------
# 5. rewind._derive_session_axes ↔ projector 对拍
# ---------------------------------------------------------------------------
_PARITY_FIELDS = (
    "state",
    "lifecycle",
    "liveness",
    "suspend_kind",
    "run_id",
    "terminal_locked",
    "terminal_resumable",
    "terminal_reason",
)


def _parity_rows(events: list[dict]) -> list[dict]:
    return [
        {
            "seq": int(e["seq"]),
            "type": e["type"],
            "data": json.dumps(e["data"]),
            "event_id": e["event_id"],
            "appended_at_ms": int(e["appended_at_ms"]),
        }
        for e in events
    ]


def _parity_scenarios():
    return {
        "interrupted_true": [
            _ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1}, 1000),
            _ev(1, "session.status", {"sessionID": _SID, "status": "busy"}, 2000),
            _ev(2, "session.terminal",
                {"reason": "interrupted", "resumable": True, "terminal_seq": 2}, 3000),
        ],
        "interrupted_legacy_missing": [
            _ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1}, 1000),
            _ev(1, "session.status", {"sessionID": _SID, "status": "busy"}, 2000),
            _ev(2, "session.terminal", {"reason": "interrupted", "terminal_seq": 2}, 3000),
        ],
        "compaction_opener_ignored": [
            _ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1}, 1000),
            _ev(1, "session.status", {"sessionID": _SID, "status": "busy"}, 2000),
            _ev(2, "session.terminal",
                {"reason": "completed", "terminal_seq": 2}, 3000),
            _ev(3, "message.user",
                {"message_id": "msg_comp", "role": "user", "text": "[compaction]",
                 "compaction": True}, 4000),
            _ev(4, "session.status", {"sessionID": _SID, "status": "busy"}, 5000),
        ],
        "resume_with_late_locked_status": [
            _ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1}, 1000),
            _ev(1, "session.status", {"sessionID": _SID, "status": "busy"}, 2000),
            _ev(2, "session.terminal",
                {"reason": "interrupted", "resumable": True, "terminal_seq": 2}, 3000),
            _ev(3, "session.status", {"sessionID": _SID, "status": "idle"}, 4000),
            _ev(4, "message.user",
                {"message_id": "msg_r1", "role": "user", "text": "again"}, 5000),
            _ev(5, "session.status", {"sessionID": _SID, "status": "busy"}, 6000),
        ],
        "old_run_terminal_quarantined": [
            _ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1}, 1000),
            _ev(1, "session.terminal",
                {"reason": "interrupted", "resumable": True, "terminal_seq": 1}, 2000),
            _ev(2, "message.user",
                {"message_id": "msg_r1", "role": "user", "text": "again"}, 3000),
            _ev(3, "session.status", {"sessionID": _SID, "status": "busy"}, 4000),
            _ev(4, "session.terminal",
                {"reason": "interrupted", "run_id": 0, "terminal_seq": 4}, 5000),
        ],
    }


@pytest.mark.parametrize("name", sorted(_parity_scenarios().keys()))
def test_rewind_derive_axes_matches_projector(name):
    events = _parity_scenarios()[name]
    db_path = _tmp_db(f"k1b_parity_{name}_")
    projector = ReadModelProjector(db_path)
    try:
        for event in events:
            projector.apply(event)
        projected = _row(projector)
        derived = _derive_session_axes(_parity_rows(events))
        for field in _PARITY_FIELDS:
            assert derived[field] == projected[field], (
                name, field, derived[field], projected[field], derived, projected
            )
        assert derived["run_start_seq"] == projected["run_start_seq"], (
            name, derived, projected
        )
    finally:
        projector.close()
        _cleanup(db_path)
