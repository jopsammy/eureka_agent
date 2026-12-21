"""readmodel 契约测试（A0-READ：派生正确性 / 删除后可重建 / 无权威写回 / 幂等 / 乱序）。

基础判据来源：``contracts/readmodel_contract@0.md`` §七

    T-READ-1 全量重建两次，rebuild_hash 三次一致
    T-READ-2 删除全部 rm_* 后重建，行数与内容与删除前一致
    T-READ-3 服务连接 PRAGMA query_only = 1；对 rm_* 的 INSERT 抛错
    T-READ-4 静态扫描 readmodel/** 无对 event / event_sequence / aep_lease 的 DML
    T-READ-5 乱序事件被跳过且 rm_watermark 不回退
    T-READ-6 滞后 ≤ 1000ms —— **属运行期测量项**，本包不启实例（见 README「未覆盖」）

跑法（仓库根 ``d:\\eureka_agent``）：

    python -m pytest "modules/模块i_EurekaProkaryon/readmodel" -q

时间墙（代码级，非仅外部 shell）：每用例 ≤30s（watchdog 到点向测试线程注入
``WallTimeout``）；整轮 ≤180s（module autouse fixture 末检）。

隔离：每用例 ``tempfile.mkdtemp`` 独立 DB，``finally`` 关闭连接 + 删目录。
测试用**真实** ``event.store.EventStore`` 写账本（真实包，非仿真）。

A1 缺陷修复用例（2026-11-11 AR0-5）：原实现只消费 ``message.created`` / ``part.created``，
而执行面实际落 ``message.user`` / ``message.assistant`` / ``part.text`` / ``tool.call`` /
``tool.result``，导致 ``rm_message=0`` / ``rm_part=0``。新增 A1 映射用例 + 端到端读回用例。
"""

from __future__ import annotations

import ast
import contextlib
import ctypes
import hashlib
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

