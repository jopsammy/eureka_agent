"""cold 契约测试（FULL-BUILD · 组 B）。

覆盖：

* 异步旁路消费 outbox → ``cold.db``；**全类型覆盖** + ``session.terminal`` 恰一次
* 重复投递幂等（outbox_id / event_id 去重）
* 多 consumer 按 aggregate 分片并行（无跨分片写冲突）
* 从任意 ``seq`` 重放 → 幂等；重放不改游标、不删行
* 读模型可由**冷面**重建，并与**热面**在线投影逐字段一致
* 零执行路径依赖：静态扫描（session/aep/event.store 不 import cold）+ 运行期断言
  （关闭冷面时写路径行为不变；全新解释器导入 event.store 不加载 cold）
* 只读校验（``PRAGMA query_only``）+ append-only（无删除入口 / 无 DELETE/UPDATE cold_event）
* ``COLD_NA_DECLARATION.md`` 状态 = IMPLEMENTED 且历史 N/A 原文逐字节保留（机判脚本复算）

时间墙（代码级）：每用例 ≤30s；整轮 ≤180s。
"""

from __future__ import annotations

import ast
import contextlib
import ctypes
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import uuid

import pytest

_REPO_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)
_MODULES_DIR = os.path.join(_REPO_ROOT, "modules")
for _path in (_REPO_ROOT, _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from modules.模块i_EurekaProkaryon.cold.consumer import (  # noqa: E402
    ColdConsumer,
    ColdIngestSink,
    OutboxReadSource,
)
from modules.模块i_EurekaProkaryon.cold.replay import (  # noqa: E402
    ColdReplayer,
    rebuild_readmodel_from_cold,
    rebuild_readmodel_from_hot,
    snapshot_diff,
)
from modules.模块i_EurekaProkaryon.cold.store import (  # noqa: E402
    COLD_EVENT_COLUMNS,
    TERMINAL_TYPE,
    ColdQuery,
    ColdStore,
)
from modules.模块i_EurekaProkaryon.event.outbox import OutboxPublisher  # noqa: E402
from modules.模块i_EurekaProkaryon.event.store import EventStore  # noqa: E402

CASE_WALL_S = 30.0
ROUND_WALL_S = 180.0

_MODULE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SESSION_DIR = os.path.join(_MODULE_DIR, "session")
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
_EVENT_STORE_PATH = os.path.join(_MODULE_DIR, "event", "store.py")
_COLD_DECLARATION = os.path.join(_MODULE_DIR, "reconcile", "COLD_NA_DECLARATION.md")
_COLD_CHECK = os.path.join(_MODULE_DIR, "reconcile", "cold_na_check.py")

BASE_MS = 1_700_000_000_000


# ---------------------------------------------------------------------------
# 代码级时间墙
# ---------------------------------------------------------------------------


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
    root = tempfile.mkdtemp(prefix="f701_cold_")
    hot = EventStore(os.path.join(root, "prokaryon.db"))
    cold = ColdStore(os.path.join(root, "cold.db"))
    try:
        yield hot, cold, root
    finally:
        with contextlib.suppress(Exception):
            hot.close()
        with contextlib.suppress(Exception):
            cold.close()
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


ALL_TYPES = (
    "session.created",
    "session.state_changed",
    "message.user",
    "message.assistant",
    "part.text",
    "tool.call",
    "tool.result",
    TERMINAL_TYPE,
)


def _seed_session(store: EventStore, aggregate_id: str, *, token: int = 1) -> dict:
    """写一条覆盖全部类型的会话（``session.created … session.terminal``）。"""
    _grant_lease(store, aggregate_id, token)
    user_mid = f"msg_{aggregate_id[-8:]}_u"
    asst_mid = f"msg_{aggregate_id[-8:]}_a"

    def put(event_type: str, data: dict) -> dict:
        return store.append(
            {
                "event_id": _eid(),
                "aggregate_id": aggregate_id,
                "seq": None,
                "type": event_type,
                "data": data,
                "durable": True,
                "causation_id": None,
                "correlation_id": None,
                "fencing_token": token,
                "schema_version": 1,
                "appended_at_ms": None,
            }
        )

    put("session.created", {"session_id": aggregate_id, "agent": "eureka", "created_at_ms": BASE_MS})
    put("session.state_changed", {"state": "busy", "version": 1})
    put("message.user", {"message_id": user_mid, "role": "user", "text": "ping"})
    put(
        "message.assistant",
        {
            "message_id": asst_mid,
            "role": "assistant",
            "created_at_ms": BASE_MS + 1,
            "text": "DONE",
            "model": "deepseek-flash",
            "usage": {"prompt_tokens": 3, "completion_tokens": 1, "total_tokens": 4},
            "latency_ms": 5,
            "http_status": 200,
            "tool_calls": [],
            "tool_intent": False,
        },
    )
    put("part.text", {"message_id": asst_mid, "part_id": f"prt_{aggregate_id[-8:]}_t", "type": "text", "text": "DONE"})
    put(
        "tool.call",
        {
            "message_id": asst_mid,
            "tool_call_id": "call_1",
            "name": "f701_echo",
            "arguments": "{\"text\": \"ping\"}",
        },
    )
    put(
        "tool.result",
        {
            "message_id": asst_mid,
            "tool_call_id": "call_1",
            "name": "f701_echo",
            "ok": True,
            "content": {"text": "ping"},
            "error_code": None,
        },
    )
    terminal = store.terminal(
        aggregate_id, reason="completed", fencing_token=token, final_message_id=asst_mid
    )
    return {"aggregate_id": aggregate_id, "terminal": terminal}


def _publish_all(hot: EventStore) -> OutboxPublisher:
    publisher = OutboxPublisher(hot, backoff_ms=0, max_backoff_ms=0, batch_size=50)
    result = publisher.publish_until_empty()
    assert result["remaining"] == 0 and result["failed"] == 0, result
    return publisher


def _consumer(cold: ColdStore, hot: EventStore, **kwargs) -> ColdConsumer:
    return ColdConsumer(cold, OutboxReadSource(store=hot), **kwargs)


# ---------------------------------------------------------------------------
# 1. 全类型覆盖 + terminal 恰一次
# ---------------------------------------------------------------------------


def test_cold_consumes_all_types_and_terminal_exactly_once(env):
    hot, cold, _root = env
    with time_wall("cold-all-types"):
        seeded = _seed_session(hot, _agg())
        _publish_all(hot)

        consumer = _consumer(cold, hot)
        result = consumer.consume_all()
        assert result["ingested"] == 8 and result["duplicates"] == 0, result
        assert result["blocked_on"] is None
        assert result["cursor"] == hot.outbox_latest_rowid()

        types = [row["type"] for row in cold.iter_events()]
        assert sorted(types) == sorted(ALL_TYPES)
        assert cold.count_events() == hot.count_events() == 8
        terminals = cold.terminals()
        assert len(terminals) == 1
        assert terminals[0]["aggregate_id"] == seeded["aggregate_id"]
        assert terminals[0]["data"]["reason"] == "completed"
        assert terminals[0]["data"]["terminal_seq"] == 7
        assert terminals[0]["event_id"] == seeded["terminal"]["event_id"]

        # 冷面列与契约一致
        raw = sqlite3.connect(cold.db_path)
        try:
            names = [row[1] for row in raw.execute("PRAGMA table_info(cold_event)")]
        finally:
            raw.close()
        assert set(names) == set(COLD_EVENT_COLUMNS)

        # 只读连接校验
        query = ColdQuery(cold.db_path)
        try:
            assert query.query_only() == 1
            with pytest.raises(sqlite3.OperationalError):
                query.connection.execute(
                    "INSERT INTO cold_event (event_id, aggregate_id, seq, type, data, durable,"
                    " fencing_token, schema_version, appended_at_ms, received_at_ms)"
                    " VALUES ('evt_probe','ses_probe',0,'x.y','{}',1,1,1,0,0)"
                )
            assert query.count_events() == 8
        finally:
            query.close()

        # 再次消费：幂等（无新行）
        again = consumer.consume_once()
        assert again["scanned"] == 0 and again["ingested"] == 0
        assert cold.count_events() == 8


# ---------------------------------------------------------------------------
# 2. push 模式 / 重复投递幂等 / terminal 同终态幂等、异终态显式失败
# ---------------------------------------------------------------------------


def test_cold_duplicate_delivery_is_idempotent(env):
    hot, cold, _root = env
    with time_wall("cold-duplicate"):
        _seed_session(hot, _agg())
        sink = ColdIngestSink(cold)
        publisher = OutboxPublisher(hot, transport=sink, backoff_ms=0, max_backoff_ms=0)
        try:
            result = publisher.publish_until_empty()
            assert result["published"] == 8, result
        finally:
            publisher.close()

        before = cold.digest()
        # 同一条消息重复 ingest（模拟至少一次重复投递）
        message = hot.list_outbox()[0]
        assert cold.ingest(message) == "duplicate"
        assert cold.ingest(message) == "duplicate"
        assert cold.digest() == before
        # 同一 event_id 经不同 outbox_id 重投 → 仍按 event_id 去重
        replayed = dict(message, outbox_id="obx_" + uuid.uuid4().hex[:24])
        assert cold.ingest(replayed) == "duplicate"
        assert cold.digest() == before

        # 第二条 terminal（不同 event_id、**同一终态**）：幂等 no-op，不增行、不抛
        # （F702 修复：会话 completed 后续跑再 completed，仅 epoch 变、结局不变 ⇒ 幂等；
        #  否则 cold_terminal_once 上永久卡死消费游标 → ~5s error 环）
        terminal = hot.terminal_event(sorted({row["aggregate_id"] for row in cold.iter_events()})[0])
        before_second = cold.digest()
        same_state = {
            "event_id": _eid(),
            "aggregate_id": terminal["aggregate_id"],
            "seq": terminal["seq"] + 1,
            "type": TERMINAL_TYPE,
            "data": dict(terminal["data"]),
            "durable": True,
            "fencing_token": terminal["fencing_token"],
            "schema_version": 1,
            "appended_at_ms": terminal["appended_at_ms"] + 1,
        }
        assert cold.ingest(same_state) == "duplicate"
        assert cold.digest() == before_second
        assert len(cold.terminals()) == 1

        # 第二条 terminal（不同 event_id、**不同终态**）：不覆盖、不抛；显式归类为
        # skipped_terminal_conflict（账本保留首条 = append-only；消费者计数 + 服务告警）
        conflicting = dict(same_state, event_id=_eid())
        conflicting["data"] = dict(terminal["data"], reason="errored")
        assert cold.ingest(conflicting) == "skipped_terminal_conflict"
        assert cold.digest() == before_second  # 首条 terminal 未被覆盖
        terminals = cold.terminals()
        assert len(terminals) == 1
        assert terminals[0]["data"]["reason"] == terminal["data"]["reason"]


class _ListSource:
    """内存 outbox 源替身（供消费者游标推进回归；只实现 ``read_rows``）。"""

    def __init__(self, rows):
        self._rows = list(rows)

    def read_rows(self, after_rowid: int = 0, limit: int = 500):
        return [row for row in self._rows if int(row["rowid"]) > int(after_rowid)][:limit]


def _delivery_row(rowid: int, event_id: str, seq: int, event_type: str, data: dict) -> dict:
    return {
        "rowid": rowid,
        "outbox_id": f"obx_{rowid}",
        "status": "published",
        "event_id": event_id,
        "aggregate_id": "ses_repeat_terminal",
        "seq": seq,
        "type": event_type,
        "data": data,
        "durable": True,
        "causation_id": None,
        "correlation_id": None,
        "fencing_token": 1,
        "schema_version": 1,
        "appended_at_ms": 1795060000000 + seq,
    }


def test_cold_second_terminal_idempotent_and_consumer_advances(tmp_path):
    """F702 生产复现回归：terminal(completed, seq8) → 续跑事件 → terminal(completed, seq19)
    → terminal(failed/TOOL_ROUND_LIMIT, seq20)。

    同终态（seq19，仅 epoch 变）⇒ ``duplicate`` 幂等；不同终态（seq20）⇒
    ``skipped_terminal_conflict``（保留首条、不覆盖、计数告警）。两者都**不抛错**且消费者
    游标前进越过全部行（修前 = COLD_TERMINAL_DUPLICATE 永久卡死成 ~5s error 环）。
    """
    term1 = {
        "session_id": "ses_repeat_terminal", "reason": "completed",
        "error_code": None, "error_details": None, "failed_shard_id": None,
        "interrupt_id": None, "final_message_id": "msg_first",
        "terminal_id": None, "terminal_seq": 8, "fencing_token": 2,
    }
    term2_same = dict(term1, final_message_id="msg_second", terminal_seq=19, fencing_token=4)
    term3_diff = dict(
        term1, reason="failed", error_code="TOOL_ROUND_LIMIT",
        final_message_id="msg_third", terminal_seq=20, fencing_token=5,
    )
    rows = [
        _delivery_row(1, "evt_c0", 0, "session.created", {"session_id": "ses_repeat_terminal"}),
        _delivery_row(2, "evt_t1", 8, TERMINAL_TYPE, term1),
        _delivery_row(3, "evt_u1", 9, "message.user", {"message_id": "m_u"}),
        _delivery_row(4, "evt_t2", 19, TERMINAL_TYPE, term2_same),
        _delivery_row(5, "evt_t3", 20, TERMINAL_TYPE, term3_diff),
    ]
    cold = ColdStore(str(tmp_path / "cold.db"))
    try:
        consumer = ColdConsumer(cold, _ListSource(rows), consumer_id="cold-main", batch_size=100)
        result = consumer.consume_once()  # 修前此处抛 COLD_TERMINAL_DUPLICATE
        assert result["blocked_on"] is None
        assert result["cursor"] == 5
        assert result["terminal_conflicts"] == 1  # seq20 不同终态被显式计数
        assert result["duplicates"] == 1  # seq19 同终态幂等
        assert len(cold.terminals()) == 1
        assert cold.terminals()[0]["data"]["reason"] == "completed"  # 首条为准、未覆盖
        assert cold.count_events() == 3  # 2 条终态跳过（不增行）
        # 续跑幂等稳定（游标不再回退、无新错误）
        again = consumer.consume_once()
        assert again["scanned"] == 0 and again["cursor"] == 5
    finally:
        cold.close()


def test_cold_accepts_out_of_order_ingest(env):
    """乱序投递：倒序 ingest 后读取仍按 (aggregate_id, seq) 升序；terminal 仍恰一次。"""
    hot, _cold, root = env
    with time_wall("cold-out-of-order"):
        aggregate_id = _agg()
        _seed_session(hot, aggregate_id)
        _publish_all(hot)
        rows = hot.list_outbox()
        assert [row["seq"] for row in rows] == list(range(8))

        fresh = ColdStore(os.path.join(root, "out_of_order.db"))
        try:
            for row in reversed(rows):
                assert fresh.ingest(row) == "inserted"
            assert fresh.count_events() == 8
            events = list(fresh.iter_events())
            assert [row["seq"] for row in events] == list(range(8))
            assert [row["type"] for row in events].count(TERMINAL_TYPE) == 1
            assert fresh.event_ids() == {
                row["event_id"] for row in hot.list_events(aggregate_id)
            }
        finally:
            fresh.close()


# ---------------------------------------------------------------------------
# 3. 多 consumer 分片并行
# ---------------------------------------------------------------------------


def test_cold_multi_shard_parallel_no_conflict(env):
    _hot, _cold, root = env
    with time_wall("cold-parallel"):
        hot_path = os.path.join(root, "parallel.db")
        cold_path = os.path.join(root, "parallel_cold.db")
        hot = EventStore(hot_path)
        cold_writer = ColdStore(cold_path)
        try:
            aggregates = [_agg() for _ in range(8)]
            for aggregate_id in aggregates:
                _seed_session(hot, aggregate_id)
            _publish_all(hot)

            consumers = [
                ColdConsumer(
                    ColdStore(cold_path),
                    OutboxReadSource(store=hot),
                    shard_index=index,
                    shard_count=2,
                )
                for index in range(2)
            ]
            results: list[dict] = []
            errors: list[BaseException] = []

            def _run(consumer: ColdConsumer) -> None:
                try:
                    results.append(consumer.consume_all())
                except BaseException as exc:  # noqa: BLE001 - 线程内异常必须回传
                    errors.append(exc)

            threads = [threading.Thread(target=_run, args=(item,)) for item in consumers]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(timeout=20.0)
            assert not any(thread.is_alive() for thread in threads), "parallel consumer stalled"
            assert errors == [], errors

            verifier = ColdStore(cold_path)
            try:
                assert verifier.count_events() == hot.count_events() == 8 * 8
                assert len(verifier.terminals()) == 8
                for aggregate_id in aggregates:
                    events = verifier.list_events(aggregate_id)
                    assert [row["seq"] for row in events] == list(range(8))
            finally:
                verifier.close()

            for consumer in consumers:
                consumer.close()
        finally:
            cold_writer.close()
            hot.close()


# ---------------------------------------------------------------------------
# 4. 重放（任意 seq / 幂等 / 不动游标）
# ---------------------------------------------------------------------------


def test_cold_replay_from_any_seq_is_idempotent(env):
    hot, cold, _root = env
    with time_wall("cold-replay"):
        aggregate_id = _agg()
        _seed_session(hot, aggregate_id)
        _publish_all(hot)

        consumer = _consumer(cold, hot)
        consumer.consume_all()
        cursor_before = cold.get_cursor(consumer.consumer_id)
        snapshot_before = cold.snapshot()
        digest_before = cold.digest()

        source = OutboxReadSource(store=hot)
        try:
            replayer = ColdReplayer(cold, source)
            partial = replayer.replay_from_seq(5)
            assert partial["ingested"] == 0 and partial["duplicates"] == 3, partial
            assert partial["skipped_below_from_seq"] == 5, partial
            assert cold.snapshot() == snapshot_before
            assert cold.get_cursor(consumer.consumer_id) == cursor_before

            first = replayer.replay_all()
            second = replayer.replay_all()
            assert first["ingested"] == second["ingested"] == 0
            assert cold.digest() == digest_before

            # 全新冷面：只从 seq>=5 起 -> 只有 seq 5/6/7 三行
            fresh_path = os.path.join(_root, "replay_fresh.db")
            fresh = ColdStore(fresh_path)
            try:
                fresh_replayer = ColdReplayer(fresh, source)
                copied = fresh_replayer.replay_from_seq(5)
                assert copied["ingested"] == 3, copied
                assert [row["seq"] for row in fresh.list_events(aggregate_id)] == [5, 6, 7]
            finally:
                fresh.close()
        finally:
            source.close()


# ---------------------------------------------------------------------------
# 5. 读模型：冷面重建 == 热面在线投影（逐字段）
# ---------------------------------------------------------------------------


def test_cold_readmodel_rebuild_matches_online_projection(env):
    hot, cold, root = env
    with time_wall("cold-readmodel"):
        for _ in range(2):
            _seed_session(hot, _agg())
        _publish_all(hot)
        _consumer(cold, hot).consume_all()

        hot_rm = rebuild_readmodel_from_hot(
            hot.db_path,
            os.path.join(root, "rm_hot.db"),
            rebuild_log_path=os.path.join(root, "rm_hot_rebuild.jsonl"),
        )
        cold_rm = rebuild_readmodel_from_cold(
            cold,
            os.path.join(root, "rm_cold.db"),
            rebuild_log_path=os.path.join(root, "rm_cold_rebuild.jsonl"),
        )
        assert hot_rm["record"]["equal"] is True
        assert cold_rm["record"]["equal"] is True
        assert hot_rm["rebuild_hash"] == cold_rm["rebuild_hash"]
        assert snapshot_diff(hot_rm["snapshot"], cold_rm["snapshot"]) == []
        assert len(cold_rm["snapshot"]["rm_session"]) == 2
        assert len(cold_rm["snapshot"]["rm_terminal"]) == 2
        assert len(cold_rm["snapshot"]["rm_message"]) == 4
        assert len(cold_rm["snapshot"]["rm_part"]) == 6


# ---------------------------------------------------------------------------
# 6. 零执行路径依赖（静态 + 运行期）
# ---------------------------------------------------------------------------


def _imported_modules(path: str) -> set[str]:
    with open(path, "r", encoding="utf-8") as handle:
        tree = ast.parse(handle.read(), filename=path)
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                names.add(node.module)
            names.update(alias.name for alias in node.names)
    return names


def test_cold_static_scan_zero_execution_dependency():
    """执行面（aep 分片）与热面账本（event/store.py）不得依赖冷面。

    **口径变更（2026-11-23，人类裁决「冷面必须端到端接线」）**：旧断言「session/** 全树
    不得 import cold」已过时——``session/server.py`` 是**唯一被授权的核入口接线点**，
    它必须拉起冷面生产旁路（见 ``test_cold_wired_into_server_entry``）。本测试改为：

    * ``aep/**``：任何文件 import cold → 失败（执行分片必须独立）；
    * ``event/store.py``：出现 ``cold`` 字样 → 失败（append-only 热面账本独立）；
    * ``session/**``：**仅** ``server.py`` 允许 import cold，其余文件 → 失败。
    """
    with time_wall("cold-static-scan"):
        hits: list[str] = []
        for base in (_AEP_DIR,):
            for dirpath, _dirs, files in os.walk(base):
                if "__pycache__" in dirpath:
                    continue
                for name in files:
                    if not name.endswith(".py"):
                        continue
                    path = os.path.join(dirpath, name)
                    for imported in _imported_modules(path):
                        if "cold" in imported.split("."):
                            hits.append(f"{path}::{imported}")
        for imported in _imported_modules(_EVENT_STORE_PATH):
            if "cold" in imported.split("."):
                hits.append(f"{_EVENT_STORE_PATH}::{imported}")
        assert hits == [], f"aep / event.store must not import cold plane: {hits}"
        with open(_EVENT_STORE_PATH, "r", encoding="utf-8") as handle:
            assert "cold" not in handle.read().lower()

        session_hits: list[str] = []
        sanctioned = os.path.join(_SESSION_DIR, "server.py")
        for dirpath, _dirs, files in os.walk(_SESSION_DIR):
            if "__pycache__" in dirpath:
                continue
            for name in files:
                if not name.endswith(".py"):
                    continue
                path = os.path.join(dirpath, name)
                for imported in _imported_modules(path):
                    if "cold" not in imported.split("."):
                        continue
                    if os.path.abspath(path) != os.path.abspath(sanctioned):
                        session_hits.append(f"{path}::{imported}")
        assert session_hits == [], (
            f"only session/server.py may import cold plane: {session_hits}"
        )


def test_cold_wired_into_server_entry():
    """生产接线正断言：核入口 ``session/server.py`` 必须拉起冷面旁路。

    详见 ``cold/service.py`` 与 ``session/server.py::_start_cold_plane``。
    """
    with open(os.path.join(_SESSION_DIR, "server.py"), "r", encoding="utf-8") as handle:
        source = handle.read()
    assert "cold.service" in source and "ColdPlaneService" in source, (
        "session/server.py must wire the cold plane (ColdPlaneService)"
    )
    assert "EUREKA_COLD_CONSUMER" in source or "cold_consumer_enabled" in source
    assert "cold_plane.stop()" in source, "server must stop the cold plane on exit"



def test_cold_not_loaded_when_importing_event_store_runtime(env):
    _hot, cold, _root = env
    with time_wall("cold-runtime-isolation"):
        code = (
            "import sys;"
            f"sys.path.insert(0, {_MODULES_DIR!r});"
            "import 模块i_EurekaProkaryon.event.store;"
            "print('COLD_LOADED=' + str(any(m == '模块i_EurekaProkaryon.cold'"
            " or m.startswith('模块i_EurekaProkaryon.cold.') for m in sys.modules)))"
        )
        completed = subprocess.run(
            [sys.executable, "-c", code],
            cwd=_REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=20,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        assert completed.returncode == 0, completed.stderr
        assert "COLD_LOADED=False" in completed.stdout, completed.stdout


def _run_write_sequence(db_path: str, cold_path: str | None) -> dict:
    """同一写序列；cold_path != None 时每步之后同步消费冷面。"""
    store = EventStore(db_path)
    cold = ColdStore(cold_path) if cold_path else None
    publisher = OutboxPublisher(store, backoff_ms=0, max_backoff_ms=0)
    consumer = (
        ColdConsumer(cold, OutboxReadSource(store=store))
        if cold is not None
        else None
    )
    try:
        aggregate_id = "ses_" + uuid.uuid4().hex[:20]
        _grant_lease(store, aggregate_id)
        seen: list[dict] = []
        for index in range(10):
            stored = store.append(
                {
                    "event_id": _eid(),
                    "aggregate_id": aggregate_id,
                    "seq": None,
                    "type": "message.user",
                    "data": {"message_id": f"msg_{index}", "role": "user", "text": "x"},
                    "durable": True,
                    "fencing_token": 1,
                    "schema_version": 1,
                }
            )
            seen.append(
                {
                    "seq": stored["seq"],
                    "deduped": stored["deduped"],
                    "appended_at_monotonic": bool(stored["appended_at_ms"] > 0),
                    "row_count": store.count_events(),
                }
            )
            if cold is not None:
                publisher.publish_until_empty()
                consumer.consume_all()
        terminal = store.terminal(aggregate_id, reason="completed", fencing_token=1)
        if cold is not None:
            publisher.publish_until_empty()
            consumer.consume_all()
        return {
            "seen": seen,
            "terminal_seq": terminal["seq"],
            "event_rows": store.count_events(),
            "outbox_rows": store.outbox_count(),
            "cold_rows": cold.count_events() if cold is not None else None,
            "latest_seq": store.latest_seq(aggregate_id),
        }
    finally:
        publisher.close()
        if cold is not None:
            cold.close()
        store.close()


def test_cold_disabled_write_path_is_identical(env):
    _hot, _cold, root = env
    with time_wall("cold-write-path-identical"):
        baseline = _run_write_sequence(os.path.join(root, "baseline.db"), None)
        with_cold = _run_write_sequence(
            os.path.join(root, "with_cold.db"), os.path.join(root, "with_cold_cold.db")
        )
        assert with_cold["seen"] == baseline["seen"]
        assert with_cold["terminal_seq"] == baseline["terminal_seq"] == 10
        assert with_cold["event_rows"] == baseline["event_rows"] == 11
        assert with_cold["outbox_rows"] == baseline["outbox_rows"] == 11
        assert with_cold["latest_seq"] == baseline["latest_seq"] == 10
        # 冷面是旁路副本：事件与 terminal 恰一次
        assert with_cold["cold_rows"] == 11


# ---------------------------------------------------------------------------
# 7. append-only 结构 / 声明状态
# ---------------------------------------------------------------------------


def test_cold_store_is_append_only(env):
    hot, cold, _root = env
    with time_wall("cold-append-only"):
        for name in ("remove", "delete", "purge", "update", "drop", "truncate", "erase"):
            assert not hasattr(ColdStore, name), f"ColdStore must not expose {name}()"
        with open(os.path.join(_MODULE_DIR, "cold", "store.py"), "r", encoding="utf-8") as handle:
            source = handle.read()
        import re

        for pattern in (
            r"(?is)\bDELETE\s+FROM\s+cold_event\b",
            r"(?is)\bUPDATE\s+cold_event\b",
            r"(?is)\bDROP\s+TABLE\s+cold_event\b",
        ):
            assert re.search(pattern, source) is None, pattern


def test_cold_declaration_implemented_and_history_preserved():
    with time_wall("cold-declaration"):
        with open(_COLD_DECLARATION, "r", encoding="utf-8") as handle:
            text = handle.read()
        import re

        blocks = re.findall(r"```json\s*\n(.*?)```", text, re.S)
        payload = None
        for block in blocks:
            parsed = json.loads(block)
            if isinstance(parsed, dict) and "cold_plane_status" in parsed:
                payload = parsed
                break
        assert payload is not None and payload["cold_plane_status"] == "IMPLEMENTED"
        assert payload["blocking_assertions"] == 0
        assert payload["metrics_impact"] == {
            "M1": "none",
            "M2": "none",
            "M3": "none",
            "M4": "none",
        }
        assert "# COLD_NA_DECLARATION · A0 真相冷面 `N/A` 声明" in text

        completed = subprocess.run(
            [sys.executable, _COLD_CHECK],
            cwd=_REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=60,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        assert completed.returncode == 0, completed.stdout + completed.stderr
        report = json.loads(completed.stdout)
        assert report["status"] == "PASS"
        assert report["cold_plane_status"] == "IMPLEMENTED"
        assert report["implementation_present"] is True
        assert report["declaration"]["history"]["preserved"] is True
        assert report["blocking_assertions"] == 0


def test_error_backoff_overflow_guard_regression():
    """F702 事故回归（2026-11-26）：consecutive 极大时 `2**exponent` 不得触发
    `OverflowError: int too large to convert to float`；修复 = cap exponent=30，
    封顶返回 max，正常路径不变（200→400→800→1600→3200→5000）。"""
    from modules.模块i_EurekaProkaryon.cold.service import ColdPlaneService

    svc = ColdPlaneService.__new__(ColdPlaneService)
    svc._error_backoff_ms = 200.0
    svc._max_error_backoff_ms = 5000.0
    # 极大 consecutive：修前会 OverflowError；修后封顶到 max。
    assert svc._error_backoff(2000) == 5000.0
    # 正常路径不变。
    assert [svc._error_backoff(n) for n in (1, 2, 3, 4, 5, 6)] == [
        200.0,
        400.0,
        800.0,
        1600.0,
        3200.0,
        5000.0,
    ]
# ---------------------------------------------------------------------------
# 8. 整会话物理硬删 + 墓碑防复活（K2；人类裁决 2026-12-14）
# ---------------------------------------------------------------------------


def test_cold_purge_deletes_and_tombstone_prevents_revival(env):
    hot, cold, _root = env
    with time_wall("cold-purge-tombstone"):
        agg = _agg()
        other = _agg()
        _seed_session(hot, agg)
        _seed_session(hot, other)
        _publish_all(hot)
        consumer = _consumer(cold, hot)
        consumer.consume_all()
        assert cold.count_events(agg) == 8
        assert cold.count_events(other) == 8
        cursor_before = cold.get_cursor(consumer.consumer_id)

        removed = cold.purge_aggregate(agg)
        assert removed["removed_events"] == 8
        assert cold.count_events(agg) == 0
        assert cold.count_events(other) == 8  # 只删目标
        assert cold.get_cursor(consumer.consumer_id) == cursor_before  # cursor 不动

        # 迟到 ingest：命中墓碑 → skipped_purged（不复活、不抛、游标可前进）。
        late = {
            "event_id": _eid(),
            "aggregate_id": agg,
            "seq": 999,
            "type": "message.user",
            "data": {"message_id": "msg_late", "role": "user", "text": "late"},
            "durable": True,
            "fencing_token": 1,
            "schema_version": 1,
            "appended_at_ms": BASE_MS + 100,
        }
        assert cold.ingest(late) == "skipped_purged"
        assert cold.count_events(agg) == 0  # 未回升

        # 幂等：再次 purge removed=0，不报错。
        assert cold.purge_aggregate(agg)["removed_events"] == 0


def test_cold_purge_sql_only_lives_in_purge_module():
    """静态守卫：DELETE FROM cold_event 只出现在 cold/purge.py（store.py 必须无）。"""
    with time_wall("cold-purge-static"):
        from modules.模块i_EurekaProkaryon.cold import store as cold_store_mod

        needle = "DELETE" + " " + "FROM" + " " + "cold_event"
        assert needle not in open(cold_store_mod.__file__, "r", encoding="utf-8").read()
        cold_dir = os.path.join(_MODULE_DIR, "cold")
        hits = set()
        for dirpath, dirnames, filenames in os.walk(cold_dir):
            dirnames[:] = [d for d in dirnames if d not in ("__pycache__", ".pytest_cache")]
            for name in sorted(filenames):
                if not name.endswith(".py") or name.startswith("test_"):
                    continue
                with open(os.path.join(dirpath, name), "r", encoding="utf-8") as handle:
                    if needle in handle.read():
                        hits.add(os.path.relpath(os.path.join(dirpath, name), cold_dir))
        assert hits == {"purge.py"}, hits

def test_cold_plane_service_purge_not_started(tmp_path):
    """D1：冷面服务未启动 → 不虚构删除成功，返回 skipped。"""
    with time_wall("cold-plane-not-started"):
        from modules.模块i_EurekaProkaryon.cold.service import ColdPlaneService

        svc = ColdPlaneService(str(tmp_path / "prokaryon.db"))
        assert svc.purge_session("ses_notstarted") == {
            "removed_events": 0, "skipped": "cold_plane_not_started"}
        # 与切库互斥锁存在（RLock）。
        assert hasattr(svc, "_purge_lock")

def test_cold_plane_stop_and_reopen_hold_purge_lock(tmp_path, monkeypatch):
    """ND3：stop() 关闭连接与 _reopen_cold() 重开均在 _purge_lock 内（与 purge/rotate 互斥）。"""
    with time_wall("cold-purge-lock-lifecycle"):
        from modules.模块i_EurekaProkaryon.cold import service as cold_service

        svc = cold_service.ColdPlaneService(str(tmp_path / "prokaryon.db"))
        owned = {"stop": None, "reopen": None}

        def spy_close():
            owned["stop"] = bool(getattr(svc._purge_lock, "_is_owned", lambda: False)())

        svc._close_resources = spy_close  # 实例属性遮蔽方法；stop 无线程时走此路径
        svc.stop()
        assert owned["stop"] is True, "stop() 的 _close_resources 必须在 _purge_lock 内"

        class _FakeCold:
            def __init__(self, path, busy_timeout_ms=0):
                owned["reopen"] = bool(getattr(svc._purge_lock, "_is_owned", lambda: False)())
                self.path = path

        monkeypatch.setattr(cold_service, "ColdStore", _FakeCold)
        monkeypatch.setattr(cold_service, "ColdConsumer", lambda *a, **k: object())
        svc._reopen_cold()
        assert owned["reopen"] is True, "_reopen_cold 必须在 _purge_lock 内"
