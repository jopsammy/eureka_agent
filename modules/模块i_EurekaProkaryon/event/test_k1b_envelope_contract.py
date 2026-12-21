"""K1b · event_envelope 1.4.0 消费/校验 + rewind↔projector 实库对拍（anyaforger-full-wiring · FC3）。

覆盖：
1. event_envelope 1.4.0：session.status / session_status_data（busy|idle；running 只读别名不发射；
   liveness/suspend_kind 约束）；session_terminal_data.run_id/resumable/run_opener_seq；
2. event/store.py 写前校验：session.status 合法/非法；session.terminal optional 字段类型；
   EventStore.terminal(run_opener_seq=...) 落账；legacy interrupted 缺 resumable 仍兼容；
3. store.rewind 后 rm_session 与 projector 重放对拍（四轴/terminal_resumable/run_start_seq）。

隔离：每用例临时 DB；时间墙：module 级 watchdog（110s）+ 单案 watchdog（30s）。
"""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
import sys
import tempfile
import threading
import time
import uuid

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULES_DIR = os.path.dirname(os.path.dirname(_HERE))
_REPO_ROOT = os.path.dirname(_MODULES_DIR)
if _MODULES_DIR not in sys.path:
    sys.path.insert(0, _MODULES_DIR)

from 模块i_EurekaProkaryon.event.port import (  # noqa: E402
    HttpEventWritePort,
    LocalEventStorePort,
)
from 模块i_EurekaProkaryon.event.gateway import WriteGateway  # noqa: E402
from 模块i_EurekaProkaryon.event.store import EventStore, EventStoreError  # noqa: E402
from 模块i_EurekaProkaryon.readmodel.projector import ReadModelProjector  # noqa: E402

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


if os.environ.get("EUREKA_K1B_EV_WHOLE_WALL_ARMED") != "1":
    os.environ["EUREKA_K1B_EV_WHOLE_WALL_ARMED"] = "1"
    _arm(_WHOLE_WALL_S, "k1b-event whole-round", 94)


@pytest.fixture(autouse=True)
def _case_wall(request):
    elapsed = time.monotonic() - _PROCESS_START
    seconds = max(0.5, min(_CASE_WALL_S, _WHOLE_WALL_S - elapsed))
    timer = _arm(seconds, f"case {request.node.name}", 93)
    try:
        yield
    finally:
        timer.cancel()


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------
def _load_json(*parts: str) -> dict:
    path = os.path.join(_REPO_ROOT, "public", "schema", *parts)
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _env(
    etype: str, data: dict, *, seq: int | None = 0, token: int = 1,
    aggregate_id: str | None = None, appended_at_ms: int | None = 1000,
) -> dict:
    return {
        "event_id": _eid(),
        "aggregate_id": aggregate_id or ("ses_" + "b" * 20),
        "seq": seq,
        "type": etype,
        "data": data,
        "durable": True,
        "causation_id": None,
        "correlation_id": None,
        "fencing_token": token,
        "schema_version": 1,
        "appended_at_ms": appended_at_ms,
    }


def _agg() -> str:
    return "ses_" + uuid.uuid4().hex[:20]


def _eid() -> str:
    return "evt_" + uuid.uuid4().hex[:20]


def _grant_lease(instance: EventStore, session_id: str, token: int = 1) -> None:
    conn = sqlite3.connect(instance.db_path, timeout=5)
    try:
        now = int(time.time() * 1000)
        conn.execute(
            "INSERT INTO aep_lease (session_id, executor_id, shard_id, fencing_token, state,"
            " acquired_at_ms, expires_at_ms, updated_at_ms) VALUES (?,?,?,?,?,?,?,?)"
            " ON CONFLICT(session_id) DO UPDATE SET"
            "   fencing_token = excluded.fencing_token, state = excluded.state,"
            "   updated_at_ms = excluded.updated_at_ms",
            (session_id, "exec-test", "shard-1", token, "active", now, now + 30000, now),
        )
        conn.commit()
    finally:
        conn.close()


@pytest.fixture()
def store():
    root = tempfile.mkdtemp(prefix="k1b_event_")
    instance = EventStore(os.path.join(root, "prokaryon.db"))
    try:
        yield instance
    finally:
        try:
            instance.close()
        finally:
            shutil.rmtree(root, ignore_errors=True)


