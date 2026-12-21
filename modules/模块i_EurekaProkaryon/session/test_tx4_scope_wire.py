#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""W15 · TX-4 scope/cascade 接线（受理面）红先证 + 回归资产。

覆盖（纯进程内 / 无 dev / 无真实核 / 无桥 / 无 live）：
- Router：由 `_meta` 建树；`scope.kind=node|subtree|set` 受理 202 + 解析 targets；
  非法 kind / 未知 target / 超 256 / cycle → 400/404 结构化；node 回归；
  同 `(session_id, request_id)` 改树后回放仍返回**原** targets。
- Store：`resolved_targets_json` / `scope_digest` / `tree_version` 落库可重开读回；
  旧行缺列兼容（仅 node 旧行回退 `[session_id]`，不伪装新解析）；`tree=None` 的 subtree
  显式拒绝（不静默窄化）；跨树显式失败。
- Adapter：非 node 不再本地拒；完整 `scope/cascade` 透传；`resolved_targets` 形状/自洽校验
  + `targets_present`；缺 `transaction_id` / `durable=false` / `state!=accepted` 仍 fail-closed；
  `expected_*` 完整透传（W16 契约变更，本地不再拒绝）。

本文件先作为 RED（接线前全部“新行为”断言失败），接线后同一断言转 GREEN。
F40 唯一入口：
  python test_reports/_harness/test_entry_adapter.py \
    --script modules/模块i_EurekaProkaryon/session/test_tx4_scope_wire.py \
    --script-arg --out --script-arg <case_dir> ...
