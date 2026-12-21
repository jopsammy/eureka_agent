"""event.outbox 契约测试（FULL-BUILD · 组 B）。

覆盖：

* 与 ``append`` / ``terminal`` **同事务**（含 outbox 写失败 → 事件回滚的反证）
* 至少一次 / 幂等标记 / 按 seq 顺序 / 断点续发 / 有界重试（attempts + 退避）
* 崩溃中断后续发（``PublisherCrash`` 模拟 kill 在「已投递、未标记」窗口）
* 重复投递幂等（消费方按 ``outbox_id`` 去重）
* 失败不阻塞写入路径（后台失败发布器 + 并发 append）
* 既有 append 语义（seq / dedupe / fencing / terminal-once）不变

时间墙（代码级）：每用例 ≤30s（watchdog 向测试线程注入 ``WallTimeout``）；整轮 ≤180s。
隔离：每用例 ``tempfile.mkdtemp`` 独立 DB；``finally`` 关库、停线程、删目录。
"""

from __future__ import annotations

import contextlib
import copy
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

from 模块i_EurekaProkaryon.event.outbox import (  # noqa: E402
    OUTBOX_COLUMNS,
    OutboxPublisher,
    PublisherCrash,
)
from 模块i_EurekaProkaryon.event.store import (  # noqa: E402
    TERMINAL_TYPE,
    EventStore,
    EventStoreError,
)

CASE_WALL_S = 30.0
ROUND_WALL_S = 180.0


# ---------------------------------------------------------------------------
# 代码级时间墙
# ---------------------------------------------------------------------------


class WallTimeout(BaseException):
    """越过代码级时间墙（BaseException：不被被测代码的 except Exception 吞掉）。"""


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
        assert elapsed <= seconds, f"WALL[{label}] elapsed {elapsed:.2f}s > {seconds:.1f}s"


@pytest.fixture(scope="module", autouse=True)
def _round_wall():
    started = time.monotonic()
    yield
    elapsed = time.monotonic() - started
    assert elapsed <= ROUND_WALL_S, f"ROUND WALL exceeded: {elapsed:.2f}s > {ROUND_WALL_S:.1f}s"


# ---------------------------------------------------------------------------
# 夹具 / 构造器
# ---------------------------------------------------------------------------


@pytest.fixture()
def env():
    root = tempfile.mkdtemp(prefix="f701_outbox_")
    db_path = os.path.join(root, "prokaryon.db")
    store = EventStore(db_path)
    try:
        yield store, db_path, root
    finally:
        with contextlib.suppress(Exception):
            store.close()
        shutil.rmtree(root, ignore_errors=True)


def _agg() -> str:
    return "ses_" + uuid.uuid4().hex[:20]


def _eid() -> str:
    return "evt_" + uuid.uuid4().hex[:20]


def _grant_lease(store: EventStore, session_id: str, token: int = 1) -> None:
    conn = sqlite3.connect(store.db_path, timeout=5)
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


def _envelope(aggregate_id: str, token: int = 1, *, event_type: str = "message.created") -> dict:
    return {
        "event_id": _eid(),
        "aggregate_id": aggregate_id,
        "seq": None,
        "type": event_type,
        "data": {"message_id": "msg_1"},
        "durable": True,
        "causation_id": None,
        "correlation_id": None,
        "fencing_token": token,
        "schema_version": 1,
        "appended_at_ms": None,
    }


def _write(store: EventStore, aggregate_id: str, n: int, *, event_type: str = "message.created") -> list[dict]:
    return [store.append(_envelope(aggregate_id, event_type=event_type)) for _ in range(n)]


def _resend(stored: dict, **overrides) -> dict:
    """把 append 的返回信封改回可再次提交的入参（去掉非信封字段 ``deduped``）。"""
    envelope = {key: value for key, value in stored.items() if key != "deduped"}
    envelope.update(overrides)
    return envelope


