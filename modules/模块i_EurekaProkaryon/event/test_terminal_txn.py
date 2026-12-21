"""TX-2 终止事务测试（草案实现；契约未冻结）。

跑法（本目录）：``python -m pytest event/test_terminal_txn.py -q``
隔离：每用例独立 tempdir DB；finally 关闭连接并删目录。
时间墙：每用例 ≤30s（本地 watchdog），整轮 ≤120s（module autouse）。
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

from 模块i_EurekaProkaryon.event.store import (  # noqa: E402
    TERMINAL_TYPE,
    EventStore,
    EventStoreError,
)
from 模块i_EurekaProkaryon.event.terminal_txn import (  # noqa: E402
    TerminalTxnControlStore,
    TerminalTxnStore,
    TxnError,
)

CASE_WALL_S = 30.0
ROUND_WALL_S = 120.0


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


@pytest.fixture()
def env():
    root = tempfile.mkdtemp(prefix="f701_txn_")
    path = os.path.join(root, "prokaryon.db")
    store = EventStore(path)
    txn = TerminalTxnStore(store)
    try:
        yield store, txn
    finally:
        try:
            store.close()
        finally:
            shutil.rmtree(root, ignore_errors=True)


def _sid() -> str:
    return "ses_" + uuid.uuid4().hex[:20]


def _rid() -> str:
    return "req_" + uuid.uuid4().hex[:20]


def _grant(store: EventStore, sid: str, token: int, *, state: str = "active", expires_in_ms: int = 30000) -> None:
    conn = sqlite3.connect(store.db_path, timeout=5)
    try:
        now = int(time.time() * 1000)
        conn.execute(
            "INSERT INTO aep_lease (session_id, executor_id, shard_id, fencing_token, state,"
            " acquired_at_ms, expires_at_ms, updated_at_ms) VALUES (?,?,?,?,?,?,?,?)"
            " ON CONFLICT(session_id) DO UPDATE SET"
            "   fencing_token = excluded.fencing_token, state = excluded.state,"
            "   expires_at_ms = excluded.expires_at_ms, updated_at_ms = excluded.updated_at_ms",
            (sid, "exec-test", "shard-1", token, state, now - 1000, now + expires_in_ms, now),
        )
        conn.commit()
    finally:
        conn.close()


SCOPE_NODE = {"kind": "node"}
CASCADE_NODE = {
    "policy": "none",
    "ordering": "independent",
    "on_missing": "fail_closed",
    "on_late_child": "report_only",
}


def _request(txn: TerminalTxnStore, sid: str, *, rid: str | None = None, scope=None, cascade=None, **kw):
    return txn.request(
        session_id=sid,
        request_id=rid or _rid(),
        scope=scope or SCOPE_NODE,
        cascade=cascade or CASCADE_NODE,
        **kw,
    )


# --------------------------------------------------------------------------- 正例


def test_request_is_accepted_and_idempotent(env):
    _, txn = env
    sid = _sid()
    rid = _rid()
    first = _request(txn, sid, rid=rid)
    assert first["state"] == "accepted" and first["code"] == "TX_ACCEPTED"
    assert first["replayed"] is False
    assert first["accepted_at"] and first["pending_at"] is None

    again = _request(txn, sid, rid=rid)
    assert again["transaction_id"] == first["transaction_id"]
    assert again["code"] == "TX_IDEMPOTENT_REPLAY" and again["replayed"] is True
    assert len(txn.list_open()) == 1


def test_request_same_key_different_payload_is_conflict(env):
    _, txn = env
    sid = _sid()
    rid = _rid()
    _request(txn, sid, rid=rid)
    with pytest.raises(TxnError) as failed:
        _request(txn, sid, rid=rid, scope={"kind": "subtree", "root_id": sid},
                 cascade={"policy": "all_in_scope", "ordering": "children_first",
                          "on_missing": "fail_closed", "on_late_child": "inherit_and_block_parent_confirm"})
    assert failed.value.code == "TX_IDEMPOTENCY_MISMATCH"
    assert len(txn.list_open()) == 1


def test_pending_then_commit_confirms_exactly_once(env):
    store, txn = env
    sid = _sid()
    _grant(store, sid, 1)
    view = _request(txn, sid)
    pending = txn.mark_pending(view["transaction_id"], quiesce_evidence={"quiet_ms": 120})
    assert pending["state"] == "terminal_pending" and pending["pending_at"]

    confirmed = txn.commit(view["transaction_id"], fencing_token=1, reason="interrupted", cause="user_cancel")
    assert confirmed["state"] == "confirmed"
    assert confirmed["terminal_event_id"] and confirmed["terminal_id"]
    assert confirmed["fast_path"] is False
    txn.assert_time_order(view["transaction_id"])
    assert txn.terminal_count(sid) == 1

    replay = txn.commit(view["transaction_id"], fencing_token=1)
    assert replay["state"] == "confirmed" and replay["replayed"] is True
    assert txn.terminal_count(sid) == 1


def test_fast_path_commit_from_accepted_records_pending(env):
    store, txn = env
    sid = _sid()
    _grant(store, sid, 1)
    view = _request(txn, sid)
    confirmed = txn.commit(view["transaction_id"], fencing_token=1)
    assert confirmed["state"] == "confirmed"
    assert confirmed["fast_path"] is True
    assert confirmed["pending_at"], "D6/契约：fast path 必须记录 pending_at"
    txn.assert_time_order(view["transaction_id"])


def test_abort_from_accepted_has_no_terminal(env):
    store, txn = env
    sid = _sid()
    _grant(store, sid, 1)
    view = _request(txn, sid)
    aborted = txn.abort(view["transaction_id"], cause="cancelled")
    assert aborted["state"] == "aborted" and aborted["finished_at"]
    assert txn.terminal_count(sid) == 0
    with pytest.raises(TxnError) as failed:
        txn.commit(view["transaction_id"], fencing_token=1)
    assert failed.value.code == "TX_INVALID_TRANSITION"


def test_scope_and_d2_validation(env):
    _, txn = env
    sid = _sid()
    from 模块i_EurekaProkaryon.event.terminal_txn import SET_MAX_TARGETS

    with pytest.raises(TxnError) as best_effort:
        _request(txn, sid, cascade={**CASCADE_NODE, "on_missing": "best_effort"})
    assert best_effort.value.code == "TX_INVALID_SCOPE"

    with pytest.raises(TxnError) as too_many:
        _request(txn, sid, scope={"kind": "set", "ids": [f"ses_{i:04d}" for i in range(SET_MAX_TARGETS + 1)]},
                 cascade={**CASCADE_NODE, "policy": "none", "on_late_child": "report_only"})
    assert too_many.value.code == "TX_INVALID_SCOPE"

    with pytest.raises(TxnError) as node_policy:
        _request(txn, sid, cascade={**CASCADE_NODE, "policy": "all_in_scope"})
    assert node_policy.value.code == "TX_INVALID_SCOPE"


# --------------------------------------------------------------------------- 失败关闭


def test_stale_token_fails_closed_without_terminal(env):
    store, txn = env
    sid = _sid()
    _grant(store, sid, 2)
    view = _request(txn, sid)
    with pytest.raises(TxnError) as failed:
        txn.commit(view["transaction_id"], fencing_token=1)
    assert failed.value.code == "TX_FENCED", failed.value.as_dict()
    row = txn.get(view["transaction_id"])
    assert row["state"] == "failed" and row["cause"] == "lease_lost"
    assert row["last_error"]["code"] == "TX_FENCED"
    assert txn.terminal_count(sid) == 0


def test_expired_lease_maps_to_lease_expired(env):
    store, txn = env
    sid = _sid()
    _grant(store, sid, 3, expires_in_ms=-1000)
    view = _request(txn, sid)
    with pytest.raises(TxnError) as failed:
        txn.commit(view["transaction_id"], fencing_token=3)
    assert failed.value.code == "TX_LEASE_EXPIRED", failed.value.as_dict()
    assert txn.get(view["transaction_id"])["state"] == "failed"
    assert txn.terminal_count(sid) == 0


def test_commit_replay_with_stale_token_is_fenced(env):
    """R-E1：已 confirmed 事务的回放也必须校验 token —— 旧 holder 不得拿到成功 ack。"""
    store, txn = env
    sid = _sid()
    _grant(store, sid, 1)
    view = _request(txn, sid)
    txn.commit(view["transaction_id"], fencing_token=1)
    assert txn.terminal_count(sid) == 1

    with pytest.raises(TxnError) as failed:
        txn.commit(view["transaction_id"], fencing_token=2)
    assert failed.value.code == "TX_FENCED", failed.value.as_dict()
    assert failed.value.details["expected_token"] == 1
    assert failed.value.details["actual_token"] == 2
    assert txn.terminal_count(sid) == 1, "被拒回放不得改真相面"

    # 同 token 的合法回放仍幂等
    same = txn.commit(view["transaction_id"], fencing_token=1)
    assert same["replayed"] is True and same["state"] == "confirmed"


def test_schema_self_heals_missing_unique_index(env):
    """R7：必需索引缺失时，构造 TerminalTxnStore 必须**补齐**（不得因快路径只判表而静默放过）。"""
    store, _ = env
    conn = sqlite3.connect(store.db_path, timeout=5)
    try:
        for name in ("terminal_txn_session_key", "terminal_txn_state"):
            conn.execute(f"DROP INDEX {name}")
        conn.commit()
        for name in ("terminal_txn_session_key", "terminal_txn_state"):
            assert conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='index' AND name=?", (name,)
            ).fetchone() is None
    finally:
        conn.close()

    TerminalTxnStore(store)  # 应自愈

    conn = sqlite3.connect(store.db_path, timeout=5)
    try:
        for name in ("terminal_txn_session_key", "terminal_txn_state"):
            assert conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='index' AND name=?", (name,)
            ).fetchone() is not None, f"索引未重建: {name}"
    finally:
        conn.close()


def test_commit_adopts_even_when_lease_stale(env):
    """O-1 修复：terminal 已存在时，即使租约已过期/失配也必须 adopt（不得落 failed）。"""
    store, txn = env
    sid = _sid()
    _grant(store, sid, 1)
    view = _request(txn, sid)
    direct = store.terminal(sid, reason="interrupted", fencing_token=1, terminal_id="term_prev")
    _grant(store, sid, 1, expires_in_ms=-1000)  # 现在旧 token 不可写
    out = txn.commit(view["transaction_id"], fencing_token=1)
    assert out["state"] == "confirmed" and out["adopted"] is True
    assert out["terminal_event_id"] == direct["event_id"]
    assert txn.terminal_count(sid) == 1


def test_commit_adopts_existing_terminal_without_second_write(env):
    store, txn = env
    sid = _sid()
    _grant(store, sid, 1)
    view = _request(txn, sid)
    direct = store.terminal(sid, reason="interrupted", fencing_token=1, terminal_id="term_outside")
    confirmed = txn.commit(view["transaction_id"], fencing_token=1)
    assert confirmed["state"] == "confirmed"
    assert confirmed["adopted"] is True
    assert confirmed["terminal_event_id"] == direct["event_id"]
    assert txn.terminal_count(sid) == 1


def test_post_terminal_append_is_rejected(env):
    store, txn = env
    sid = _sid()
    _grant(store, sid, 1)
    view = _request(txn, sid)
    txn.commit(view["transaction_id"], fencing_token=1)
    before = store.count_events(sid)
    with pytest.raises(EventStoreError) as failed:
        store.append(
            {
                "event_id": "evt_" + uuid.uuid4().hex[:20],
                "aggregate_id": sid,
                "seq": None,
                "type": "message.created",
                "data": {"message_id": "msg_late"},
                "durable": True,
                "causation_id": None,
                "correlation_id": None,
                "fencing_token": 1,
                "schema_version": 1,
                "appended_at_ms": None,
            }
        )
    assert failed.value.code == "EUREKA_SESSION_TERMINAL"
    assert store.count_events(sid) == before
    assert store.count_events(sid, type=TERMINAL_TYPE) == 1


# --------------------------------------------------------------------------- 并发 / 恢复


def test_16_concurrent_commits_yield_one_terminal(env):
    store, txn = env
    sid = _sid()
    _grant(store, sid, 1)
    view = _request(txn, sid)
    results: list[str] = []
    errors: list[str] = []
    lock = threading.Lock()
    barrier = threading.Barrier(16)

    def worker() -> None:
        try:
            barrier.wait(timeout=30)
            out = txn.commit(view["transaction_id"], fencing_token=1)
            with lock:
                results.append(out["state"])
        except TxnError as exc:
            with lock:
                errors.append(exc.code)
        except BaseException as exc:  # noqa: BLE001 - 屏障超时/未知异常显式登记，禁止静默少线程
            with lock:
                errors.append(type(exc).__name__)

    threads = [threading.Thread(target=worker, daemon=True) for _ in range(16)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)
    assert all(not thread.is_alive() for thread in threads)
    assert not errors, errors
    assert results == ["confirmed"] * 16
    assert txn.terminal_count(sid) == 1


def test_recovery_adopts_and_is_idempotent(env):
    store, txn = env
    sid = _sid()
    _grant(store, sid, 1)
    view = _request(txn, sid)
    txn.commit(view["transaction_id"], fencing_token=1)
    # 模拟「terminal 已写、事务行未落 confirmed」的崩溃窗口
    conn = sqlite3.connect(store.db_path, timeout=5)
    try:
        conn.execute(
            "UPDATE terminal_txn SET state='terminal_pending', confirmed_at=NULL, finished_at=NULL,"
            " terminal_event_id=NULL, terminal_id=NULL WHERE transaction_id=?",
            (view["transaction_id"],),
        )
        conn.commit()
    finally:
        conn.close()

    first = txn.recover()
    second = txn.recover()
    assert first["adopted"] == 1 and second["adopted"] == 0, (first, second)
    assert second["scanned"] == 0
    assert txn.get(view["transaction_id"])["state"] == "confirmed"
    assert txn.terminal_count(sid) == 1


def test_recovery_without_token_reports_needs_token_without_mutation(env):
    store, txn = env
    sid = _sid()
    _grant(store, sid, 1)
    view = _request(txn, sid)
    txn.mark_pending(view["transaction_id"])
    summary = txn.recover()
    assert summary["needs_token"] == 1
    assert summary["committed"] == 0
    assert txn.get(view["transaction_id"])["state"] == "terminal_pending"
    assert txn.terminal_count(sid) == 0

    summary2 = txn.recover(token_resolver=lambda row: 1)
    assert summary2["committed"] == 1
    assert txn.terminal_count(sid) == 1
    summary3 = txn.recover(token_resolver=lambda row: 1)
    assert summary3["scanned"] == 0 and txn.terminal_count(sid) == 1


# ---------------------------------------------------------------------------
# TX-4 纯函数部分：scope 解析 / cascade 计划与报告 / 越界漏检
# 纯离线：无 DB / 无时钟 / 无网络；输入为只读树 fixture。
# ---------------------------------------------------------------------------

from 模块i_EurekaProkaryon.event.terminal_txn import (  # noqa: E402
    assert_no_scope_violation,
    assert_parent_confirmable,
    build_cascade_report,
    check_scope_violations,
    children_first_blocked,
    resolve_scope,
    validate_cascade,
    validate_scope_shape,
)

TREE = {
    "version": 7,
    "tree_id": "t1",
    "nodes": {
        "ses_root": {"parent": None},
        "ses_a": {"parent": "ses_root"},
        "ses_b": {"parent": "ses_root"},
        "ses_a1": {"parent": "ses_a"},
        "ses_x": {"parent": None, "tree_id": "t2"},
    },
}
CASCADE_SUBTREE = {
    "policy": "all_in_scope",
    "ordering": "children_first",
    "on_missing": "fail_closed",
    "on_late_child": "inherit_and_block_parent_confirm",
}
CASCADE_NODE = {
    "policy": "none",
    "ordering": "independent",
    "on_missing": "fail_closed",
    "on_late_child": "report_only",
}


def test_scope_node_resolves_single_target():
    out = resolve_scope(session_id="ses_root", scope={"kind": "node"}, tree=TREE, cascade=CASCADE_NODE)
    assert out["resolved_targets"] == ["ses_root"]
    assert out["targets_total"] == 1
    assert out["tree_version"] == 7
    assert out["digest"].startswith("sha256:")


def test_scope_node_with_root_id_is_invalid():
    with pytest.raises(TxnError) as failed:
        resolve_scope(
            session_id="ses_root",
            scope={"kind": "node", "root_id": "ses_root"},
            tree=TREE,
            cascade=CASCADE_NODE,
        )
    assert failed.value.code == "TX_INVALID_SCOPE"


def test_scope_subtree_resolves_sorted_descendants():
    out = resolve_scope(
        session_id="ses_root",
        scope={"kind": "subtree", "root_id": "ses_root"},
        tree=TREE,
        cascade=CASCADE_SUBTREE,
    )
    assert out["resolved_targets"] == ["ses_a", "ses_a1", "ses_b", "ses_root"]
    assert out["root_id"] == "ses_root"


def test_scope_subtree_unknown_root_is_not_found():
    with pytest.raises(TxnError) as failed:
        resolve_scope(
            session_id="ses_root",
            scope={"kind": "subtree", "root_id": "ses_missing"},
            tree=TREE,
            cascade=CASCADE_SUBTREE,
        )
    assert failed.value.code == "TX_NOT_FOUND"


def test_scope_set_dedupes_sorts_and_checks_permission():
    out = resolve_scope(
        session_id="ses_root",
        scope={"kind": "set", "ids": ["ses_b", "ses_a", "ses_a"]},
        tree=TREE,
        cascade={**CASCADE_NODE, "on_late_child": "report_only"},
    )
    assert out["resolved_targets"] == ["ses_a", "ses_b"]

    with pytest.raises(TxnError) as denied:
        resolve_scope(
            session_id="ses_root",
            scope={"kind": "set", "ids": ["ses_a", "ses_b"]},
            tree=TREE,
            actor_scope={"ses_a"},
            cascade={**CASCADE_NODE, "on_late_child": "report_only"},
        )
    assert denied.value.code == "TX_PERMISSION_DENIED"


def test_scope_set_cross_tree_and_unknown():
    with pytest.raises(TxnError) as cross:
        resolve_scope(
            session_id="ses_root",
            scope={"kind": "set", "ids": ["ses_a", "ses_x"]},
            tree=TREE,
            cascade={**CASCADE_NODE, "on_late_child": "report_only"},
        )
    assert cross.value.code == "TX_INVALID_SCOPE"

    with pytest.raises(TxnError) as unknown:
        resolve_scope(
            session_id="ses_root",
            scope={"kind": "set", "ids": ["ses_a", "ses_nope"]},
            tree=TREE,
            cascade={**CASCADE_NODE, "on_late_child": "report_only"},
        )
    assert unknown.value.code == "TX_NOT_FOUND"


def test_scope_set_limit_256():
    from 模块i_EurekaProkaryon.event.terminal_txn import SET_MAX_TARGETS

    too_many = [f"ses_{i:04d}" for i in range(SET_MAX_TARGETS + 1)]
    with pytest.raises(TxnError) as failed:
        validate_scope_shape("ses_root", {"kind": "set", "ids": too_many})
    assert failed.value.code == "TX_INVALID_SCOPE"
    assert failed.value.details["limit"] == SET_MAX_TARGETS


def test_scope_subtree_has_no_default_limit_but_optin_limit_works():
    """D1 是 set-only：subtree 默认**不设上限**（spec §5.2）；仅调用方显式 limit= 时才限制。"""
    nodes = {"root": {"parent": None}}
    for i in range(300):
        nodes[f"c{i:04d}"] = {"parent": "root"}
    tree = {"version": 1, "tree_id": "t", "nodes": nodes}

    big = resolve_scope(
        session_id="root",
        scope={"kind": "subtree", "root_id": "root"},
        tree=tree,
        cascade=CASCADE_SUBTREE,
    )
    assert big["targets_total"] == 301, "合法大 subtree 不得被 256 误伤"

    with pytest.raises(TxnError) as failed:
        resolve_scope(
            session_id="root",
            scope={"kind": "subtree", "root_id": "root"},
            tree=tree,
            limit=10,
            cascade=CASCADE_SUBTREE,
        )
    assert failed.value.code == "TX_INVALID_SCOPE"
    assert failed.value.details["limit"] == 10


def test_scope_cycle_is_invalid():
    tree = {
        "version": 1,
        "tree_id": "t",
        "nodes": {"a": {"parent": "b"}, "b": {"parent": "a"}, "root": {"parent": None}},
    }
    with pytest.raises(TxnError) as failed:
        resolve_scope(
            session_id="root",
            scope={"kind": "subtree", "root_id": "a"},
            tree=tree,
            cascade=CASCADE_SUBTREE,
        )
    assert failed.value.code == "TX_INVALID_SCOPE"


def test_digest_is_stable_and_version_sensitive():
    one = resolve_scope(
        session_id="ses_root",
        scope={"kind": "subtree", "root_id": "ses_root"},
        tree=TREE,
        cascade=CASCADE_SUBTREE,
    )
    permuted = {
        "nodes": {
            "ses_a1": {"parent": "ses_a"},
            "ses_b": {"parent": "ses_root"},
            "ses_x": {"parent": None, "tree_id": "t2"},
            "ses_root": {"parent": None},
            "ses_a": {"parent": "ses_root"},
        },
        "tree_id": "t1",
        "version": 7,
    }
    two = resolve_scope(
        session_id="ses_root",
        scope={"kind": "subtree", "root_id": "ses_root"},
        tree=permuted,
        cascade=CASCADE_SUBTREE,
    )
    assert one["digest"] == two["digest"], "同语义树序变换必须同 digest"

    bumped = resolve_scope(
        session_id="ses_root",
        scope={"kind": "subtree", "root_id": "ses_root"},
        tree={**TREE, "version": 8},
        cascade=CASCADE_SUBTREE,
    )
    assert one["digest"] != bumped["digest"], "tree_version 变化必须改变 digest"


@pytest.mark.parametrize(
    "kind,cascade,expected",
    [
        ("node", {**CASCADE_NODE, "policy": "all_in_scope"}, "TX_INVALID_SCOPE"),
        (
            "set",
            {**CASCADE_NODE, "on_late_child": "inherit_and_block_parent_confirm"},
            "TX_INVALID_SCOPE",
        ),
        (
            "subtree",
            {**CASCADE_SUBTREE, "ordering": "independent"},
            "TX_INVALID_SCOPE",
        ),
        (
            "subtree",
            {**CASCADE_SUBTREE, "on_missing": "best_effort"},
            "TX_INVALID_SCOPE",
        ),
            (
                "subtree",
                {**CASCADE_SUBTREE, "on_late_child": "report_only"},
                "TX_INVALID_SCOPE",
            ),
    ],
)
def test_cascade_illegal_combinations(kind, cascade, expected):
    with pytest.raises(TxnError) as failed:
        validate_cascade(kind, cascade)
    assert failed.value.code == expected


def test_cascade_report_partial_and_children_first():
    resolution = resolve_scope(
        session_id="ses_root",
        scope={"kind": "subtree", "root_id": "ses_root"},
        tree=TREE,
        cascade=CASCADE_SUBTREE,
    )
    outcomes = {"ses_a": "confirmed", "ses_a1": "confirmed", "ses_b": "failed"}
    report = build_cascade_report(resolution, outcomes, late_targets=["ses_late"])
    assert report["targets_total"] == 4
    assert report["confirmed"] == ["ses_a", "ses_a1"]
    assert report["failed"] == ["ses_b"]
    assert report["missing"] == ["ses_root"]  # 未给 outcome 默认 missing（fail-closed）
    assert report["late_targets"] == ["ses_late"]

    assert children_first_blocked(resolution, outcomes) == ["ses_b"]
    with pytest.raises(TxnError) as blocked:
        assert_parent_confirmable(resolution, outcomes, ordering="children_first")
    assert blocked.value.code == "TX_CASCADE_CHILD_FAILED"
    assert blocked.value.details["blocked_children"] == ["ses_b"]

    all_ok = {"ses_root": "confirmed", "ses_a": "confirmed", "ses_a1": "confirmed", "ses_b": "confirmed"}
    assert_parent_confirmable(resolution, all_ok, ordering="children_first")  # 不抛
    assert_parent_confirmable(resolution, outcomes, ordering="independent")  # 非 children_first 不抛


def test_scope_violations_overreach_and_missed():
    resolved = ["ses_a", "ses_b"]
    # 越界：写了 ses_c
    violations = check_scope_violations(resolved, ["ses_a", "ses_b", "ses_c"], policy="all_in_scope")
    assert violations["overreach"] == ["ses_c"]
    with pytest.raises(TxnError) as over:
        assert_no_scope_violation(resolved, ["ses_a", "ses_b", "ses_c"], policy="all_in_scope")
    assert over.value.code == "TX_INVALID_SCOPE"

    # 漏停：ses_b 未 confirmed 且未归因
    missed = check_scope_violations(resolved, ["ses_a"], policy="all_in_scope")
    assert missed["missed"] == ["ses_b"]
    with pytest.raises(TxnError) as miss:
        assert_no_scope_violation(resolved, ["ses_a"], policy="all_in_scope")
    assert miss.value.code == "TX_CASCADE_CHILD_FAILED"

    # 归因后不算漏停
    ok = assert_no_scope_violation(
        resolved, ["ses_a"], policy="all_in_scope",
        report={"failed": [], "missing": ["ses_b"], "confirmed": ["ses_a"]},
    )
    assert ok["missed"] == []

    # policy=none 不判漏停；late_targets 允许
    none_policy = assert_no_scope_violation(
        resolved, ["ses_a"], policy="none", late_targets=["ses_late"]
    )
    assert none_policy["missed"] == []
    assert_no_scope_violation(resolved, ["ses_late"], policy="none", late_targets=["ses_late"])
# ---------------------------------------------------------------------------
# K3：终端事务控制面整会话 purge（人类裁决 2026-12-14）
# ---------------------------------------------------------------------------


def _control(tmp_path):
    return TerminalTxnControlStore(str(tmp_path / "terminal_txn.db"))


def test_control_store_purge_session_removes_txn_and_targets(tmp_path):
    store = _control(tmp_path)
    try:
        sid = _sid()
        _request_control(store, sid)
        tid = store.list_open()[0]["transaction_id"]
        store.record_target_outcome(tid, sid, "confirmed")
        store.claim(tid)
        store.finish(tid, "failed", cause="test")

        result = store.purge_session(sid)
        assert result == {"removed_transactions": 1, "removed_targets": 1}
        assert store.latest_for_session(sid) is None
        # 幂等
        assert store.purge_session(sid) == {
            "removed_transactions": 0, "removed_targets": 0}
    finally:
        store.close()


def test_control_store_purge_refuses_inflight_transaction(tmp_path):
    store = _control(tmp_path)
    try:
        sid = _sid()
        _request_control(store, sid)
        with pytest.raises(TxnError) as failed:
            store.purge_session(sid)
        assert failed.value.code == "TX_PURGE_INFLIGHT"
        # 保守拒绝：进行中事务未被擅杀。
        assert store.latest_for_session(sid) is not None
    finally:
        store.close()


def _request_control(store, sid):
    return store.request(
        session_id=sid,
        request_id=_rid(),
        scope=SCOPE_NODE,
        cascade=CASCADE_NODE,
    )