_REPO_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)
_MODULES_DIR = os.path.join(_REPO_ROOT, "modules")
for _path in (_REPO_ROOT, _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from modules.模块i_EurekaProkaryon.event.store import EventStore  # noqa: E402
from modules.模块i_EurekaProkaryon.readmodel.projector import (  # noqa: E402
    ProjectionError,
    ReadModelProjector,
    StoreReadAdapter,
)
from modules.模块i_EurekaProkaryon.readmodel.query import (  # noqa: E402
    ReadModelQuery,
)

CASE_WALL_S = 30.0
ROUND_WALL_S = 180.0
_READMODEL_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECTOR_PATH = os.path.join(_READMODEL_DIR, "projector.py")
_QUERY_PATH = os.path.join(_READMODEL_DIR, "query.py")
_MODULE_DIR = os.path.dirname(_READMODEL_DIR)
_ARMS_DIR = os.path.join(_MODULE_DIR, "arms")
_SESSION_DIR = os.path.join(_MODULE_DIR, "session")
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
_EVIDENCE_DIR = os.path.join(
    _REPO_ROOT, "test_reports", "f701_eureka_prokaryon", "run_e0c", "ar05"
)

_LEDGER_DML_RE = re.compile(
    r"(?is)\b(?:insert\s+into|update|delete\s+from|drop\s+table|alter\s+table)"
    r"\s+[\"'`\[]?(event|event_sequence|aep_lease)\b"
)
_FORBIDDEN_CALL_ATTRS = frozenset(
    {
        "append",
        "terminal",
        "acquire_lease",
        "renew_lease",
        "release_lease",
        "purge",
        "truncate",
    }
)


# ---------------------------------------------------------------------------
# 代码级时间墙
# ---------------------------------------------------------------------------


class WallTimeout(BaseException):
    """越过代码级时间墙（BaseException：不被被测代码的 ``except Exception`` 吞掉）。"""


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
def env():
    """(EventStore, db_path, tmp_root)；每用例独立临时 DB，``finally`` 清理。"""
    root = tempfile.mkdtemp(prefix="f701_readmodel_")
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
    """测试夹具：代 ``aep/``（A0-EXEC）写 lease 行；本包无该 API。"""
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


BASE_MS = 1_700_000_000_000


def _seed(store: EventStore, agg: str, *, token: int = 1) -> dict:
    """写一条会话的完整事件序列：created → busy → msg/part(创建+更新) → msg → 未知 → terminal。"""
    _grant_lease(store, agg, token)
    seeded: dict = {"agg": agg}

    def put(event_type: str, data: dict) -> dict:
        return store.append(
            {
                "event_id": _eid(),
                "aggregate_id": agg,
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

    seeded["created"] = put(
        "session.created",
        {"session_id": agg, "agent": "eureka", "created_at_ms": BASE_MS},
    )
    seeded["busy"] = put("session.state_changed", {"state": "busy", "version": 1})
    seeded["msg_user"] = put(
        "message.created",
        {"message_id": f"msg_{agg[-8:]}_u", "role": "user", "seq": 0, "created_at_ms": BASE_MS + 1},
    )
    seeded["part_text"] = put(
        "part.created",
        {
            "part_id": f"prt_{agg[-8:]}_1",
            "message_id": f"msg_{agg[-8:]}_u",
            "type": "text",
            "seq": 0,
            "data": {"text": "hello readmodel"},
        },
    )
    seeded["part_text_updated"] = put(
        "part.updated",
        {
            "part_id": f"prt_{agg[-8:]}_1",
            "message_id": f"msg_{agg[-8:]}_u",
            "type": "text",
            "seq": 0,
            "data": {"text": "hello readmodel v2"},
        },
    )
    seeded["msg_assistant"] = put(
        "message.created",
        {
            "message_id": f"msg_{agg[-8:]}_a",
            "role": "assistant",
            "seq": 1,
            "created_at_ms": BASE_MS + 2,
        },
    )
    seeded["part_tool"] = put(
        "part.created",
        {
            "part_id": f"prt_{agg[-8:]}_2",
            "message_id": f"msg_{agg[-8:]}_a",
            "type": "text",
            "seq": 0,
            "data": {"text": "world"},
        },
    )
    seeded["unknown"] = put("tool.requested", {"tool": "read", "path": "x"})
    seeded["terminal"] = store.terminal(
        agg, reason="completed", fencing_token=token, final_message_id=f"msg_{agg[-8:]}_a"
    )
    return seeded


def _make(store: EventStore, root: str) -> tuple[ReadModelProjector, ReadModelQuery]:
    log_path = os.path.join(root, "rebuild_log", "readmodel_rebuild.jsonl")
    projector = ReadModelProjector(store.db_path, rebuild_log_path=log_path)
    query = ReadModelQuery(store.db_path)
    return projector, query


A1_PROMPT = 'Use the f701_echo tool with value "ping", then reply DONE'
A1_ASSISTANT_TEXT = "DONE"


def _seed_a1(store: EventStore, agg: str, *, token: int = 1) -> dict:
    """A1 执行面真实事件序列（``message.user`` / ``message.assistant`` / ``part.text`` /
    ``tool.call`` / ``tool.result`` + ``session.created`` / ``session.terminal``）。"""
    _grant_lease(store, agg, token)
    user_mid = f"msg_{agg[-8:]}_u"
    asst_mid = f"msg_{agg[-8:]}_a"
    seeded: dict = {"agg": agg, "user_mid": user_mid, "assistant_mid": asst_mid}

    def put(event_type: str, data: dict) -> dict:
        return store.append(
            {
                "event_id": _eid(),
                "aggregate_id": agg,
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

    seeded["created"] = put(
        "session.created",
        {"session_id": agg, "agent": "eureka", "created_at_ms": BASE_MS},
    )
    seeded["user"] = put(
        "message.user",
        {"message_id": user_mid, "role": "user", "text": A1_PROMPT,
         "parts": None, "delivery": "immediate"},
    )
    seeded["assistant"] = put(
        "message.assistant",
        {"message_id": asst_mid, "role": "assistant", "created_at_ms": BASE_MS + 1,
         "text": A1_ASSISTANT_TEXT, "model": "deepseek-flash",
         "usage": {"prompt_tokens": 11, "completion_tokens": 3, "total_tokens": 14},
         "latency_ms": 7, "http_status": 200,
         "tool_calls": [{"tool_call_id": "call_fake_echo_1", "name": "f701_echo",
                         "arguments": "{\"text\": \"ping\"}"}],
         "tool_intent": True},
    )
    seeded["tool_call"] = put(
        "tool.call",
        {"message_id": asst_mid, "tool_call_id": "call_fake_echo_1",
         "name": "f701_echo", "arguments": "{\"text\": \"ping\"}"},
    )
    seeded["tool_result"] = put(
        "tool.result",
        {"message_id": asst_mid, "tool_call_id": "call_fake_echo_1",
         "name": "f701_echo", "ok": True,
         "content": {"text": "ping"}, "error_code": None},
    )
    seeded["part_text"] = put(
        "part.text",
        {"message_id": asst_mid, "part_id": f"prt_{agg[-8:]}_t",
         "type": "text", "text": A1_ASSISTANT_TEXT},
    )
    seeded["terminal"] = store.terminal(
        agg, reason="completed", fencing_token=token, final_message_id=asst_mid
    )
    return seeded



def _read_rebuild_log(projector: ReadModelProjector) -> list[dict]:
    with open(projector.rebuild_log_path, "r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


# ---------------------------------------------------------------------------
# 1. 派生正确性（§三）
# ---------------------------------------------------------------------------


def test_projection_fields_match_event_stream(env):
    """给定事件序列 → 投影字段逐条断言（session / message / part / terminal / watermark）。"""
    store, _db_path, root = env
    with time_wall("projection-fields"):
        seeded = _seed(store, _agg())
        projector, query = _make(store, root)
        try:
            # 真实 event 包读侧适配器（只读方法）驱动增量投影
            adapter = StoreReadAdapter(store)
            projector._source = adapter  # noqa: SLF001 - 测试注入只读适配器
            result = projector.catch_up()
            assert result == {"applied": 9, "skipped_out_of_order": 0}, result

            agg = seeded["agg"]
            state = query.get_state(agg)
            assert state is not None
            assert state["state"] == "terminal"
            assert state["version"] == 1
            assert state["seq"] == 8  # 9 条事件 seq 0..8
            assert state["agent"] == "eureka"
            assert state["created_at_ms"] == BASE_MS
            assert state["terminal_reason"] == "completed"
            assert state["terminal_event_id"] == seeded["terminal"]["event_id"]
            assert state["terminal_seq"] == 8
            assert state["final_message_id"] == f"msg_{agg[-8:]}_a"
            assert state["watermark_seq"] == 8
            assert state["updated_at_ms"] == state["terminal_at_ms"]
            assert state["not_projected"] == [
                "fencing_token",
                "executor_shard_id",
                "executor_pid",
                "active_message_id",
            ]

            page = query.list_messages(agg)
            assert page is not None and page["session_id"] == agg
            assert [m["role"] for m in page["messages"]] == ["user", "assistant"]
            assert [m["seq"] for m in page["messages"]] == [0, 1]
            user_msg = page["messages"][0]
            assert user_msg["created_at_ms"] == BASE_MS + 1
            assert len(user_msg["parts"]) == 1
            # part.updated 覆盖同 part_id（upsert，§三）
            assert user_msg["parts"][0]["part_id"] == f"prt_{agg[-8:]}_1"
            assert user_msg["parts"][0]["data"] == {"text": "hello readmodel v2"}
            assert page["messages"][1]["parts"][0]["data"] == {"text": "world"}

            listed = query.list_sessions()
            assert [s["session_id"] for s in listed["sessions"]] == [agg]
            assert listed["next_cursor"] is None
            assert query.watermarks() == {agg: 8}

            hits = query.search_min("readmodel", session_id=agg)
            assert len(hits) == 1
            assert hits[0]["part_id"] == f"prt_{agg[-8:]}_1"
            assert "readmodel v2" in hits[0]["snippet"]
        finally:
            query.close()
            projector.close()


def test_unknown_event_only_advances_watermark(env):
    """§三「其它」：只推进 rm_watermark，不建表。"""
    store, _db_path, root = env
    with time_wall("unknown-event"):
        agg = _agg()
        _grant_lease(store, agg)
        store.append(
            {
                "event_id": _eid(),
                "aggregate_id": agg,
                "seq": None,
                "type": "session.created",
                "data": {"session_id": agg, "created_at_ms": BASE_MS},
                "durable": True,
                "causation_id": None,
                "correlation_id": None,
                "fencing_token": 1,
                "schema_version": 1,
                "appended_at_ms": None,
            }
        )
        store.append(
            {
                "event_id": _eid(),
                "aggregate_id": agg,
                "seq": None,
                "type": "tool.requested",
                "data": {"tool": "bash"},
                "durable": True,
                "causation_id": None,
                "correlation_id": None,
                "fencing_token": 1,
                "schema_version": 1,
                "appended_at_ms": None,
            }
        )
        projector, query = _make(store, root)
        try:
            assert projector.catch_up() == {"applied": 2, "skipped_out_of_order": 0}
            snapshot = projector.snapshot()
            assert snapshot["rm_watermark"] == [{"aggregate_id": agg, "projected_seq": 1}]
            assert snapshot["rm_message"] == []
            assert snapshot["rm_part"] == []
            assert snapshot["rm_terminal"] == []
            assert query.get_state(agg)["state"] == "idle"
        finally:
            query.close()
            projector.close()


# ---------------------------------------------------------------------------
# 2. 删除后可重建（§四 / T-READ-1 / T-READ-2）
# ---------------------------------------------------------------------------


def test_rebuild_after_delete_restores_identical_projection(env):
    """T-READ-2 + §四：删除全部 rm_* 后重建，逐字段与重建前相等；账本零改动。"""
    store, _db_path, root = env
    with time_wall("rebuild-identical"):
        seeded = _seed(store, _agg())
        projector, query = _make(store, root)
        try:
            projector.catch_up()
            snapshot_before = projector.snapshot()
            hash_before = projector.rebuild_hash()
            ledger_events_before = store.count_events()
            ledger_bytes_before = store.replay_bytes(seeded["agg"])

            record = projector.rebuild_all()

            # ——「删除后可重建」核心断言 ——
            assert record["equal"] is True, record
            assert record["rebuild_hash_before"] == hash_before
            assert record["rebuild_hash_after"] == hash_before
            assert record["events_replayed"] == ledger_events_before == 9
            assert projector.snapshot() == snapshot_before

            # 账本零改动（重建只删 rm_*，§四 / §六-4）
            assert store.count_events() == ledger_events_before
            assert store.replay_bytes(seeded["agg"]) == ledger_bytes_before

            # 重建记录已落盘（§四 step 7）
            log = _read_rebuild_log(projector)
            assert log[-1]["equal"] is True
            assert log[-1]["rebuild_hash_after"] == hash_before

            # T-READ-1：第二次重建，三次哈希一致
            second = projector.rebuild_all()
            assert second["rebuild_hash_before"] == hash_before
            assert second["rebuild_hash_after"] == hash_before
            assert projector.snapshot() == snapshot_before
            query_state = query.get_state(seeded["agg"])
            assert query_state["seq"] == 8
            assert query_state["state"] == "terminal"
        finally:
            query.close()
            projector.close()


# ---------------------------------------------------------------------------
# 3. 幂等（§三）
# ---------------------------------------------------------------------------


def test_apply_same_event_twice_is_idempotent(env):
    """同一事件重复 apply 结果不变（按 seq 去重）；upsert 不产生重复行。"""
    store, _db_path, root = env
    with time_wall("idempotent"):
        seeded = _seed(store, _agg())
        projector, query = _make(store, root)
        try:
            events = store.list_events(seeded["agg"])
            counts = projector.apply_many(events)
            assert counts == {"applied": 9, "skipped_out_of_order": 0}
            snapshot_once = projector.snapshot()

            # 重放同一条 message.created（seq=2）与 terminal（seq=8）
            status_msg = projector.apply(events[2])
            status_terminal = projector.apply(events[8])
            assert status_msg == "skipped_out_of_order"
            assert status_terminal == "skipped_out_of_order"
            assert projector.snapshot() == snapshot_once

            # rebuild 两次同样幂等（§四）
            first = projector.rebuild_all()
            second = projector.rebuild_all()
            assert first["rebuild_hash_after"] == second["rebuild_hash_after"]
            assert projector.snapshot() == snapshot_once
            assert query.projected_seq(seeded["agg"]) == 8
        finally:
            query.close()
            projector.close()


# ---------------------------------------------------------------------------
# 4. 乱序防护（§三 / T-READ-5）
# ---------------------------------------------------------------------------


def test_out_of_order_event_is_skipped_and_watermark_never_regresses(env):
    """T-READ-5：仅当 event.seq > watermark 才应用；水位不回退。"""
    store, _db_path, root = env
    with time_wall("out-of-order"):
        seeded = _seed(store, _agg())
        projector, query = _make(store, root)
        try:
            events = store.list_events(seeded["agg"])
            assert projector.apply(events[0]) == "applied"  # session.created seq=0
            assert projector.apply(events[2]) == "applied"  # message.created seq=2（跳过 seq=1）
            before = projector.snapshot()

            status = projector.apply(events[1])  # session.state_changed seq=1 → 乱序
            assert status == "skipped_out_of_order"
            assert projector.snapshot() == before
            assert query.projected_seq(seeded["agg"]) == 2
            # 水位不回退 ⇒ seq=1 的 state_changed 未被投影，state 仍 idle
            assert query.get_state(seeded["agg"])["state"] == "idle"
            assert projector.stats == {"applied": 2, "skipped_out_of_order": 1}
        finally:
            query.close()
            projector.close()


# ---------------------------------------------------------------------------
# 5. 无权威写回（T-READ-3 / T-READ-4）
# ---------------------------------------------------------------------------


def _module_string_constants(path: str) -> list[str]:
    with open(path, "r", encoding="utf-8") as handle:
        tree = ast.parse(handle.read(), filename=path)
    return [
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    ]


def _module_imported_names(path: str) -> set[str]:
    with open(path, "r", encoding="utf-8") as handle:
        tree = ast.parse(handle.read(), filename=path)
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
    return names


def _module_called_attributes(path: str) -> set[str]:
    with open(path, "r", encoding="utf-8") as handle:
        tree = ast.parse(handle.read(), filename=path)
    return {
        node.func.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
    }


def test_no_authoritative_writeback_static_scan():
    """T-READ-4：projector.py / query.py 无 append/terminal/lease 写口，无账本 DML，不 import event。"""
    with time_wall("static-no-writeback"):
        for path in (_PROJECTOR_PATH, _QUERY_PATH):
            name = os.path.basename(path)
            called = _module_called_attributes(path)
            offending_calls = called & _FORBIDDEN_CALL_ATTRS
            assert not offending_calls, f"{name} calls forbidden write ports: {sorted(offending_calls)}"

            imported = _module_imported_names(path)
            event_imports = {item for item in imported if item.split(".")[-1] == "event"}
            assert not event_imports, f"{name} must not import the event package: {sorted(event_imports)}"

            for text in _module_string_constants(path):
                match = _LEDGER_DML_RE.search(text)
                assert match is None, f"{name} contains ledger DML (target={match.group(1) if match else None}): {text[:120]!r}"

        # query.py 无任何写方法名（端口只暴露读方法）
        write_like = {
            "apply",
            "append",
            "terminal",
            "write",
            "rebuild",
            "rebuild_all",
            "insert",
            "update",
            "delete",
            "commit",
        }
        public_names = {n for n in dir(ReadModelQuery) if not n.startswith("_")}
        assert public_names & write_like == set(), public_names & write_like
        assert _module_called_attributes(_QUERY_PATH) & write_like == set()


def test_no_authoritative_writeback_runtime(env):
    """T-READ-3：读连接 PRAGMA query_only=1；对 rm_* / event 的写被 SQLite 拒绝；写守卫只放行 rm_*。"""
    store, _db_path, root = env
    with time_wall("runtime-no-writeback"):
        _seed(store, _agg())
        projector, query = _make(store, root)
        try:
            projector.catch_up()

            # 账本读侧：只读连接（运行期物理保障）
            assert projector.ledger_query_only() == 1
            with pytest.raises(sqlite3.OperationalError):
                projector.source.connection.execute(
                    "INSERT INTO event (event_id, aggregate_id, seq, type, data, durable,"
                    " causation_id, correlation_id, fencing_token, schema_version, appended_at_ms)"
                    " VALUES ('evt_readmodel_probe_00000','ses_probe_0000000000000000',0,'x.y','{}',1,"
                    " NULL,NULL,1,1,0)"
                )
            # 结构性写守卫：即使 SQL 字面量合法也被拒（非 rm_*）
            with pytest.raises(ProjectionError) as excinfo:
                projector._write("UPDATE event SET type = 'x'")  # noqa: SLF001
            assert excinfo.value.code == "READMODEL_NON_RM_WRITE"

            # 查询连接：只读（T-READ-3 前半）
            assert query.query_only() == 1
            with pytest.raises(sqlite3.OperationalError):
                query.connection.execute(
                    "INSERT INTO rm_session (session_id, state, version, seq, created_at_ms,"
                    " updated_at_ms) VALUES ('ses_x','idle',0,0,0,0)"
                )
            with pytest.raises(sqlite3.OperationalError):
                query.connection.execute("UPDATE rm_session SET state = 'busy'")

            # 读模型未污染真相面：账本行数/内容仍与 store 一致
            assert store.count_events() == 9
            assert query.get_state(next(iter(query.watermarks())))["watermark_seq"] == 8
        finally:
            query.close()
            projector.close()


# ---------------------------------------------------------------------------
# 6. 查询 API 语义（§五 / execution §2.4 / §2.6 / §2.7）
# ---------------------------------------------------------------------------


def test_query_api_paging_filters_and_errors(env):
    store, _db_path, root = env
    with time_wall("query-api"):
        older = _agg()
        newer = _agg()
        _seed(store, older)
        _seed(store, newer)
        projector, query = _make(store, root)
        try:
            projector.catch_up()

            # created_at_ms 相同（BASE_MS）⇒ session_id 升序稳定
            page1 = query.list_sessions(limit=1)
            assert len(page1["sessions"]) == 1
            assert page1["next_cursor"] is not None
            page2 = query.list_sessions(limit=1, cursor=page1["next_cursor"])
            assert len(page2["sessions"]) == 1
            assert page2["sessions"][0]["session_id"] != page1["sessions"][0]["session_id"]
            assert page2["sessions"][0]["session_id"] > page1["sessions"][0]["session_id"]
            assert query.list_sessions(limit=1, cursor=page2["next_cursor"])["next_cursor"] is None

            assert [s["session_id"] for s in query.list_sessions(state="terminal")["sessions"]] == sorted(
                [older, newer]
            )
            assert query.list_sessions(state="busy")["sessions"] == []

            # §2.7：after_seq 不含，limit 生效，next_cursor = 末条 seq
            page = query.list_messages(newer, limit=1)
            assert [m["seq"] for m in page["messages"]] == [0]
            assert page["next_cursor"] == 0
            rest = query.list_messages(newer, after_seq=page["next_cursor"])
            assert [m["seq"] for m in rest["messages"]] == [1]

            assert query.get_state("ses_unknown_000000000000") is None
            assert query.list_messages("ses_unknown_000000000000") is None

            for bad_limit in (0, 201, True):
                with pytest.raises(ValueError):
                    query.list_sessions(limit=bad_limit)
            with pytest.raises(ValueError):
                query.list_messages(newer, after_seq=-2)
            with pytest.raises(ValueError):
                query.list_sessions(state="running")
            with pytest.raises(ValueError):
                query.search_min("   ")
            assert query.search_min("not-present-anywhere") == []
        finally:
            query.close()
            projector.close()


# ---------------------------------------------------------------------------
# 7. A1 实际事件映射（缺陷修复：rm_message / rm_part 不再为 0）
# ---------------------------------------------------------------------------


def _snapshot_counts(projector: ReadModelProjector) -> tuple[int, int, int]:
    snapshot = projector.snapshot()
    return len(snapshot["rm_session"]), len(snapshot["rm_message"]), len(snapshot["rm_part"])


def _ledger_fingerprint(events: list[dict]) -> str:
    """账本指纹（只读摘要）：探针「重建不碰账本」用，不写账本。"""
    payload = [
        [row["event_id"], int(row["seq"]), row["type"],
         json.dumps(row["data"], ensure_ascii=False, sort_keys=True)]
        for row in events
    ]
    return hashlib.sha256(
        json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()


def test_a1_event_projection_builds_conversation_read_model(env):
    """A1 序列 → rm_message=2（user+assistant）、rm_part=3（text+tool_call+tool_result）。"""
    store, _db_path, root = env
    with time_wall("a1-projection"):
        seeded = _seed_a1(store, _agg())
        projector, query = _make(store, root)
        try:
            counts = projector.catch_up()
            assert counts == {"applied": 7, "skipped_out_of_order": 0}, counts
            assert _snapshot_counts(projector) == (1, 2, 3)

            page = query.list_messages(seeded["agg"])
            assert page is not None
            assert [m["role"] for m in page["messages"]] == ["user", "assistant"]
            user_msg, assistant_msg = page["messages"]
            assert user_msg["message_id"] == seeded["user_mid"]
            assert user_msg["content"] == A1_PROMPT
            assert user_msg["parts"] == []
            assert assistant_msg["message_id"] == seeded["assistant_mid"]
            assert assistant_msg["content"] == A1_ASSISTANT_TEXT
            assert assistant_msg["data"]["model"] == "deepseek-flash"
            assert assistant_msg["data"]["usage"]["total_tokens"] == 14

            parts = assistant_msg["parts"]
            assert [p["type"] for p in parts] == ["tool_call", "tool_result", "text"]
            assert parts[0]["data"] == {"name": "f701_echo",
                                        "arguments": "{\"text\": \"ping\"}",
                                        "tool_call_id": "call_fake_echo_1"}
            assert parts[1]["data"] == {"ok": True, "content": {"text": "ping"},
                                        "tool_call_id": "call_fake_echo_1"}
            assert parts[2]["data"] == {"text": A1_ASSISTANT_TEXT}

            # get_state 语义不变（A1 映射不触碰状态面）
            state = query.get_state(seeded["agg"])
            assert state["state"] == "terminal"
            assert state["terminal_reason"] == "completed"
            assert state["watermark_seq"] == 6
        finally:
            query.close()
            projector.close()


def test_a1_apply_same_events_twice_is_idempotent(env):
    """同一 A1 事件（含 tool）重复 apply 不增行（水位去重 + upsert）。"""
    store, _db_path, root = env
    with time_wall("a1-idempotent"):
        seeded = _seed_a1(store, _agg())
        projector, query = _make(store, root)
        try:
            events = store.list_events(seeded["agg"])
            assert projector.apply_many(events) == {"applied": 7, "skipped_out_of_order": 0}
            snapshot_once = projector.snapshot()
            assert (len(snapshot_once["rm_message"]), len(snapshot_once["rm_part"])) == (2, 3)

            assert projector.apply_many(events) == {"applied": 0, "skipped_out_of_order": 7}
            assert projector.snapshot() == snapshot_once
            assert _snapshot_counts(projector) == (1, 2, 3)
            assert query.list_messages(seeded["agg"])["messages"][1]["parts"][0]["type"] == (
                "tool_call"
            )
        finally:
            query.close()
            projector.close()


def test_a1_out_of_order_event_is_skipped(env):
    """seq 回退（早于水位）的 A1 事件被跳过，rm_* 与水位不回退。"""
    store, _db_path, root = env
    with time_wall("a1-out-of-order"):
        seeded = _seed_a1(store, _agg())
        projector, query = _make(store, root)
        try:
            events = store.list_events(seeded["agg"])
            assert projector.apply(events[0]) == "applied"  # created
            assert projector.apply(events[2]) == "applied"  # message.assistant（跳过 seq1）
            before = projector.snapshot()

            assert projector.apply(events[1]) == "skipped_out_of_order"  # message.user 回退
            assert projector.snapshot() == before
            assert query.projected_seq(seeded["agg"]) == 2
            assert _snapshot_counts(projector)[1] == 1
        finally:
            query.close()
            projector.close()


def test_a1_rebuild_matches_incremental_and_ledger_untouched(env):
    """rebuild_all 后 rm_message/rm_part 与增量逐字段相等；账本零改动。"""
    store, _db_path, root = env
    with time_wall("a1-rebuild"):
        seeded = _seed_a1(store, _agg())
        projector, query = _make(store, root)
        try:
            projector.catch_up()
            snapshot_before = projector.snapshot()
            hash_before = projector.rebuild_hash()
            ledger_events_before = store.count_events()
            ledger_bytes_before = store.replay_bytes(seeded["agg"])

            record = projector.rebuild_all()

            assert record["equal"] is True, record
            assert record["rebuild_hash_before"] == hash_before == record["rebuild_hash_after"]
            assert record["events_replayed"] == ledger_events_before == 7
            assert projector.snapshot() == snapshot_before
            assert _snapshot_counts(projector) == (1, 2, 3)

            # 账本零改动（重建只删 rm_*）
            assert store.count_events() == ledger_events_before
            assert store.replay_bytes(seeded["agg"]) == ledger_bytes_before

            # 重建后读面仍完整（content / 三类 part 均在）
            page = query.list_messages(seeded["agg"])
            assert [m["role"] for m in page["messages"]] == ["user", "assistant"]
            assert page["messages"][1]["content"] == A1_ASSISTANT_TEXT
            assert [p["type"] for p in page["messages"][1]["parts"]] == [
                "tool_call", "tool_result", "text"
            ]
        finally:
            query.close()
            projector.close()


# ---------------------------------------------------------------------------
# 8. 端到端读回（真实写路径：gateway + exec + 1 shard + 本地 fake provider）
# ---------------------------------------------------------------------------


def test_e2e_readback_real_write_path():
    """起真实写路径（EUREKA_MODEL_RUNNER=active + 本地 fake provider，零费用），
    跑一轮 tool 对话后用读模型查询，证据落 ``run_e0c/ar05/e2e_readback.json``。"""
    for _path in (_SESSION_DIR, _AEP_DIR, _ARMS_DIR):
        if _path not in sys.path:
            sys.path.insert(0, _path)

    from e2e_harness import (  # noqa: E402
        http as h_http,
        start_exec,
        start_gateway,
        stop_exec,
        temp_db,
        wait as h_wait,
    )
    from fake_openai_server import FakeOpenAIServer  # noqa: E402

    os.makedirs(_EVIDENCE_DIR, exist_ok=True)
    evidence_path = os.path.join(_EVIDENCE_DIR, "e2e_readback.json")
    server = FakeOpenAIServer(mode="tool").start()
    db_path = temp_db("ar05_readback")
    gateway = None
    stack = None
    try:
        with time_wall("e2e-readback"):
            gateway, token = start_gateway(db_path)
            stack = start_exec(
                gateway_url=gateway.write_url,
                token=token,
                shards=1,
                worker_env={
                    "EUREKA_MODEL_RUNNER": "active",
                    "DEEPSEEK_API_KEY": "test-key",
                    "F701_MODEL": "deepseek-v4-pro",
                    "F701_MODEL_BASE": server.base_url,
                    "F701_MODEL_TIMEOUT_S": "10",
                },
            )
            host, port = stack["host"], stack["http_port"]
            status, frame = h_http(
                host, port, "POST", "/session",
                {"agent": "eureka", "model": {"provider": "deepseek",
                                              "model_id": "deepseek-v4-pro"}},
            )
            assert status == 201, frame
            sid = frame["session_id"]

            status, admitted = h_http(
                host, port, "POST", f"/session/{sid}/prompt", {"text": A1_PROMPT}
            )
            assert status == 202, admitted

            def _terminal() -> bool:
                return h_http(host, port, "GET", f"/session/{sid}/state")[1].get(
                    "state"
                ) == "terminal"

            assert h_wait(_terminal, timeout=20.0), "真实分片模型路径未在时限内终态"

            ledger_events = stack["port"].fetch_events(
                session_id=sid, after_seq=-1, limit=5000
            )
            ledger_types = [row["type"] for row in ledger_events]
            assert "tool.call" in ledger_types and "tool.result" in ledger_types, ledger_types

            projector = ReadModelProjector(
                db_path, rebuild_log_path=os.path.join(_EVIDENCE_DIR, "rebuild_log.jsonl")
            )
            query = ReadModelQuery(db_path)
            try:
                applied = projector.catch_up()
                ledger_query_only = projector.ledger_query_only()
                query_only = query.query_only()
                page = query.list_messages(sid)
                assert page is not None
                assert query.get_state(sid)["state"] == "terminal"

                rm_message_count = len(projector.snapshot()["rm_message"])
                rm_part_count = len(projector.snapshot()["rm_part"])
                assert rm_message_count >= 2, rm_message_count
                assert rm_part_count >= 3, rm_part_count
                assert len(page["messages"]) >= 2
                assert any(m["role"] == "assistant" for m in page["messages"])

                all_parts = [part for message in page["messages"] for part in message["parts"]]
                part_types = [part["type"] for part in all_parts]
                assert "tool_call" in part_types, part_types
                assert "tool_result" in part_types, part_types
                assistant_texts = [
                    m["content"] for m in page["messages"]
                    if m["role"] == "assistant" and m["content"]
                ]
                assert assistant_texts, "读面缺少 assistant 文本"
                assert any(m["parts"] and m["parts"][-1]["type"] == "text"
                           and m["parts"][-1]["data"].get("text")
                           for m in page["messages"] if m["role"] == "assistant")

                # —— 幂等（真实事件重放）：全部被水位去重，投影不变 ——
                snapshot_before = projector.snapshot()
                reapply = projector.apply_many(ledger_events)
                assert reapply == {"applied": 0, "skipped_out_of_order": len(ledger_events)}, reapply
                idempotent_unchanged = projector.snapshot() == snapshot_before

                # —— 乱序：早于水位的首条事件被跳过，水位不回退 ——
                out_of_order_status = projector.apply(ledger_events[0])
                assert out_of_order_status == "skipped_out_of_order"
                projected_seq_after_early = query.projected_seq(sid)

                # —— 重建一致：重建前后哈希相等，账本零改动 ——
                hash_before = projector.rebuild_hash()
                ledger_fingerprint_before = _ledger_fingerprint(ledger_events)
                rebuild = projector.rebuild_all()
                hash_after = projector.rebuild_hash()
                ledger_events_after = stack["port"].fetch_events(
                    session_id=sid, after_seq=-1, limit=5000
                )
                ledger_fingerprint_after = _ledger_fingerprint(ledger_events_after)
                assert rebuild["equal"] is True
                assert hash_before == hash_after == rebuild["rebuild_hash_after"]
                assert ledger_fingerprint_before == ledger_fingerprint_after
                page_after = query.list_messages(sid)
                assert page_after["messages"][-1]["parts"][-1]["data"] == {
                    "text": assistant_texts[0]
                }

                evidence = {
                    "session_id": sid,
                    "ledger_event_types": ledger_types,
                    "ledger_event_count": len(ledger_events),
                    "projection_applied": applied,
                    "rm_message": rm_message_count,
                    "rm_part": rm_part_count,
                    "list_messages": {
                        "message_count": len(page["messages"]),
                        "roles": [m["role"] for m in page["messages"]],
                        "contents": [m["content"] for m in page["messages"]],
                        "assistant_texts": assistant_texts,
                        "part_types": part_types,
                        "parts": [
                            {"message_id": m["message_id"], "type": p["type"], "data": p["data"]}
                            for m in page["messages"] for p in m["parts"]
                        ],
                    },
                    "tool_part_present": "tool_call" in part_types
                    and "tool_result" in part_types,
                    "assistant_text_present": bool(assistant_texts),
                    "query_only": {
                        "readmodel_query": query_only,
                        "ledger_read_connection": ledger_query_only,
                    },
                    "idempotent": {
                        "reapply_counts": reapply,
                        "snapshot_unchanged": idempotent_unchanged,
                        "rm_message": rm_message_count,
                        "rm_part": rm_part_count,
                    },
                    "out_of_order": {
                        "status": out_of_order_status,
                        "projected_seq_after_early_event": projected_seq_after_early,
                    },
                    "rebuild": {
                        "equal": rebuild["equal"],
                        "events_replayed": rebuild["events_replayed"],
                        "rebuild_hash_before": hash_before,
                        "rebuild_hash_after": hash_after,
                        "ledger_fingerprint_before": ledger_fingerprint_before,
                        "ledger_fingerprint_after": ledger_fingerprint_after,
                        "ledger_unchanged": ledger_fingerprint_before == ledger_fingerprint_after,
                    },
                    "wall": {"case_limit_s": CASE_WALL_S},
                }
                with open(evidence_path, "w", encoding="utf-8") as handle:
                    json.dump(evidence, handle, ensure_ascii=False, indent=2)
            finally:
                query.close()
                projector.close()
    finally:
        if stack is not None:
            stop_exec(stack)
        if gateway is not None:
            gateway.stop()
        server.stop()
        for suffix in ("", "-wal", "-shm"):
            with contextlib.suppress(OSError):
                os.remove(db_path + suffix)

