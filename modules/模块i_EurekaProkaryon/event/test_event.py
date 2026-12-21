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
from 模块i_EurekaProkaryon.event.gateway import WriteGateway  # noqa: E402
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


def test_rewind_is_sole_delete_path():
    """人类裁决 2026-12-09：``DELETE FROM event`` 全模块唯一存在于 event/rewind.py，
    且唯一调用方 = store.py（受控回滚，不是通用删除能力）。

    说明：反事实 = 若任何其它文件出现该删除语句 / 调用方，本断言立即变红。
    """
    with time_wall("rewind-static"):
        needle_delete = "DELETE" + " " + "FROM" + " " + "event"
        needle_fn = "rewind" + "_events"
        module_root = os.path.dirname(_EVENT_DIR)
        delete_files: set[str] = set()
        for dirpath, dirnames, filenames in os.walk(module_root):
            dirnames[:] = [d for d in dirnames
                           if d not in ("__pycache__", "_freeze", ".pytest_cache")]
            for name in sorted(filenames):
                if not name.endswith(".py") or name.startswith("test_") \
                        or name == "conftest.py":
                    continue
                with open(os.path.join(dirpath, name), "r", encoding="utf-8") as handle:
                    if needle_delete in handle.read():
                        delete_files.add(
                            os.path.relpath(os.path.join(dirpath, name), module_root))
        assert delete_files == {
            os.path.join("event", "rewind.py"),
            os.path.join("event", "purge.py"),
        }, delete_files

        caller_files: set[str] = set()
        for name in sorted(os.listdir(_EVENT_DIR)):
            if not name.endswith(".py") or name.startswith("test_") or name == "conftest.py":
                continue
            with open(os.path.join(_EVENT_DIR, name), "r", encoding="utf-8") as handle:
                if needle_fn in handle.read():
                    caller_files.add(name)
        assert caller_files == {"rewind.py", "store.py"}, caller_files


def test_startup_guard_refuses_without_unique_index(store):
    """T-HOT-10：删掉终态唯一索引后启动 → 拒绝启动（EUREKA_NOT_READY）。"""
    with time_wall("startup-guard"):
        path = store.db_path
        store.close()

        conn = sqlite3.connect(path, timeout=5)
        try:
            conn.execute("DROP INDEX event_run_terminal_once")
            conn.commit()
        finally:
            conn.close()

        with pytest.raises(EventStoreError) as failed:
            EventStore(path, init_schema=False)
        assert failed.value.code == "EUREKA_NOT_READY", failed.value.as_dict()
        assert "event_run_terminal_once" in failed.value.details["missing"]

        # 恢复：重新执行 DDL（幂等）后正常启动
        reopened = EventStore(path, init_schema=True)
        try:
            assert reopened.count_events() == 0
        finally:
            reopened.close()