class RecordingSink:
    """记录投递；可制造失败 / 崩溃 / 重复投递。"""

    def __init__(
        self,
        *,
        fail_times: int = 0,
        crash_after: int | None = None,
    ) -> None:
        self._lock = threading.Lock()
        self.messages: list[dict] = []
        self.fail_times = fail_times
        self.crash_after = crash_after
        self.calls = 0
        self.refused = 0

    def __call__(self, message):
        with self._lock:
            self.calls += 1
            if self.fail_times > 0:
                self.fail_times -= 1
                self.refused += 1
                raise RuntimeError("transport down (simulated)")
            self.messages.append(copy.deepcopy(dict(message)))
            if self.crash_after is not None and len(self.messages) == self.crash_after:
                raise PublisherCrash("publisher killed after delivery, before mark")

    def ids(self) -> list[str]:
        with self._lock:
            return [message["outbox_id"] for message in self.messages]


def _publisher(store: EventStore, sink, **kwargs) -> OutboxPublisher:
    return OutboxPublisher(store, transport=sink, backoff_ms=0, max_backoff_ms=0, **kwargs)


# ---------------------------------------------------------------------------
# 1. 同事务 / 表结构
# ---------------------------------------------------------------------------


def test_outbox_rows_are_written_in_same_transaction(env):
    """append ×3 + terminal → outbox 4 行，字段/载荷/顺序与热面一致，初始 pending。"""
    store, _db_path, _root = env
    with time_wall("outbox-same-tx"):
        agg = _agg()
        _grant_lease(store, agg)
        appended = _write(store, agg, 3)
        terminal = store.terminal(agg, reason="completed", fencing_token=1)

        rows = store.list_outbox()
        assert [row["seq"] for row in rows] == [0, 1, 2, 3]
        assert [row["event_id"] for row in rows] == [item["event_id"] for item in appended] + [
            terminal["event_id"]
        ]
        assert rows[-1]["type"] == TERMINAL_TYPE
        assert all(row["status"] == "pending" and row["attempts"] == 0 for row in rows)
        assert all(row["published_at_ms"] is None for row in rows)
        assert rows[0]["payload"]["data"] == {"message_id": "msg_1"}
        assert rows[-1]["payload"]["data"]["terminal_seq"] == 3
        assert [row["rowid"] for row in rows] == sorted(row["rowid"] for row in rows)
        assert store.outbox_count() == store.count_events() == 4

        # 表结构 = 契约冻结列（顺序不敏感）
        raw = sqlite3.connect(store.db_path)
        try:
            names = [row[1] for row in raw.execute("PRAGMA table_info(outbox)")]
        finally:
            raw.close()
        assert set(names) == set(OUTBOX_COLUMNS) and len(names) == len(OUTBOX_COLUMNS)


def test_rejected_append_leaves_no_outbox_row(env):
    """fencing 过期 / 幂等去重 / 终态后写入：outbox 行数与事件一致，不留孤儿。"""
    store, _db_path, _root = env
    with time_wall("outbox-rollback"):
        agg = _agg()
        _grant_lease(store, agg, 2)
        with pytest.raises(EventStoreError) as stale:
            store.append(_envelope(agg, token=1))
        assert stale.value.code == "EUREKA_FENCING_STALE"
        assert store.outbox_count() == 0 and store.count_events() == 0

        first = store.append(_envelope(agg, token=2))
        store.append(_resend(first))  # 同 event_id 同载荷 → deduped
        assert store.outbox_count() == store.count_events() == 1

        store.terminal(agg, reason="interrupted", fencing_token=2)
        with pytest.raises(EventStoreError) as post:
            store.append(_envelope(agg, token=2))
        assert post.value.code == "EUREKA_SESSION_TERMINAL"
        assert store.outbox_count() == store.count_events() == 2