"""
from __future__ import annotations

import argparse
import asyncio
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
from types import SimpleNamespace

import httpx

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
for _path in (_HERE, os.path.join(_MODULE_DIR, "aep"), _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from 模块i_EurekaProkaryon.event.terminal_txn import (  # noqa: E402
    TerminalTxnControlStore,
    TxnError,
    resolve_scope,
)
from router import RouterService, SessionMeta  # noqa: E402

import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402

ROOT = "ses_w15_root"
A = "ses_w15_a"
B = "ses_w15_b"
A1 = "ses_w15_a1"
C = "ses_w15_c"
S1_CHILD = "ses_w15_shard_child"
F1_CHILD = "ses_w15_f1_child"
F2_CHILD = "ses_w15_f2_child"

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

HARD_DEADLINE_S = 110.0
_WATCHDOG_STATE: dict = {"armed": False, "triggered": False, "interval_s": None}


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


class StubPort:
    def __init__(self) -> None:
        self.calls = 0

    def fetch_events(self, **kwargs):  # noqa: ANN003
        self.calls += 1
        return []


class FakePool:
    """最简 shard 池桩（S1：发现强制 + strict 失败语义）。"""

    def __init__(self, shards: object) -> None:
        self._shards = shards
        self.bound: list[tuple[str, str, str]] = []

    def alive_shards(self):
        if isinstance(self._shards, BaseException):
            raise self._shards
        return list(self._shards)  # type: ignore[arg-type]

    def bind_session(self, session_id: str, shard_id: str, state: str) -> None:
        self.bound.append((session_id, shard_id, state))


def _make_router(root: str, tree: list[tuple[str, str]]) -> RouterService:
    db_path = os.path.join(root, f"terminal_txn_{uuid.uuid4().hex[:8]}.db")
    router = RouterService(
        pool=None,
        port=StubPort(),
        config=SimpleNamespace(instance_id="w15", instance_offset=0, port=0),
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
        )
    return router


def _close_router(router: RouterService) -> None:
    store = getattr(router, "_terminal_txn", None)
    if store is not None:
        try:
            store.close()
        except Exception:  # noqa: BLE001
            pass


def _body(session_id: str, scope: dict, cascade: dict, request_id: str) -> dict:
    # W16-r2 SOFT-1：requester 为契约必填（缺失 → TX_INVALID_SCOPE）；测试用 user 全树。
    return {
        "schema_version": "1.0.0",
        "request_id": request_id,
        "session_id": session_id,
        "scope": dict(scope),
        "cascade": dict(cascade),
        "reason": "user_cancel",
        "requester": {"kind": "user", "actor_id": "u1"},
    }


def _route_tree() -> list[tuple[str, str]]:
    return [(ROOT, ""), (A, ROOT), (B, ROOT), (A1, A)]


# --------------------------------------------------------------------------- adapter fake


class FakeKernel:
    def __init__(self, routes: dict) -> None:
        self.routes = routes
        self.calls: list[dict] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        body = None
        if request.content:
            try:
                body = json.loads(request.content)
            except ValueError:
                body = None
        self.calls.append(
            {"method": request.method, "path": request.url.path, "body": body}
        )
        route = self.routes.get((request.method, request.url.path))
        if route is None:
            return httpx.Response(404, json={"code": "EUREKA_SESSION_NOT_FOUND"})
        if isinstance(route, BaseException):
            raise route
        if callable(route):
            return route(request)
        return route


def _run_adapter(routes: dict, fn) -> dict:
    old_transport = kernel.KERNEL_TRANSPORT
    old_cache = dict(kernel._client_cache)
    kernel._client_cache.clear()
    fake = FakeKernel(routes)
    kernel.KERNEL_TRANSPORT = httpx.MockTransport(fake.handler)

    async def _runner() -> dict:
        try:
            value = await asyncio.wait_for(fn(), timeout=15.0)
            out = {"ok": True, "value": value}
        except BaseException as exc:  # noqa: BLE001
            out = {
                "ok": False,
                "error": {"type": type(exc).__name__, "code": getattr(exc, "code", None),
                          "message": str(exc)},
            }
        out["calls"] = fake.calls
        return out

    try:
        return asyncio.run(_runner())
    finally:
        kernel.KERNEL_TRANSPORT = old_transport
        kernel._client_cache.clear()
        kernel._client_cache.update(old_cache)


def _adapter_body(*, scope: dict | None = None, cascade: dict | None = None,
                  expected_fencing_token: int | None = None,
                  request_id: str = "req_w15_adapter_0001") -> dict:
    return {
        "schema_version": "1.0.0",
        "request_id": request_id,
        "session_id": ROOT,
        "scope": scope if scope is not None else {"kind": "node"},
        "cascade": cascade if cascade is not None else dict(NODE_CASCADE),
        "reason": "user_cancel",
        "requested_at": "2026-11-16T10:00:00.000Z",
        "requester": {"kind": "user", "actor_id": "u1"},
        "deadline_ms": None,
        "expected_fencing_token": expected_fencing_token,
        "expected_state_seq": None,
    }


def _accept_payload(*, transaction_id: str | None = "txn_w15_0000000001",
                    durable: bool | None = True, state: str = "accepted",
                    resolved_targets: object = None) -> dict:
    payload = {
        "code": "TX_ACCEPTED",
        "message": "accepted",
        "session_id": ROOT,
        "transaction_id": transaction_id,
        "terminal_ref": None,
        "state": state,
        "accepted_at": "2026-11-16T10:00:00.000Z",
        "retryable": False,
        "replayed": False,
    }
    if durable is not None:
        payload["durable"] = durable
    if resolved_targets is not None:
        payload["resolved_targets"] = resolved_targets
        payload["targets_total"] = len(resolved_targets) if isinstance(resolved_targets, list) else 1
    return payload


# --------------------------------------------------------------------------- facts


def _router_facts(root: str) -> dict:
    out: dict = {}
    router = _make_router(root, _route_tree())
    try:
        node_s, node_p = router.terminate(ROOT, _body(ROOT, {"kind": "node"}, NODE_CASCADE, "req_w15_node_01"))
        sub_s, sub_p = router.terminate(
            ROOT, _body(ROOT, {"kind": "subtree", "root_id": ROOT}, SUB_CASCADE, "req_w15_sub_01")
        )
        set_s, set_p = router.terminate(
            ROOT, _body(ROOT, {"kind": "set", "ids": [B, A]}, NODE_CASCADE, "req_w15_set_01")
        )
        bad_s, bad_p = router.terminate(
            ROOT, _body(ROOT, {"kind": "bogus"}, NODE_CASCADE, "req_w15_bad_01")
        )
        unk_s, unk_p = router.terminate(
            ROOT, _body(ROOT, {"kind": "set", "ids": [A, "ses_missing_x"]}, NODE_CASCADE,
                        "req_w15_unk_01")
        )
        big_s, big_p = router.terminate(
            ROOT, _body(ROOT, {"kind": "set", "ids": [f"ses_big{i}" for i in range(257)]},
                        NODE_CASCADE, "req_w15_big_01")
        )
        rep1_s, rep1_p = router.terminate(
            ROOT, _body(ROOT, {"kind": "subtree", "root_id": ROOT}, SUB_CASCADE, "req_w15_replay_01")
        )
        router._meta[C] = SessionMeta(
            session_id=C, agent="eureka", model={}, created_at_ms=0, shard_id="shard_1",
            parent_id=ROOT,
        )
        rep2_s, rep2_p = router.terminate(
            ROOT, _body(ROOT, {"kind": "subtree", "root_id": ROOT}, SUB_CASCADE, "req_w15_replay_01")
        )
        out.update(
            {
                "node": {"status": node_s, "code": node_p.get("code"),
                         "targets": node_p.get("resolved_targets"),
                         "total": node_p.get("targets_total"),
                         "digest": node_p.get("scope_digest"),
                         "tree_version": node_p.get("tree_version")},
                "subtree": {"status": sub_s, "code": sub_p.get("code"),
                            "targets": sub_p.get("resolved_targets"),
                            "total": sub_p.get("targets_total"),
                            "digest": sub_p.get("scope_digest"),
                            "tree_version": sub_p.get("tree_version")},
                "set": {"status": set_s, "code": set_p.get("code"),
                        "targets": set_p.get("resolved_targets"),
                        "total": set_p.get("targets_total")},
                "bad": {"status": bad_s, "code": bad_p.get("code")},
                "unknown": {"status": unk_s, "code": unk_p.get("code")},
                "big": {"status": big_s, "code": big_p.get("code")},
                "replay": {"first_status": rep1_s, "second_status": rep2_s,
                           "first": rep1_p.get("resolved_targets"),
                           "second": rep2_p.get("resolved_targets"),
                           "second_code": rep2_p.get("code")},
            }
        )
    finally:
        _close_router(router)

    cycle_router = _make_router(root, [(ROOT, ""), (A, ROOT)])
    cycle_router._meta[ROOT].parent_id = A  # ROOT <-> A cycle
    try:
        cyc_s, cyc_p = cycle_router.terminate(
            ROOT, _body(ROOT, {"kind": "subtree", "root_id": ROOT}, SUB_CASCADE, "req_w15_cyc_01")
        )
        out["cycle"] = {"status": cyc_s, "code": cyc_p.get("code")}
    finally:
        _close_router(cycle_router)
    return out


def _store_facts(root: str) -> dict:
    db = os.path.join(root, f"store_{uuid.uuid4().hex[:8]}.db")
    tree = {
        "version": 3,
        "tree_id": "t1",
        "nodes": {
            ROOT: {"parent": None}, A: {"parent": ROOT}, B: {"parent": ROOT},
            A1: {"parent": A},
        },
    }
    store = TerminalTxnControlStore(db)
    resolved = None
    txn_id = None
    try:
        view = store.request(
            session_id=ROOT, request_id="req_w15_store_01",
            scope={"kind": "subtree", "root_id": ROOT}, cascade=SUB_CASCADE, tree=tree,
        )
        txn_id = view.get("transaction_id")
        resolved = view.get("resolved_targets")
        live_digest = view.get("scope_digest")
        live_version = view.get("tree_version")
    finally:
        store.close()

    reopened = TerminalTxnControlStore(db)
    try:
        got = reopened.get(txn_id) if txn_id else {}
        persisted = {"targets": got.get("resolved_targets"),
                     "digest": got.get("scope_digest"),
                     "tree_version": got.get("tree_version")}
        # tree=None + subtree -> 必须显式拒绝（不得以空树静默窄化）
        try:
            reopened.request(session_id=ROOT, request_id="req_w15_tree_none",
                             scope={"kind": "subtree", "root_id": ROOT}, cascade=SUB_CASCADE)
            tree_none_code = None
        except TxnError as exc:
            tree_none_code = exc.code
        # 跨树
        cross_tree = {
            "version": 1, "tree_id": "t1",
            "nodes": {ROOT: {"parent": None}, "ses_other": {"parent": None, "tree_id": "t2"}},
        }
        try:
            reopened.request(session_id=ROOT, request_id="req_w15_cross_01",
                             scope={"kind": "set", "ids": ["ses_other"]},
                             cascade=NODE_CASCADE, tree=cross_tree)
            cross_code = None
        except TxnError as exc:
            cross_code = exc.code
        # 旧行兼容：手工插入无新列的 node / subtree 行
        conn = reopened._conn
        conn.execute("BEGIN IMMEDIATE")
        for tid, sid, scope in (
            ("txn_legacy_node_0001", "ses_legacy_node", {"kind": "node"}),
            ("txn_legacy_sub_0001", "ses_legacy_sub", {"kind": "subtree", "root_id": "ses_legacy_sub"}),
        ):
            conn.execute(
                "INSERT INTO terminal_txn (transaction_id, session_id, idempotency_key,"
                " request_id, payload_hash, scope_json, cascade_json, state, accepted_at,"
                " created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (tid, sid, tid, tid, "h", json.dumps(scope), json.dumps(NODE_CASCADE),
                 "accepted", "2026-11-16T10:00:00.000Z", "2026-11-16T10:00:00.000Z",
                 "2026-11-16T10:00:00.000Z"),
            )
        conn.commit()
        legacy_node = reopened.get("txn_legacy_node_0001")
        legacy_sub = reopened.get("txn_legacy_sub_0001")
    finally:
        reopened.close()

    # 纯函数：解析结果与 router/store 一致（同一树序无关）
    direct = resolve_scope(session_id=ROOT, scope={"kind": "subtree", "root_id": ROOT},
                           tree=tree, cascade=SUB_CASCADE)
    return {
        "live": {"targets": resolved, "digest": live_digest, "tree_version": live_version},
        "persisted": persisted,
        "tree_none_code": tree_none_code,
        "cross_tree_code": cross_code,
        "legacy_node": {"targets": legacy_node.get("resolved_targets"),
                        "present": legacy_node.get("resolved_targets_present")},
        "legacy_sub": {"targets": legacy_sub.get("resolved_targets"),
                       "present": legacy_sub.get("resolved_targets_present")},
        "direct_targets": direct["resolved_targets"],
    }


def _adapter_facts() -> dict:
    out: dict = {}
    route = ("POST", f"/session/{ROOT}/terminate")
    sub_scope = {"kind": "subtree", "root_id": ROOT}

    captured: list[dict] = []

    def _accept(request: httpx.Request) -> httpx.Response:
        captured.append(json.loads(request.content))
        return httpx.Response(202, json=_accept_payload(resolved_targets=[ROOT, A, A1, B]))

    out["subtree"] = _run_adapter(
        {route: _accept},
        lambda: kernel.request_termination(_adapter_body(scope=sub_scope, cascade=SUB_CASCADE)),
    )

    set_scope = {"kind": "set", "ids": [A, B]}

    def _accept_set(request: httpx.Request) -> httpx.Response:
        captured.append(json.loads(request.content))
        return httpx.Response(202, json=_accept_payload(resolved_targets=[A, B]))

    out["set"] = _run_adapter(
        {route: _accept_set},
        lambda: kernel.request_termination(_adapter_body(scope=set_scope, cascade=NODE_CASCADE)),
    )
    out["sent_bodies"] = captured

    # fail-closed：缺 transaction_id / durable=false / state!=accepted
    out["no_txn"] = _run_adapter(
        {route: httpx.Response(202, json=_accept_payload(transaction_id=None, durable=None))},
        lambda: kernel.request_termination(_adapter_body(scope=sub_scope, cascade=SUB_CASCADE)),
    )
    out["not_durable"] = _run_adapter(
        {route: httpx.Response(202, json=_accept_payload(durable=False))},
        lambda: kernel.request_termination(_adapter_body(scope=sub_scope, cascade=SUB_CASCADE)),
    )
    out["bad_state"] = _run_adapter(
        {route: httpx.Response(202, json=_accept_payload(state="stopping"))},
        lambda: kernel.request_termination(_adapter_body(scope=sub_scope, cascade=SUB_CASCADE)),
    )
    # S2：state 缺失不得默认 accepted；confirmed/terminal 亦 fail-closed。
    missing_state = _accept_payload()
    missing_state.pop("state", None)
    out["state_missing"] = _run_adapter(
        {route: httpx.Response(202, json=missing_state)},
        lambda: kernel.request_termination(_adapter_body(scope=sub_scope, cascade=SUB_CASCADE)),
    )
    for state_value in ("confirmed", "terminal"):
        out[f"state_{state_value}"] = _run_adapter(
            {
                route: httpx.Response(202, json=_accept_payload(state=state_value)),
                ("GET", f"/session/{ROOT}/state"): httpx.Response(
                    404, json={"code": "EUREKA_SESSION_NOT_FOUND"}
                ),
            },
            lambda: kernel.request_termination(_adapter_body(scope=sub_scope, cascade=SUB_CASCADE)),
        )
    # 响应 resolved_targets 形状非法 / 数量不自洽 -> fail-closed
    out["bad_targets_shape"] = _run_adapter(
        {route: httpx.Response(202, json=_accept_payload(resolved_targets=[ROOT, 7]))},
        lambda: kernel.request_termination(_adapter_body(scope=sub_scope, cascade=SUB_CASCADE)),
    )

    def _mismatch(request: httpx.Request) -> httpx.Response:
        payload = _accept_payload(resolved_targets=[ROOT, A, A1, B])
        payload["targets_total"] = 99
        return httpx.Response(202, json=payload)

    out["targets_total_mismatch"] = _run_adapter(
        {route: _mismatch},
        lambda: kernel.request_termination(_adapter_body(scope=sub_scope, cascade=SUB_CASCADE)),
    )
    # W16（契约 §17.2 第 6 条连带变更）：expected_* 不再本地拒绝，改为完整透传；
    # 核侧负责比对（TX_FENCED / TX_CONFLICT_SCOPE）。此处钉“确实到达核且字段不丢”。
    out["expected_passthrough"] = _run_adapter(
        {route: httpx.Response(202, json=_accept_payload(resolved_targets=[ROOT, A, A1, B]))},
        lambda: kernel.request_termination(
            _adapter_body(scope=sub_scope, cascade=SUB_CASCADE, expected_fencing_token=7)
        ),
    )
    return out


def _s1_facts(root: str) -> dict:
    """S1：subtree/set 解析前强制发现（绕过节流）；发现失败 → TX_UNAVAILABLE。"""
    shard_payload = {
        "sessions": [
            {"session_id": ROOT, "state": "idle", "created_at_ms": 0, "parentID": None},
            {"session_id": S1_CHILD, "state": "idle", "created_at_ms": 1, "parentID": ROOT},
        ]
    }

    fresh = _make_router(root, [(ROOT, "")])
    fresh.pool = FakePool(["shard_1"])

    def _fresh_http(shard_id, method, path, timeout=None, **kwargs):  # noqa: ANN001
        return 200, shard_payload

    fresh._http = _fresh_http  # type: ignore[assignment]
    fresh._last_discovery_mono = time.monotonic()  # 处于节流窗口内
    try:
        fresh_status, fresh_payload = fresh.terminate(
            ROOT, _body(ROOT, {"kind": "subtree", "root_id": ROOT}, SUB_CASCADE, "req_s1_fresh_01")
        )
    finally:
        _close_router(fresh)

    failed = _make_router(root, [(ROOT, "")])
    failed.pool = FakePool(RuntimeError("shard listing down"))
    failed._last_discovery_mono = time.monotonic()
    try:
        fail_status, fail_payload = failed.terminate(
            ROOT, _body(ROOT, {"kind": "subtree", "root_id": ROOT}, SUB_CASCADE, "req_s1_fail_01")
        )
    finally:
        _close_router(failed)

    node_light = _make_router(root, [(ROOT, "")])
    node_light.pool = FakePool(RuntimeError("shard listing down"))
    node_light._last_discovery_mono = time.monotonic()
    try:
        node_status, node_payload = node_light.terminate(
            ROOT, _body(ROOT, {"kind": "node"}, NODE_CASCADE, "req_s1_node_01")
        )
    finally:
        _close_router(node_light)

    return {
        "fresh": {"status": fresh_status, "targets": fresh_payload.get("resolved_targets"),
                  "total": fresh_payload.get("targets_total")},
        "failure": {"status": fail_status, "code": fail_payload.get("code"),
                    "targets": fail_payload.get("resolved_targets")},
        "node_light": {"status": node_status, "code": node_payload.get("code"),
                       "targets": node_payload.get("resolved_targets")},
    }


def _f1_facts(root: str) -> dict:
    """F1：幂等回放先于发现——已受理事务回放不因分片 listing 失败而失败。"""
    shard_payload = {
        "sessions": [
            {"session_id": ROOT, "state": "idle", "created_at_ms": 0, "parentID": None},
            {"session_id": F1_CHILD, "state": "idle", "created_at_ms": 1, "parentID": ROOT},
        ]
    }

    router = _make_router(root, [(ROOT, "")])
    router.pool = FakePool(["shard_1"])

    def _ok_http(shard_id, method, path, timeout=None, **kwargs):  # noqa: ANN001
        return 200, shard_payload

    router._http = _ok_http  # type: ignore[assignment]
    body = _body(ROOT, {"kind": "subtree", "root_id": ROOT}, SUB_CASCADE, "req_f1_replay_01")
    try:
        first_status, first_payload = router.terminate(ROOT, body)
        # 断掉 listing：回放不得重新发现
        router.pool = FakePool(RuntimeError("shard listing down"))
        router._last_discovery_mono = time.monotonic()
        replay_status, replay_payload = router.terminate(ROOT, body)
        new_status, new_payload = router.terminate(
            ROOT, _body(ROOT, {"kind": "subtree", "root_id": ROOT}, SUB_CASCADE, "req_f1_new_01")
        )
    finally:
        _close_router(router)

    return {
        "first": {"status": first_status, "targets": first_payload.get("resolved_targets")},
        "replay": {"status": replay_status, "code": replay_payload.get("code"),
                   "targets": replay_payload.get("resolved_targets")},
        "new": {"status": new_status, "code": new_payload.get("code")},
    }


def _f2_facts(root: str) -> dict:
    """F2：strict 发现按 next_cursor 有界翻页；始终有 cursor → 503（不静默截断）。"""
    page1 = {
        "sessions": [
            {"session_id": ROOT, "state": "idle", "created_at_ms": 0, "parentID": None},
            *[
                {"session_id": f"ses_w15_filler{i:03d}", "state": "idle",
                 "created_at_ms": 0, "parentID": None}
                for i in range(199)
            ],
        ],
        "next_cursor": "p1",
    }
    page2 = {
        "sessions": [
            {"session_id": F2_CHILD, "state": "idle", "created_at_ms": 1, "parentID": ROOT}
        ],
        "next_cursor": None,
    }

    paged = _make_router(root, [(ROOT, "")])
    paged.pool = FakePool(["shard_1"])

    def _paged_http(shard_id, method, path, timeout=None, **kwargs):  # noqa: ANN001
        if "cursor=p1" in path:
            return 200, page2
        return 200, page1

    paged._http = _paged_http  # type: ignore[assignment]
    try:
        paged_status, paged_payload = paged.terminate(
            ROOT, _body(ROOT, {"kind": "subtree", "root_id": ROOT}, SUB_CASCADE, "req_f2_paged_01")
        )
    finally:
        _close_router(paged)

    endless = _make_router(root, [(ROOT, "")])
    endless.pool = FakePool(["shard_1"])

    def _endless_http(shard_id, method, path, timeout=None, **kwargs):  # noqa: ANN001
        return 200, {"sessions": [{"session_id": ROOT, "parentID": None}], "next_cursor": "loop"}

    endless._http = _endless_http  # type: ignore[assignment]
    try:
        endless_status, endless_payload = endless.terminate(
            ROOT, _body(ROOT, {"kind": "subtree", "root_id": ROOT}, SUB_CASCADE, "req_f2_loop_01")
        )
    finally:
        _close_router(endless)

    return {
        "paged": {"status": paged_status, "targets": paged_payload.get("resolved_targets")},
        "endless": {"status": endless_status, "code": endless_payload.get("code"),
                    "targets": endless_payload.get("resolved_targets")},
    }


def _collect_facts() -> dict:
    root = tempfile.mkdtemp(prefix="f701_tx4_wire_")
    facts: dict = {}
    try:
        for name, fn in (
            ("router", _router_facts),
            ("store", _store_facts),
            ("s1", _s1_facts),
            ("f1", _f1_facts),
            ("f2", _f2_facts),
        ):
            try:
                facts[name] = fn(root)
            except BaseException as exc:  # noqa: BLE001 - RED 阶段允许整段缺失，断言逐条失败
                facts[name] = {"error": f"{type(exc).__name__}: {exc}"}
        try:
            facts["adapter"] = _adapter_facts()
        except BaseException as exc:  # noqa: BLE001
            facts["adapter"] = {"error": f"{type(exc).__name__}: {exc}"}
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return facts


# --------------------------------------------------------------------------- assertions


def _expect(cond: bool, message: str) -> None:
    assert cond, message


CHECKS: dict = {}


def check(name):
    def deco(fn):
        CHECKS[name] = fn
        return fn

    return deco


@check("router_node_regression")
def _c_router_node(f: dict) -> None:
    n = f["router"]["node"]
    _expect(n["status"] == 202 and n["code"] == "TX_ACCEPTED", f"node 回归: {n}")
    _expect(n["targets"] == [ROOT], f"node targets: {n['targets']}")
    _expect(n["total"] == 1, f"node total: {n['total']}")


@check("router_subtree_resolved")
def _c_router_subtree(f: dict) -> None:
    s = f["router"]["subtree"]
    _expect(s["status"] == 202 and s["code"] == "TX_ACCEPTED", f"subtree 未受理: {s}")
    _expect(s["targets"] == sorted([ROOT, A, A1, B]), f"subtree targets: {s['targets']}")
    _expect(s["total"] == 4, f"subtree total: {s['total']}")
    _expect(isinstance(s["digest"], str) and s["digest"].startswith("sha256:"), f"digest: {s}")
    _expect(isinstance(s["tree_version"], int) and s["tree_version"] >= 0, f"tree_version: {s}")


@check("router_set_resolved")
def _c_router_set(f: dict) -> None:
    s = f["router"]["set"]
    _expect(s["status"] == 202 and s["code"] == "TX_ACCEPTED", f"set 未受理: {s}")
    _expect(s["targets"] == sorted([A, B]), f"set targets: {s['targets']}")
    _expect(s["total"] == 2, f"set total: {s['total']}")


@check("router_invalid_scope_explicit")
def _c_router_invalid(f: dict) -> None:
    _expect(f["router"]["bad"]["status"] in (400, 404), f"bad status: {f['router']['bad']}")
    _expect(f["router"]["bad"]["code"] == "TX_INVALID_SCOPE", f"bad kind: {f['router']['bad']}")
    _expect(f["router"]["unknown"]["status"] == 404, f"unknown status: {f['router']['unknown']}")
    _expect(f["router"]["unknown"]["code"] == "TX_NOT_FOUND", f"unknown code: {f['router']['unknown']}")
    _expect(f["router"]["big"]["status"] == 400, f"big status: {f['router']['big']}")
    _expect(f["router"]["big"]["code"] == "TX_INVALID_SCOPE", f"big code: {f['router']['big']}")
    _expect(f["router"]["cycle"]["status"] == 400, f"cycle status: {f['router']['cycle']}")
    _expect(f["router"]["cycle"]["code"] == "TX_INVALID_SCOPE", f"cycle code: {f['router']['cycle']}")


@check("router_replay_uses_original_targets")
def _c_router_replay(f: dict) -> None:
    r = f["router"]["replay"]
    _expect(r["first_status"] == 202, f"first: {r}")
    _expect(r["second_status"] == 200 and r["second_code"] == "TX_IDEMPOTENT_REPLAY", f"replay: {r}")
    _expect(r["second"] == r["first"], f"replay targets changed after tree mutation: {r}")
    _expect(C not in (r["second"] or []), f"replay must not include late child: {r['second']}")


@check("store_persists_resolution")
def _c_store_persist(f: dict) -> None:
    s = f["store"]
    _expect(s["live"]["targets"] == sorted([ROOT, A, A1, B]), f"live targets: {s['live']}")
    _expect(s["persisted"]["targets"] == s["live"]["targets"], f"persisted: {s['persisted']}")
    _expect(s["persisted"]["digest"] == s["live"]["digest"], f"digest persist: {s['persisted']}")
    _expect(s["persisted"]["tree_version"] == s["live"]["tree_version"], f"version persist: {s['persisted']}")
    _expect(s["direct_targets"] == s["live"]["targets"], f"pure fn drift: {s['direct_targets']}")


@check("store_legacy_and_explicit_scope")
def _c_store_legacy(f: dict) -> None:
    s = f["store"]
    _expect(s["tree_none_code"] == "TX_INVALID_SCOPE", f"tree=None subtree: {s['tree_none_code']}")
    _expect(s["cross_tree_code"] == "TX_INVALID_SCOPE", f"cross tree: {s['cross_tree_code']}")
    _expect(s["legacy_node"]["targets"] == ["ses_legacy_node"], f"legacy node: {s['legacy_node']}")
    _expect(s["legacy_sub"]["targets"] is None, f"legacy subtree must not fake: {s['legacy_sub']}")


@check("adapter_forwards_full_scope")
def _c_adapter_forward(f: dict) -> None:
    a = f["adapter"]
    _expect(a["subtree"]["ok"], f"adapter subtree 仍未透传: {a['subtree']}")
    _expect(a["subtree"]["value"]["code"] == "TX_ACCEPTED", str(a["subtree"]["value"]))
    _expect(a["set"]["ok"], f"adapter set: {a['set']}")
    _expect(a["set"]["value"]["code"] == "TX_ACCEPTED", str(a["set"]["value"]))
    bodies = a["sent_bodies"]
    _expect(len(bodies) == 2, f"HTTP 调用数: {len(bodies)}")
    _expect(bodies[0]["scope"] == {"kind": "subtree", "root_id": ROOT}, f"sent scope: {bodies[0]}")
    _expect(bodies[0]["cascade"] == SUB_CASCADE, f"sent cascade: {bodies[0]}")
    _expect(bodies[1]["scope"] == {"kind": "set", "ids": [A, B]}, f"sent set scope: {bodies[1]}")


@check("adapter_targets_shape")
def _c_adapter_targets(f: dict) -> None:
    v = f["adapter"]["subtree"]["value"]
    _expect(v.get("targets_present") is True, f"targets_present: {v}")
    _expect(v.get("resolved_targets") == [ROOT, A, A1, B], f"resolved_targets: {v}")


@check("adapter_fail_closed")
def _c_adapter_failclosed(f: dict) -> None:
    a = f["adapter"]
    for key, code in (
        ("no_txn", "TX_UNAVAILABLE"),
        ("not_durable", "TX_UNAVAILABLE"),
        ("bad_state", "TX_UNAVAILABLE"),
        ("bad_targets_shape", "TX_UNAVAILABLE"),
        ("targets_total_mismatch", "TX_UNAVAILABLE"),
    ):
        _expect(not a[key]["ok"], f"{key} 未 fail-closed: {a[key]}")
        _expect(a[key]["error"].get("code") == code, f"{key} code: {a[key]['error']}")
    _expect(a["expected_passthrough"]["ok"], f"expected 透传失败: {a['expected_passthrough']}")
    sent = [c for c in a["expected_passthrough"]["calls"] if c["method"] == "POST"]
    _expect(sent and sent[-1]["body"].get("expected_fencing_token") == 7,
            f"expected_fencing_token 未透传到核: {a['expected_passthrough']['calls']}")


@check("adapter_state_required")
def _c_adapter_state_required(f: dict) -> None:
    a = f["adapter"]
    _expect(not a["state_missing"]["ok"], f"state 缺失被默认 accepted: {a['state_missing']}")
    _expect(a["state_missing"]["error"].get("code") == "TX_UNAVAILABLE",
            f"state 缺失 code: {a['state_missing']['error']}")
    for key in ("state_confirmed", "state_terminal"):
        _expect(not a[key]["ok"], f"{key} 未 fail-closed: {a[key]}")
        _expect(
            a[key]["error"].get("code") in ("TX_UNAVAILABLE", "TX_CONFLICT_TERMINAL_CONFIRMED"),
            f"{key} code: {a[key]['error']}",
        )


@check("s1_fresh_tree_forced")
def _c_s1_fresh(f: dict) -> None:
    s = f["s1"]["fresh"]
    _expect(s["status"] == 202, f"S1 fresh 未受理: {s}")
    _expect(s["targets"] == sorted([ROOT, S1_CHILD]), f"S1 漏掉新 child: {s}")
    _expect(s["total"] == 2, f"S1 total: {s}")


@check("s1_discovery_failure_unavailable")
def _c_s1_failure(f: dict) -> None:
    s = f["s1"]["failure"]
    _expect(s["status"] == 503, f"发现失败不得继续解析: {s}")
    _expect(s["code"] == "TX_UNAVAILABLE", f"发现失败 code: {s}")
    _expect(s["targets"] is None, f"发现失败不得返回部分 targets: {s}")
    n = f["s1"]["node_light"]
    _expect(n["status"] == 202 and n["code"] == "TX_ACCEPTED", f"node 轻路径回归: {n}")
    _expect(n["targets"] == [ROOT], f"node targets: {n}")


@check("f1_replay_before_discovery")
def _c_f1(f: dict) -> None:
    f1 = f["f1"]
    _expect(f1["first"]["status"] == 202, f"F1 seed 未受理: {f1['first']}")
    _expect(f1["first"]["targets"] == sorted([ROOT, F1_CHILD]), f"F1 seed targets: {f1['first']}")
    _expect(f1["replay"]["status"] == 200, f"回放被 discovery 阻断: {f1['replay']}")
    _expect(f1["replay"]["code"] == "TX_IDEMPOTENT_REPLAY", f"F1 replay code: {f1['replay']}")
    _expect(f1["replay"]["targets"] == f1["first"]["targets"], f"F1 回放 targets 漂移: {f1['replay']}")
    _expect(f1["new"]["status"] == 503, f"新事务未 fail-closed: {f1['new']}")
    _expect(f1["new"]["code"] == "TX_UNAVAILABLE", f"F1 new code: {f1['new']}")


@check("f2_strict_pagination_bounded")
def _c_f2(f: dict) -> None:
    f2 = f["f2"]
    _expect(f2["paged"]["status"] == 202, f"F2 翻页未受理: {f2['paged']}")
    _expect(F2_CHILD in (f2["paged"]["targets"] or []), f"F2 漏掉第二页 child: {f2['paged']}")
    _expect(f2["paged"]["targets"] == sorted([ROOT, F2_CHILD]), f"F2 targets: {f2['paged']}")
    _expect(f2["endless"]["status"] == 503, f"始终有 cursor 未 fail-closed: {f2['endless']}")
    _expect(f2["endless"]["code"] == "TX_UNAVAILABLE", f"F2 endless code: {f2['endless']}")
    _expect(f2["endless"]["targets"] is None, f"F2 endless 不得返回部分 targets: {f2['endless']}")


def _evaluate(facts: dict) -> list[dict]:
    rows = []
    for name, fn in CHECKS.items():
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
            "router_observations": isinstance(facts.get("router"), dict)
            and "node" in facts["router"],
            "store_rows_observed": isinstance(
                (facts.get("store") or {}).get("live", {}).get("targets"), list
            ),
            "adapter_http_observed": len((facts.get("adapter") or {}).get("sent_bodies") or []) >= 1,
            "node_control_observed": (facts.get("router") or {}).get("node", {}).get("status") == 202,
            "s1_discovery_observed": (facts.get("s1") or {}).get("fresh", {}).get("status") == 202,
            "f1_replay_observed": (facts.get("f1") or {}).get("first", {}).get("status") == 202,
            "f2_paged_observed": (facts.get("f2") or {}).get("paged", {}).get("status") == 202,
        }
        evidence = {
            "schema_version": "1.0.0",
            "case": "W15 TX-4 scope/cascade wire (acceptance surface, not execution)",
            "verdict": verdict,
            "phase_note": "接线前运行 → 新行为断言失败即 RED；接线后 → 全 PASS 即 GREEN",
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
                "本文件覆盖受理面；实际执行/children_first/迟到子由 test_tx4_terminal_exec.py 覆盖",
                "expected_fencing_token / expected_state_seq 已支持（TX_FENCED / TX_CONFLICT_SCOPE）；见 W16 契约变更",
            ],
        }
        (out / "tx4_wire_result.json").write_text(
            json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(json.dumps({"case": "TX4-WIRE", "verdict": verdict,
                          "passed": f"{passed}/{len(rows)}", "wall_s": round(wall, 3)},
                         ensure_ascii=False))
        return 0 if verdict == "PASS" else 1
    finally:
        watchdog.cancel()


def test_tx4_scope_wire():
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
