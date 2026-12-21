#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""W16 · TX4-EXEC 实际终止执行（execution slice 1）红先证 + 回归资产。

覆盖（纯进程内 / 无 dev / 无真实核 / 无桥 / 无 live）：
- Store：claim / record_target_outcome / finish / add_late_targets 持久且单 worker（重复 claim 拒绝）。
- Executor：node/subtree/set 的实际 interrupt（非 0）；children_first depth 降序（子先父后）；
  independent 按 resolved / set 按 ids 排序；idle-noop 在 deadline 内无 terminal = missing（fail-closed）。
- 父子失败：任一子 failed/missing → 父不得 confirmed；父 terminal reason=failed +
  error_code=TX_CASCADE_CHILD_FAILED；txn failed(cascade_child_failed)；report complete=false。
- 迟到子：父 interrupt 前 discover(force,strict) 纳入新后代；inherit 模式父不得先于迟到子 confirm；
  父已 terminal 后才发现 → late_targets 记录、complete=false、不重写父 terminal；report_only 仅报告。
- Router：expected_fencing_token / expected_state_seq 分别 TX_FENCED / TX_CONFLICT_SCOPE（匹配则受理）；
  governance/subagent 越权 → TX_PERMISSION_DENIED（不部分执行）；daemon 单 worker 真正推进到 terminal。

RED（修复前）：executor 模块不存在 → 所有执行面断言失败；expected/actor 仍沿用旧行为。
GREEN（修复后）：同一断言全 PASS。
F40 唯一入口：
  python test_reports/_harness/test_entry_adapter.py \
    --script modules/模块i_EurekaProkaryon/session/test_tx4_terminal_exec.py \
    --script-arg --out --script-arg <case_dir>