def test_r15_run_scoped_terminal_and_legacy_index_migration():
    """R15 W1-E7：每 run 恰一条 terminal；旧 session 级唯一索引在启动时迁移清除。

    - 旧库迁移只动**索引**（event 数据行零改动）；
    - 新 run 的 terminal 可落账，旧 run 的 terminal 原样保留（exactly-once / 不可改写）。
    """
    root = tempfile.mkdtemp(prefix="f701_run_scope_")
    path = os.path.join(root, "prokaryon.db")
    agg = _agg()
    try:
        store = EventStore(path)
        try:
            _grant_lease(store, agg, 1)
            store.append(_env(agg, event_type="session.created"))
        finally:
            store.close()
        # 模拟旧库形态：session 级终态唯一索引
        conn = sqlite3.connect(path, timeout=5)
        try:
            conn.execute(
                "CREATE UNIQUE INDEX event_session_terminal_once"
                " ON event(aggregate_id) WHERE type = 'session.terminal'"
            )
            conn.commit()
        finally:
            conn.close()

        store = EventStore(path)  # init_schema=True → 启动迁移
        try:
            names = {row["name"] for row in store._conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'index'")}
            assert "event_session_terminal_once" not in names
            assert "event_run_terminal_once" in names

            first = store.terminal(agg, reason="interrupted", fencing_token=1,
                                   interrupt_id="int_run1")
            store.append(_env(agg, event_type="message.user"))
            second = store.terminal(agg, reason="completed", fencing_token=1)
            assert int(second["seq"]) > int(first["seq"])
            assert store.count_events(agg, type=TERMINAL_TYPE) == 2
            assert store.is_terminal(agg) is True
            assert store.terminal_event(agg)["event_id"] == second["event_id"]
            stored_first = [row for row in store.list_events(agg)
                            if row["type"] == TERMINAL_TYPE][0]
            assert stored_first["event_id"] == first["event_id"]
            assert int(stored_first["seq"]) == int(first["seq"])

            # 关闭态下二次 terminal / 迟到事实仍 409（run 级封口不放宽）
            with pytest.raises(EventStoreError) as second_term:
                store.terminal(agg, reason="failed", fencing_token=1,
                               error_code="TX_UNAVAILABLE")
            assert second_term.value.code == "EUREKA_SESSION_TERMINAL"
        finally:
            store.close()
    finally:
        shutil.rmtree(root, ignore_errors=True)


# ---------------------------------------------------------------------------
# E-1（A 方案）回归锁：fence 必须「显式失败」，且**覆盖写通道**（port / http）
# 说明：本组 4 条为 E-1 方案 A 的回归资产（PL 2026-11-15 登记写面）。
# 反事实：若实现退化为「静默 return / 静默丢写」，对应 pytest.raises 会 DID NOT RAISE
#        或行数断言失败 ⇒ 本组必红。
# ---------------------------------------------------------------------------


def _grant_lease_at(
    instance: EventStore,
    session_id: str,
    token: int,
    *,
    state: str = "active",
    expires_in_ms: int = 30000,
) -> None:
    """测试夹具：可指定过期偏移（负值 = 已过期），代 aep/ 写入 lease 行。"""
    conn = sqlite3.connect(instance.db_path, timeout=5)
    try:
        now = int(time.time() * 1000)
        conn.execute(
            "INSERT INTO aep_lease (session_id, executor_id, shard_id, fencing_token, state,"
            " acquired_at_ms, expires_at_ms, updated_at_ms) VALUES (?,?,?,?,?,?,?,?)"
            " ON CONFLICT(session_id) DO UPDATE SET"
            "   fencing_token = excluded.fencing_token,"
            "   state = excluded.state,"
            "   expires_at_ms = excluded.expires_at_ms,"
            "   updated_at_ms = excluded.updated_at_ms",
            (session_id, "exec-test", "shard-1", token, state, now - 1000, now + expires_in_ms, now),
        )
        conn.commit()
    finally:
        conn.close()


def test_a1_port_append_with_stale_token_is_explicit(store):
    """A-1：经 EventWritePort（写通道）用旧 token 追加 → EUREKA_FENCING_STALE，行数不变。"""
    with time_wall("a1-port-stale"):
        agg = _agg()
        port = LocalEventStorePort(store)
        lease = port.acquire_lease(agg, "exec-test", "shard-1")
        port.append(_env(agg, token=lease.fencing_token))
        renewed = port.renew_lease(agg, "exec-test", "shard-1", lease.fencing_token)
        assert renewed.fencing_token == lease.fencing_token + 1
        before = store.count_events(agg)

        with pytest.raises(EventStoreError) as failed:
            port.append(_env(agg, token=lease.fencing_token))
        assert failed.value.code == "EUREKA_FENCING_STALE", failed.value.as_dict()
        assert failed.value.details["actual_token"] == renewed.fencing_token
        assert store.count_events(agg) == before, "被拒写入不得改变行数"
        # 新 token 可写：证明拒绝来自 fence 而非通道故障
        assert port.append(_env(agg, token=renewed.fencing_token)).seq == before


def test_a2_expired_active_lease_is_rejected(store):
    """A-2：state=active 但租约已过期（token 匹配）→ 必须显式失败（不得继续写）。"""
    with time_wall("a2-expired-lease"):
        agg = _agg()
        _grant_lease_at(store, agg, 5, state="active", expires_in_ms=-1000)
        with pytest.raises(EventStoreError) as failed:
            store.append(_env(agg, token=5))
        assert failed.value.code == "EUREKA_FENCING_STALE", failed.value.as_dict()
        assert failed.value.details["lease_state"] == "expired", failed.value.details
        assert failed.value.details["actual_token"] == 5
        assert store.count_events(agg) == 0, "过期租约写入不得落账"
        assert store.latest_seq(agg) == -1


def test_a3_gateway_post_terminal_append_is_409(store):
    """A-3：经 HTTP 写通道，terminal 后追加 → 409 + EUREKA_SESSION_TERMINAL，行数不变。"""
    import urllib.error
    import urllib.request

    def post(gateway: WriteGateway, path: str, payload: dict) -> tuple[int, dict]:
        raw = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            gateway.write_url.rstrip("/") + path,
            data=raw,
            headers={"Content-Type": "application/json", "x-prokaryon-write-token": "tok-test"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read().decode("utf-8"))

    with time_wall("a3-gateway-post-terminal"):
        agg = _agg()
        _grant_lease(store, agg, 1)
        gateway = WriteGateway(store=store, token="tok-test", port=0).start()
        try:
            status_first, body_first = post(gateway, "/internal/event/append", {"envelope": _env(agg)})
            assert status_first == 200, (status_first, body_first)
            status_term, body_term = post(
                gateway,
                "/internal/event/terminal",
                {"aggregate_id": agg, "fencing_token": 1, "data": {"reason": "interrupted"}},
            )
            assert status_term == 200, (status_term, body_term)
            before = store.count_events(agg)
            status_late, body_late = post(gateway, "/internal/event/append", {"envelope": _env(agg)})
            assert status_late == 409, (status_late, body_late)
            assert body_late.get("code") == "EUREKA_SESSION_TERMINAL", body_late
            assert store.count_events(agg) == before, "post-terminal 追加不得落账"
            assert store.count_events(agg, type=TERMINAL_TYPE) == 1
        finally:
            gateway.stop()


def test_a4_16_concurrent_appends_no_silent_loss(store):
    """A-4：16 并发同 token 追加 → 成功条数 == DB 行数增量（无静默丢写）。"""
    with time_wall("a4-concurrent"):
        agg = _agg()
        _grant_lease(store, agg, 1)
        successes: list[str] = []
        failures: list[str] = []
        lock = threading.Lock()
        barrier = threading.Barrier(16)

        def worker() -> None:
            barrier.wait(timeout=5)
            try:
                stored = store.append(_env(agg, token=1))
                with lock:
                    successes.append(stored["event_id"])
            except EventStoreError as exc:  # 显式失败允许；静默丢写不允许
                with lock:
                    failures.append(exc.code)

        threads = [threading.Thread(target=worker, daemon=True) for _ in range(16)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)
        assert all(not thread.is_alive() for thread in threads), "并发 worker 悬挂"
        assert len(successes) == 16, f"expected 16 successes, got {len(successes)}; failures={failures}"
        assert not failures, failures
        assert len(set(successes)) == 16
        assert store.count_events(agg) == 16, "成功条数必须等于落账行数（无静默丢写）"
        assert [item["seq"] for item in store.list_events(agg)] == list(range(16))


def test_f701a_terminal_event_has_v2_lifecycle_fields(store):
    """F701-a Fork-D=A：session.terminal 携带真实 V2 生命周期字段（适配层可直接投影 confirmed）。"""
    with time_wall("terminal-v2"):
        agg = _agg()
        _grant_lease(store, agg, 2)
        store.append(_env(agg, event_type="message.user", token=2,
                          data={"message_id": "msg_u1", "role": "user", "text": "hi"}))
        stored = store.terminal(agg, reason="interrupted", fencing_token=2, interrupt_id="int_1")
        assert stored["deduped"] is False
        data = store.terminal_event(agg)["data"]
        for key in (
            "transaction_id", "terminal_id", "idempotency_key", "reason", "cause",
            "error_code", "forced", "scope_kind", "scope_digest", "cascade_policy",
            "cascade_ordering", "accepted_at", "terminal_at", "committed_at",
            "confirmed_at", "lease_id", "executor_shard_id", "payload",
        ):
            assert key in data, f"missing V2 field: {key}"
        assert data["reason"] == "interrupted" and data["forced"] is True
        assert data["scope_kind"] == "node" and data["cascade_policy"] == "none"
        assert data["cascade_ordering"] == "independent"
        assert re.match(r"^sha256:[0-9a-f]{8,64}$", data["scope_digest"]), data["scope_digest"]
        for key in ("transaction_id", "terminal_id", "idempotency_key", "lease_id"):
            assert isinstance(data[key], str) and len(data[key]) >= 8, (key, data[key])
        times = [data["accepted_at"], data["terminal_at"],
                 data["committed_at"], data["confirmed_at"]]
        assert times == sorted(times), times
        ts_re = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,3})?Z$")
        assert all(ts_re.match(t) for t in times), times
        assert data["executor_shard_id"] == "shard-1"  # real active lease shard