# ---------------------------------------------------------------------------
# 1. event_envelope 1.4.0 schema 契约
# ---------------------------------------------------------------------------
def _envelope_validator():
    jsonschema = pytest.importorskip("jsonschema")
    schema = _load_json("prokaryon", "event_envelope.schema.json")
    assert schema["version"] == "1.4.0"
    assert schema["$id"].endswith(":1.4.0")
    return jsonschema.Draft7Validator(schema)


def _lifecycle_payload_validator(name: str):
    jsonschema = pytest.importorskip("jsonschema")
    lifecycle = _load_json("session", "session_lifecycle.schema.json")
    sub = dict(lifecycle["definitions"][name])
    sub["definitions"] = lifecycle["definitions"]
    return jsonschema.Draft7Validator(sub)


def test_event_envelope_1_4_0_session_status_contract():
    validator = _envelope_validator()
    payload_validator = _lifecycle_payload_validator("session_status_payload")
    assert "session.status" in _load_json("prokaryon", "event_envelope.schema.json")["properties"]["type"]["enum"]

    legal = [
        {"sessionID": "ses_" + "b" * 20, "status": "busy"},
        {"sessionID": "ses_" + "b" * 20, "status": "busy", "liveness": "active"},
        {"sessionID": "ses_" + "b" * 20, "status": "busy",
         "liveness": "suspended", "suspend_kind": "task"},
        {"sessionID": "ses_" + "b" * 20, "status": "idle"},
        {"sessionID": "ses_" + "b" * 20, "status": "idle", "reason": "lease_expired"},
        {"sessionID": "ses_" + "b" * 20, "status": "busy", "phase": "tool_call",
         "tools": ["task"]},
    ]
    for data in legal:
        assert validator.is_valid(_env("session.status", data)), data
        if "status" in data and data["status"] in ("busy", "idle"):
            assert payload_validator.is_valid(data), data

    illegal = [
        {"sessionID": "ses_" + "b" * 20},  # missing status
        {"sessionID": "ses_" + "b" * 20, "status": "paused"},
        {"sessionID": "ses_" + "b" * 20, "status": "idle", "liveness": "active"},
        {"sessionID": "ses_" + "b" * 20, "status": "busy",
         "liveness": "suspended"},  # requires suspend_kind
        {"sessionID": "ses_" + "b" * 20, "status": "busy",
         "liveness": "active", "suspend_kind": "io"},
        {"sessionID": "ses_" + "b" * 20, "status": "busy", "suspend_kind": "task"},
    ]
    for data in illegal:
        assert not validator.is_valid(_env("session.status", data)), data

    # running = 只读别名：event_envelope 允许读面兼容，session_lifecycle 写者语义拒绝发射
    running = {"sessionID": "ses_" + "b" * 20, "status": "running"}
    assert validator.is_valid(_env("session.status", running)), running
    assert not payload_validator.is_valid(running), running


def test_event_envelope_1_4_0_session_terminal_data_contract():
    validator = _envelope_validator()
    payload_validator = _lifecycle_payload_validator("session_terminal_payload")
    token = 1
    legal = [
        {"session_id": "ses_" + "b" * 20, "reason": "interrupted",
         "terminal_seq": 2, "fencing_token": token, "run_id": 0,
         "resumable": True, "run_opener_seq": 1, "interrupt_id": None,
         "final_message_id": None},
        {"session_id": "ses_" + "b" * 20, "reason": "completed",
         "terminal_seq": 5, "fencing_token": token, "run_id": 1,
         "resumable": None, "run_opener_seq": 3, "error_code": None,
         "final_message_id": None},
    ]
    for data in legal:
        event = _env("session.terminal", data)
        errors = list(validator.iter_errors(event))
        assert not errors, (data, [e.message for e in errors])
    assert payload_validator.is_valid(
        {"run_id": 0, "reason": "interrupted", "resumable": False,
         "final_message_id": None}
    )
    assert not payload_validator.is_valid(
        {"run_id": 0, "reason": "interrupted", "final_message_id": None}
    )

    for bad in (
        {"session_id": "ses_" + "b" * 20, "reason": "interrupted",
         "terminal_seq": 2, "fencing_token": token, "resumable": "yes"},
        {"session_id": "ses_" + "b" * 20, "reason": "interrupted",
         "terminal_seq": 2, "fencing_token": token, "run_opener_seq": -1},
        {"session_id": "ses_" + "b" * 20, "reason": "completed",
         "terminal_seq": 5, "fencing_token": token, "run_id": "0"},
    ):
        assert not validator.is_valid(_env("session.terminal", bad)), bad


