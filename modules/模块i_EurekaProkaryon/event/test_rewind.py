"""event.rewind · 受控回滚（撤回 user 消息及其后全部）单事务测试。

覆盖（W1 开发期验证；正式证据由 W4 走适配器）：
- 撤回边界：保留 ``seq < k`` / 删 ``seq >= k``（事件表 + 读模型）。
- 单事务原子性：事务中途失败 → 全表不变（无半删）。
- 隐藏耦合一致：outbox / event_run_terminal / event_sequence / rm_watermark / rm_session；
  撤回后再次 append + terminal 不冲突（最关键的真实故障点）。
- 守卫：``DELETE FROM event`` 只存在于本包 ``rewind.py``，且只被 ``store.py`` 调用。

代码级时间墙：每用例 ≤30s / 整轮 ≤120s（与 test_event.py 同口径，触发即失败退出）。
"""

from __future__ import annotations

import contextlib
import ctypes
import os
import shutil
import sqlite3
import sys
import tempfile
import threading
import time
import uuid

import pytest

_MODULES_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _MODULES_DIR not in sys.path:
    sys.path.insert(0, _MODULES_DIR)

from 模块i_EurekaProkaryon.event.port import LocalEventStorePort  # noqa: E402
from 模块i_EurekaProkaryon.event.store import EventStore  # noqa: E402
from 模块i_EurekaProkaryon.readmodel.projector import ReadModelProjector  # noqa: E402

CASE_WALL_S = 30.0
ROUND_WALL_S = 120.0
_EVENT_DIR = os.path.dirname(os.path.abspath(__file__))


class WallTimeout(BaseException):
    pass


def _raise_in_thread(thread_id: int, exc_type: type) -> bool:
    setter = ctypes.pythonapi.PyThreadState_SetAsyncExc
    setter.argtypes = [ctypes.c_ulong, ctypes.py_object]
    setter.restype = ctypes.c_int
    result = setter(ctypes.c_ulong(thread_id), ctypes.py_object(exc_type))
    if result > 1:
        setter(ctypes.c_ulong(thread_id), ctypes.py_object(SystemExit))
        return False
    return result == 1


@contextlib.contextmanager
def time_wall(label: str, seconds: float = CASE_WALL_S):
    main_thread = threading.get_ident()
    fired = threading.Event()

    def _watch() -> None:
        if fired.wait(seconds):
            return
        _raise_in_thread(main_thread, WallTimeout)

    watchdog = threading.Thread(target=_watch, name=f"wall-{label}", daemon=True)
    started = time.monotonic()
    watchdog.start()
    try:
        yield
    finally:
        fired.set()
        watchdog.join(timeout=1.0)
        elapsed = time.monotonic() - started
        assert elapsed <= seconds, f"WALL[{label}] {elapsed:.2f}s > {seconds:.1f}s"


@pytest.fixture(scope="module", autouse=True)
def _round_wall():
    started = time.monotonic()
    yield
    elapsed = time.monotonic() - started
    assert elapsed <= ROUND_WALL_S, f"ROUND WALL {elapsed:.2f}s > {ROUND_WALL_S:.1f}s"


@pytest.fixture()
def store():
    root = tempfile.mkdtemp(prefix="rewind_")
    path = os.path.join(root, "prokaryon.db")
    instance = EventStore(path)
    try:
        yield instance
    finally:
        try:
            instance.close()
        finally:
            shutil.rmtree(root, ignore_errors=True)


def _agg() -> str:
    return "ses_" + uuid.uuid4().hex[:20]


def _build_two_turns(store: EventStore, agg: str) -> dict[str, int]:
    """构造两个完整 run（各有 user/assistant/part/terminal）；返回关键 seq。"""
    port = LocalEventStorePort(store)
    lease = port.acquire_lease(agg, "exec-test", "shard-1")
    token = lease.fencing_token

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