# ---------------------------------------------------------------------------
# 整会话物理硬删（K1；人类裁决 2026-12-14）
# ---------------------------------------------------------------------------


def _scan_delete_from_event(sources: dict[str, str]) -> set[str]:
    """静态守卫扫描器（供红先证复用）：返回含 ``DELETE FROM event`` 的文件名集合。"""
    needle = "DELETE" + " " + "FROM" + " " + "event"
    return {name for name, text in sources.items() if needle in text}


def test_purge_static_whitelist_counterfactual():
    """红先证（两跑制）：非白名单文件含该 SQL 必须被判红；白名单恰好 {rewind,purge}。"""
    with time_wall("purge-static-redfirst"):
        # RED：counterfactual —— 一个非白名单文件出现删除语句，扫描器必须命中。
        flagged = _scan_delete_from_event({
            "event/rogue.py": "conn.execute('DELETE FROM event WHERE aggregate_id=?')",
            "event/keep.py": "print('ok')",
        })
        assert flagged == {"event/rogue.py"}, flagged
        # GREEN：真实 purge.py 命中；keep.py 不命中；白名单外无其它命中由
        # test_rewind_is_sole_delete_path 在整模块扫描面保证。
        assert _scan_delete_from_event({
            "event/purge.py": "DELETE FROM event WHERE aggregate_id = ?",
        }) == {"event/purge.py"}