# ---------------------------------------------------------------------------
# 2. event/store.py 写前校验与落账
# ---------------------------------------------------------------------------
def test_store_appends_valid_session_status_roundtrip(store):
    agg = _agg()
    _grant_lease(store, agg, 1)
    for status, extra in (
        ("busy", {}),
        ("busy", {"liveness": "suspended", "suspend_kind": "question"}),
        ("busy", {"liveness": "active"}),
        ("idle", {"reason": "lease_expired"}),
    ):
        data = {"sessionID": agg, "status": status, **extra}
        result = store.append(_env(
            "session.status", data, seq=None, aggregate_id=agg, appended_at_ms=None
        ))
        assert result["type"] == "session.status", result
    rows = store.list_events(agg)
    assert [r["data"]["status"] for r in rows] == ["busy", "busy", "busy", "idle"], rows
    assert rows[1]["data"]["suspend_kind"] == "question", rows[1]


@pytest.mark.parametrize("payload", [
    {"sessionID": "x"},
    {"sessionID": "x", "status": "paused"},
    {"sessionID": "x", "status": "running"},  # 写者不得发射只读别名
    {"sessionID": "x", "status": "idle", "liveness": "active"},
    {"sessionID": "x", "status": "busy", "liveness": "suspended"},
    {"sessionID": "x", "status": "busy", "liveness": "active", "suspend_kind": "io"},
    {"sessionID": "x", "status": "busy", "suspend_kind": "task"},
    {"sessionID": "x", "status": "busy", "liveness": "weird"},
    {"sessionID": "x", "status": "busy", "suspend_kind": "weird"},
])
def test_store_rejects_invalid_session_status_payload(store, payload):
    agg = _agg()
    _grant_lease(store, agg, 1)
    with pytest.raises(EventStoreError) as ei:
        store.append(_env("session.status", payload, seq=None, aggregate_id=agg))
    assert ei.value.code == "EUREKA_BAD_REQUEST", ei.value.as_dict()
    assert store.list_events(agg) == []


def test_store_terminal_persists_run_opener_seq_and_resumable(store):
    agg = _agg()
    _grant_lease(store, agg, 1)
    stored = store.terminal(
        agg, reason="interrupted", fencing_token=1,
        interrupt_id=None, final_message_id=None, resumable=True, run_opener_seq=3,
    )
    assert stored["data"]["resumable"] is True, stored
    assert stored["data"]["run_opener_seq"] == 3, stored
    row = store.list_events(agg)[0]
    assert row["data"]["resumable"] is True and row["data"]["run_opener_seq"] == 3, row

    # legacy 兼容：interrupted 缺 resumable 仍允许（不臆测 0/1；读模型按 NULL 保真）
    agg2 = _agg()
    _grant_lease(store, agg2, 1)
    legacy = store.terminal(agg2, reason="interrupted", fencing_token=1)
    assert "resumable" not in legacy["data"], legacy


@pytest.mark.parametrize("bad_field", [
    ("run_id", "bad"), ("run_id", True), ("run_id", -1),
    ("run_opener_seq", "bad"), ("run_opener_seq", True), ("run_opener_seq", -1),
    ("terminal_seq", "bad"), ("terminal_seq", True), ("terminal_seq", -1),
])
def test_store_rejects_bad_session_terminal_optional_fields(store, bad_field):
    agg = _agg()
    _grant_lease(store, agg, 1)
    key, value = bad_field
    data = {
        "session_id": agg, "reason": "completed", "terminal_seq": 1,
        "fencing_token": 1, "error_code": None,
    }
    data[key] = value
    envelope = _env("session.terminal", data, seq=None, aggregate_id=agg)
    with pytest.raises(EventStoreError) as ei:
        store.append(envelope)
    assert ei.value.code == "EUREKA_BAD_REQUEST", ei.value.as_dict()
    assert store.list_events(agg) == []


def test_store_terminal_rejects_bad_run_opener_seq_argument(store):
    agg = _agg()
    _grant_lease(store, agg, 1)
    for bad in (-1, True, "3"):
        with pytest.raises(EventStoreError) as ei:
            store.terminal(
                agg, reason="interrupted", fencing_token=1,
                resumable=True, run_opener_seq=bad,
            )
        assert ei.value.code == "EUREKA_BAD_REQUEST", ei.value.as_dict()
    assert store.list_events(agg) == []