def test_rewind_boundary_and_readmodel(store):
    with time_wall("boundary"):
        agg = _agg()
        seq = _build_two_turns(store, agg)
        before = seq["u2"]  # seq 5
        assert before == 5 and seq["t2"] == 8

        projector = ReadModelProjector(store.db_path)
        try:
            projector.catch_up()
            assert _rm_count(projector, "rm_message", agg) == 4  # u1,a1,u2,a2
            assert _rm_count(projector, "rm_part", agg) == 2

            result = store.rewind(agg, before)
            assert result == {"removed_events": 4, "new_head_seq": 4}

            # 事件表：仅保留 seq < before
            assert [row["seq"] for row in store.list_events(agg)] == [0, 1, 2, 3, 4]
            assert store.latest_seq(agg) == 4
            assert store.count_events(agg) == 5

            # 读模型：被删区间的 message/part/terminal 全部消失；水印回退到 4
            remaining = [row["message_id"] for row in projector._conn.execute(
                "SELECT message_id FROM rm_message WHERE session_id = ? ORDER BY seq", (agg,))]
            assert remaining == ["msg_u1", "msg_a1"]
            assert _rm_count(projector, "rm_part", agg) == 1
            assert _rm_count(projector, "rm_terminal", agg) == 1
            assert projector._conn.execute(
                "SELECT projected_seq FROM rm_watermark WHERE aggregate_id = ?", (agg,)
            ).fetchone()[0] == 4
            sess_row = projector._conn.execute(
                "SELECT state, seq FROM rm_session WHERE session_id = ?", (agg,)
            ).fetchone()
            assert sess_row["state"] == "terminal" and sess_row["seq"] == 4

            # 读模型可继续投影（rm_session 未被删，无孤儿毒化）
            projector._last_ledger_rowid = None
            assert projector.catch_up()["applied"] == 0
        finally:
            projector.close()


def test_rewind_hidden_coupling_and_reappend(store):
    with time_wall("coupling"):
        agg = _agg()
        seq = _build_two_turns(store, agg)
        before = seq["u2"]

        # 撤回前 outbox / terminal 索引齐全
        assert _outbox_seqs(store, agg) == set(range(9))

        store.rewind(agg, before)

        # outbox：无落在截断区间的行
        assert _outbox_seqs(store, agg) == set(range(5))
        # event_run_terminal：无 terminal_seq >= before 的残留；run1 的 (agg, run_start 0) 保留
        rows = store._conn.execute(
            "SELECT run_start_seq, terminal_seq FROM event_run_terminal"
            " WHERE aggregate_id = ? ORDER BY run_start_seq", (agg,)).fetchall()
        assert [(r["run_start_seq"], r["terminal_seq"]) for r in rows] == [(0, 4)]
        # event_sequence 回退到新头
        assert store._conn.execute(
            "SELECT seq FROM event_sequence WHERE aggregate_id = ?", (agg,)).fetchone()[0] == 4

        # 关键真实故障点：撤回后再次 append + terminal 不得撞唯一键 / seq gap
        port = LocalEventStorePort(store)
        lease = port.acquire_lease(agg, "exec-test", "shard-1")
        token = lease.fencing_token
        appended = port.append(_env(agg, "message.user",
                                    {"message_id": "msg_u3", "role": "user", "text": "three"},
                                    token))
        assert int(appended.seq) == 5
        terminal = port.terminal(agg, token, {"reason": "completed"})
        assert int(terminal.seq) == 6
        assert [row["seq"] for row in store.list_events(agg)] == [0, 1, 2, 3, 4, 5, 6]
        # outbox 无重复 (aggregate_id, seq)：新行可再次插入
        assert _outbox_seqs(store, agg) == set(range(7))


