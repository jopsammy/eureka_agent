"""event 契约测试（T-HOT-1..10，正例 + 五个反例）。

跑法（本目录）：

    python -m pytest "<repo>/modules/模块i_EurekaProkaryon/event" -q

时间墙（代码级，非仅外部 shell）：每用例 ≤30s（watchdog 到点向测试线程注入
``WallTimeout``）；整轮 ≤120s（module autouse fixture 末检）。stall 30s 即失败退出。

隔离：每用例 ``tempfile.mkdtemp`` 独立 DB，``finally`` 关闭连接 + 删目录。

测试内的 lease 行由 ``_grant_lease`` 直接写 ``aep_lease``——它是 ``aep/``（A0-EXEC）的
DDL 与写者，本包只读消费其 fencing 门；这里仅作**测试夹具**，不引入任何产品 API。
"""

from __future__ import annotations

import contextlib
import ctypes
import json
import os
import re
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

from 模块i_EurekaProkaryon.event.port import (  # noqa: E402
    AppendResult,
    EventWritePort,
    LocalEventStorePort,
)
from 模块i_EurekaProkaryon.event.store import (  # noqa: E402
    FORBIDDEN_API_NAMES,
    TERMINAL_TYPE,
    EventStore,
    EventStoreError,
)

CASE_WALL_S = 30.0
ROUND_WALL_S = 120.0
_EVENT_DIR = os.path.dirname(os.path.abspath(__file__))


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
    if result > 1:  # 不应发生；回滚以免误伤其他线程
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
        assert elapsed <= seconds, f"WALL[{label}] elapsed {elapsed:.2f}s > {seconds:.1f}s (stall/timeout)"


@pytest.fixture(scope="module", autouse=True)
def _round_wall():
    started = time.monotonic()
    yield
    elapsed = time.monotonic() - started
    assert elapsed <= ROUND_WALL_S, f"ROUND WALL exceeded: {elapsed:.2f}s > {ROUND_WALL_S:.1f}s"


# ---------------------------------------------------------------------------
# 夹具与构造器
# ---------------------------------------------------------------------------


@pytest.fixture()
def store():
    root = tempfile.mkdtemp(prefix="f701_event_")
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


def _eid() -> str:
    return "evt_" + uuid.uuid4().hex[:20]


def _grant_lease(instance: EventStore, session_id: str, token: int, state: str = "active") -> None:
    """测试夹具：代 aep/ 写入 lease 行（本包不提供该 API）。"""
    conn = sqlite3.connect(instance.db_path, timeout=5)
    try:
        now = int(time.time() * 1000)
        conn.execute(
            "INSERT INTO aep_lease (session_id, executor_id, shard_id, fencing_token, state,"
            " acquired_at_ms, expires_at_ms, updated_at_ms) VALUES (?,?,?,?,?,?,?,?)"
            " ON CONFLICT(session_id) DO UPDATE SET"
            "   fencing_token = excluded.fencing_token,"
            "   state = excluded.state,"
            "   updated_at_ms = excluded.updated_at_ms",
            (session_id, "exec-test", "shard-1", token, state, now, now + 30000, now),
        )
        conn.commit()
    finally:
        conn.close()


def _env(
    aggregate_id: str,
    *,
    event_id: str | None = None,
    seq: int | None = None,
    event_type: str = "message.created",
    data: dict | None = None,
    token: int = 1,
    **extra,
) -> dict:
    envelope = {
        "event_id": event_id or _eid(),
        "aggregate_id": aggregate_id,
        "seq": seq,
        "type": event_type,
        "data": {"message_id": "msg_1"} if data is None else data,
        "durable": True,
        "causation_id": None,
        "correlation_id": None,
        "fencing_token": token,
        "schema_version": 1,
        "appended_at_ms": None,
    }
    envelope.update(extra)
    return envelope


# ---------------------------------------------------------------------------
# 正例
# ---------------------------------------------------------------------------