# ---------------------------------------------------------------------------
# 2b. run_opener_seq 写通道透传（V1 SOFT-1：LocalEventStorePort + gateway）
# ---------------------------------------------------------------------------
def test_local_port_terminal_forwards_run_opener_seq(store):
    """LocalEventStorePort.terminal 必须把 data.run_opener_seq 透传到 terminal 载荷。"""
    agg = _agg()
    _grant_lease(store, agg, 1)
    port = LocalEventStorePort(store)
    port.terminal(agg, 1, {"reason": "interrupted", "resumable": True,
                           "run_opener_seq": 3})
    row = store.list_events(agg)[0]
    assert row["type"] == "session.terminal", row
    assert row["data"].get("run_opener_seq") == 3, row["data"]
    assert row["data"].get("resumable") is True, row["data"]


def test_http_port_gateway_terminal_forwards_run_opener_seq(store):
    """HttpEventWritePort → WriteGateway._op_terminal 必须透传 data.run_opener_seq。"""
    agg = _agg()
    _grant_lease(store, agg, 1)
    gateway = WriteGateway(store=store, token="tok-k1b", port=0).start()
    try:
        port = HttpEventWritePort(gateway.write_url, "tok-k1b")
        port.terminal(agg, 1, {"reason": "interrupted", "resumable": True,
                               "run_opener_seq": 4})
        row = store.list_events(agg)[0]
        assert row["type"] == "session.terminal", row
        assert row["data"].get("run_opener_seq") == 4, row["data"]
        assert row["data"].get("resumable") is True, row["data"]
    finally:
        gateway.stop()


# ---------------------------------------------------------------------------
# 3. store.rewind 后 rm_session 与 projector 重放对拍
# ---------------------------------------------------------------------------
def _row(projector: ReadModelProjector, sid: str) -> dict:
    return next(
        r for r in projector.snapshot()["rm_session"] if r["session_id"] == sid
    )


def test_rewind_recomputes_run_start_seq_and_terminal_resumable_parity(store):
    agg = _agg()
    port = LocalEventStorePort(store)
    token = port.acquire_lease(agg, "exec-k1b", "shard-1").fencing_token

    def _append(etype: str, data: dict) -> int:
        return int(port.append({
            "event_id": _eid(), "aggregate_id": agg, "seq": None,
            "type": etype, "data": data, "durable": True,
            "causation_id": None, "correlation_id": None,
            "fencing_token": token, "schema_version": 1, "appended_at_ms": None,
        }).seq)

    assert _append("session.created", {"session_id": agg, "agent": "eureka",
                                       "model_provider": "p", "model_id": "m"}) == 0
    assert _append("message.user", {"message_id": "msg_u1", "role": "user",
                                    "text": "one"}) == 1
    t1 = port.terminal(agg, token, {"reason": "interrupted"})  # legacy: 缺 resumable
    assert int(t1.seq) == 2
    u2 = _append("message.user", {"message_id": "msg_u2", "role": "user", "text": "two"})
    assert _append("session.status", {"sessionID": agg, "status": "busy"}) == u2 + 1
    port.terminal(agg, token, {"reason": "completed", "resumable": None, "run_opener_seq": u2})

    projector = ReadModelProjector(store.db_path)
    try:
        projector.catch_up()
        before = _row(projector, agg)
        assert int(before["run_id"]) == 1, before
        assert int(before["run_start_seq"]) == 2, before

        store.rewind(agg, u2)
        rewound = _row(projector, agg)
        assert rewound["state"] == "terminal", rewound
        assert rewound["lifecycle"] == "interrupted", rewound
        assert int(rewound["run_id"]) == 0, rewound
        assert int(rewound["run_start_seq"]) == 0, rewound
        assert rewound["terminal_resumable"] is None, rewound
        assert int(rewound["terminal_locked"]) == 1, rewound

        # 独立对拍：新 projector 只重放剩余事件（seq < u2）应得同四轴与 run_start_seq
        remaining = store.list_events(agg)
        fresh_root = tempfile.mkdtemp(prefix="k1b_rewind_fresh_")
        fresh_path = os.path.join(fresh_root, "rm.db")
        fresh = ReadModelProjector(fresh_path)
        try:
            for event in remaining:
                fresh.apply(event)
            expected = _row(fresh, agg)
        finally:
            fresh.close()
            for suffix in ("", "-wal", "-shm"):
                try:
                    os.remove(fresh_path + suffix)
                except OSError:
                    pass
            shutil.rmtree(fresh_root, ignore_errors=True)
        for field in ("state", "lifecycle", "liveness", "suspend_kind", "run_id",
                      "run_start_seq", "terminal_locked", "terminal_resumable",
                      "terminal_reason"):
            assert rewound[field] == expected[field], (field, rewound, expected)
    finally:
        projector.close()