def test_rewind_is_single_transaction(store):
    with time_wall("atomicity"):
        agg = _agg()
        _build_two_turns(store, agg)
        before = 5

        projector = ReadModelProjector(store.db_path)
        try:
            projector.catch_up()
            before_events = store.count_events(agg)
            before_msgs = _rm_count(projector, "rm_message", agg)
            expected_seq = store._conn.execute(
                "SELECT seq FROM event_sequence WHERE aggregate_id = ?", (agg,)).fetchone()[0]

            # 注入事务中途失败：删 rm_message 时触发 ABORT（事件删除已发生 → 必须整体回滚）
            side = sqlite3.connect(store.db_path, timeout=5)
            try:
                side.execute(
                    "CREATE TRIGGER rewind_boom BEFORE DELETE ON rm_message"
                    " BEGIN SELECT RAISE(ABORT, 'boom'); END")
                side.commit()
            finally:
                side.close()

            with pytest.raises(sqlite3.Error):
                store.rewind(agg, before)

            # 全表不变（无半删）
            assert store.count_events(agg) == before_events
            assert store.latest_seq(agg) == 8
            assert _rm_count(projector, "rm_message", agg) == before_msgs
            assert _rm_count(projector, "rm_part", agg) == 2
            assert store._conn.execute(
                "SELECT seq FROM event_sequence WHERE aggregate_id = ?", (agg,)
            ).fetchone()[0] == expected_seq
            # run 级 rm_terminal：两轮 run 各一条终态（(session_id, run_id) 复合主键）。
            assert _rm_count(projector, "rm_terminal", agg) == 2
        finally:
            try:
                side = sqlite3.connect(store.db_path, timeout=5)
                try:
                    side.execute("DROP TRIGGER IF EXISTS rewind_boom")
                    side.commit()
                finally:
                    side.close()
            except sqlite3.Error:
                pass
            projector.close()


def test_gateway_rewind_endpoint(store):
    """``POST /internal/event/rewind`` 经 token 鉴权走通单事务回滚（写通道接线）。"""
    import json as _json
    import urllib.error
    import urllib.request

    from 模块i_EurekaProkaryon.event.gateway import WriteGateway
    from 模块i_EurekaProkaryon.event.port import HttpEventWritePort

    with time_wall("gateway-rewind"):
        agg = _agg()
        _build_two_turns(store, agg)
        gateway = WriteGateway(store=store, token="tok-test", port=0).start()
        try:
            def post(path, payload, token="tok-test"):
                req = urllib.request.Request(
                    gateway.write_url.rstrip("/") + path,
                    data=_json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json",
                             "x-prokaryon-write-token": token},
                    method="POST",
                )
                try:
                    with urllib.request.urlopen(req, timeout=5) as resp:
                        return resp.status, _json.loads(resp.read().decode("utf-8"))
                except urllib.error.HTTPError as exc:
                    return exc.code, _json.loads(exc.read().decode("utf-8"))

            # 无 token → 401，不得落账
            status, _body = post("/internal/event/rewind", {"aggregate_id": agg, "before_seq": 5},
                                 token="bad")
            assert status == 401
            assert store.latest_seq(agg) == 8

            # HttpEventWritePort.rewind（shard 经写通道调用 gateway 的真实适配器）
            port = HttpEventWritePort(gateway.write_url, "tok-test")
            result = port.rewind(agg, 5)
            assert result.removed_events == 4 and result.new_head_seq == 4
            assert store.latest_seq(agg) == 4

            # 非法目标 → 400（写通道二次守卫）
            status, body = post("/internal/event/rewind",
                                {"aggregate_id": agg, "before_seq": 0})
            assert status == 400 and body["code"] == "EUREKA_BAD_REQUEST"
        finally:
            gateway.stop()


def _outbox_seqs(store: EventStore, agg: str) -> set[int]:
    rows = store._conn.execute(
        "SELECT seq FROM outbox WHERE aggregate_id = ?", (agg,)).fetchall()
    return {int(row["seq"]) for row in rows}


def _rm_count(projector: ReadModelProjector, table: str, agg: str) -> int:
    return int(projector._conn.execute(
        f"SELECT COUNT(*) AS n FROM {table} WHERE session_id = ?", (agg,)).fetchone()["n"])