def test_append_list_replay_roundtrip(store):
    with time_wall("roundtrip"):
        agg = _agg()
        _grant_lease(store, agg, 1)

        ids = [_eid() for _ in range(3)]
        for index, event_id in enumerate(ids):
            stored = store.append(
                _env(agg, event_id=event_id, data={"message_id": f"msg_{index}"})
            )
            assert stored["seq"] == index
            assert stored["deduped"] is False
            assert stored["durable"] is True

        listed = store.list_events(agg)
        assert [item["event_id"] for item in listed] == ids
        assert [item["seq"] for item in listed] == [0, 1, 2]
        assert [item["data"]["message_id"] for item in listed] == ["msg_0", "msg_1", "msg_2"]
        assert store.replay(agg) == listed
        assert store.latest_seq(agg) == 2
        assert store.count_events(agg) == 3
        assert store.get_event(ids[1]) == listed[1]
        assert store.read_aggregate(agg, after_seq=0) == listed[1:]


def test_seq_is_contiguous_per_aggregate(store):
    """T-HOT-1：连续 append N 条，seq = 0..N-1 无空洞。"""
    with time_wall("seq-contiguous"):
        agg = _agg()
        _grant_lease(store, agg, 1)
        for index in range(25):
            stored = store.append(_env(agg))
            assert stored["seq"] == index, f"seq hole at {index}: got {stored['seq']}"
        assert [item["seq"] for item in store.list_events(agg)] == list(range(25))
        assert store.latest_seq(agg) == 24


def test_event_id_dedupe_is_idempotent(store):
    """T-HOT-2：同 event_id 同载荷重复提交 → deduped=True，不增行、不改 seq。"""
    with time_wall("dedupe"):
        agg = _agg()
        _grant_lease(store, agg, 1)
        envelope = _env(agg, event_id=_eid(), data={"message_id": "msg_same"})

        first = store.append(envelope)
        second = store.append(dict(envelope))

        assert first["deduped"] is False
        assert second["deduped"] is True
        assert second["seq"] == first["seq"] == 0
        assert second["event_id"] == first["event_id"]
        assert store.count_events(agg) == 1
        assert store.latest_seq(agg) == 0


def test_port_append_and_lease_are_real(store):
    """本轮：LocalEventStorePort 的 lease 三方法已真实现（不再是 NotImplementedError）。"""
    with time_wall("port"):
        agg = _agg()
        port = LocalEventStorePort(store)
        assert isinstance(port, EventWritePort)

        lease = port.acquire_lease(agg, "exec-test", "shard-1")
        assert lease.fencing_token == 1 and lease.state == "active"
        result = port.append(_env(agg, token=lease.fencing_token))
        assert isinstance(result, AppendResult)
        assert result.as_dict() == {
            "event_id": result.event_id,
            "aggregate_id": agg,
            "seq": 0,
            "appended_at_ms": result.appended_at_ms,
            "deduped": False,
        }

        renewed = port.renew_lease(agg, "exec-test", "shard-1", lease.fencing_token)
        assert renewed.fencing_token == lease.fencing_token + 1
        with pytest.raises(EventStoreError) as stale:
            port.renew_lease(agg, "exec-test", "shard-1", lease.fencing_token)
        assert stale.value.code == "EUREKA_FENCING_STALE"

        released = port.release_lease(agg, "exec-test", "shard-1", renewed.fencing_token)
        assert released.state == "released"
        with pytest.raises(EventStoreError) as no_token_acquire:
            port.acquire_lease(agg, "exec-test", "shard-1", fencing_token=1)
        assert no_token_acquire.value.code == "EUREKA_BAD_REQUEST"


def test_replay_is_byte_identical_across_runs(store):
    """T-HOT-9：同事件集重放两次，内容与 seq 完全一致（逐字节）。"""
    with time_wall("replay-determinism"):
        agg = _agg()
        _grant_lease(store, agg, 1)
        for index in range(6):
            store.append(_env(agg, data={"index": index, "nested": {"b": 2, "a": 1}}))

        first = store.replay_bytes(agg)
        second = store.replay_bytes(agg)
        assert isinstance(first, bytes)
        assert first == second, "replay must be byte-identical"

        decoded = json.loads(first.decode("utf-8"))
        assert [item["seq"] for item in decoded] == list(range(6))
        assert first.decode("utf-8").startswith("[")