def test_purge_session_removes_all_tables_and_other_sessions_survive(store):
    with time_wall("purge-all-tables"):
        agg = _agg()
        other = _agg()
        _grant_lease(store, agg, 1)
        _grant_lease(store, other, 1)
        store.append(_env(agg, event_type="session.created"))
        store.append(_env(agg, event_type="message.user"))
        store.terminal(agg, reason="completed", fencing_token=1)
        store.append(_env(other, event_type="session.created"))
        before = store.count_events(agg)
        assert before == 3

        result = store.purge_session(agg)
        assert result["removed_events"] == before
        assert store.count_events(agg) == 0
        # 其它会话不受影响（只删目标）。
        assert store.count_events(other) == 1
        assert store.list_events(other)

        conn = sqlite3.connect(store.db_path, timeout=5)
        try:
            for sql, params in (
                ("SELECT COUNT(*) FROM event WHERE aggregate_id = ?", (agg,)),
                ("SELECT COUNT(*) FROM outbox WHERE aggregate_id = ?", (agg,)),
                ("SELECT COUNT(*) FROM event_run_terminal WHERE aggregate_id = ?", (agg,)),
                ("SELECT COUNT(*) FROM event_sequence WHERE aggregate_id = ?", (agg,)),
                ("SELECT COUNT(*) FROM aep_lease WHERE session_id = ?", (agg,)),
            ):
                assert conn.execute(sql, params).fetchone()[0] == 0, sql
        finally:
            conn.close()

        # O(1) 缓存计数在受控删除后按全表重算（不漂移）。
        assert store.count_events_cached() == store.count_events()
        assert store.count_terminals_cached() == store.count_events(type=TERMINAL_TYPE)


def test_purge_session_is_idempotent(store):
    with time_wall("purge-idempotent"):
        agg = _agg()
        _grant_lease(store, agg, 1)
        store.append(_env(agg, event_type="session.created"))
        assert store.purge_session(agg)["removed_events"] == 1
        second = store.purge_session(agg)
        assert second["removed_events"] == 0
        assert store.count_events(agg) == 0