def test_outbox_insert_failure_rolls_back_event(env):
    """反证同事务：outbox 表不可写 → append 抛错，event / event_sequence 均回滚。"""
    store, db_path, _root = env
    with time_wall("outbox-insert-fail"):
        agg = _agg()
        _grant_lease(store, agg)
        raw = sqlite3.connect(db_path, timeout=5)
        try:
            raw.execute("DROP TABLE outbox")
            raw.commit()
        finally:
            raw.close()

        with pytest.raises(sqlite3.OperationalError):
            store.append(_envelope(agg))
        assert store.count_events() == 0
        assert store.latest_seq(agg) == -1


# ---------------------------------------------------------------------------
# 2. 发布：顺序 / 至少一次 / 幂等 / 有界重试
# ---------------------------------------------------------------------------


def test_publisher_delivers_once_per_row_in_seq_order(env):
    store, _db_path, _root = env
    with time_wall("publisher-order"):
        a, b = _agg(), _agg()
        _grant_lease(store, a)
        _grant_lease(store, b)
        for index in range(4):
            store.append(_envelope(a))
            store.append(_envelope(b))

        sink = RecordingSink()
        publisher = _publisher(store, sink, batch_size=3)
        try:
            result = publisher.publish_until_empty()
            assert result["published"] == 8 and result["failed"] == 0, result
            assert result["remaining"] == 0
            assert store.outbox_count("published") == 8
            assert store.outbox_count("pending") == 0
            assert sorted(sink.ids()) == sorted(row["outbox_id"] for row in store.list_outbox())
            for aggregate in (a, b):
                seqs = [m["seq"] for m in sink.messages if m["aggregate_id"] == aggregate]
                assert seqs == sorted(seqs) == [0, 1, 2, 3]
            # 每个 outbox_id 恰投递一次（至少一次 + 幂等标记）
            assert len(sink.ids()) == len(set(sink.ids())) == 8
        finally:
            publisher.close()


def test_publisher_crash_before_mark_resumes_and_redelivers(env):
    """kill 在「已投递、未标记」窗口 → 行仍 pending；重启续发 → 重复投递可被 outbox_id 去重。"""
    store, db_path, _root = env
    with time_wall("publisher-crash-resume"):
        agg = _agg()
        _grant_lease(store, agg)
        _write(store, agg, 5)

        crash_sink = RecordingSink(crash_after=2)
        crashing = _publisher(store, crash_sink)
        with pytest.raises(PublisherCrash):
            crashing.publish_once()
        crashing.close()

        # 现场：第一条已标记，第二条已投递但未标记（模拟两步之间进程死亡）
        assert store.outbox_count("published") == 1
        assert store.outbox_count("pending") == 4
        assert len(crash_sink.ids()) == 2

        resume_sink = RecordingSink()
        resumed = OutboxPublisher(
            db_path,  # 独立连接模式（等价于重启后的新进程）
            transport=resume_sink,
            backoff_ms=0,
            max_backoff_ms=0,
        )
        try:
            result = resumed.publish_until_empty()
            assert result["published"] == 4 and result["remaining"] == 0, result
            assert store.outbox_count("published") == 5
            assert store.outbox_count("pending") == 0
        finally:
            resumed.close()

        delivered_ids = crash_sink.ids() + resume_sink.ids()
        assert len(delivered_ids) == 6, "第二条被重复投递（至少一次语义）"
        assert len(set(delivered_ids)) == 5, "去重键 outbox_id 覆盖全部 5 行"
        assert sorted(set(delivered_ids)) == sorted(
            row["outbox_id"] for row in store.list_outbox()
        )