def test_causation_id_must_reference_existing_event(store):
    """T-HOT-8：causation_id 指向不存在事件 → 400；指向已存在 → 通过。"""
    with time_wall("causation"):
        agg = _agg()
        _grant_lease(store, agg, 1)
        root = store.append(_env(agg, event_type="session.created"))

        with pytest.raises(EventStoreError) as failed:
            store.append(_env(agg, causation_id=_eid()))
        assert failed.value.code == "EUREKA_BAD_REQUEST"
        assert failed.value.details["causation_id"].startswith("evt_")
        assert store.count_events(agg) == 1

        linked = store.append(_env(agg, causation_id=root["event_id"], correlation_id="corr_1"))
        assert linked["causation_id"] == root["event_id"]
        assert store.count_events(agg) == 2


# ---------------------------------------------------------------------------
# 反例（必须真跑出预期失败语义）
# ---------------------------------------------------------------------------


def test_reverse_duplicate_event_id_with_different_payload(store):
    """反例 ① T-HOT-3：同 event_id 异载荷 → EUREKA_EVENT_ID_CONFLICT，行数不变。"""
    with time_wall("reverse-id-conflict"):
        agg = _agg()
        _grant_lease(store, agg, 1)
        event_id = _eid()
        store.append(_env(agg, event_id=event_id, data={"message_id": "msg_a"}))

        with pytest.raises(EventStoreError) as failed:
            store.append(_env(agg, event_id=event_id, data={"message_id": "msg_b"}))

        assert failed.value.code == "EUREKA_EVENT_ID_CONFLICT", failed.value.as_dict()
        assert "data" in failed.value.details["conflict_fields"]
        assert failed.value.details["event_id"] == event_id
        assert store.count_events(agg) == 1
        assert store.latest_seq(agg) == 0


def test_reverse_seq_conflict(store):
    """反例 ② T-HOT seq 冲突：显式 seq 与 per-aggregate 下一序号不符 → EUREKA_SEQ_GAP。"""
    with time_wall("reverse-seq-gap"):
        agg = _agg()
        _grant_lease(store, agg, 1)
        store.append(_env(agg))

        with pytest.raises(EventStoreError) as duplicate_seq:
            store.append(_env(agg, seq=0))
        assert duplicate_seq.value.code == "EUREKA_SEQ_GAP", duplicate_seq.value.as_dict()
        assert duplicate_seq.value.details == {
            "aggregate_id": agg,
            "expected_seq": 1,
            "supplied_seq": 0,
        }

        with pytest.raises(EventStoreError) as future_seq:
            store.append(_env(agg, seq=7))
        assert future_seq.value.code == "EUREKA_SEQ_GAP"
        assert future_seq.value.details["expected_seq"] == 1

        assert store.count_events(agg) == 1
        assert store.latest_seq(agg) == 0


def test_reverse_stale_fencing_token_is_explicit_failure(store):
    """反例 ③ T-HOT-4：旧 fencing token 写入 → EUREKA_FENCING_STALE，不落账、不静默。"""
    with time_wall("reverse-fencing"):
        agg = _agg()
        _grant_lease(store, agg, 2)  # 当前 holder = token 2

        with pytest.raises(EventStoreError) as failed:
            store.append(_env(agg, token=1))  # 旧 token
        assert failed.value.code == "EUREKA_FENCING_STALE", failed.value.as_dict()
        assert failed.value.details == {
            "aggregate_id": agg,
            "expected_token": 1,
            "actual_token": 2,
            "lease_state": "active",
        }
        assert store.count_events(agg) == 0
        assert store.latest_seq(agg) == -1

        # 非 active lease 同样显式失败
        _grant_lease(store, agg, 3, state="draining")
        with pytest.raises(EventStoreError) as draining:
            store.append(_env(agg, token=3))
        assert draining.value.code == "EUREKA_FENCING_STALE"
        assert draining.value.details["lease_state"] == "draining"

        # 无 lease 行 = missing（同样失败，不得当成 token 1 放行）
        orphan = _agg()
        with pytest.raises(EventStoreError) as missing:
            store.append(_env(orphan, token=1))
        assert missing.value.code == "EUREKA_FENCING_STALE"
        assert missing.value.details["lease_state"] == "missing"
        assert store.count_events(orphan) == 0

        # 正确 token（lease 重新 active）落账
        _grant_lease(store, agg, 4)
        accepted = store.append(_env(agg, token=4))
        assert accepted["seq"] == 0


