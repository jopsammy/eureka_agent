"""叶A 续 · rewind 四轴重算红先证（回滚后 rm_session 六轴须与 state/reducer 一致）。

两跑制：改前 RED（rewind 只改 state，lifecycle/run_id/terminal_locked 留旧值）→ 改后 GREEN。
"""

from __future__ import annotations

import os
import sys
import tempfile
import uuid

import pytest

_MODULES_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _MODULES_DIR not in sys.path:
    sys.path.insert(0, _MODULES_DIR)

from 模块i_EurekaProkaryon.event.port import LocalEventStorePort  # noqa: E402
from 模块i_EurekaProkaryon.event.rewind import _recompute_rm_session  # noqa: E402
from 模块i_EurekaProkaryon.event.store import EventStore  # noqa: E402
from 模块i_EurekaProkaryon.readmodel.projector import ReadModelProjector  # noqa: E402


def _agg() -> str:
    return "ses_" + uuid.uuid4().hex[:20]


def _env(agg: str, etype: str, data: dict, token: int) -> dict:
    return {
        "event_id": "evt_" + uuid.uuid4().hex[:20],
        "aggregate_id": agg,
        "seq": None,
        "type": etype,
        "data": data,
        "durable": True,
        "causation_id": None,
        "correlation_id": None,
        "fencing_token": token,
        "schema_version": 1,
        "appended_at_ms": None,
    }


def _build_two_turns(store: EventStore, agg: str) -> dict[str, int]:
    port = LocalEventStorePort(store)
    token = port.acquire_lease(agg, "exec-test", "shard-1").fencing_token

    def _append(etype: str, data: dict) -> int:
        return int(port.append(_env(agg, etype, data, token)).seq)

    seq = {}
    seq["created"] = _append("session.created", {"agent": "eureka"})
    seq["u1"] = _append("message.user", {"message_id": "msg_u1", "role": "user", "text": "one"})
    seq["a1"] = _append("message.assistant", {"message_id": "msg_a1", "role": "assistant"})
    seq["p1"] = _append("part.text", {"message_id": "msg_a1", "part_id": "prt_a1",
                                      "type": "text", "data": {"text": "reply-1"}})
    seq["t1"] = int(port.terminal(agg, token, {"reason": "completed"}).seq)
    seq["u2"] = _append("message.user", {"message_id": "msg_u2", "role": "user", "text": "two"})
    seq["a2"] = _append("message.assistant", {"message_id": "msg_a2", "role": "assistant"})
    seq["p2"] = _append("part.text", {"message_id": "msg_a2", "part_id": "prt_a2",
                                      "type": "text", "data": {"text": "reply-2"}})
    seq["t2"] = int(port.terminal(agg, token, {"reason": "completed"}).seq)
    return seq


def _row(projector: ReadModelProjector, agg: str) -> dict:
    return dict(projector._conn.execute(
        "SELECT * FROM rm_session WHERE session_id = ?", (agg,)).fetchone())


@pytest.fixture()
def store():
    root = tempfile.mkdtemp(prefix="leafA_rewind_axes_")
    instance = EventStore(os.path.join(root, "prokaryon.db"))
    try:
        yield instance
    finally:
        instance.close()
        import shutil
        shutil.rmtree(root, ignore_errors=True)


def test_rewind_recompute_axes_consistent_with_state(store):
    """回滚到 run0 终态后，lifecycle/locked/run_id/resumable 须与 state=terminal 一致。"""
    agg = _agg()
    seq = _build_two_turns(store, agg)
    before = seq["u2"]  # 保留 run0 终态（seq4），截断 run1 区段
    projector = ReadModelProjector(store.db_path)
    try:
        projector.catch_up()
        store.rewind(agg, before)
        row = _row(projector, agg)
        assert row["state"] == "terminal", row
        assert row["lifecycle"] == "completed", row
        assert int(row["terminal_locked"]) == 1, row
        assert row["terminal_reason"] == "completed", row
        assert row["terminal_resumable"] is None, row
        assert row["liveness"] is None and row["suspend_kind"] is None, row
        assert int(row["run_id"]) == 0, row
    finally:
        projector.close()


def test_rewind_recompute_is_idempotent(store):
    """同一保留事件集重复重算 → 六轴逐字段恒定（不漂移）。"""
    agg = _agg()
    seq = _build_two_turns(store, agg)
    before = seq["u2"]
    projector = ReadModelProjector(store.db_path)
    try:
        projector.catch_up()
        store.rewind(agg, before)
        snap1 = _row(projector, agg)
        _recompute_rm_session(store._conn, agg)
        snap2 = _row(projector, agg)
        assert snap1 == snap2, (snap1, snap2)
    finally:
        projector.close()