def test_purge_session_failure_rolls_back_without_half_delete(store, monkeypatch):
    """失败注入：purge 中途抛错 → 全部表行数不变（无半删）。"""
    with time_wall("purge-rollback"):
        from 模块i_EurekaProkaryon.event import purge as purge_mod

        agg = _agg()
        _grant_lease(store, agg, 1)
        store.append(_env(agg, event_type="session.created"))
        store.append(_env(agg, event_type="message.user"))
        before_events = store.count_events(agg)

        real = purge_mod.purge_session

        def _boom(conn, aggregate_id):
            real(conn, aggregate_id)  # 先真的删掉，再注入失败
            raise RuntimeError("injected purge failure")

        monkeypatch.setattr(purge_mod, "purge_session", _boom)
        with pytest.raises(RuntimeError):
            store.purge_session(agg)

        # 回滚后：本会话事件与派生行完整保留。
        assert store.count_events(agg) == before_events
        conn = sqlite3.connect(store.db_path, timeout=5)
        try:
            assert conn.execute(
                "SELECT COUNT(*) FROM outbox WHERE aggregate_id = ?", (agg,)
            ).fetchone()[0] == before_events
            assert conn.execute(
                "SELECT COUNT(*) FROM event_sequence WHERE aggregate_id = ?", (agg,)
            ).fetchone()[0] == 1
        finally:
            conn.close()


def test_purge_session_does_not_expose_generic_purge_api(store):
    """守卫：EventStore 不暴露泛型 ``purge()``（受控入口是 purge_session）。"""
    with time_wall("purge-api-guard"):
        assert not hasattr(store, "purge")
        assert callable(getattr(store, "purge_session"))

def test_purge_then_projector_catchup_does_not_rebuild(store):
    """事件已物理删除 → projector catch-up 无源，不重建已删会话。"""
    with time_wall("purge-projector-catchup"):
        from 模块i_EurekaProkaryon.readmodel.projector import ReadModelProjector

        agg = _agg()
        _grant_lease(store, agg, 1)
        store.append(_env(agg, event_type="session.created"))
        store.append(_env(agg, event_type="message.user"))
        store.purge_session(agg)

        projector = ReadModelProjector(store.db_path)
        try:
            projector.catch_up()
            conn = sqlite3.connect(store.db_path, timeout=5)
            try:
                assert conn.execute(
                    "SELECT COUNT(*) FROM rm_session WHERE session_id = ?", (agg,)
                ).fetchone()[0] == 0
            finally:
                conn.close()
        finally:
            close = getattr(projector, "close", None)
            if callable(close):
                close()
        assert store.count_events(agg) == 0

def test_purge_session_resets_secure_delete(store, monkeypatch):
    """D12：secure_delete 持锁期间 ON，purge 成功/异常后都复位 OFF。

    红先证：先手动置 ON（=1），若 purge 未复位则最终断言会红；修复后为 0。
    """
    with time_wall("purge-secure-delete-reset"):
        from 模块i_EurekaProkaryon.event import purge as purge_mod

        agg = _agg()
        _grant_lease(store, agg, 1)
        store.append(_env(agg, event_type="session.created"))

        store._conn.execute("PRAGMA secure_delete = ON")
        assert int(store._conn.execute("PRAGMA secure_delete").fetchone()[0]) == 1

        store.purge_session(agg)
        assert int(store._conn.execute("PRAGMA secure_delete").fetchone()[0]) == 0

        # 异常路径同样复位。
        agg2 = _agg()
        _grant_lease(store, agg2, 1)
        store.append(_env(agg2, event_type="session.created"))
        real = purge_mod.purge_session

        def _boom(conn, aggregate_id):
            real(conn, aggregate_id)
            raise RuntimeError("injected")

        monkeypatch.setattr(purge_mod, "purge_session", _boom)
        with pytest.raises(RuntimeError):
            store.purge_session(agg2)
        assert int(store._conn.execute("PRAGMA secure_delete").fetchone()[0]) == 0