def test_reverse_second_session_terminal(store):
    """反例 ④ T-HOT-5 / T-HOT-6：第二次 terminal → EUREKA_SESSION_TERMINAL，总行数 = 1。"""
    with time_wall("reverse-terminal"):
        agg = _agg()
        _grant_lease(store, agg, 1)
        store.append(_env(agg))

        first = store.terminal(agg, reason="interrupted", fencing_token=1, interrupt_id="int_1")
        assert first["type"] == TERMINAL_TYPE
        assert first["data"]["terminal_seq"] == first["seq"] == 1
        assert first["data"]["session_id"] == agg
        assert store.terminal_event(agg)["event_id"] == first["event_id"]
        assert store.count_events(agg, type=TERMINAL_TYPE) == 1

        with pytest.raises(EventStoreError) as second:
            store.terminal(agg, reason="completed", fencing_token=1, event_id=_eid())
        assert second.value.code == "EUREKA_SESSION_TERMINAL", second.value.as_dict()
        assert second.value.details["aggregate_id"] == agg
        assert store.count_events(agg, type=TERMINAL_TYPE) == 1

        # terminal 后任意 append（非 terminal type）也必须失败
        with pytest.raises(EventStoreError) as post:
            store.append(_env(agg))
        assert post.value.code == "EUREKA_SESSION_TERMINAL"
        assert store.count_events(agg) == 2  # 1 条 message.created + 1 条 terminal
        assert store.latest_seq(agg) == 1


def test_reverse_no_delete_api_exists(store):
    """反例 ⑤ T-HOT-7：公开 API 无删除入口 → 访问即 AttributeError。"""
    with time_wall("reverse-no-delete-api"):
        for name in FORBIDDEN_API_NAMES:
            with pytest.raises(AttributeError):
                getattr(store, name)
            assert not hasattr(EventStore, name), f"EventStore must not expose {name}()"
        assert not any(hasattr(store, name) for name in FORBIDDEN_API_NAMES)


def test_static_scan_no_delete_or_update_on_event(store):
    """T-HOT-7：静态扫描源码无 ``DELETE FROM event`` / ``UPDATE event`` / ``DROP TABLE event``。"""
    with time_wall("static-scan"):
        patterns = (
            re.compile(r"(?is)\bDELETE\s+FROM\s+event\b"),
            re.compile(r"(?is)\bUPDATE\s+event\b"),
            re.compile(r"(?is)\bDROP\s+TABLE\s+event\b"),
        )
        targets = ["store.py", "lease.py", "gateway.py", "port.py", "__init__.py", "ddl.sql"]
        for name in targets:
            path = os.path.join(_EVENT_DIR, name)
            with open(path, "r", encoding="utf-8") as handle:
                source = handle.read()
            for pattern in patterns:
                match = pattern.search(source)
                assert match is None, f"{name} contains forbidden SQL: {match.group(0) if match else ''}"


def test_startup_guard_refuses_without_unique_index(store):
    """T-HOT-10：删掉终态唯一索引后启动 → 拒绝启动（EUREKA_NOT_READY）。"""
    with time_wall("startup-guard"):
        path = store.db_path
        store.close()

        conn = sqlite3.connect(path, timeout=5)
        try:
            conn.execute("DROP INDEX event_session_terminal_once")
            conn.commit()
        finally:
            conn.close()

        with pytest.raises(EventStoreError) as failed:
            EventStore(path, init_schema=False)
        assert failed.value.code == "EUREKA_NOT_READY", failed.value.as_dict()
        assert "event_session_terminal_once" in failed.value.details["missing"]

        # 恢复：重新执行 DDL（幂等）后正常启动
        reopened = EventStore(path, init_schema=True)
        try:
            assert reopened.count_events() == 0
        finally:
            reopened.close()