"""
from __future__ import annotations

import argparse
import importlib
import json
import os
import sys
import tempfile
import threading
import time
import traceback
import uuid
from pathlib import Path
from types import SimpleNamespace

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
for _path in (_HERE, os.path.join(_MODULE_DIR, "aep"), _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from 模块i_EurekaProkaryon.event.terminal_txn import (  # noqa: E402
    TerminalTxnControlStore,
    TxnError,
)
from router import RouterService, SessionMeta  # noqa: E402

HARD_DEADLINE_S = 110.0
_WATCHDOG_STATE: dict = {"armed": False, "triggered": False, "interval_s": None}

ROOT = "ses_w16_root"
A = "ses_w16_a"
A1 = "ses_w16_a1"
B = "ses_w16_b"
A2_LATE = "ses_w16_a2_late"
B_LATE = "ses_w16_b_late"

NODE_CASCADE = {
    "policy": "none",
    "ordering": "independent",
    "on_missing": "fail_closed",
    "on_late_child": "report_only",
}
SUB_CASCADE = {
    "policy": "all_in_scope",
    "ordering": "children_first",
    "on_missing": "fail_closed",
    "on_late_child": "inherit_and_block_parent_confirm",
}
SUB_REPORT_ONLY = {
    "policy": "none",
    "ordering": "children_first",
    "on_missing": "fail_closed",
    "on_late_child": "report_only",
}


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
    _WATCHDOG_STATE.update(
        {"armed": timer.is_alive(), "interval_s": timer.interval, "triggered": False}
    )
    return timer


# --------------------------------------------------------------------------- fakes


class FakeClock:
    """可控时钟：sleep 推进逻辑时间（确定性，不依赖 wall-clock）。"""

    def __init__(self) -> None:
        self.ms = 1_000_000

    def now_ms(self) -> int:
        return self.ms

    def sleep(self, seconds: float) -> None:
        self.ms += max(1, int(round(float(seconds) * 1000.0)))


class FakeWorld:
    """假 session 树 + 假 shard interrupt/state/probe/tree/discover。"""

    def __init__(
        self,
        tree: list[tuple[str, str]],
        *,
        busy: set[str] | None = None,
        idle: set[str] | None = None,
        fail_interrupt: set[str] | None = None,
        late_add: tuple[int, str, str] | None = None,
        clock: FakeClock | None = None,
    ) -> None:
        self.parents = {sid: parent for sid, parent in tree}
        self.states = {sid: "busy" for sid in self.parents}
        for sid in idle or set():
            self.states[sid] = "idle"
        for sid in busy or set():
            self.states[sid] = "busy"
        self.fail_interrupt = set(fail_interrupt or set())
        self.late_add = late_add  # (discover_call_no, parent, child_id)
        self.terminals: dict[str, dict] = {}
        self.interrupts: list[dict] = []
        self.discover_calls: list[dict] = []
        self.state_calls = 0
        self.clock = clock or FakeClock()
        self.tree_version = 1

    # -- tree / discovery ---------------------------------------------------
    def tree(self) -> dict:
        return {
            "tree_id": "w16-tree",
            "version": self.tree_version,
            "nodes": {
                sid: {"parent": (parent or None), "tree_id": "w16-tree"}
                for sid, parent in self.parents.items()
            },
        }

    def discover(self, *, force: bool = False, strict: bool = False) -> int:
        self.discover_calls.append({"force": bool(force), "strict": bool(strict)})
        added = 0
        if self.late_add is not None:
            at_call, parent, child = self.late_add
            if len(self.discover_calls) == at_call and child not in self.parents:
                self.parents[child] = parent
                self.states[child] = "busy"
                self.tree_version += 1
                added = 1
        return added

    # -- interrupt / state / probe -----------------------------------------
    def interrupt(self, sid: str, body: dict | None = None) -> tuple[int, dict]:
        body = dict(body or {})
        self.interrupts.append({"sid": sid, "body": body, "at_ms": self.clock.now_ms()})
        state = self.states.get(sid)
        if state == "terminal":
            return 200, {"session_id": sid, "noop": True, "state_at_accept": "terminal"}
        if state == "idle":
            return 200, {"session_id": sid, "noop": True, "state_at_accept": "idle"}
        if sid in self.fail_interrupt:
            return 500, {"code": "EUREKA_SHARD_DOWN", "message": "fake shard down"}
        reason = body.get("terminal_reason") or "interrupted"
        if reason not in ("interrupted", "completed", "failed"):
            return 400, {"code": "EUREKA_BAD_REQUEST", "message": "bad terminal_reason"}
        self.states[sid] = "terminal"
        self.terminals[sid] = {
            "event_id": f"evt_{sid}_{len(self.terminals)}",
            "aggregate_id": sid,
            "seq": 10 + len(self.terminals),
            "type": "session.terminal",
            "data": {
                "session_id": sid,
                "reason": reason,
                "terminal_id": f"term_{sid}",
                "error_code": body.get("error_code"),
                "error_details": body.get("error_details"),
            },
            "appended_at_ms": self.clock.now_ms(),
        }
        return 202, {
            "session_id": sid,
            "interrupt_id": "int_w16",
            "accepted_at_ms": self.clock.now_ms(),
            "state_at_accept": "busy",
            "terminal_pending": True,
        }

    def state(self, sid: str) -> dict:
        self.state_calls += 1
        return {"session_id": sid, "state": self.states.get(sid, "idle")}

    def probe(self, sid: str) -> dict | None:
        return self.terminals.get(sid)

    # -- introspection ------------------------------------------------------
    def interrupt_sids(self) -> list[str]:
        return [row["sid"] for row in self.interrupts]


class StubPort:
    """只读事件面桩（router._probe_terminal 用）。"""

    def __init__(self) -> None:
        self.events: list[dict] = []

    def fetch_events(self, **kwargs):  # noqa: ANN003
        return list(self.events)


class FakePool:
    """最小 shard 池桩（仅 router 执行路径所需）。"""

    def __init__(self) -> None:
        self.bound: list[tuple[str, str, str]] = []

    def alive_shards(self):
        return ["shard_1"]

    def dead_shards(self):
        return set()

    def refresh(self):
        return None

    def shard_port(self, shard_id: str) -> int:
        return 1 if shard_id == "shard_1" else 0

    def shard_serviceable(self, shard_id: str, timeout_s: float = 1.0) -> bool:
        return True

    def shard_of(self, session_id: str):
        return "shard_1"

    def bind_session(self, session_id: str, shard_id: str, state: str) -> None:
        self.bound.append((session_id, shard_id, state))

    def mark_state(self, session_id: str, state: str) -> None:
        return None

    def mark_dead(self, shard_id: str) -> None:
        return None


def _load_executor():
    try:
        module = importlib.import_module("模块i_EurekaProkaryon.event.terminal_txn_exec")
    except Exception:  # noqa: BLE001 - RED 期模块不存在
        return None, "module_missing"
    return getattr(module, "TerminalTxnExecutor", None), None


def _tmp_db(root: str, tag: str) -> str:
    return os.path.join(root, f"terminal_txn_{tag}_{uuid.uuid4().hex[:8]}.db")


def _request(store, *, session_id: str = ROOT, request_id: str, scope: dict, cascade: dict,
             tree: dict, deadline_ms: int | None = None) -> dict:
    return store.request(
        session_id=session_id,
        request_id=request_id,
        scope=scope,
        cascade=cascade,
        tree=tree,
        deadline_ms=deadline_ms,
    )


def _make_executor(store, world: FakeWorld, *, drain_deadline_ms: int = 120,
                   poll_interval_ms: int = 10, use_tree: bool = True):
    executor_cls, err = _load_executor()
    if executor_cls is None:
        raise RuntimeError(f"TerminalTxnExecutor 不可用: {err}")
    return executor_cls(
        store,
        interrupt=world.interrupt,
        state=world.state,
        probe_terminal=world.probe,
        tree_snapshot=(world.tree if use_tree else (lambda: None)),
        discover=world.discover,
        clock_ms=world.clock.now_ms,
        sleep=world.clock.sleep,
        drain_deadline_ms=drain_deadline_ms,
        poll_interval_ms=poll_interval_ms,
    )


# --------------------------------------------------------------------------- facts


def _fact_executor_node(root: str) -> dict:
    out: dict = {}
    world = FakeWorld([(ROOT, "")])
    db = _tmp_db(root, "node")
    store = TerminalTxnControlStore(db)
    try:
        txn = _request(store, request_id="req_w16_node_01", scope={"kind": "node"},
                      cascade=NODE_CASCADE, tree=world.tree())
        out["txn_id"] = txn["transaction_id"]
        out["accepted_state"] = txn["state"]
        out["interrupts_before"] = list(world.interrupt_sids())
        executor = _make_executor(store, world)
        result = executor.run_once(txn["transaction_id"])
        view = store.get(txn["transaction_id"])
        out.update(
            {
                "result": result,
                "final_state": view["state"],
                "cause": view.get("cause"),
                "report": view.get("cascade_report"),
                "outcomes": view.get("target_outcomes"),
                "interrupts": list(world.interrupt_sids()),
                "terminal": world.terminals.get(ROOT),
                "interrupt_bodies": [row["body"] for row in world.interrupts],
            }
        )
    finally:
        store.close()
    return out


def _fact_executor_idle(root: str) -> dict:
    out: dict = {}
    world = FakeWorld([(ROOT, "")], idle={ROOT})
    db = _tmp_db(root, "idle")
    store = TerminalTxnControlStore(db)
    try:
        txn = _request(store, request_id="req_w16_idle_01", scope={"kind": "node"},
                      cascade=NODE_CASCADE, tree=world.tree())
        executor = _make_executor(store, world, drain_deadline_ms=120, poll_interval_ms=10)
        executor.run_once(txn["transaction_id"])
        view = store.get(txn["transaction_id"])
        out.update(
            {
                "final_state": view["state"],
                "cause": view.get("cause"),
                "report": view.get("cascade_report"),
                "outcomes": view.get("target_outcomes"),
                "interrupts": list(world.interrupt_sids()),
                "terminal": world.terminals.get(ROOT),
            }
        )
    finally:
        store.close()
    return out


def _fact_children_first(root: str) -> dict:
    out: dict = {}
    world = FakeWorld([(ROOT, ""), (A, ROOT), (A1, A), (B, ROOT)])
    db = _tmp_db(root, "children")
    store = TerminalTxnControlStore(db)
    try:
        txn = _request(store, request_id="req_w16_children_01",
                      scope={"kind": "subtree", "root_id": ROOT},
                      cascade=SUB_CASCADE, tree=world.tree())
        executor = _make_executor(store, world)
        executor.run_once(txn["transaction_id"])
        view = store.get(txn["transaction_id"])
        out.update(
            {
                "interrupts": list(world.interrupt_sids()),
                "final_state": view["state"],
                "cause": view.get("cause"),
                "report": view.get("cascade_report"),
                "outcomes": view.get("target_outcomes"),
            }
        )
    finally:
        store.close()
    return out


def _fact_set_order(root: str) -> dict:
    out: dict = {}
    ids = ["ses_w16_z", "ses_w16_m", "ses_w16_a"]
    world = FakeWorld([(sid, "") for sid in ids])
    db = _tmp_db(root, "set")
    store = TerminalTxnControlStore(db)
    try:
        txn = _request(store, request_id="req_w16_set_01",
                      scope={"kind": "set", "ids": ids}, cascade=NODE_CASCADE,
                      tree=world.tree())
        executor = _make_executor(store, world)
        executor.run_once(txn["transaction_id"])
        out.update(
            {
                "resolved": txn.get("resolved_targets"),
                "interrupts": list(world.interrupt_sids()),
                "final_state": store.get(txn["transaction_id"])["state"],
            }
        )
    finally:
        store.close()
    return out


def _fact_child_failure(root: str) -> dict:
    out: dict = {}
    world = FakeWorld([(ROOT, ""), (A, ROOT), (A1, A)], fail_interrupt={A1})
    db = _tmp_db(root, "childfail")
    store = TerminalTxnControlStore(db)
    try:
        txn = _request(store, request_id="req_w16_childfail_01",
                      scope={"kind": "subtree", "root_id": ROOT},
                      cascade=SUB_CASCADE, tree=world.tree())
        executor = _make_executor(store, world)
        executor.run_once(txn["transaction_id"])
        view = store.get(txn["transaction_id"])
        out.update(
            {
                "interrupts": list(world.interrupt_sids()),
                "interrupt_bodies": {row["sid"]: row["body"] for row in world.interrupts},
                "final_state": view["state"],
                "cause": view.get("cause"),
                "report": view.get("cascade_report"),
                "outcomes": view.get("target_outcomes"),
                "terminal_reasons": {
                    sid: (evt.get("data") or {}).get("reason")
                    for sid, evt in world.terminals.items()
                },
                "terminal_error_codes": {
                    sid: (evt.get("data") or {}).get("error_code")
                    for sid, evt in world.terminals.items()
                },
            }
        )
    finally:
        store.close()
    return out


def _fact_late_before_parent(root: str) -> dict:
    out: dict = {}
    world = FakeWorld([(ROOT, ""), (A, ROOT)], late_add=(1, A, A2_LATE))
    db = _tmp_db(root, "latebefore")
    store = TerminalTxnControlStore(db)
    try:
        txn = _request(store, request_id="req_w16_late_01",
                      scope={"kind": "subtree", "root_id": ROOT},
                      cascade=SUB_CASCADE, tree=world.tree())
        executor = _make_executor(store, world)
        executor.run_once(txn["transaction_id"])
        view = store.get(txn["transaction_id"])
        out.update(
            {
                "interrupts": list(world.interrupt_sids()),
                "final_state": view["state"],
                "cause": view.get("cause"),
                "report": view.get("cascade_report"),
                "late_targets": view.get("late_targets"),
                "outcomes": view.get("target_outcomes"),
            }
        )
    finally:
        store.close()
    return out


def _fact_late_after_parent_terminal(root: str) -> dict:
    out: dict = {}
    world = FakeWorld([(ROOT, "")], late_add=(2, ROOT, B_LATE))
    db = _tmp_db(root, "lateafter")
    store = TerminalTxnControlStore(db)
    try:
        txn = _request(store, request_id="req_w16_late_02",
                      scope={"kind": "subtree", "root_id": ROOT},
                      cascade=SUB_CASCADE, tree=world.tree())
        executor = _make_executor(store, world)
        executor.run_once(txn["transaction_id"])
        view = store.get(txn["transaction_id"])
        out.update(
            {
                "interrupts": list(world.interrupt_sids()),
                "final_state": view["state"],
                "cause": view.get("cause"),
                "report": view.get("cascade_report"),
                "late_targets": view.get("late_targets"),
                "parent_terminal": world.terminals.get(ROOT),
            }
        )
    finally:
        store.close()
    return out


def _fact_store_claim(root: str) -> dict:
    out: dict = {}
    db = _tmp_db(root, "claim")
    store = TerminalTxnControlStore(db)
    try:
        txn = store.request(
            session_id=ROOT, request_id="req_w16_claim_01",
            scope={"kind": "node"}, cascade=NODE_CASCADE,
            tree={"tree_id": "t", "version": 1, "nodes": {ROOT: {"parent": None}}},
        )
        txn_id = txn["transaction_id"]
        first = store.claim(txn_id)
        out["first_state"] = first["state"]
        try:
            store.claim(txn_id)
            out["second_claim_error"] = None
        except TxnError as exc:
            out["second_claim_error"] = exc.code
        store.record_target_outcome(txn_id, ROOT, "confirmed",
                                    terminal_ref={"terminal_id": "t1"})
        store.finish(txn_id, "confirmed", None,
                     {"targets_total": 1, "confirmed": [ROOT], "failed": [],
                      "missing": [], "late_targets": [], "complete": True})
        out["finished"] = store.get(txn_id)
        out["has_methods"] = {
            name: hasattr(store, name)
            for name in ("claim", "record_target_outcome", "finish", "add_late_targets")
        }
    finally:
        store.close()
    return out


def _fact_recovery(root: str) -> dict:
    """HARD-3：claim/受理后崩溃 → 新 executor 恢复为 failed(execution_lost)，不得永久 pending。"""
    out: dict = {}
    world = FakeWorld([(ROOT, "")])
    db = _tmp_db(root, "recovery")
    store = TerminalTxnControlStore(db)
    try:
        accepted = _request(store, request_id="req_w16_recover_01",
                            scope={"kind": "node"}, cascade=NODE_CASCADE, tree=world.tree())
        pending = _request(store, request_id="req_w16_recover_02",
                           scope={"kind": "node"}, cascade=NODE_CASCADE, tree=world.tree())
        store.claim(pending["transaction_id"])
        out["before"] = {
            "accepted": store.get(accepted["transaction_id"])["state"],
            "pending": store.get(pending["transaction_id"])["state"],
            "open": [row["request_id"] for row in store.list_open()],
        }
        executor = _make_executor(store, world)
        recover = getattr(executor, "recover_open", None)
        out["has_recover"] = callable(recover)
        if callable(recover):
            out["recovered"] = recover()
        view_accepted = store.get(accepted["transaction_id"])
        view_pending = store.get(pending["transaction_id"])
        out["accepted"] = {"state": view_accepted["state"],
                           "cause": view_accepted.get("cause")}
        out["pending"] = {"state": view_pending["state"],
                          "cause": view_pending.get("cause")}
        out["open_after"] = [row["request_id"] for row in store.list_open()]
        if callable(recover):
            out["second_recover"] = recover()
    finally:
        store.close()
    return out


def _fact_tree_unavailable(root: str) -> dict:
    """SOFT-2：children_first 无树 → fail-closed（不得静默丢父屏障/当 confirmed）。"""
    out: dict = {}
    world = FakeWorld([(ROOT, ""), (A, ROOT)])
    db = _tmp_db(root, "notree")
    store = TerminalTxnControlStore(db)
    try:
        txn = _request(store, request_id="req_w16_notree_01",
                       scope={"kind": "subtree", "root_id": ROOT},
                       cascade=SUB_CASCADE, tree=world.tree())
        executor = _make_executor(store, world, use_tree=False)
        executor.run_once(txn["transaction_id"])
        view = store.get(txn["transaction_id"])
        out.update(
            {
                "final_state": view["state"],
                "cause": view.get("cause"),
                "report": view.get("cascade_report"),
                "interrupts": list(world.interrupt_sids()),
            }
        )
    finally:
        store.close()
    return out


def _fact_exec_unavailable(root: str) -> dict:
    """SOFT-3：生产形 config + 无 shard_port 池 → accept 显式 TX_UNAVAILABLE（不得悬挂）。"""
    out: dict = {}
    db = _tmp_db(root, "execunavail")
    router = RouterService(
        pool=None,
        port=StubPort(),
        config=SimpleNamespace(instance_id="w16p", instance_offset=0, port=0,
                               aep_control=True, lease_ttl_ms=30000,
                               drain_deadline_ms=30000),
        controller=None,
    )
    router._terminal_txn_path = db
    router._meta[ROOT] = SessionMeta(
        session_id=ROOT, agent="eureka", model={"provider": "p", "model_id": "m"},
        created_at_ms=0, shard_id="shard_1", state="busy",
    )
    try:
        status, payload = router.terminate(
            ROOT, _body(request_id="req_w16_exec_unavail_01",
                        scope={"kind": "node"}, cascade=NODE_CASCADE))
        out.update(
            {
                "status": status,
                "code": payload.get("code"),
                "retryable": payload.get("retryable"),
                "open": [row["request_id"] for row in router._txn_store().list_open()],
            }
        )
    finally:
        _close_router(router)
    return out


def _fact_requester_required(root: str) -> dict:
    """SOFT-1：requester 为契约必填；缺失必须 TX_INVALID_SCOPE（不得 legacy 全树）。"""
    out: dict = {}
    router, _port = _make_router([(ROOT, "")])
    try:
        body = _body(request_id="req_w16_requester_01",
                     scope={"kind": "node"}, cascade=NODE_CASCADE)
        body.pop("requester", None)
        status, payload = router.terminate(ROOT, body)
        out.update(
            {
                "status": status,
                "code": payload.get("code"),
                "open": [row["request_id"] for row in router._txn_store().list_open()],
            }
        )
    finally:
        _close_router(router)
    return out


def _fact_router_recovery(root: str) -> dict:
    """HARD-3（router 首次使用）：新实例恢复上一进程残留，不静默悬挂。"""
    out: dict = {}
    db = _tmp_db(root, "routerrecover")
    def _mk():
        r = RouterService(
            pool=None,
            port=StubPort(),
            config=SimpleNamespace(instance_id="w16r", instance_offset=0, port=0),
            controller=None,
        )
        r._terminal_txn_path = db
        r._meta[ROOT] = SessionMeta(
            session_id=ROOT, agent="eureka", model={"provider": "p", "model_id": "m"},
            created_at_ms=0, shard_id="shard_1", state="busy",
        )
        return r

    r1 = _mk()
    txn1 = None
    try:
        status1, payload1 = r1.terminate(
            ROOT, _body(request_id="req_w16_rrec_01",
                        scope={"kind": "node"}, cascade=NODE_CASCADE))
        txn1 = payload1.get("transaction_id")
        out["first"] = {"status": status1, "state": payload1.get("state")}
    finally:
        _close_router(r1)

    r2 = _mk()
    try:
        status2, payload2 = r2.terminate(
            ROOT, _body(request_id="req_w16_rrec_02",
                        scope={"kind": "node"}, cascade=NODE_CASCADE))
        view1 = r2._txn_store().get(txn1) if txn1 else {}
        out["second"] = {"status": status2, "state": payload2.get("state")}
        out["old"] = {"state": view1.get("state"), "cause": view1.get("cause")}
        out["open"] = [row["request_id"] for row in r2._txn_store().list_open()]
    finally:
        _close_router(r2)
    return out


def _fact_replay_state(root: str) -> dict:
    """SOFT-R3-1：回放必须暴露真实 state/cause，不得硬编码 accepted。"""
    out: dict = {}
    router, _port = _make_router([(ROOT, "")])
    try:
        def _replay(request_id: str) -> dict:
            body = _body(request_id=request_id, scope={"kind": "node"},
                         cascade=NODE_CASCADE)
            first_s, first_p = router.terminate(ROOT, body)
            second_s, second_p = router.terminate(ROOT, body)
            return {
                "first": {"status": first_s, "state": first_p.get("state")},
                "second": {"status": second_s, "code": second_p.get("code"),
                           "state": second_p.get("state"),
                           "cause": second_p.get("cause")},
            }

        accepted = _replay("req_w16_r3_accepted")
        pending = _replay("req_w16_r3_pending")
        pending_txn = router._txn_store().latest_for_session(ROOT)
        # 让 pending 事务真实处于 terminal_pending 再做回放
        router._txn_store().claim(pending_txn["transaction_id"])
        ps, pp = router.terminate(
            ROOT, _body(request_id="req_w16_r3_pending", scope={"kind": "node"},
                        cascade=NODE_CASCADE))
        pending["second"] = {"status": ps, "code": pp.get("code"),
                             "state": pp.get("state"), "cause": pp.get("cause")}

        failed_body = _body(request_id="req_w16_r3_failed", scope={"kind": "node"},
                            cascade=NODE_CASCADE)
        router.terminate(ROOT, failed_body)
        router._executor().recover_open()
        fs, fp = router.terminate(ROOT, failed_body)
        out.update(
            {
                "accepted": accepted,
                "pending": pending,
                "failed": {"status": fs, "code": fp.get("code"),
                           "state": fp.get("state"), "cause": fp.get("cause")},
            }
        )
    finally:
        _close_router(router)
    return out


def _make_router(tree: list[tuple[str, str]], *, events: list[dict] | None = None,
                 meta_state: str = "busy") -> tuple[RouterService, StubPort]:
    db_path = _tmp_db(tempfile.gettempdir(), "router")
    port = StubPort()
    port.events.extend(events or [])
    router = RouterService(
        pool=None,
        port=port,
        config=SimpleNamespace(instance_id="w16", instance_offset=0, port=0,
                               drain_deadline_ms=500),
        controller=None,
    )
    router._terminal_txn_path = db_path
    router._meta.clear()
    for sid, parent in tree:
        router._meta[sid] = SessionMeta(
            session_id=sid,
            agent="eureka",
            model={"provider": "p", "model_id": "m"},
            created_at_ms=0,
            shard_id="shard_1",
            parent_id=parent,
            state=meta_state,
        )
    return router, port


def _close_router(router: RouterService) -> None:
    store = getattr(router, "_terminal_txn", None)
    if store is not None:
        try:
            store.close()
        except Exception:  # noqa: BLE001
            pass


def _body(*, request_id: str, scope: dict, cascade: dict,
          requester: dict | None = {"kind": "user", "actor_id": "u1"},
          expected_fencing_token: int | None = None,
          expected_state_seq: int | None = None) -> dict:
    body = {
        "schema_version": "1.0.0",
        "request_id": request_id,
        "session_id": ROOT,
        "scope": dict(scope),
        "cascade": dict(cascade),
        "reason": "user_cancel",
        "expected_fencing_token": expected_fencing_token,
        "expected_state_seq": expected_state_seq,
    }
    if requester is not None:
        body["requester"] = requester
    return body


def _fact_expected(root: str) -> dict:
    out: dict = {}
    router, _port = _make_router([(ROOT, "")])
    try:
        router._meta[ROOT].fencing_token = 5
        router._meta[ROOT].seq = 7
        fence_s, fence_p = router.terminate(
            ROOT, _body(request_id="req_w16_fence_01", scope={"kind": "node"},
                        cascade=NODE_CASCADE, expected_fencing_token=4))
        seq_s, seq_p = router.terminate(
            ROOT, _body(request_id="req_w16_seq_01", scope={"kind": "node"},
                        cascade=NODE_CASCADE, expected_state_seq=6))
        ok_s, ok_p = router.terminate(
            ROOT, _body(request_id="req_w16_expected_ok_01", scope={"kind": "node"},
                        cascade=NODE_CASCADE, expected_fencing_token=5,
                        expected_state_seq=7))
        out.update(
            {
                "fence": {"status": fence_s, "code": fence_p.get("code"),
                          "retryable": fence_p.get("retryable")},
                "seq": {"status": seq_s, "code": seq_p.get("code"),
                        "conflict_scope": seq_p.get("conflict_scope")},
                "ok": {"status": ok_s, "code": ok_p.get("code")},
                "open": [row["request_id"] for row in router._txn_store().list_open()],
            }
        )
    finally:
        _close_router(router)
    return out


def _fact_actor_scope(root: str) -> dict:
    out: dict = {}
    router, _port = _make_router([(ROOT, ""), (A, ROOT), (A1, A)])
    try:
        gov_out_s, gov_out_p = router.terminate(
            ROOT, _body(request_id="req_w16_gov_out_01",
                        scope={"kind": "subtree", "root_id": ROOT}, cascade=SUB_CASCADE,
                        requester={"kind": "governance", "actor_id": "ses_not_in_tree"}))
        gov_root_s, gov_root_p = router.terminate(
            ROOT, _body(request_id="req_w16_gov_root_01",
                        scope={"kind": "subtree", "root_id": ROOT}, cascade=SUB_CASCADE,
                        requester={"kind": "governance", "actor_id": A}))
        gov_own_s, gov_own_p = router.terminate(
            ROOT, _body(request_id="req_w16_gov_own_01",
                        scope={"kind": "subtree", "root_id": A}, cascade=SUB_CASCADE,
                        requester={"kind": "governance", "actor_id": A}))
        user_s, user_p = router.terminate(
            ROOT, _body(request_id="req_w16_user_01",
                        scope={"kind": "subtree", "root_id": ROOT}, cascade=SUB_CASCADE,
                        requester={"kind": "user", "actor_id": "u1"}))
        out.update(
            {
                "gov_out": {"status": gov_out_s, "code": gov_out_p.get("code")},
                "gov_root": {"status": gov_root_s, "code": gov_root_p.get("code")},
                "gov_own": {"status": gov_own_s, "code": gov_own_p.get("code"),
                            "targets": gov_own_p.get("resolved_targets")},
                "user": {"status": user_s, "code": user_p.get("code")},
                "open": [row["request_id"] for row in router._txn_store().list_open()],
            }
        )
    finally:
        _close_router(router)
    return out


class _DaemonWorld:
    """router daemon 执行链的 in-process 假 shard（无 dev / 无真核）。"""

    def __init__(self) -> None:
        self.terminals: dict[str, dict] = {}
        self.state = {ROOT: "busy"}
        self.interrupts: list[dict] = []

    def http(self, shard_id: str, method: str, path: str, body=None,
             timeout: float = 8.0):  # noqa: ANN001
        if method == "POST" and path.endswith("/interrupt"):
            sid = path.split("/")[2]
            self.interrupts.append({"sid": sid, "body": body})
            if self.state.get(sid) == "terminal":
                return 200, {"session_id": sid, "noop": True, "state_at_accept": "terminal"}
            self.state[sid] = "terminal"
            self.terminals[sid] = {
                "event_id": f"evt_daemon_{sid}",
                "aggregate_id": sid,
                "seq": 2,
                "type": "session.terminal",
                "data": {"session_id": sid, "reason": "interrupted",
                         "terminal_id": f"term_{sid}"},
                "appended_at_ms": 1,
            }
            return 202, {"session_id": sid, "interrupt_id": "int_daemon",
                         "accepted_at_ms": 1, "state_at_accept": "busy",
                         "terminal_pending": True}
        if method == "GET" and path.endswith("/state"):
            sid = path.split("/")[2]
            return 200, {"session_id": sid, "state": self.state.get(sid, "idle"),
                         "version": 1, "seq": 2, "fencing_token": 1}
        if method == "GET" and path.startswith("/session"):
            return 200, {"sessions": [
                {"session_id": sid, "state": st, "parentID": ""}
                for sid, st in self.state.items()
            ]}
        return 404, {"code": "EUREKA_SESSION_NOT_FOUND"}


def _fact_daemon(root: str) -> dict:
    out: dict = {}
    world = _DaemonWorld()
    port = StubPort()
    router = RouterService(
        pool=FakePool(),
        port=port,
        config=SimpleNamespace(instance_id="w16d", instance_offset=0, port=0,
                               drain_deadline_ms=800),
        controller=None,
    )
    router._terminal_txn_path = _tmp_db(root, "daemon")
    router._meta.clear()
    router._meta[ROOT] = SessionMeta(
        session_id=ROOT, agent="eureka", model={"provider": "p", "model_id": "m"},
        created_at_ms=0, shard_id="shard_1", state="busy",
    )
    router._http = world.http  # type: ignore[assignment]
    original_fetch = port.fetch_events
    port.fetch_events = lambda **kwargs: list(world.terminals.values())  # type: ignore[assignment]
    try:
        status, payload = router.terminate(
            ROOT, _body(request_id="req_w16_daemon_01", scope={"kind": "node"},
                        cascade=NODE_CASCADE,
                        requester={"kind": "user", "actor_id": "u1"}))
        out["accept"] = {"status": status, "code": payload.get("code"),
                         "transaction_id": payload.get("transaction_id")}
        txn_id = payload.get("transaction_id")
        deadline = time.monotonic() + 5.0
        view = None
        while time.monotonic() < deadline and txn_id:
            view = router._txn_store().get(txn_id)
            if view["state"] in ("confirmed", "failed"):
                break
            time.sleep(0.02)
        out.update(
            {
                "view": {
                    "state": None if view is None else view["state"],
                    "cause": None if view is None else view.get("cause"),
                    "report": None if view is None else view.get("cascade_report"),
                    "outcomes": None if view is None else view.get("target_outcomes"),
                },
                "interrupts": list(world.interrupts),
                "port_events": len(port.events),
                "terminal_in_port": len(world.terminals),
            }
        )
    finally:
        port.fetch_events = original_fetch  # type: ignore[assignment]
        _close_router(router)
    return out


def _collect_facts() -> dict:
    root = tempfile.mkdtemp(prefix="f701_tx4exec_")
    facts: dict = {}
    steps = (
        ("store_claim", lambda: _fact_store_claim(root)),
        ("recovery", lambda: _fact_recovery(root)),
        ("router_recovery", lambda: _fact_router_recovery(root)),
        ("replay_state", lambda: _fact_replay_state(root)),
        ("node", lambda: _fact_executor_node(root)),
        ("idle", lambda: _fact_executor_idle(root)),
        ("children_first", lambda: _fact_children_first(root)),
        ("set_order", lambda: _fact_set_order(root)),
        ("child_failure", lambda: _fact_child_failure(root)),
        ("late_before", lambda: _fact_late_before_parent(root)),
        ("late_after", lambda: _fact_late_after_parent_terminal(root)),
        ("tree_unavailable", lambda: _fact_tree_unavailable(root)),
        ("expected", lambda: _fact_expected(root)),
        ("actor_scope", lambda: _fact_actor_scope(root)),
        ("requester_required", lambda: _fact_requester_required(root)),
        ("exec_unavailable", lambda: _fact_exec_unavailable(root)),
        ("daemon", lambda: _fact_daemon(root)),
    )
    for name, fn in steps:
        heartbeat(f"fact:{name}")
        try:
            facts[name] = fn()
        except BaseException as exc:  # noqa: BLE001 - RED 期逐项失败而非整文件崩
            facts[name] = {
                "error": f"{type(exc).__name__}: {exc}",
                "trace": traceback.format_exc()[-1200:],
            }
    return facts


# --------------------------------------------------------------------------- checks

CHECKS: list[tuple[str, object]] = []


def check(name):
    def _decorator(fn):
        CHECKS.append((name, fn))
        return fn

    return _decorator


def _expect(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def _err(fact: dict, name: str) -> str:
    if isinstance(fact, dict) and fact.get("error"):
        return str(fact["error"])
    return f"{name} fact 缺失"


@check("store_claim_single_worker")
def _c_claim(facts: dict) -> None:
    f = facts.get("store_claim") or {}
    _expect(not f.get("error"), _err(f, "store_claim"))
    _expect(f["first_state"] == "terminal_pending", f"claim 未进入 terminal_pending: {f}")
    _expect(f["second_claim_error"] == "TX_INVALID_TRANSITION",
            f"重复 claim 未被拒绝: {f}")
    _expect(f["finished"]["state"] == "confirmed", f"finish 未落 confirmed: {f}")
    _expect(all(f["has_methods"].values()), f"store 方法缺失: {f['has_methods']}")
    _expect((f["finished"].get("target_outcomes") or {}).get(ROOT, {}).get("outcome")
            == "confirmed", f"target outcome 未落库: {f['finished'].get('target_outcomes')}")


@check("node_actual_interrupt_and_confirmed")
def _c_node(facts: dict) -> None:
    f = facts.get("node") or {}
    _expect(not f.get("error"), _err(f, "node"))
    _expect(f["interrupts_before"] == [], f"受理阶段不应 interrupt: {f['interrupts_before']}")
    _expect(f["interrupts"] == [ROOT], f"node 实际 interrupt 次数/目标错: {f['interrupts']}")
    _expect(f["final_state"] == "confirmed", f"txn 未 confirmed: {f}")
    _expect((f["outcomes"] or {}).get(ROOT, {}).get("outcome") == "confirmed",
            f"target outcome 非 confirmed: {f.get('outcomes')}")
    _expect((f["report"] or {}).get("complete") is True,
            f"report complete 应为 True: {f.get('report')}")
    _expect(f["terminal"] is not None, "executor 未产生 terminal（不得伪造 confirmed）")


@check("idle_noop_is_missing_fail_closed")
def _c_idle(facts: dict) -> None:
    f = facts.get("idle") or {}
    _expect(not f.get("error"), _err(f, "idle"))
    _expect(f["interrupts"] == [ROOT], f"idle 目标仍应发 interrupt: {f['interrupts']}")
    _expect(f["final_state"] == "failed", f"idle-noop 不得成 confirmed: {f}")
    _expect((f["outcomes"] or {}).get(ROOT, {}).get("outcome") == "missing",
            f"idle-noop 应为 missing: {f.get('outcomes')}")
    _expect((f["report"] or {}).get("complete") is False, f"complete 应为 False: {f.get('report')}")
    _expect(ROOT in ((f["report"] or {}).get("missing") or []),
            f"report.missing 未列目标: {f.get('report')}")


@check("children_first_depth_desc")
def _c_children(facts: dict) -> None:
    f = facts.get("children_first") or {}
    _expect(not f.get("error"), _err(f, "children_first"))
    order = f["interrupts"]
    _expect(len(order) == 4, f"subtree 实际 interrupt 数应为 4: {order}")
    _expect(order == [A1, A, B, ROOT], f"children_first 顺序错（应 depth 降序）: {order}")
    _expect(order.index(A1) < order.index(A) < order.index(ROOT),
            f"子必须先于父: {order}")
    _expect(f["final_state"] == "confirmed", f"全 confirmed 时 txn 应 confirmed: {f}")


@check("set_ids_sorted")
def _c_set(facts: dict) -> None:
    f = facts.get("set_order") or {}
    _expect(not f.get("error"), _err(f, "set_order"))
    _expect(f["resolved"] == sorted(["ses_w16_z", "ses_w16_m", "ses_w16_a"]),
            f"set resolved 未排序: {f['resolved']}")
    _expect(f["interrupts"] == sorted(f["resolved"]),
            f"set 执行顺序应按 ids 排序: {f['interrupts']}")
    _expect(f["final_state"] == "confirmed", f"set 全 confirmed: {f}")


@check("child_failure_blocks_parent_completion")
def _c_child_failure(facts: dict) -> None:
    f = facts.get("child_failure") or {}
    _expect(not f.get("error"), _err(f, "child_failure"))
    _expect(f["final_state"] == "failed", f"子失败时 txn 必须 failed: {f}")
    _expect(f["cause"] == "cascade_child_failed", f"txn cause 应为 cascade_child_failed: {f}")
    report = f["report"] or {}
    _expect(report.get("complete") is False, f"complete 必须 False: {report}")
    _expect(A1 in (report.get("failed") or []), f"report.failed 未列失败子: {report}")
    _expect(ROOT not in (report.get("confirmed") or []),
            f"子失败时父不得 completed: {report}")
    bodies = f.get("interrupt_bodies") or {}
    _expect((bodies.get(ROOT) or {}).get("terminal_reason") == "failed",
            f"父 interrupt 未带 terminal_reason=failed: {bodies.get(ROOT)}")
    _expect((bodies.get(ROOT) or {}).get("error_code") == "TX_CASCADE_CHILD_FAILED",
            f"父 interrupt 未带 TX_CASCADE_CHILD_FAILED: {bodies.get(ROOT)}")
    _expect((f.get("terminal_reasons") or {}).get(ROOT) == "failed",
            f"父 terminal 仍非 failed: {f.get('terminal_reasons')}")
    _expect((f.get("terminal_error_codes") or {}).get(ROOT) == "TX_CASCADE_CHILD_FAILED",
            f"父 terminal error_code 未落: {f.get('terminal_error_codes')}")


@check("late_child_before_parent_confirm")
def _c_late_before(facts: dict) -> None:
    f = facts.get("late_before") or {}
    _expect(not f.get("error"), _err(f, "late_before"))
    order = f["interrupts"]
    _expect(A2_LATE in order, f"迟到子未被 interrupt: {order}")
    _expect(order.index(A2_LATE) < order.index(A),
            f"父 interrupt 早于迟到子 confirm: {order}")
    _expect(A2_LATE in (f.get("late_targets") or []),
            f"late_targets 未记录迟到子: {f.get('late_targets')}")
    _expect(f["final_state"] == "confirmed", f"迟到子已确认时 txn 可 confirmed: {f}")
    _expect((f["report"] or {}).get("complete") is True,
            f"迟到子已确认时 complete 应为 True: {f.get('report')}")


@check("late_child_after_parent_terminal")
def _c_late_after(facts: dict) -> None:
    f = facts.get("late_after") or {}
    _expect(not f.get("error"), _err(f, "late_after"))
    _expect(B_LATE in (f.get("late_targets") or []),
            f"父 terminal 后发现的迟到子未记录: {f.get('late_targets')}")
    _expect(B_LATE not in f["interrupts"],
            f"父已 terminal 后不得再改父 terminal/补 interrupt: {f['interrupts']}")
    _expect((f["report"] or {}).get("complete") is False,
            f"late_targets 存在时 complete 必须 False: {f.get('report')}")
    _expect(f["final_state"] == "failed", f"late_targets 时 txn 应 failed: {f}")
    parent = f.get("parent_terminal") or {}
    _expect((parent.get("data") or {}).get("reason") == "interrupted",
            f"父 terminal 被重写: {parent}")


@check("recovery_fail_closed_no_hang")
def _c_recovery(facts: dict) -> None:
    f = facts.get("recovery") or {}
    _expect(not f.get("error"), _err(f, "recovery"))
    _expect(f["before"]["accepted"] == "accepted" and f["before"]["pending"] == "terminal_pending",
            f"恢复前状态不符: {f.get('before')}")
    _expect(f.get("has_recover") is True, "executor 缺 recover_open（claim 后会永久 pending）")
    _expect(f["accepted"]["state"] == "failed" and f["accepted"]["cause"] == "execution_lost",
            f"accepted 残留未 fail-closed: {f.get('accepted')}")
    _expect(f["pending"]["state"] == "failed" and f["pending"]["cause"] == "execution_lost",
            f"terminal_pending 残留未 fail-closed: {f.get('pending')}")
    _expect(f["open_after"] == [], f"恢复后仍有悬挂事务: {f['open_after']}")
    _expect(f.get("second_recover") == [], f"恢复非幂等: {f.get('second_recover')}")


@check("router_recovery_on_first_use")
def _c_router_recovery(facts: dict) -> None:
    f = facts.get("router_recovery") or {}
    _expect(not f.get("error"), _err(f, "router_recovery"))
    _expect(f["first"]["status"] == 202, f"首事务未受理: {f['first']}")
    _expect(f["second"]["status"] == 202, f"新实例新事务未受理: {f['second']}")
    _expect(f["old"]["state"] == "failed" and f["old"]["cause"] == "execution_lost",
            f"上一进程残留未被 fail-closed: {f.get('old')}")
    _expect(f["open"] == ["req_w16_rrec_02"], f"恢复后 open 集不符: {f['open']}")


@check("children_first_tree_unavailable_fail_closed")
def _c_tree_unavailable(facts: dict) -> None:
    f = facts.get("tree_unavailable") or {}
    _expect(not f.get("error"), _err(f, "tree_unavailable"))
    _expect(f["interrupts"] == [], f"无树时不得盲发 interrupt: {f['interrupts']}")
    _expect(f["final_state"] == "failed", f"无树不得静默当 confirmed: {f}")
    _expect(f["cause"] == "tree_unavailable", f"cause 应为 tree_unavailable: {f}")
    _expect((f["report"] or {}).get("complete") is False, f"complete 应 False: {f.get('report')}")


@check("requester_required")
def _c_requester(facts: dict) -> None:
    f = facts.get("requester_required") or {}
    _expect(not f.get("error"), _err(f, "requester_required"))
    _expect(f["status"] == 400, f"requester 缺失未被拒: {f}")
    _expect(f["code"] == "TX_INVALID_SCOPE", f"requester 缺失码错: {f}")
    _expect(f["open"] == [], f"requester 缺失不得留下事务: {f['open']}")


@check("replay_state_truthful")
def _c_replay_state(facts: dict) -> None:
    f = facts.get("replay_state") or {}
    _expect(not f.get("error"), _err(f, "replay_state"))
    acc = f["accepted"]["second"]
    _expect(acc["status"] == 200 and acc["code"] == "TX_IDEMPOTENT_REPLAY",
            f"accepted 回放 code/status: {acc}")
    _expect(acc["state"] == "accepted", f"accepted 回放 state: {acc}")
    pend = f["pending"]["second"]
    _expect(pend["status"] == 200 and pend["code"] == "TX_IDEMPOTENT_REPLAY",
            f"terminal_pending 回放被误拒: {pend}")
    _expect(pend["state"] == "terminal_pending",
            f"terminal_pending 回放 state 不真实: {pend}")
    failed = f["failed"]
    _expect(failed["status"] == 200 and failed["code"] == "TX_IDEMPOTENT_REPLAY",
            f"failed 回放状态: {failed}")
    _expect(failed["state"] == "failed",
            f"恢复后回放仍伪装 accepted: {failed}")
    _expect(failed["cause"] == "execution_lost",
            f"回放未带 cause=execution_lost: {failed}")


@check("exec_unavailable_fail_closed")
def _c_exec_unavailable(facts: dict) -> None:
    f = facts.get("exec_unavailable") or {}
    _expect(not f.get("error"), _err(f, "exec_unavailable"))
    _expect(f["status"] == 503, f"无执行能力不得静默 accepted: {f}")
    _expect(f["code"] == "TX_UNAVAILABLE", f"码应为 TX_UNAVAILABLE: {f}")
    _expect(f["retryable"] is True, f"TX_UNAVAILABLE 应 retryable: {f}")
    _expect(f["open"] == [], f"不得留下悬挂事务: {f['open']}")


@check("expected_mismatch_semantics")
def _c_expected(facts: dict) -> None:
    f = facts.get("expected") or {}
    _expect(not f.get("error"), _err(f, "expected"))
    _expect(f["fence"]["status"] == 409, f"fencing 不匹配状态错: {f['fence']}")
    _expect(f["fence"]["code"] == "TX_FENCED", f"fencing 不匹配码错: {f['fence']}")
    _expect(f["seq"]["status"] == 409, f"state_seq 不匹配状态错: {f['seq']}")
    _expect(f["seq"]["code"] == "TX_CONFLICT_SCOPE", f"state_seq 不匹配码错: {f['seq']}")
    _expect(f["seq"]["conflict_scope"] == "state_seq",
            f"conflict_scope 应为 state_seq: {f['seq']}")
    _expect(f["ok"]["status"] == 202, f"匹配的 expected 未被受理: {f['ok']}")
    _expect(f["open"] == ["req_w16_expected_ok_01"],
            f"不匹配请求留下了半截事务: {f['open']}")


@check("actor_scope_fail_closed")
def _c_actor(facts: dict) -> None:
    f = facts.get("actor_scope") or {}
    _expect(not f.get("error"), _err(f, "actor_scope"))
    _expect(f["gov_out"]["status"] == 403, f"governance 非树内 actor 未被拒: {f['gov_out']}")
    _expect(f["gov_out"]["code"] == "TX_PERMISSION_DENIED",
            f"越权码应为 TX_PERMISSION_DENIED: {f['gov_out']}")
    _expect(f["gov_root"]["status"] == 403,
            f"governance 子树外目标未被拒（不得部分执行）: {f['gov_root']}")
    _expect(f["gov_own"]["status"] == 202, f"governance 自身子树应受理: {f['gov_own']}")
    _expect(f["gov_own"]["targets"] == sorted([A, A1]),
            f"governance 子树 targets 错: {f['gov_own']}")
    _expect(f["user"]["status"] == 202, f"user 全树应受理: {f['user']}")
    _expect(f["open"] == ["req_w16_gov_own_01", "req_w16_user_01"],
            f"越权请求不得留下事务: {f['open']}")


@check("daemon_reaches_terminal")
def _c_daemon(facts: dict) -> None:
    f = facts.get("daemon") or {}
    _expect(not f.get("error"), _err(f, "daemon"))
    _expect(f["accept"]["status"] == 202, f"daemon 用例受理失败: {f['accept']}")
    _expect(f["view"]["state"] == "confirmed",
            f"daemon 未把 accepted 推进到 terminal: {f['view']}")
    _expect(f["interrupts"] and f["interrupts"][0]["sid"] == ROOT,
            f"daemon 未发 interrupt: {f['interrupts']}")
    _expect(f["terminal_in_port"] >= 1, "terminal 未写入事件面（不得伪造 confirmed）")
    _expect((f["view"]["outcomes"] or {}).get(ROOT, {}).get("outcome") == "confirmed",
            f"daemon target outcome 非 confirmed: {f['view'].get('outcomes')}")


def _evaluate(facts: dict) -> list[dict]:
    rows = []
    for name, fn in CHECKS:
        try:
            fn(facts)
        except AssertionError as exc:
            rows.append({"id": name, "passed": False, "note": str(exc)})
        except BaseException as exc:  # noqa: BLE001
            rows.append({"id": name, "passed": False,
                         "note": f"{type(exc).__name__}: {exc}\n{traceback.format_exc()[-800:]}"})
        else:
            rows.append({"id": name, "passed": True, "note": ""})
    return rows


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
        facts = _collect_facts()
        heartbeat("collected")
        rows = _evaluate(facts)
        passed = sum(1 for row in rows if row["passed"])
        failed = [row for row in rows if not row["passed"]]
        wall = time.monotonic() - start
        verdict = "PASS" if not failed else "FAIL"
        instrument = {
            "executor_module_loaded": _load_executor()[0] is not None,
            "store_methods_observed": bool(
                ((facts.get("store_claim") or {}).get("has_methods") or {})
            ),
            "interrupt_observed": bool((facts.get("node") or {}).get("interrupts")),
            "daemon_terminal_observed": (
                (facts.get("daemon") or {}).get("terminal_in_port") or 0
            ) >= 1,
            "children_order_observed": len(
                (facts.get("children_first") or {}).get("interrupts") or []
            ) >= 4,
            "late_child_observed": bool((facts.get("late_before") or {}).get("late_targets")),
            "expected_path_observed": (
                (facts.get("expected") or {}).get("fence", {}).get("status") in (400, 409)
            ),
            "actor_path_observed": (
                (facts.get("actor_scope") or {}).get("gov_out", {}).get("status")
                in (202, 403)
            ),
            "recovery_observed": bool((facts.get("recovery") or {}).get("has_recover")),
            "replay_state_observed": (
                (facts.get("replay_state") or {}).get("failed", {}).get("state")
                in ("failed", "accepted")
            ),
            "router_recovery_observed": (
                (facts.get("router_recovery") or {}).get("old", {}).get("state")
                in ("failed", "accepted")
            ),
            "tree_unavailable_observed": (
                (facts.get("tree_unavailable") or {}).get("final_state") in ("failed", "confirmed")
            ),
            "exec_unavailable_observed": (
                (facts.get("exec_unavailable") or {}).get("status") in (202, 503)
            ),
            "requester_required_observed": (
                (facts.get("requester_required") or {}).get("status") in (202, 400)
            ),
        }
        evidence = {
            "schema_version": "1.0.0",
            "case": "W16 TX4-EXEC actual termination execution (slice 1)",
            "verdict": verdict,
            "phase_note": "修复前运行 → 执行面断言失败即 RED；修复后 → 全 PASS 即 GREEN",
            "counts": {"passed": passed, "total": len(rows)},
            "instrument_self_check": instrument,
            "code_wall": {
                "hard_deadline_s": HARD_DEADLINE_S,
                "backend": "threading.Timer + os._exit",
                "armed": _WATCHDOG_STATE["armed"],
                "triggered": _WATCHDOG_STATE["triggered"],
            },
            "wall_actual_s": round(wall, 3),
            "facts": facts,
            "assertions": rows,
            "residual": [
                "真实核/shard interrupt 语义差异未 live 验证",
                "idle/noop 目标是否应视为已停（当前 fail-closed missing）待 owner",
                "父 failed terminal 的 internal interrupt 扩展需契约 owner 确认",
                "迟到子与父 terminal 的竞态窗口 / 跨进程 tree_version 未覆盖",
            ],
        }
        (out / "tx4_exec_result.json").write_text(
            json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(json.dumps({"case": "TX4-EXEC", "verdict": verdict,
                          "passed": f"{passed}/{len(rows)}", "wall_s": round(wall, 3)},
                         ensure_ascii=False))
        return 0 if verdict == "PASS" else 1
    finally:
        watchdog.cancel()


def test_tx4_terminal_exec():
    watchdog = _arm_watchdog()
    try:
        facts = _collect_facts()
        rows = _evaluate(facts)
    finally:
        watchdog.cancel()
    failures = [row for row in rows if not row["passed"]]
    assert not failures, json.dumps(failures, ensure_ascii=False, indent=2)[:4000]


if __name__ == "__main__":
    raise SystemExit(run())
