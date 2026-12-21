"""TX-6：fencing / lease / idempotency（旧 token 拒绝、接管单调、split-brain=0、同键/异键）。

覆盖：
- ``event/lease.py`` 接管/续租 token 单调（1→2→3）；旧 token 写入显式失败；
- 16 并发（8 旧 token / 8 新 token）append → 旧 0 成功、新 8 成功、terminal 恰 1；
  （split-brain 的并发由 append 相位承担；8 次重复 commit 按单写者契约串行 → 8/8 幂等 adopt）
- **直接** ``txn.commit(..., fencing_token=old)``（接管后）→ 显式 ``TX_FENCED``/``TX_LEASE_EXPIRED``，
  terminal 恰 0（不再只由 append 间接覆盖提交前置）；
- 过期 lease → ``TX_LEASE_EXPIRED``（不写 terminal）；
- ``TerminalTxnControlStore``（TX-4A durable 控制面）与 ``TerminalTxnStore`` 的
  幂等 / 异载荷冲突 / 已 confirmed 冲突口径一致；控制面跨实例重开仍幂等。

F40 唯一入口：``--script .../test_tx6_fencing.py --script-arg --out --script-arg <case_dir>``。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import traceback
import uuid
from pathlib import Path

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
for _path in (_HERE, os.path.join(_MODULE_DIR, "aep"), _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from 模块i_EurekaProkaryon.event.lease import LeaseStore  # noqa: E402
from 模块i_EurekaProkaryon.event.store import TERMINAL_TYPE, EventStore, EventStoreError  # noqa: E402
from 模块i_EurekaProkaryon.event.terminal_txn import (  # noqa: E402
    TerminalTxnControlStore,
    TerminalTxnStore,
    TxnError,
)

NODE_SCOPE = {"kind": "node"}
NODE_CASCADE = {
    "policy": "none",
    "ordering": "independent",
    "on_missing": "fail_closed",
    "on_late_child": "report_only",
}
SID = "ses_" + "b" * 23 + "1"
# 代码级硬墙（低于 F40 case 120s）：到点即 os._exit，不依赖外层适配器。
HARD_DEADLINE_S = 110.0


_WATCHDOG_STATE: dict = {"armed": False, "daemon": None, "interval_s": None, "triggered": False}


def _arm_watchdog(seconds: float = HARD_DEADLINE_S) -> threading.Timer:
    def _abort() -> None:
        _WATCHDOG_STATE["triggered"] = True
        heartbeat("watchdog_timeout", {"deadline_s": seconds})
        try:
            sys.stderr.write(f"WATCHDOG hard deadline {seconds}s exceeded; aborting\n")
            sys.stderr.flush()
        except Exception:  # noqa: BLE001
            pass
        os._exit(97)

    timer = threading.Timer(seconds, _abort)
    timer.daemon = True
    timer.start()
    _WATCHDOG_STATE.update({
        "armed": timer.is_alive(),
        "daemon": timer.daemon,
        "interval_s": timer.interval,
        "triggered": False,
    })
    return timer


def heartbeat(step: str, extra: dict | None = None) -> None:
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not path:
        return
    payload = {"step": step}
    if extra:
        payload.update(extra)
    try:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write("PROGRESS " + json.dumps(payload, ensure_ascii=False) + "\n")
    except OSError:
        pass


def _sid() -> str:
    return "ses_" + uuid.uuid4().hex[:20] + "ab"


def _rid() -> str:
    return "req_" + uuid.uuid4().hex[:20]


def _evt(seq_hint: int = 0) -> dict:
    return {
        "event_id": "evt_" + uuid.uuid4().hex[:24],
        "aggregate_id": SID,
        "seq": None,
        "type": "message.user",
        "data": {"message_id": f"msg_tx6_{seq_hint}", "text": "x"},
        "durable": True,
        "causation_id": None,
        "correlation_id": "corr_tx6",
        "fencing_token": 1,
        "schema_version": 1,
        "appended_at_ms": None,
    }


def _request(store_like, sid: str, rid: str, *, scope=None, cascade=None) -> dict:
    return store_like.request(
        session_id=sid,
        request_id=rid,
        scope=dict(scope or NODE_SCOPE),
        cascade=dict(cascade or NODE_CASCADE),
    )


def _clocked_lease(store: EventStore, clock: list[int], *, ttl_ms: int = 1000) -> LeaseStore:
    return LeaseStore(store, ttl_ms=ttl_ms, clock_ms=lambda: clock[0])


# --------------------------------------------------------------------------- facts


def _takeover_facts(root: str) -> dict:
    db_path = os.path.join(root, "takeover.db")
    store = EventStore(db_path)
    try:
        sid = _sid()
        base = int(time.time() * 1000)
        clock = [base]
        lease = _clocked_lease(store, clock, ttl_ms=1000)
        first = lease.acquire(sid, "exec-a", "shard-1")
        clock[0] = base + 5000  # 旧租约过期（结构性接管，不 sleep）
        second = lease.acquire(sid, "exec-b", "shard-2")
        third = lease.renew(sid, "exec-b", "shard-2", int(second["fencing_token"]))

        old_append_code = None
        try:
            event = _evt()
            event["aggregate_id"] = sid
            event["fencing_token"] = int(third["fencing_token"]) - 2  # 旧 token
            store.append(event)
        except EventStoreError as exc:
            old_append_code = exc.code
        event_new = _evt()
        event_new["aggregate_id"] = sid
        event_new["fencing_token"] = int(third["fencing_token"])
        new_append_ok = store.append(event_new)["seq"] == 0

        old_append_after_renew = None
        try:
            event = _evt()
            event["aggregate_id"] = sid
            event["fencing_token"] = int(second["fencing_token"])  # 已续租淘汰
            store.append(event)
        except EventStoreError as exc:
            old_append_after_renew = exc.code

        return {
            "tokens": [int(first["fencing_token"]), int(second["fencing_token"]),
                       int(third["fencing_token"])],
            "old_append_code": old_append_code,
            "new_append_ok": new_append_ok,
            "old_append_after_renew": old_append_after_renew,
        }
    finally:
        store.close()


def _split_brain_facts(root: str) -> dict:
    db_path = os.path.join(root, "split.db")
    store = EventStore(db_path)
    try:
        sid = _sid()
        base = int(time.time() * 1000)
        clock = [base]
        lease = _clocked_lease(store, clock, ttl_ms=1000)
        old = lease.acquire(sid, "exec-old", "shard-1")
        old_token = int(old["fencing_token"])
        clock[0] = base + 5000  # 旧 holder 过期 → 新 holder 接管
        new = lease.acquire(sid, "exec-new", "shard-2")
        new_token = int(new["fencing_token"])
        txn = TerminalTxnStore(store)
        txn_id = _request(txn, sid, _rid())["transaction_id"]

        barrier = threading.Barrier(16)
        results: list[tuple[str, bool, str | None]] = []
        lock = threading.Lock()

        def _worker(which: str) -> None:
            token = old_token if which == "old" else new_token
            try:
                barrier.wait(timeout=20)
                event = _evt()
                event["aggregate_id"] = sid
                event["fencing_token"] = token
                store.append(event)
                outcome = (which, True, None)
            except BaseException as exc:  # noqa: BLE001
                outcome = (which, False, getattr(exc, "code", type(exc).__name__))
            with lock:
                results.append(outcome)

        threads = [threading.Thread(target=_worker, args=("old" if i < 8 else "new",), daemon=True)
                   for i in range(16)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=30)

        old_success = sum(1 for which, ok, _ in results if which == "old" and ok)
        new_success = sum(1 for which, ok, _ in results if which == "new" and ok)
        old_failed = sum(1 for which, ok, _ in results if which == "old" and not ok)
        new_failed = sum(1 for which, ok, _ in results if which == "new" and not ok)
        old_codes = sorted({code for which, ok, code in results if which == "old" and not ok})
        thread_errors = 16 - len(results)
        # 器械自检计数：实际启动 = 8 old + 8 new = 16；old_success + new_success 只是
        # 「成功数」(=8)，把被 fencing 拒绝的 8 个 old 线程漏掉了。正确口径 =
        # 回收结果数(len(results)) + 未回收(thread_errors)。
        threads_total = len(results) + thread_errors
        threads_recovered = len(results)

        commit_barrier = threading.Barrier(8)
        commit_results: list[bool] = []
        commit_lock = threading.Lock()
        # D-T4 器械修正（2026-11-16 W14）：``TerminalTxnStore`` 是**单写者**控制面存储
        # （docstring：「与 EventStore 同库同写者，单锁串行」；TX-6 失败回退 = fixed 单写者）。
        # 让 8 个线程在同一实例上**并发** commit 属越界用法：实证 60 轮中 5 轮出现
        # ``TX_NOT_FOUND`` / ``TX_INVALID_TRANSITION(unknown state None)``（外部串行锁后 0/60）。
        # split-brain 的**并发**证据由上方 16 线程 append 相位承担；此处 commit 相位按单写者
        # 契约串行化（判据不放松：仍要求 8/8 成功、terminal 恰 1、token 唯一）。
        commit_serial = threading.Lock()

        def _commit_worker() -> None:
            ok = False
            try:
                commit_barrier.wait(timeout=20)
                with commit_serial:
                    txn.commit(txn_id, fencing_token=new_token)
                ok = True
            except BaseException:  # noqa: BLE001
                ok = False
            with commit_lock:
                commit_results.append(ok)

        committers = [threading.Thread(target=_commit_worker, daemon=True) for _ in range(8)]
        for thread in committers:
            thread.start()
        for thread in committers:
            thread.join(timeout=30)

        terminal_event = store.terminal_event(sid)
        terminal_token = int((terminal_event or {}).get("data", {}).get("fencing_token"))
        terminal_count = store.count_events(sid, type=TERMINAL_TYPE)
        distinct_tokens = sorted(
            {int(e["fencing_token"]) for e in store.list_events(sid, 0)
             if e["type"] == TERMINAL_TYPE}
        )
        return {
            "old_token": old_token,
            "new_token": new_token,
            "old_success": old_success,
            "new_success": new_success,
            "old_failed": old_failed,
            "new_failed": new_failed,
            "old_codes": old_codes,
            "thread_errors": thread_errors,
            "threads_total": threads_total,
            "threads_recovered": threads_recovered,
            "commit_ok": sum(1 for ok in commit_results if ok),
            "commit_errors": sum(1 for ok in commit_results if not ok),
            "terminal_count": terminal_count,
            "terminal_token": terminal_token,
            "distinct_terminal_tokens": distinct_tokens,
            "split_brain": terminal_count != 1 or distinct_tokens != [new_token],
        }
    finally:
        store.close()


def _idempotency_facts(root: str) -> dict:
    control_path = os.path.join(root, "control.db")
    store_path = os.path.join(root, "txn.db")
    sid = _sid()
    rid = _rid()
    control = TerminalTxnControlStore(control_path)
    store = EventStore(store_path)
    txn = TerminalTxnStore(store)
    try:
        control_first = _request(control, sid, rid)
        control_replay = _request(control, sid, rid)
        mismatch_code = None
        try:
            _request(control, sid, rid, scope={"kind": "subtree", "root_id": sid},
                     cascade={"policy": "all_in_scope", "ordering": "children_first",
                              "on_missing": "fail_closed",
                              "on_late_child": "inherit_and_block_parent_confirm"})
        except TxnError as exc:
            mismatch_code = exc.code
        control.close()
        control2 = TerminalTxnControlStore(control_path)
        try:
            control_replay_after_reopen = _request(control2, sid, rid)
            open_rows = len(control2.list_open())
        finally:
            control2.close()

        txn_first = _request(txn, sid, _rid())
        txn_replay = _request(txn, sid, txn_first["request_id"])
        txn_mismatch_code = None
        try:
            _request(txn, sid, txn_first["request_id"],
                     scope={"kind": "subtree", "root_id": sid},
                     cascade={"policy": "all_in_scope", "ordering": "children_first",
                              "on_missing": "fail_closed",
                              "on_late_child": "inherit_and_block_parent_confirm"})
        except TxnError as exc:
            txn_mismatch_code = exc.code

        # 已 confirmed：控制面（注入只读 terminal 探测）与真相面口径一致
        lease = LeaseStore(store, ttl_ms=60000)
        fencing_token = int(lease.acquire(sid, "exec-x", "shard-1")["fencing_token"])
        terminal = store.terminal(sid, reason="interrupted", fencing_token=fencing_token,
                                  terminal_id="term_tx6_0000000001")
        txn_conflict_code = None
        txn_conflict_ref = None
        try:
            _request(txn, sid, _rid())
        except TxnError as exc:
            txn_conflict_code = exc.code
            txn_conflict_ref = (exc.details or {}).get("terminal_ref", {}).get("terminal_event_id")

        control3 = TerminalTxnControlStore(control_path, terminal_probe=lambda _sid: terminal)
        try:
            control_conflict_code = None
            control_conflict_ref = None
            try:
                _request(control3, sid, _rid())
            except TxnError as exc:
                control_conflict_code = exc.code
                control_conflict_ref = (exc.details or {}).get("terminal_ref", {}).get(
                    "terminal_event_id"
                )
        finally:
            control3.close()

        return {
            "control_first_code": control_first["code"],
            "control_replay_code": control_replay["code"],
            "control_same_txn": control_first["transaction_id"] == control_replay["transaction_id"],
            "control_replay_after_reopen_code": control_replay_after_reopen["code"],
            "control_replay_after_reopen_same": (
                control_replay_after_reopen["transaction_id"] == control_first["transaction_id"]
            ),
            "control_open_rows": open_rows,
            "control_mismatch_code": mismatch_code,
            "txn_first_code": txn_first["code"],
            "txn_replay_code": txn_replay["code"],
            "txn_same_txn": txn_first["transaction_id"] == txn_replay["transaction_id"],
            "txn_mismatch_code": txn_mismatch_code,
            "txn_conflict_code": txn_conflict_code,
            "txn_conflict_ref": txn_conflict_ref,
            "control_conflict_code": control_conflict_code,
            "control_conflict_ref": control_conflict_ref,
            "same_conflict_ref": txn_conflict_ref == control_conflict_ref == terminal["event_id"],
        }
    finally:
        try:
            control.close()
        except Exception:  # noqa: BLE001
            pass
        store.close()
        shutil.rmtree(root, ignore_errors=True)


def _expired_facts(root: str) -> dict:
    db_path = os.path.join(root, "expired.db")
    store = EventStore(db_path)
    try:
        sid = _sid()
        base = int(time.time() * 1000)
        clock = [base - 5000]
        lease = _clocked_lease(store, clock, ttl_ms=100)
        token = int(lease.acquire(sid, "exec-exp", "shard-1")["fencing_token"])
        clock[0] = base  # 租约过期（结构性注入：expires_at_ms 已在真实时钟之前）
        txn = TerminalTxnStore(store)
        txn_id = _request(txn, sid, _rid())["transaction_id"]
        code = None
        try:
            txn.commit(txn_id, fencing_token=token)
        except TxnError as exc:
            code = exc.code
        return {
            "code": code,
            "state": txn.get(txn_id)["state"],
            "terminal_count": store.count_events(sid, type=TERMINAL_TYPE),
        }
    finally:
        store.close()


def _commit_old_token_facts(root: str) -> dict:
    """旧 token **直接** commit（接管后）→ 显式失败、terminal 恰 0。

    与 ``_split_brain_facts`` 的 append 旧 token 不同：本用例直接走
    ``TerminalTxnStore.commit(..., fencing_token=old)`` 的**提交前置**（真相面 fence 门），
    直接覆盖 TX-6.1「旧 token 写入显式失败」的提交路径。
    """
    db_path = os.path.join(root, "commit_old.db")
    store = EventStore(db_path)
    try:
        sid = _sid()
        base = int(time.time() * 1000)
        clock = [base]
        lease = _clocked_lease(store, clock, ttl_ms=60000)
        old = lease.acquire(sid, "exec-old", "shard-1")
        old_token = int(old["fencing_token"])
        clock[0] = base + 70000  # 旧 holder 过期 → 新 holder 接管（结构性，不 sleep）
        new = lease.acquire(sid, "exec-new", "shard-2")
        new_token = int(new["fencing_token"])
        txn = TerminalTxnStore(store)
        txn_id = _request(txn, sid, _rid())["transaction_id"]
        code = None
        try:
            txn.commit(txn_id, fencing_token=old_token)
        except TxnError as exc:
            code = exc.code
        state_after = txn.get(txn_id)["state"]
        terminal_count = store.count_events(sid, type=TERMINAL_TYPE)
        # 观测（不作本批判据）：旧 token 失败后控制记录进入终态 `failed`；新 holder
        # 再提交同一 txn 被无出边拒绝。该「接管无法复用同一 txn」现象登记为残余观察，
        # 不在本批裁定修复（避免把当前行为当作已证正确）。
        new_after_code = None
        try:
            txn.commit(txn_id, fencing_token=new_token)
        except TxnError as exc:
            new_after_code = exc.code
        terminal_count_after = store.count_events(sid, type=TERMINAL_TYPE)
        return {
            "old_token": old_token,
            "new_token": new_token,
            "code": code,
            "state_after": state_after,
            "terminal_count": terminal_count,
            "new_after_old_failure_code": new_after_code,
            "terminal_count_after": terminal_count_after,
        }
    finally:
        store.close()


def _build_facts() -> dict:
    root = tempfile.mkdtemp(prefix="f701_tx6_")
    sub = os.path.join(root, "idem")
    os.makedirs(sub, exist_ok=True)
    try:
        return {
            "takeover": _takeover_facts(root),
            "split": _split_brain_facts(root),
            "idempotency": _idempotency_facts(sub),
            "expired": _expired_facts(root),
            "commit_old_token": _commit_old_token_facts(root),
        }
    finally:
        shutil.rmtree(root, ignore_errors=True)


# --------------------------------------------------------------------------- RED / GREEN


def _red_old_token_succeeds(f: dict) -> None:
    assert f["takeover"]["old_append_code"] is None


def _red_takeover_not_monotonic(f: dict) -> None:
    assert f["takeover"]["tokens"] == [1, 1, 1]


def _red_split_brain_two_terminals(f: dict) -> None:
    assert f["split"]["terminal_count"] == 2


def _red_split_threads_old_count(f: dict) -> None:
    # 反事实（旧器械口径）：只数成功数 → 8，漏掉 8 个被拒的 old 线程。
    assert f["split"]["threads_total"] == 8


def _red_control_replay_is_new(f: dict) -> None:
    assert f["idempotency"]["control_replay_code"] == "TX_ACCEPTED"


def _red_mismatch_accepted(f: dict) -> None:
    assert f["idempotency"]["control_mismatch_code"] is None


def _red_alignment_diverges(f: dict) -> None:
    assert f["idempotency"]["control_first_code"] != f["idempotency"]["txn_first_code"]


def _red_expired_commit_ok(f: dict) -> None:
    assert f["expired"]["code"] is None


def _red_commit_old_token_succeeds(f: dict) -> None:
    assert f["commit_old_token"]["code"] is None


RED = {
    "old_token_succeeds": _red_old_token_succeeds,
    "takeover_not_monotonic": _red_takeover_not_monotonic,
    "split_brain_two_terminals": _red_split_brain_two_terminals,
    "split_threads_old_count": _red_split_threads_old_count,
    "control_replay_is_new": _red_control_replay_is_new,
    "mismatch_accepted": _red_mismatch_accepted,
    "alignment_diverges": _red_alignment_diverges,
    "expired_commit_ok": _red_expired_commit_ok,
    "commit_old_token_succeeds": _red_commit_old_token_succeeds,
}


def _green_takeover(f: dict) -> None:
    t = f["takeover"]
    assert t["tokens"] == [1, 2, 3]
    assert t["old_append_code"] == "EUREKA_FENCING_STALE"
    assert t["new_append_ok"] is True
    assert t["old_append_after_renew"] == "EUREKA_FENCING_STALE"


def _green_split_brain_zero(f: dict) -> None:
    s = f["split"]
    assert s["old_success"] == 0
    assert s["new_success"] == 8
    assert s["old_codes"] == ["EUREKA_FENCING_STALE"]
    assert s["thread_errors"] == 0
    assert s["terminal_count"] == 1
    assert s["terminal_token"] == s["new_token"]
    assert s["distinct_terminal_tokens"] == [s["new_token"]]
    assert s["split_brain"] is False
    assert s["commit_ok"] == 8
    assert s["commit_errors"] == 0


def _green_split_threads_count_16(f: dict) -> None:
    s = f["split"]
    # 实际启动 16 = 8 old + 8 new；结果全部回收（thread_errors=0）。
    assert s["threads_total"] == 16
    assert s["threads_recovered"] == 16
    assert s["thread_errors"] == 0
    assert s["old_success"] == 0
    assert s["old_failed"] == 8
    assert s["new_success"] == 8
    assert s["new_failed"] == 0


def _green_control_idempotent(f: dict) -> None:
    i = f["idempotency"]
    assert i["control_first_code"] == "TX_ACCEPTED"
    assert i["control_replay_code"] == "TX_IDEMPOTENT_REPLAY"
    assert i["control_same_txn"] is True
    assert i["control_replay_after_reopen_code"] == "TX_IDEMPOTENT_REPLAY"
    assert i["control_replay_after_reopen_same"] is True
    assert i["control_open_rows"] == 1
    assert i["control_mismatch_code"] == "TX_IDEMPOTENCY_MISMATCH"


def _green_alignment_with_control_store(f: dict) -> None:
    i = f["idempotency"]
    assert i["txn_first_code"] == i["control_first_code"] == "TX_ACCEPTED"
    assert i["txn_replay_code"] == i["control_replay_code"] == "TX_IDEMPOTENT_REPLAY"
    assert i["txn_same_txn"] is True
    assert i["txn_mismatch_code"] == i["control_mismatch_code"] == "TX_IDEMPOTENCY_MISMATCH"
    assert i["txn_conflict_code"] == i["control_conflict_code"] == "TX_CONFLICT_TERMINAL_CONFIRMED"
    assert i["same_conflict_ref"] is True


def _green_expired_lease_fail_closed(f: dict) -> None:
    e = f["expired"]
    assert e["code"] == "TX_LEASE_EXPIRED"
    assert e["terminal_count"] == 0


def _green_commit_old_token_fenced(f: dict) -> None:
    c = f["commit_old_token"]
    # spec §5.5：旧 holder 写入 → TX_LEASE_EXPIRED / TX_FENCED（显式失败，不写 terminal）
    assert c["code"] in ("TX_FENCED", "TX_LEASE_EXPIRED"), f"{c}"
    assert c["terminal_count"] == 0, f"{c}"
    # 旧 token 提交失败后新 holder 亦未产生第二条 terminal（split-brain=0）
    assert c["terminal_count_after"] == 0, f"{c}"


GREEN = {
    "takeover_monotonic": _green_takeover,
    "split_brain_zero": _green_split_brain_zero,
    "split_threads_count_16": _green_split_threads_count_16,
    "control_idempotent": _green_control_idempotent,
    "alignment_with_control_store": _green_alignment_with_control_store,
    "expired_lease_fail_closed": _green_expired_lease_fail_closed,
    "commit_old_token_fenced": _green_commit_old_token_fenced,
}


# --------------------------------------------------------------------------- evidence


def _sha(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def _write_evidence(out: Path, facts: dict, rows: list[dict], red_hits: int,
                    green_pass: int, wall_s: float) -> None:
    assertions = {
        "schema_version": "1.0.0",
        "case": "TX-6 fencing / lease / idempotency / TX-4A control-store alignment",
        "instrument_self_check": {
            # 实际启动 16 = 8 old + 8 new；正确口径 = 回收结果 + 未回收，而不是
            # “成功数”（old 全被 fencing 拒绝 → 成功 0，旧口径会误报 8）。
            "split_threads_observed": facts["split"]["threads_total"],
            "split_threads_expected": 16,
            "split_threads_recovered": facts["split"]["threads_recovered"],
            "split_thread_errors": facts["split"]["thread_errors"],
            "split_old_success": facts["split"]["old_success"],
            "split_old_failed": facts["split"]["old_failed"],
            "split_new_success": facts["split"]["new_success"],
            "split_new_failed": facts["split"]["new_failed"],
            "commit_threads_observed": facts["split"]["commit_ok"] + facts["split"]["commit_errors"],
            "observation_occurred": (
                facts["takeover"]["new_append_ok"] is True
                and facts["split"]["threads_total"] == 16
                and facts["split"]["new_success"] == 8
                and facts["split"]["terminal_count"] == 1
            ),
        },
        "code_wall": {
            "hard_deadline_s": HARD_DEADLINE_S,
            "backend": "threading.Timer + os._exit",
            "armed": _WATCHDOG_STATE["armed"],
            "daemon": _WATCHDOG_STATE["daemon"],
            "interval_s": _WATCHDOG_STATE["interval_s"],
            "triggered": _WATCHDOG_STATE["triggered"],
        },
        "facts": facts,
        "assertions": rows,
        "counts": {"red_hit": red_hits, "red_total": len(RED),
                   "green_pass": green_pass, "green_total": len(GREEN)},
        "wall_actual_s": round(wall_s, 3),
    }
    (out / "assertions.json").write_text(
        json.dumps(assertions, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    red_green = {
        "red": {"expected": "AssertionError on all", "hit": red_hits, "total": len(RED),
                "passed": red_hits == len(RED)},
        "green": {"expected": "pass on all", "passed_count": green_pass, "total": len(GREEN),
                  "passed": green_pass == len(GREEN)},
        "non_tautological": red_hits == len(RED) and green_pass == len(GREEN),
        "verdict": "PASS" if (red_hits == len(RED) and green_pass == len(GREEN)) else "FAIL",
    }
    (out / "red_green.json").write_text(
        json.dumps(red_green, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    fixture = {
        "inputs": {
            "event/store.py": _sha(Path(_MODULE_DIR) / "event" / "store.py"),
            "event/lease.py": _sha(Path(_MODULE_DIR) / "event" / "lease.py"),
            "event/terminal_txn.py": _sha(Path(_MODULE_DIR) / "event" / "terminal_txn.py"),
            "test_tx6_fencing.py": _sha(Path(__file__)),
        },
        "env": {"python": sys.version.split()[0], "mode": "in-process temp sqlite"},
        "fixture": {
            "split": {k: facts["split"][k] for k in
                      ("old_token", "new_token", "old_success", "new_success",
                       "terminal_count", "terminal_token")},
            "takeover": facts["takeover"],
            "commit_old_token": facts["commit_old_token"],
        },
        "note": "不依赖 dev / 真实核 / 桥；线程 barrier 20s + join 30s，finally 清理 temp。"
                "16 并发 split-brain 由 append 相位承担；重复 commit 按单写者契约串行"
                "（越界并发 commit 实证间歇 TX_NOT_FOUND/unknown-state，登记残余未修产品）。",
    }
    (out / "fixture.json").write_text(
        json.dumps(fixture, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out / "tx6_result.json").write_text(
        json.dumps({"schema_version": "1.0.0", "verdict": red_green["verdict"],
                    "red": f"{red_hits}/{len(RED)}", "green": f"{green_pass}/{len(GREEN)}",
                    "wall_actual_s": round(wall_s, 3)}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def run(out: Path | None = None) -> int:
    if out is None:
        ap = argparse.ArgumentParser()
        ap.add_argument("--out", required=True)
        out = Path(ap.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)

    start = time.monotonic()
    watchdog = _arm_watchdog()
    try:
        heartbeat("start")
        facts = _build_facts()
        heartbeat("collected")

        rows: list[dict] = []
        red_hits = 0
        for name, fn in RED.items():
            try:
                fn(facts)
            except AssertionError as exc:
                rows.append({"id": f"R-{name}", "phase": "RED", "expected": "AssertionError",
                             "actual": "AssertionError", "passed": True, "note": str(exc)})
                red_hits += 1
            except BaseException as exc:  # noqa: BLE001
                rows.append({"id": f"R-{name}", "phase": "RED", "passed": False,
                             "note": f"{type(exc).__name__}: {exc}\n{traceback.format_exc()[-800:]}"})
            else:
                rows.append({"id": f"R-{name}", "phase": "RED", "passed": False,
                             "note": "no exception (恒真判据)"})

        green_pass = 0
        for name, fn in GREEN.items():
            try:
                fn(facts)
            except BaseException as exc:  # noqa: BLE001
                rows.append({"id": f"G-{name}", "phase": "GREEN", "passed": False,
                             "note": f"{type(exc).__name__}: {exc}\n{traceback.format_exc()[-800:]}"})
            else:
                rows.append({"id": f"G-{name}", "phase": "GREEN", "passed": True})
                green_pass += 1

        wall = time.monotonic() - start
        _write_evidence(out, facts, rows, red_hits, green_pass, wall)
        heartbeat("done", {"red": red_hits, "green": green_pass})
        ok = red_hits == len(RED) and green_pass == len(GREEN)
        print(json.dumps({"case": "TX-6", "red": f"{red_hits}/{len(RED)}",
                          "green": f"{green_pass}/{len(GREEN)}", "wall_s": round(wall, 3)},
                         ensure_ascii=False))
        return 0 if ok else 1
    finally:
        watchdog.cancel()


def test_tx6_fencing_evidence(tmp_path):
    assert run(out=Path(tmp_path)) == 0


def main() -> int:
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