def test_publisher_bounded_retry_marks_failed_and_resumes_new_rows(env):
    store, _db_path, _root = env
    with time_wall("publisher-bounded-retry"):
        agg = _agg()
        _grant_lease(store, agg)
        _write(store, agg, 1)

        sink = RecordingSink(fail_times=10)
        publisher = _publisher(store, sink, max_attempts=2)
        try:
            result = publisher.publish_once()
            assert result["failed"] == 1 and result["attempts"] == 2, result
            assert result["remaining"] == 0
            row = store.list_outbox()[0]
            assert row["status"] == "failed" and row["attempts"] == 2

            # 失败不阻塞写入路径；新行照常可发
            second = store.append(_envelope(agg))
            assert second["seq"] == 1
            sink.fail_times = 0
            result2 = publisher.publish_once()
            assert result2["published"] == 1, result2
            statuses = {row["event_id"]: row["status"] for row in store.list_outbox()}
            assert statuses[second["event_id"]] == "published"
            assert list(statuses.values()).count("failed") == 1

            # failed 行不再重试
            before_calls = sink.calls
            publisher.publish_once()
            assert sink.calls == before_calls
        finally:
            publisher.close()


def test_publisher_failure_does_not_block_write_path(env):
    """后台失败发布器运行期间，append 全部成功且耗时远低于时间墙。"""
    store, _db_path, _root = env
    with time_wall("publisher-nonblocking"):
        agg = _agg()
        _grant_lease(store, agg)
        sink = RecordingSink(fail_times=10**9)
        publisher = OutboxPublisher(
            store,
            transport=sink,
            max_attempts=3,
            backoff_ms=5,
            max_backoff_ms=20,
            batch_size=5,
        )
        publisher.start(poll_ms=5)
        try:
            started = time.monotonic()
            for _ in range(40):
                assert store.append(_envelope(agg))["deduped"] is False
            elapsed = time.monotonic() - started
            assert elapsed < 15.0, f"write path blocked by failing publisher: {elapsed:.2f}s"
            publisher.stop(timeout=5.0)
            assert publisher.stats["attempts"] >= 1
            assert sink.refused >= 1
            assert store.count_events(agg) == 40
            assert store.outbox_count() == 40
        finally:
            publisher.close()


def test_publisher_ordering_survives_restart(env):
    store, db_path, _root = env
    with time_wall("publisher-restart-order"):
        agg = _agg()
        _grant_lease(store, agg)
        _write(store, agg, 6)

        first_sink = RecordingSink()
        first = _publisher(store, first_sink, batch_size=2)
        try:
            first.publish_once()
        finally:
            first.close()
        assert [m["seq"] for m in first_sink.messages] == [0, 1]

        second_sink = RecordingSink()
        second = OutboxPublisher(db_path, transport=second_sink, backoff_ms=0, max_backoff_ms=0)
        try:
            second.publish_until_empty()
        finally:
            second.close()
        assert [m["seq"] for m in second_sink.messages] == [2, 3, 4, 5]


# ---------------------------------------------------------------------------
# 3. 既有 append 语义不变（9 项 AEP 语义不因 outbox 改动）
# ---------------------------------------------------------------------------


def test_existing_append_semantics_unchanged(env):
    store, _db_path, _root = env
    with time_wall("append-semantics"):
        agg = _agg()
        _grant_lease(store, agg, 1)
        first = store.append(_envelope(agg))
        second = store.append(_envelope(agg))
        assert (first["seq"], second["seq"]) == (0, 1)
        assert store.latest_seq(agg) == 1

        assert store.append(_resend(first))["deduped"] is True
        with pytest.raises(EventStoreError) as conflict:
            store.append(_resend(first, data={"message_id": "msg_other"}))
        assert conflict.value.code == "EUREKA_EVENT_ID_CONFLICT"

        _grant_lease(store, agg, 2)
        with pytest.raises(EventStoreError) as stale:
            store.append(_envelope(agg, token=1))
        assert stale.value.code == "EUREKA_FENCING_STALE"

        terminal = store.terminal(agg, reason="completed", fencing_token=2)
        assert terminal["data"]["terminal_seq"] == 2
        with pytest.raises(EventStoreError) as twice:
            store.terminal(agg, reason="failed", fencing_token=2,
                           error_code="TX_UNAVAILABLE")
        assert twice.value.code == "EUREKA_SESSION_TERMINAL"

        assert store.outbox_count() == store.count_events() == 3
        assert store.list_outbox()[-1]["payload"]["data"]["reason"] == "completed"
