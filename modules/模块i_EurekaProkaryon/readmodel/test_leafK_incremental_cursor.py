"""Leaf K · 读面全局追加游标 RED→GREEN 判据（2026-12-15 事故修复）。

缺陷：旧 ``iter_unprojected`` 以 ``event LEFT JOIN rm_watermark`` 过滤，
``EXPLAIN`` = 全索引扫描 ``event_aggregate_seq_uidx``；streaming 追加使
``MAX(rowid)`` 恒变，每个读请求都触发 O(全历史) 扫描（715k 事件 ~1.7s）。

修复判据（本文件）：
1. 200k+ 事件库：新 projector（重启，内存短路为空）steady-state catch_up 不再全扫
   （sqlite ``set_progress_handler`` VM 步数远低于全扫阈值）；
2. 同一 projector 追加 1 条新事件后 catch_up 只读新增行（O(新增)）；
3. 游标持久化在 ``rm_projection_cursor``，重启后继续增量；
4. 崩溃中途异常 → 水位与游标同事务回滚，重跑不丢不重；
5. 无 ``rm_watermark`` 的 event-only 源保持全量语义。
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import threading
import time
import types

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_REPO_ROOT = os.path.dirname(_MODULE_DIR)
for _path in (_REPO_ROOT, os.path.dirname(_REPO_ROOT)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from modules.模块i_EurekaProkaryon.event.store import EventStore  # noqa: E402
from modules.模块i_EurekaProkaryon.readmodel.projector import (  # noqa: E402
    LedgerReadConnection,
    ReadModelProjector,
)

BASE_MS = 1_700_000_000_000
CASE_WALL_S = 30.0
BIG_TOTAL = 200_000
AGG_BIG = "ses_" + "a" * 20


@pytest.fixture(autouse=True)
def _code_wall():
    timer = threading.Timer(CASE_WALL_S, lambda: os._exit(97))
    timer.daemon = True
    timer.start()
    try:
        yield
    finally:
        timer.cancel()


def _new_db(tmp_path, name: str = "truth.db") -> str:
    path = str(tmp_path / name)
    store = EventStore(path)
    store.close()
    return path


def _insert_rows(conn: sqlite3.Connection, rows) -> None:
    conn.executemany(
        "INSERT INTO event (event_id, aggregate_id, seq, type, data, durable,"
        " causation_id, correlation_id, fencing_token, schema_version, appended_at_ms)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        rows,
    )


def _seed_big(db_path: str, total: int = BIG_TOTAL, agg: str = AGG_BIG) -> int:
    conn = sqlite3.connect(db_path)
    try:
        rows = []
        created = json.dumps(
            {"session_id": agg, "agent": "eureka", "created_at_ms": BASE_MS},
            separators=(",", ":"),
        )
        rows.append((f"evt_{agg}_0", agg, 0, "session.created", created, 1,
                     None, None, 1, 1, BASE_MS))
        rows.extend(
            (f"evt_{agg}_{seq}", agg, seq, "tool.requested", "{}", 1,
             None, None, 1, 1, BASE_MS + seq)
            for seq in range(1, total)
        )
        _insert_rows(conn, rows)
        conn.commit()
        return int(conn.execute("SELECT MAX(rowid) FROM event").fetchone()[0])
    finally:
        conn.close()


def _append_one(db_path: str, agg: str, seq: int) -> int:
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "INSERT INTO event (event_id, aggregate_id, seq, type, data, durable,"
            " causation_id, correlation_id, fencing_token, schema_version, appended_at_ms)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (f"evt_{agg}_{seq}", agg, seq, "tool.requested", "{}", 1,
             None, None, 1, 1, BASE_MS + seq),
        )
        conn.commit()
        return int(conn.execute("SELECT MAX(rowid) FROM event").fetchone()[0])
    finally:
        conn.close()


def _cursor_row(projector: ReadModelProjector):
    row = projector.connection.execute(
        "SELECT last_rowid FROM rm_projection_cursor WHERE id = 1"
    ).fetchone()
    return None if row is None else int(row[0])


def _vm_step_counter(conn: sqlite3.Connection, every: int = 100):
    state = {"calls": 0}

    def _handler():
        state["calls"] += 1
        return 0

    conn.set_progress_handler(_handler, every)
    return state


def _make(db_path: str) -> ReadModelProjector:
    return ReadModelProjector(
        db_path, rebuild_log_path=os.path.join(os.path.dirname(db_path), "rebuild.jsonl")
    )


# ---------------------------------------------------------------------------
# 1) 200k 事件：重启后 steady-state catch_up 不再全扫 + 游标持久化
# ---------------------------------------------------------------------------


def test_leafk_steady_state_restart_catch_up_is_not_full_scan(tmp_path):
    db = _new_db(tmp_path)
    max_rowid = _seed_big(db)
    p1 = _make(db)
    try:
        first = p1.catch_up()
        assert first["applied"] == BIG_TOTAL, first
        assert _cursor_row(p1) == max_rowid, "catch_up 必须持久化全局 rowid 游标"
    finally:
        p1.close()

    p2 = _make(db)  # 模拟进程重启：内存短路为空
    try:
        conn = p2.source._conn  # noqa: SLF001 - 只读源连接，仅用于 VM 步数取证
        counter = _vm_step_counter(conn)
        t0 = time.perf_counter()
        result = p2.catch_up()
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        conn.set_progress_handler(None, 0)
        assert result == {"applied": 0, "skipped_out_of_order": 0}, result
        assert counter["calls"] < 2000, (
            f"steady-state catch_up 疑似全索引扫描：progress-handler calls={counter['calls']} "
            f"(every=100 VM ops), elapsed={elapsed_ms:.1f}ms"
        )
        assert elapsed_ms < 200.0, elapsed_ms
    finally:
        p2.close()


# ---------------------------------------------------------------------------
# 2) 200k 事件：追加 1 条 → catch_up 只读新增行（O(新增)）
# ---------------------------------------------------------------------------


def test_leafk_incremental_one_event_not_full_scan(tmp_path):
    db = _new_db(tmp_path)
    _seed_big(db)
    p = _make(db)
    try:
        assert p.catch_up()["applied"] == BIG_TOTAL
        new_max = _append_one(db, AGG_BIG, BIG_TOTAL)
        conn = p.source._conn  # noqa: SLF001
        counter = _vm_step_counter(conn)
        t0 = time.perf_counter()
        result = p.catch_up()
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        conn.set_progress_handler(None, 0)
        assert result == {"applied": 1, "skipped_out_of_order": 0}, result
        assert _cursor_row(p) == new_max
        assert counter["calls"] < 2000, (
            f"追加 1 条事件仍全扫：progress-handler calls={counter['calls']}, "
            f"elapsed={elapsed_ms:.1f}ms"
        )
        assert elapsed_ms < 200.0, elapsed_ms
    finally:
        p.close()


# ---------------------------------------------------------------------------
# 3) 游标持久化 + 重启继续增量 + 新事件只投影一次
# ---------------------------------------------------------------------------


def test_leafk_cursor_persists_and_restart_continues_incrementally(tmp_path):
    db = _new_db(tmp_path)
    _seed_big(db, total=120, agg="ses_" + "b" * 20)
    agg = "ses_" + "b" * 20
    p1 = _make(db)
    try:
        assert p1.catch_up()["applied"] == 120
        c1 = _cursor_row(p1)
        assert c1 == 120
        new_max = _append_one(db, agg, 120)
        assert p1.catch_up() == {"applied": 1, "skipped_out_of_order": 0}
        assert _cursor_row(p1) == new_max
    finally:
        p1.close()

    p2 = _make(db)
    try:
        assert p2.catch_up() == {"applied": 0, "skipped_out_of_order": 0}
        assert _cursor_row(p2) == 121
        new_max = _append_one(db, agg, 121)
        assert p2.catch_up() == {"applied": 1, "skipped_out_of_order": 0}
        assert _cursor_row(p2) == new_max
        # 再打一次幂等：不重放已投影事件
        assert p2.catch_up() == {"applied": 0, "skipped_out_of_order": 0}
        assert p2.snapshot()["rm_watermark"] == [{"aggregate_id": agg, "projected_seq": 121}]
    finally:
        p2.close()


# ---------------------------------------------------------------------------
# 4) 崩溃安全：异常中途 → 水位与游标同事务回滚
# ---------------------------------------------------------------------------


def test_leafk_crash_rolls_back_watermark_and_cursor(tmp_path):
    db = _new_db(tmp_path)
    agg = "ses_" + "c" * 20
    conn = sqlite3.connect(db)
    try:
        rows = []
        for seq in range(20):
            if seq == 0:
                rows.append((f"evt_{agg}_{seq}", agg, seq, "session.created",
                             json.dumps({"session_id": agg, "agent": "eureka",
                                         "created_at_ms": BASE_MS}),
                             1, None, None, 1, 1, BASE_MS))
            else:
                rows.append((f"evt_{agg}_{seq}", agg, seq, "tool.requested", "{}",
                             1, None, None, 1, 1, BASE_MS + seq))
        _insert_rows(conn, rows)
        conn.commit()
    finally:
        conn.close()

    p = _make(db)
    try:
        original = p._apply_locked
        seen = {"n": 0}

        def boom(self, event):
            seen["n"] += 1
            if seen["n"] == 10:
                raise RuntimeError("simulated crash mid-batch")
            return original(event)

        p._apply_locked = types.MethodType(boom, p)
        with pytest.raises(RuntimeError):
            p.catch_up()
        assert _cursor_row(p) == 0, "异常后游标必须随事务回滚"
        assert p.snapshot()["rm_watermark"] == []

        p._apply_locked = original
        result = p.catch_up()
        assert result == {"applied": 20, "skipped_out_of_order": 0}, result
        assert _cursor_row(p) == 20
        assert p.snapshot()["rm_watermark"] == [{"aggregate_id": agg, "projected_seq": 19}]
    finally:
        p.close()


# ---------------------------------------------------------------------------
# 4b) 老库迁移：无 rm_projection_cursor 表 + 已有 rm_watermark + 少量未投影尾事件
# ---------------------------------------------------------------------------


def test_leafk_legacy_db_migration_uses_watermark_scan_once_and_advances_cursor(tmp_path):
    db = _new_db(tmp_path)
    agg = "ses_" + "f" * 20
    conn = sqlite3.connect(db)
    try:
        rows = [(f"evt_{agg}_0", agg, 0, "session.created",
                 json.dumps({"session_id": agg, "agent": "eureka",
                             "created_at_ms": BASE_MS}),
                 1, None, None, 1, 1, BASE_MS)]
        rows.extend(
            (f"evt_{agg}_{seq}", agg, seq, "tool.requested", "{}", 1,
             None, None, 1, 1, BASE_MS + seq)
            for seq in range(1, 50)
        )
        _insert_rows(conn, rows)
        conn.commit()
    finally:
        conn.close()

    p1 = _make(db)
    try:
        assert p1.catch_up()["applied"] == 50
        # 模拟老库：没有游标表（旧构建从未创建）。
        p1.connection.execute("DROP TABLE rm_projection_cursor")
        p1.connection.commit()
    finally:
        p1.close()

    conn = sqlite3.connect(db)
    try:
        _insert_rows(conn, [
            (f"evt_{agg}_{seq}", agg, seq, "tool.requested", "{}", 1,
             None, None, 1, 1, BASE_MS + seq)
            for seq in range(50, 55)
        ])
        conn.commit()
    finally:
        conn.close()

    p2 = _make(db)
    try:
        # init 重建游标表为 0；首次 catch_up 走一次旧水位扫描只投影 5 条尾事件。
        assert _cursor_row(p2) == 0
        result = p2.catch_up()
        assert result == {"applied": 5, "skipped_out_of_order": 0}, result
        assert _cursor_row(p2) == 55
        assert p2.catch_up() == {"applied": 0, "skipped_out_of_order": 0}
    finally:
        p2.close()


# ---------------------------------------------------------------------------
# 5) event-only 源（无 rm_watermark）保持全量语义
# ---------------------------------------------------------------------------


def _rm_message_ids(projector: ReadModelProjector, agg: str):
    return [
        row["message_id"]
        for row in projector.connection.execute(
            "SELECT message_id FROM rm_message WHERE session_id = ? ORDER BY seq ASC",
            (agg,),
        ).fetchall()
    ]


def _max_event_rowid(store: EventStore) -> int:
    return int(store._conn.execute("SELECT MAX(rowid) AS mx FROM event").fetchone()["mx"] or 0)


def _event_message_ids(store: EventStore, agg: str):
    rows = store._conn.execute(
        "SELECT data FROM event WHERE aggregate_id = ? AND type IN ('message.user','message.assistant')"
        " ORDER BY seq ASC",
        (agg,),
    ).fetchall()
    return [json.loads(row["data"]).get("message_id") for row in rows]


def _rewind_env(agg: str, etype: str, data: dict, token: int) -> dict:
    import uuid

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


def _append_via_port(port, agg: str, token: int, etype: str, data: dict) -> int:
    return int(port.append(_rewind_env(agg, etype, data, token)).seq)


def _append_via_port_with_id(port, agg: str, token: int, etype: str, data: dict,
                             event_id: str | None = None) -> int:
    env = _rewind_env(agg, etype, data, token)
    if event_id is not None:
        env["event_id"] = event_id
    return int(port.append(env).seq)


def _event_id_at_rowid(db_path: str, rowid: int):
    conn = sqlite3.connect(db_path)
    try:
        row = conn.execute(
            "SELECT event_id FROM event WHERE rowid = ?", (int(rowid),)
        ).fetchone()
        return None if row is None else str(row[0])
    finally:
        conn.close()


def _build_two_turns(store: EventStore, agg: str):
    from modules.模块i_EurekaProkaryon.event.port import LocalEventStorePort

    port = LocalEventStorePort(store)
    lease = port.acquire_lease(agg, "exec-test", "shard-1")
    token = lease.fencing_token
    seq = {}
    seq["created"] = _append_via_port(
        port, agg, token, "session.created", {"agent": "eureka"})
    seq["u1"] = _append_via_port(
        port, agg, token, "message.user",
        {"message_id": "msg_u1", "role": "user", "text": "one"})
    seq["a1"] = _append_via_port(
        port, agg, token, "message.assistant",
        {"message_id": "msg_a1", "role": "assistant"})
    seq["p1"] = _append_via_port(
        port, agg, token, "part.text",
        {"message_id": "msg_a1", "part_id": "prt_a1", "type": "text",
         "data": {"text": "reply-1"}})
    seq["t1"] = int(port.terminal(agg, token, {"reason": "completed"}).seq)
    seq["u2"] = _append_via_port(
        port, agg, token, "message.user",
        {"message_id": "msg_u2", "role": "user", "text": "two"})
    seq["a2"] = _append_via_port(
        port, agg, token, "message.assistant",
        {"message_id": "msg_a2", "role": "assistant"})
    seq["p2"] = _append_via_port(
        port, agg, token, "part.text",
        {"message_id": "msg_a2", "part_id": "prt_a2", "type": "text",
         "data": {"text": "reply-2"}})
    seq["t2"] = int(port.terminal(agg, token, {"reason": "completed"}).seq)
    return seq


class _PrefixEventPort:
    """冷面 duck-typed 只读端口：只暴露热库前 N 条事件（模拟冷面滞后）。"""

    def __init__(self, db_path: str, limit: int):
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        try:
            rows = conn.execute(
                "SELECT * FROM event ORDER BY rowid ASC LIMIT ?", (int(limit),)
            ).fetchall()
        finally:
            conn.close()
        self._events = []
        for row in rows:
            payload = {key: row[key] for key in row.keys()}
            payload["data"] = json.loads(payload["data"])
            payload["durable"] = bool(payload["durable"])
            self._events.append(payload)

    def iter_events(self):
        return iter([dict(event) for event in self._events])

    def max_seq(self, aggregate_id: str) -> int:
        seqs = [
            int(event["seq"]) for event in self._events
            if event["aggregate_id"] == aggregate_id
        ]
        return max(seqs) if seqs else -1


def test_leafk_rewind_then_append_past_stale_cursor_projects_all(tmp_path):
    """V1 GAP-K1：rewind 删尾后新事件复用 rowid 且 MAX > 旧游标，仍必须全部投影。"""
    from modules.模块i_EurekaProkaryon.event.port import LocalEventStorePort

    db = _new_db(tmp_path)
    store = EventStore(db)
    try:
        agg = "ses_" + "1" * 20
        seq = _build_two_turns(store, agg)
        assert seq["u2"] == 5 and seq["t2"] == 8

        p = _make(db)
        try:
            assert p.catch_up() == {"applied": 9, "skipped_out_of_order": 0}
            assert _cursor_row(p) == 9
            assert _rm_message_ids(p, agg) == ["msg_u1", "msg_a1", "msg_u2", "msg_a2"]

            result = store.rewind(agg, seq["u2"])
            assert result == {"removed_events": 4, "new_head_seq": 4}
            assert _cursor_row(p) == 0, "rewind 同事务归零投影游标（防相同锚点精确重放短路）"
            assert _rm_message_ids(p, agg) == ["msg_u1", "msg_a1"]

            port = LocalEventStorePort(store)
            lease = port.acquire_lease(agg, "exec-test", "shard-1")
            token = lease.fencing_token
            for index, (etype, payload) in enumerate(
                [
                    ("message.user",
                     {"message_id": "msg_u3", "role": "user", "text": "three"}),
                    ("message.assistant",
                     {"message_id": "msg_a3", "role": "assistant"}),
                    ("part.text",
                     {"message_id": "msg_a3", "part_id": "prt_a3", "type": "text",
                      "data": {"text": "reply-3"}}),
                    ("message.user",
                     {"message_id": "msg_u4", "role": "user", "text": "four"}),
                    ("message.assistant",
                     {"message_id": "msg_a4", "role": "assistant"}),
                    ("part.text",
                     {"message_id": "msg_a4", "part_id": "prt_a4", "type": "text",
                      "data": {"text": "reply-4"}}),
                ]
            ):
                _append_via_port(port, agg, token, etype, payload)

            new_max = _max_event_rowid(store)
            assert new_max == 11 and new_max > 9, "新事件 rowid 复用后超过旧游标"

            caught = p.catch_up()
            assert caught == {"applied": 6, "skipped_out_of_order": 0}, caught
            assert _cursor_row(p) == new_max
            assert _rm_message_ids(p, agg) == [
                "msg_u1", "msg_a1", "msg_u3", "msg_a3", "msg_u4", "msg_a4"
            ]
            parts = p.connection.execute(
                "SELECT part_id FROM rm_part WHERE session_id = ? ORDER BY seq ASC", (agg,)
            ).fetchall()
            assert [row["part_id"] for row in parts] == ["prt_a1", "prt_a3", "prt_a4"]
            assert p.catch_up() == {"applied": 0, "skipped_out_of_order": 0}
        finally:
            p.close()
    finally:
        store.close()


def test_leafk_rewind_append_cycles_repeatedly_recover(tmp_path):
    """V1 GAP-K1：多次 rewind/append 循环，每次游标都必须自检回退并补齐所有消息。"""
    from modules.模块i_EurekaProkaryon.event.port import LocalEventStorePort

    db = _new_db(tmp_path)
    store = EventStore(db)
    try:
        agg = "ses_" + "2" * 20
        seq = _build_two_turns(store, agg)
        p = _make(db)
        try:
            assert p.catch_up() == {"applied": 9, "skipped_out_of_order": 0}
            target = seq["u2"]
            for cycle in range(3):
                old_cursor = _cursor_row(p)
                rewound = store.rewind(agg, target)
                assert rewound["new_head_seq"] == target - 1
                port = LocalEventStorePort(store)
                lease = port.acquire_lease(agg, "exec-test", "shard-1")
                token = lease.fencing_token
                max_after = _max_event_rowid(store)
                need = max(2, old_cursor - max_after + 2)
                last_user_seq = None
                for j in range(need):
                    mid = f"msg_c{cycle}_{j}"
                    if j % 2 == 0:
                        s = _append_via_port(
                            port, agg, token, "message.user",
                            {"message_id": mid, "role": "user", "text": mid})
                        last_user_seq = s
                    else:
                        _append_via_port(
                            port, agg, token, "message.assistant",
                            {"message_id": mid, "role": "assistant", "text": mid})
                new_max = _max_event_rowid(store)
                assert new_max > old_cursor, (cycle, new_max, old_cursor)
                caught = p.catch_up()
                assert caught == {"applied": need, "skipped_out_of_order": 0}, (
                    cycle, caught, need)
                assert _cursor_row(p) == new_max
                assert _rm_message_ids(p, agg) == _event_message_ids(store, agg), cycle
                assert last_user_seq is not None
                target = last_user_seq
            assert p.catch_up() == {"applied": 0, "skipped_out_of_order": 0}
        finally:
            p.close()
    finally:
        store.close()


def test_leafk_r2a_reused_cursor_rowid_same_event_id_different_content_not_skipped(tmp_path):
    """V1 R2-A：rewind 后新事件复用旧游标 rowid 且复用同 event_id（内容不同）不得丢事件。"""
    from modules.模块i_EurekaProkaryon.event.port import LocalEventStorePort

    db = _new_db(tmp_path)
    store = EventStore(db)
    try:
        agg = "ses_" + "5" * 20
        seq = _build_two_turns(store, agg)
        assert seq["u2"] == 5 and seq["t2"] == 8

        p = _make(db)
        try:
            assert p.catch_up() == {"applied": 9, "skipped_out_of_order": 0}
            assert _cursor_row(p) == 9
            old_cursor_event_id = _event_id_at_rowid(db, 9)
            assert old_cursor_event_id, "游标 rowid=9 必须有事件 id 锚点"

            rewound = store.rewind(agg, seq["u2"])
            assert rewound == {"removed_events": 4, "new_head_seq": 4}
            assert _cursor_row(p) == 0

            port = LocalEventStorePort(store)
            lease = port.acquire_lease(agg, "exec-test", "shard-1")
            token = lease.fencing_token
            payloads = [
                ("message.user",
                 {"message_id": "msg_u3", "role": "user", "text": "three"}),
                ("message.assistant",
                 {"message_id": "msg_a3", "role": "assistant"}),
                ("part.text",
                 {"message_id": "msg_a3", "part_id": "prt_a3", "type": "text",
                  "data": {"text": "reply-3"}}),
                ("message.user",
                 {"message_id": "msg_u4", "role": "user", "text": "four"}),
                ("message.assistant",
                 {"message_id": "msg_a4", "role": "assistant"}),
                ("part.text",
                 {"message_id": "msg_a4", "part_id": "prt_a4", "type": "text",
                  "data": {"text": "reply-4"}}),
            ]
            for index, (etype, payload) in enumerate(payloads):
                # 第 4 条新事件恰好落回旧游标 rowid=9，并显式复用旧 event_id（内容不同）。
                reused_id = old_cursor_event_id if index == 3 else None
                _append_via_port_with_id(port, agg, token, etype, payload, reused_id)

            assert _max_event_rowid(store) == 11
            assert _event_id_at_rowid(db, 9) == old_cursor_event_id
            conn = sqlite3.connect(db)
            try:
                row = conn.execute(
                    "SELECT type FROM event WHERE rowid = 9"
                ).fetchone()
            finally:
                conn.close()
            assert row is not None and row[0] == "message.user", (
                "复用了旧 event_id 的新事件应为不同内容/type")

            caught = p.catch_up()
            assert caught == {"applied": 6, "skipped_out_of_order": 0}, caught
            assert _cursor_row(p) == 11
            assert _rm_message_ids(p, agg) == [
                "msg_u1", "msg_a1", "msg_u3", "msg_a3", "msg_u4", "msg_a4"
            ]
            parts = p.connection.execute(
                "SELECT part_id FROM rm_part WHERE session_id = ? ORDER BY seq ASC", (agg,)
            ).fetchall()
            assert [r["part_id"] for r in parts] == ["prt_a1", "prt_a3", "prt_a4"]
            assert p.catch_up() == {"applied": 0, "skipped_out_of_order": 0}
        finally:
            p.close()
    finally:
        store.close()


def test_leafk_r2a_exact_anchor_replay_after_rewind_not_skipped(tmp_path):
    """V5 R2-A 残余：rewind 后精确重放同 rowid+同 event_id+同 seq+同 type+同 data 不得短路丢事件。"""
    from modules.模块i_EurekaProkaryon.event.port import LocalEventStorePort

    db = _new_db(tmp_path)
    store = EventStore(db)
    try:
        agg = "ses_" + "9" * 20
        port = LocalEventStorePort(store)
        lease = port.acquire_lease(agg, "exec-test", "shard-1")
        token = lease.fencing_token
        _append_via_port(port, agg, token, "session.created", {"agent": "eureka"})
        _append_via_port(port, agg, token, "message.user",
                         {"message_id": "msg_u1", "role": "user", "text": "one"})
        _append_via_port(port, agg, token, "message.assistant",
                         {"message_id": "msg_a1", "role": "assistant"})
        target_seq = _append_via_port(
            port, agg, token, "message.user",
            {"message_id": "msg_u2", "role": "user", "text": "two"})
        _append_via_port(port, agg, token, "message.assistant",
                         {"message_id": "msg_a2", "role": "assistant"})
        assert target_seq == 3

        p = _make(db)
        try:
            assert p.catch_up() == {"applied": 5, "skipped_out_of_order": 0}
            assert _cursor_row(p) == 5
            assert _rm_message_ids(p, agg) == ["msg_u1", "msg_a1", "msg_u2", "msg_a2"]

            conn = sqlite3.connect(db)
            conn.row_factory = sqlite3.Row
            try:
                old_rows = [
                    dict(row)
                    for row in conn.execute(
                        "SELECT event_id, seq, type, data FROM event WHERE rowid IN (4, 5)"
                        " ORDER BY rowid ASC"
                    ).fetchall()
                ]
            finally:
                conn.close()
            assert len(old_rows) == 2

            rewound = store.rewind(agg, target_seq)
            assert rewound == {"removed_events": 2, "new_head_seq": 2}
            assert _cursor_row(p) == 0, "rewind 必须同事务归零投影游标"
            assert _rm_message_ids(p, agg) == ["msg_u1", "msg_a1"]

            for row in old_rows:
                _append_via_port_with_id(
                    port, agg, token, str(row["type"]),
                    json.loads(row["data"]), str(row["event_id"]))

            assert _max_event_rowid(store) == 5
            conn = sqlite3.connect(db)
            conn.row_factory = sqlite3.Row
            try:
                new_anchor = conn.execute(
                    "SELECT event_id, seq, type, data FROM event WHERE rowid = 5"
                ).fetchone()
            finally:
                conn.close()
            assert new_anchor is not None
            assert tuple(new_anchor) == (
                old_rows[1]["event_id"], old_rows[1]["seq"],
                old_rows[1]["type"], old_rows[1]["data"],
            ), "重放事件必须与旧游标锚点四分量完全相同"

            caught = p.catch_up()
            assert caught == {"applied": 2, "skipped_out_of_order": 0}, caught
            assert _cursor_row(p) == 5
            assert _rm_message_ids(p, agg) == ["msg_u1", "msg_a1", "msg_u2", "msg_a2"]
            assert p.catch_up() == {"applied": 0, "skipped_out_of_order": 0}
        finally:
            p.close()
    finally:
        store.close()


def test_leafk_r2a_purge_reused_cursor_rowid_same_event_id_not_skipped(tmp_path):
    """V1 R2-A（purge 路径）：整会话硬删后新事件复用旧游标 rowid+同 event_id 不得漏投影。"""
    from modules.模块i_EurekaProkaryon.event.port import LocalEventStorePort

    db = _new_db(tmp_path)
    store = EventStore(db)
    try:
        port = LocalEventStorePort(store)
        agg_a = "ses_" + "7" * 20
        agg_b = "ses_" + "8" * 20
        lease_a = port.acquire_lease(agg_a, "exec-a", "shard-1")
        token_a = lease_a.fencing_token
        _append_via_port(port, agg_a, token_a, "session.created", {"agent": "eureka"})
        _append_via_port(port, agg_a, token_a, "message.user",
                         {"message_id": "msg_u1", "role": "user", "text": "u1"})
        _append_via_port(port, agg_a, token_a, "message.assistant",
                         {"message_id": "msg_a1", "role": "assistant"})
        lease_b = port.acquire_lease(agg_b, "exec-b", "shard-1")
        token_b = lease_b.fencing_token
        _append_via_port(port, agg_b, token_b, "session.created", {"agent": "eureka"})
        _append_via_port(port, agg_b, token_b, "message.user",
                         {"message_id": "msg_ub1", "role": "user", "text": "b1"})
        _append_via_port(port, agg_b, token_b, "message.assistant",
                         {"message_id": "msg_ab1", "role": "assistant"})
        _append_via_port(port, agg_b, token_b, "message.user",
                         {"message_id": "msg_ub2", "role": "user", "text": "b2"})

        p = _make(db)
        try:
            assert p.catch_up() == {"applied": 7, "skipped_out_of_order": 0}
            assert _cursor_row(p) == 7
            old_cursor_event_id = _event_id_at_rowid(db, 7)
            assert old_cursor_event_id

            removed = store.purge_session(agg_b)
            assert int(removed["removed_events"]) == 4
            assert _cursor_row(p) == 7, "purge 不调整游标（由 projector 锚点自检兜底）"

            new_payloads = [
                ("message.user",
                 {"message_id": "msg_u2", "role": "user", "text": "u2"}),
                ("message.assistant",
                 {"message_id": "msg_a2", "role": "assistant"}),
                ("message.user",
                 {"message_id": "msg_u3", "role": "user", "text": "u3"}),
                ("message.assistant",
                 {"message_id": "msg_a3", "role": "assistant"}),
            ]
            for index, (etype, payload) in enumerate(new_payloads):
                _append_via_port_with_id(
                    port, agg_a, token_a, etype, payload,
                    old_cursor_event_id if index == 3 else None)

            assert _max_event_rowid(store) == 7
            assert _event_id_at_rowid(db, 7) == old_cursor_event_id
            caught = p.catch_up()
            assert caught == {"applied": 4, "skipped_out_of_order": 0}, caught
            assert _rm_message_ids(p, agg_a) == [
                "msg_u1", "msg_a1", "msg_u2", "msg_a2", "msg_u3", "msg_a3"
            ]
            assert p.catch_up() == {"applied": 0, "skipped_out_of_order": 0}
        finally:
            p.close()
    finally:
        store.close()


class _NoAfterRowidWrap:
    """非生产包装 source：无 after_rowid 参数、无 legacy、不暴露锚点方法。"""

    def __init__(self, inner) -> None:
        self._inner = inner

    def iter_events(self):
        yield from self._inner.iter_events()

    def max_seq(self, aggregate_id: str) -> int:
        return int(self._inner.max_seq(aggregate_id))

    def max_rowid(self) -> int:
        return int(self._inner.max_rowid())

    def iter_unprojected(self):
        # 关键：无 after_rowid 参数，内部默认读持久化旧游标。
        yield from self._inner.iter_unprojected()

    def query_only(self) -> int:
        return int(self._inner.query_only())

    def close(self) -> None:
        self._inner.close()


def test_leafk_r2b_wrapper_without_after_rowid_or_legacy_recovers_after_rewind(tmp_path):
    """V1 R2-B：包装 source 无 after_rowid/无 legacy 时 rewind 后不得丢事件。"""
    from modules.模块i_EurekaProkaryon.event.port import LocalEventStorePort

    db = _new_db(tmp_path)
    store = EventStore(db)
    try:
        agg = "ses_" + "6" * 20
        seq = _build_two_turns(store, agg)
        source = _NoAfterRowidWrap(LedgerReadConnection(db))
        p = ReadModelProjector(
            db, event_source=source,
            rebuild_log_path=os.path.join(str(tmp_path), "rebuild.jsonl"),
        )
        try:
            assert p.catch_up() == {"applied": 9, "skipped_out_of_order": 0}
            assert _cursor_row(p) == 9

            rewound = store.rewind(agg, seq["u2"])
            assert rewound == {"removed_events": 4, "new_head_seq": 4}
            assert _cursor_row(p) == 0

            port = LocalEventStorePort(store)
            lease = port.acquire_lease(agg, "exec-test", "shard-1")
            token = lease.fencing_token
            for etype, payload in [
                ("message.user",
                 {"message_id": "msg_u3", "role": "user", "text": "three"}),
                ("message.assistant",
                 {"message_id": "msg_a3", "role": "assistant"}),
                ("part.text",
                 {"message_id": "msg_a3", "part_id": "prt_a3", "type": "text",
                  "data": {"text": "reply-3"}}),
                ("message.user",
                 {"message_id": "msg_u4", "role": "user", "text": "four"}),
                ("message.assistant",
                 {"message_id": "msg_a4", "role": "assistant"}),
                ("part.text",
                 {"message_id": "msg_a4", "part_id": "prt_a4", "type": "text",
                  "data": {"text": "reply-4"}}),
            ]:
                _append_via_port(port, agg, token, etype, payload)

            assert _max_event_rowid(store) == 11
            caught = p.catch_up()
            assert caught == {"applied": 6, "skipped_out_of_order": 0}, caught
            assert _cursor_row(p) == 11
            assert _rm_message_ids(p, agg) == [
                "msg_u1", "msg_a1", "msg_u3", "msg_a3", "msg_u4", "msg_a4"
            ]
            assert p.catch_up() == {"applied": 0, "skipped_out_of_order": 0}
        finally:
            p.close()
    finally:
        store.close()


def test_leafk_cold_rebuild_resets_cursor_so_hot_catch_up_fills_lagging_events(tmp_path):
    """V1 GAP-K2：冷面滞后重建后游标不得用热面信号推进，否则热面独有事件永不投影。"""
    db = _new_db(tmp_path)
    agg = "ses_" + "3" * 20
    conn = sqlite3.connect(db)
    try:
        rows = [
            (f"evt_{agg}_0", agg, 0, "session.created",
             json.dumps({"session_id": agg, "agent": "eureka", "created_at_ms": BASE_MS}),
             1, None, None, 1, 1, BASE_MS),
            (f"evt_{agg}_1", agg, 1, "message.user",
             json.dumps({"message_id": "msg_u1", "role": "user", "text": "u1"}),
             1, None, None, 1, 1, BASE_MS + 1),
            (f"evt_{agg}_2", agg, 2, "message.assistant",
             json.dumps({"message_id": "msg_a1", "role": "assistant"}),
             1, None, None, 1, 1, BASE_MS + 2),
            (f"evt_{agg}_3", agg, 3, "message.user",
             json.dumps({"message_id": "msg_u2", "role": "user", "text": "u2"}),
             1, None, None, 1, 1, BASE_MS + 3),
            (f"evt_{agg}_4", agg, 4, "message.assistant",
             json.dumps({"message_id": "msg_a2", "role": "assistant"}),
             1, None, None, 1, 1, BASE_MS + 4),
        ]
        _insert_rows(conn, rows)
        conn.commit()
    finally:
        conn.close()

    p = _make(db)
    try:
        p.attach_cold_source(_PrefixEventPort(db, limit=3))
        record = p.rebuild_all(source="cold")
        assert record["events_replayed"] == 3
        assert _rm_message_ids(p, agg) == ["msg_u1", "msg_a1"]
        assert _cursor_row(p) == 0, "冷面重建后游标必须重置为安全值 0（不得取热面信号）"

        caught = p.catch_up()
        assert caught == {"applied": 2, "skipped_out_of_order": 0}, caught
        assert _rm_message_ids(p, agg) == ["msg_u1", "msg_a1", "msg_u2", "msg_a2"]
        assert _cursor_row(p) == 5
        assert p.catch_up() == {"applied": 0, "skipped_out_of_order": 0}
    finally:
        p.close()


def test_leafk_rowid_order_out_of_order_seq_skips_and_keeps_watermark(tmp_path):
    """同批乱序 seq（低 seq 后到）：按水位单调跳过、不破坏水位；行为契约确认。"""
    db = _new_db(tmp_path)
    agg = "ses_" + "4" * 20
    conn = sqlite3.connect(db)
    try:
        rows = [
            (f"evt_{agg}_0", agg, 0, "session.created",
             json.dumps({"session_id": agg, "agent": "eureka", "created_at_ms": BASE_MS}),
             1, None, None, 1, 1, BASE_MS),
            (f"evt_{agg}_3", agg, 3, "tool.requested", "{}",
             1, None, None, 1, 1, BASE_MS + 3),
            (f"evt_{agg}_1", agg, 1, "tool.requested", "{}",
             1, None, None, 1, 1, BASE_MS + 1),
        ]
        _insert_rows(conn, rows)
        conn.commit()
    finally:
        conn.close()

    p = _make(db)
    try:
        result = p.catch_up()
        assert result == {"applied": 2, "skipped_out_of_order": 1}, result
        assert p.snapshot()["rm_watermark"] == [
            {"aggregate_id": agg, "projected_seq": 3}
        ]
        assert _cursor_row(p) == 3

        conn = sqlite3.connect(db)
        try:
            _insert_rows(conn, [
                (f"evt_{agg}_2", agg, 2, "tool.requested", "{}",
                 1, None, None, 1, 1, BASE_MS + 2),
            ])
            conn.commit()
        finally:
            conn.close()

        result = p.catch_up()
        assert result == {"applied": 0, "skipped_out_of_order": 1}, result
        assert p.snapshot()["rm_watermark"] == [
            {"aggregate_id": agg, "projected_seq": 3}
        ]
        assert _cursor_row(p) == 4
    finally:
        p.close()


def test_leafk_event_only_source_keeps_full_semantics(tmp_path):
    event_db = _new_db(tmp_path, "event_only.db")
    agg = "ses_" + "d" * 20
    conn = sqlite3.connect(event_db)
    try:
        rows = [
            (f"evt_{agg}_0", agg, 0, "session.created",
             json.dumps({"session_id": agg, "agent": "eureka", "created_at_ms": BASE_MS}),
             1, None, None, 1, 1, BASE_MS),
            (f"evt_{agg}_1", agg, 1, "tool.requested", "{}", 1,
             None, None, 1, 1, BASE_MS + 1),
            (f"evt_{agg}_2", agg, 2, "tool.requested", "{}", 1,
             None, None, 1, 1, BASE_MS + 2),
        ]
        _insert_rows(conn, rows)
        conn.commit()
    finally:
        conn.close()

    rm_db = str(tmp_path / "rm_only.db")
    source = LedgerReadConnection(event_db)
    p = ReadModelProjector(
        rm_db, event_source=source,
        rebuild_log_path=os.path.join(str(tmp_path), "rebuild.jsonl"),
    )
    try:
        assert source.iter_unprojected is not None
        result = p.catch_up()
        assert result["applied"] == 3, result
        assert p.snapshot()["rm_watermark"] == [{"aggregate_id": agg, "projected_seq": 2}]
        assert p.snapshot()["rm_session"][0]["session_id"] == agg
    finally:
        p.close()
