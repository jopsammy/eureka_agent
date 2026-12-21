#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""F701-a TX-3 · U0 终止事务适配层契约测试 + 红先证（RED/GREEN）· 复核修复批。

被测：`modules/模块0_核适配层/u0_kernel_adapter.py` 的
`request_termination` / `fetch_session_state` / `fetch_terminal` /
`replay_session_events`（pyi 2.1.0）。

本批针对独立复核 BLOCK（H1/H2/H3/S1-S8）：
- H1：非 node scope（subtree/set）已接线（W15 受理面）→ 完整 scope/cascade 透传；
  未支持字段显式 fail-closed（不假装消费）；node 也必须有 durable `terminal_txn` 证据才 accepted。
- H2：idle / 200 noop 不再返回 TX_ACCEPTED；无 durable 证据 -> TX_UNAVAILABLE。
- H3：fetch_terminal 对 unavailable / stopping 无 pending 不 fail-open。
- S1：重复 request_id 不当作新受理；S2：已 confirmed 二次终止 -> CONFLICT。
- S3/S4：schema_version type/值/未知 MAJOR、minLength 8。
- S7：`sys.dont_write_bytecode=True` + public pycache 前后快照断言（不写 public）。
- S8：collect 阶段也受总预算约束。
- S6：fixture 记录 adapter/test sha256（pre-fix 快照不可得 -> 如实登记）。

测试形态：`httpx.MockTransport` fake 核（不依赖真实核 / dev / 桥）。
GREEN 产出同时过 `public/schema/terminal/validate_contract.py`（只读）。

用法（必须经 F40 唯一入口）：
  python test_reports/_harness/test_entry_adapter.py \
    --script modules/模块0_核适配层/test_u0_terminal_adapter.py \
    --script-arg --out --script-arg <case_dir> \
    --case-id TX3-ADAPTER-01 --evidence-dir <case_dir> \
    --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 \
    --approved-overrun --approval-ref <ref>
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import sys
import time
import traceback
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Callable
from unittest import mock

import httpx

# S7：必须在导入 public 下的 validate_contract 之前禁用字节码写入。
sys.dont_write_bytecode = True

REPO = Path(__file__).resolve().parents[2]
MODULES = REPO / "modules"
TERMINAL_SCHEMA_DIR = REPO / "public" / "schema" / "terminal"
PYCACHE_DIR = TERMINAL_SCHEMA_DIR / "__pycache__"
if str(MODULES) not in sys.path:
    sys.path.insert(0, str(MODULES))
if str(TERMINAL_SCHEMA_DIR) not in sys.path:
    sys.path.insert(0, str(TERMINAL_SCHEMA_DIR))


def pycache_snapshot() -> dict[str, list[int]]:
    if not PYCACHE_DIR.is_dir():
        return {}
    return {
        item.name: [item.stat().st_size, item.stat().st_mtime_ns]
        for item in sorted(PYCACHE_DIR.iterdir())
        if item.is_file()
    }


_PYCACHE_BEFORE = pycache_snapshot()
import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402
import validate_contract  # noqa: E402
_PYCACHE_AFTER_IMPORT = pycache_snapshot()

SID = "ses_tx3_00000000000000000001"
TERM_ID = "term_tx3_0000000000000001"
EVT_ID = "evt_tx3000000000000001"
TXN_ID = "txn_tx3_0000000001"
T0 = "2026-11-16T10:00:00.000Z"
T1 = "2026-11-16T10:00:00.010Z"
T2 = "2026-11-16T10:00:00.020Z"
T3 = "2026-11-16T10:00:00.030Z"
DIGEST = "sha256:" + "a" * 16
SCENARIO_TIMEOUT_S = 20.0
TOTAL_BUDGET_S = 60.0


# --------------------------------------------------------------------------- 心跳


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


# --------------------------------------------------------------------------- fake 核


class FakeKernel:
    def __init__(self, routes: dict[tuple[str, str], Any]) -> None:
        self.routes = routes
        self.calls: list[dict] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        body: Any = None
        if request.content:
            try:
                body = json.loads(request.content)
            except ValueError:
                body = request.content.decode("utf-8", "replace")
        self.calls.append(
            {
                "method": request.method,
                "path": request.url.path,
                "query": dict(request.url.params),
                "body": body,
            }
        )
        route = self.routes.get((request.method, request.url.path))
        if route is None:
            return httpx.Response(
                404,
                json={"code": "EUREKA_SESSION_NOT_FOUND", "message": "no route"},
            )
        if isinstance(route, BaseException):
            raise route
        if callable(route):
            return route(request)
        return route


@contextmanager
def fake_kernel(routes: dict[tuple[str, str], Any]):
    old_transport = kernel.KERNEL_TRANSPORT
    old_cache = dict(kernel._client_cache)
    kernel._client_cache.clear()
    fake = FakeKernel(routes)
    kernel.KERNEL_TRANSPORT = httpx.MockTransport(fake.handler)
    try:
        yield fake
    finally:
        kernel.KERNEL_TRANSPORT = old_transport
        kernel._client_cache.clear()
        kernel._client_cache.update(old_cache)


def sse_route(
    events: list[dict], *, heartbeat_line: bool = False
) -> Callable[[httpx.Request], httpx.Response]:
    def _route(request: httpx.Request) -> httpx.Response:
        after = int(request.url.params.get("after_seq", "-1"))
        rows = [ev for ev in events if int(ev.get("seq", -1)) > after]
        chunks = []
        if heartbeat_line:
            chunks.append(": hb\n\n")
        for row in rows:
            chunks.append("data: " + json.dumps(row, ensure_ascii=False) + "\n\n")
        return httpx.Response(
            200,
            text="".join(chunks),
            headers={"content-type": "text/event-stream"},
        )

    return _route


# --------------------------------------------------------------------------- fixtures


def request_body(
    *,
    scope: dict | None = None,
    cascade: dict | None = None,
    deadline_ms: int | None = None,
    expected_fencing_token: int | None = None,
    expected_state_seq: int | None = None,
    schema_version: str = "1.0.0",
    request_id: str = "req_tx3_0000000000000001",
) -> dict:
    return {
        "schema_version": schema_version,
        "request_id": request_id,
        "session_id": SID,
        "scope": scope if scope is not None else {"kind": "node"},
        "cascade": cascade
        if cascade is not None
        else {
            "policy": "none",
            "ordering": "independent",
            "on_missing": "fail_closed",
            "on_late_child": "report_only",
        },
        "reason": "user_cancel",
        "requested_at": T0,
        "requester": {"kind": "user", "actor_id": "u1"},
        "deadline_ms": deadline_ms,
        "expected_fencing_token": expected_fencing_token,
        "expected_state_seq": expected_state_seq,
    }


def accept_payload(
    *,
    transaction_id: str | None = TXN_ID,
    durable: bool | None = True,
    code: str = "TX_ACCEPTED",
    replayed: bool = False,
) -> dict:
    payload = {
        "code": code,
        "message": "termination accepted (durable); not terminal",
        "session_id": SID,
        "transaction_id": transaction_id,
        "terminal_ref": None,
        "state": "accepted",
        "accepted_at": T0,
        "retryable": False,
        "replayed": replayed,
    }
    if durable is not None:
        payload["durable"] = durable
    return payload


def raw_terminal_event(
    *,
    seq: int = 2,
    causation: Any = "int_tx3_00000000000001",
    correlation: Any = "req_tx3_0000000000000001",
    enriched: bool = True,
    transaction_id: str = TXN_ID,
    schema_version: Any = 1,
) -> dict:
    data: dict[str, Any] = {
        "session_id": SID,
        "reason": "interrupted",
        "terminal_seq": seq,
        "terminal_id": TERM_ID,
        "fencing_token": 7,
        "interrupt_id": "int_tx3_00000000000001",
        "final_message_id": None,
        "failed_shard_id": None,
        "error_code": None,
        "error_details": None,
    }
    if enriched:
        data.update(
            {
                "transaction_id": transaction_id,
                "idempotency_key": "req_tx3_0000000000000001",
                "cause": "user_cancel",
                "forced": False,
                "scope_kind": "node",
                "scope_digest": DIGEST,
                "cascade_policy": "none",
                "cascade_ordering": "independent",
                "accepted_at": T0,
                "terminal_at": T1,
                "committed_at": T2,
                "confirmed_at": T3,
                "lease_id": "lease_tx3_0001",
                "executor_shard_id": "shard_1",
            }
        )
    return {
        "event_id": EVT_ID,
        "aggregate_id": SID,
        "seq": seq,
        "type": "session.terminal",
        "data": data,
        "durable": True,
        "causation_id": causation,
        "correlation_id": correlation,
        "fencing_token": 7,
        "schema_version": schema_version,
        "appended_at_ms": 1760000000000 + seq,
    }


def simple_event(seq: int, etype: str = "message.user") -> dict:
    return {
        "event_id": f"evt_tx3simple{seq:012d}",
        "aggregate_id": SID,
        "seq": seq,
        "type": etype,
        "data": {"session_id": SID, "text": "x"},
        "durable": True,
        "causation_id": None,
        "correlation_id": None,
        "fencing_token": 7,
        "schema_version": 1,
        "appended_at_ms": 1760000000000 + seq,
    }


def node_scope(digest: str = DIGEST) -> dict:
    return {
        "kind": "node",
        "digest": digest,
        "targets_total": 1,
        "confirmed": 1,
        "failed": 0,
        "missing": 0,
        "targets": [{"id": SID, "status": "confirmed"}],
    }


def confirmed_terminal_view() -> dict:
    return {
        "schema_version": "1.0.0",
        "session_id": SID,
        "status": "confirmed",
        "transaction_id": TXN_ID,
        "terminal_id": TERM_ID,
        "terminal_event_id": EVT_ID,
        "reason": "interrupted",
        "cause": "user_cancel",
        "error_code": None,
        "forced": False,
        "accepted_at": T0,
        "terminal_at": T1,
        "confirmed_at": T3,
        "seq": 2,
        "fencing_token": 7,
        "scope": node_scope(),
        "cascade": {"policy": "none", "ordering": "independent", "complete": True},
        "integrity": "verified",
        "confirmed": True,
        "source": "kernel",
        "stale": False,
        "observed_at": T3,
    }


def pending_terminal_view() -> dict:
    view = confirmed_terminal_view()
    view.update(
        {
            "status": "pending",
            "terminal_id": None,
            "terminal_event_id": None,
            "reason": None,
            "cause": None,
            "error_code": None,
            "forced": None,
            "terminal_at": None,
            "confirmed_at": None,
            "seq": None,
            "fencing_token": None,
            "scope": {
                "kind": "node",
                "digest": DIGEST,
                "targets_total": 1,
                "confirmed": 0,
                "failed": 0,
                "missing": 0,
                "targets": [{"id": SID, "status": "pending"}],
            },
            "cascade": {"policy": "none", "ordering": "independent", "complete": False},
            "integrity": "unverified",
            "confirmed": False,
            "observed_at": T0,
        }
    )
    return view


def none_terminal_view() -> dict:
    return {
        "schema_version": "1.0.0",
        "session_id": SID,
        "status": "none",
        "transaction_id": None,
        "terminal_id": None,
        "terminal_event_id": None,
        "reason": None,
        "cause": None,
        "error_code": None,
        "forced": None,
        "accepted_at": None,
        "terminal_at": None,
        "confirmed_at": None,
        "seq": None,
        "fencing_token": None,
        "scope": {
            "kind": "node",
            "digest": DIGEST,
            "targets_total": 1,
            "confirmed": 0,
            "failed": 0,
            "missing": 0,
            "targets": [{"id": SID, "status": "pending"}],
        },
        "cascade": {"policy": "none", "ordering": "independent", "complete": False},
        "integrity": "unverified",
        "confirmed": False,
        "source": "kernel",
        "stale": False,
        "observed_at": T0,
    }


def state_view(
    *,
    state: str = "terminal",
    terminal: dict | None = None,
    terminal_confirmed: bool | None = None,
    active: bool = False,
    unavailable_reason: str | None = None,
    accepted_at: str | None = T0,
    confirmed_at: str | None = T3,
    schema_version: str = "1.0.0",
) -> dict:
    term = terminal if terminal is not None else (
        confirmed_terminal_view() if state == "terminal" else none_terminal_view()
    )
    if terminal_confirmed is None:
        terminal_confirmed = state == "terminal"
    return {
        "schema_version": schema_version,
        "session_id": SID,
        "state_seq": 9,
        "state": state,
        "active": active,
        "active_executor": None,
        "last_event_seq": 2 if state == "terminal" else 0,
        "last_event_id": EVT_ID if state == "terminal" else None,
        "terminal": term,
        "terminal_confirmed": terminal_confirmed,
        "accepted_at": accepted_at,
        "confirmed_at": confirmed_at if state == "terminal" else None,
        "fencing_token": 7,
        "lease_valid": state == "running",
        "unavailable_reason": unavailable_reason,
        "source": "kernel",
        "stale": False,
        "observed_at": T3,
    }


def compat_state(state: str, *, seq: int = 2, version: int = 3) -> dict:
    return {
        "session_id": SID,
        "state": state,
        "version": version,
        "seq": seq,
        "fencing_token": 7,
        "executor_shard_id": "shard_1",
        "executor_pid": 4242,
        "active_message_id": None,
        "terminal_reason": "interrupted" if state == "terminal" else None,
        "terminal_event_id": EVT_ID if state == "terminal" else None,
        "updated_at_ms": 1760000000000,
        "title": None,
        "parentID": None,
    }


# --------------------------------------------------------------------------- 场景执行


def run_scenario(
    routes: dict[tuple[str, str], Any],
    fn: Callable[[FakeKernel], Any],
    *,
    timeout: float = SCENARIO_TIMEOUT_S,
    deadline: float | None = None,
) -> dict:
    if deadline is not None:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return {
                "ok": False,
                "error": {"type": "TimeoutError", "code": "TOTAL_BUDGET", "message": ""},
                "calls": [],
            }
        timeout = min(timeout, remaining)

    async def _runner() -> dict:
        with fake_kernel(routes) as fake:
            try:
                value = await asyncio.wait_for(fn(fake), timeout=timeout)
                outcome: dict[str, Any] = {"ok": True, "value": value}
            except asyncio.TimeoutError:
                outcome = {
                    "ok": False,
                    "error": {"type": "TimeoutError", "code": "STEP_TIMEOUT", "message": ""},
                }
            except BaseException as exc:  # noqa: BLE001
                outcome = {
                    "ok": False,
                    "error": {
                        "type": type(exc).__name__,
                        "code": getattr(exc, "code", None),
                        "message": str(exc),
                        "terminal_ref": getattr(exc, "terminal_ref", None),
                        "retryable": getattr(exc, "retryable", None),
                        "state": getattr(exc, "state", None),
                        "conflict_scope": getattr(exc, "conflict_scope", None),
                    },
                }
            outcome["calls"] = fake.calls
            return outcome

    return asyncio.run(_runner())


def err(outcome: dict) -> dict:
    return outcome.get("error") or {}


def val(outcome: dict) -> Any:
    return outcome.get("value")


def paths(outcome: dict) -> list[str]:
    return [call["path"] for call in outcome.get("calls", [])]


# --------------------------------------------------------------------------- 采集


def collect(deadline: float) -> dict[str, dict]:
    facts: dict[str, dict] = {}

    # H2 正例：核给出 durable terminal_txn 证据 -> TX_ACCEPTED（仍不 confirmed）
    facts["accept"] = run_scenario(
        {("POST", f"/session/{SID}/terminate"): httpx.Response(202, json=accept_payload())},
        lambda fake: kernel.request_termination(request_body()),
        deadline=deadline,
    )
    # H2 反例：202 + terminal_pending 但无 transaction_id -> 不得 accepted
    facts["accept_no_txn"] = run_scenario(
        {("POST", f"/session/{SID}/terminate"): httpx.Response(
            202, json=accept_payload(transaction_id=None, durable=None))},
        lambda fake: kernel.request_termination(request_body()),
        deadline=deadline,
    )
    # H2 反例：200 noop idle -> 不得 accepted
    facts["idle_noop"] = run_scenario(
        {("POST", f"/session/{SID}/terminate"): httpx.Response(
            200,
            json={"session_id": SID, "interrupt_id": "int_x", "accepted_at_ms": 1,
                  "state_at_accept": "idle", "noop": True},
        )},
        lambda fake: kernel.request_termination(request_body()),
        deadline=deadline,
    )

    # H1：非 node scope 已接线（W15 受理面）→ 必须透传到核，不得本地窄化为 node
    non_node = []
    for scope in (
        {"kind": "subtree", "root_id": SID},
        {"kind": "set", "ids": [SID]},
    ):
        body = request_body(scope=scope)
        non_node.append(
            run_scenario(
                {("POST", f"/session/{SID}/terminate"): httpx.Response(
                    202, json=accept_payload())},
                lambda fake, body=body: kernel.request_termination(body),
                deadline=deadline,
            )
        )
    facts["non_node"] = {"items": non_node}

    # W16（契约 §17.2 第 6 条连带变更）：expected_* 不再本地拒绝 → 完整透传，核侧比对。
    expected_passthrough = []
    for kwargs in (
        {"expected_fencing_token": 7},
        {"expected_state_seq": 1},
    ):
        body = request_body(**kwargs)
        expected_passthrough.append(
            run_scenario(
                {("POST", f"/session/{SID}/terminate"): httpx.Response(
                    202, json=accept_payload())},
                lambda fake, body=body: kernel.request_termination(body),
                deadline=deadline,
            )
        )
    facts["expected_passthrough"] = {"items": expected_passthrough}

    # deadline_ms 已由 durable 路由消费（写入 deadline_at）→ 必须透传到核且可受理
    def _deadline_route(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        if body.get("deadline_ms") != 30000:
            return httpx.Response(400, json={"code": "TX_INVALID_SCOPE",
                                             "message": "deadline_ms 未透传"})
        return httpx.Response(202, json=accept_payload())

    facts["deadline"] = run_scenario(
        {("POST", f"/session/{SID}/terminate"): _deadline_route},
        lambda fake: kernel.request_termination(request_body(deadline_ms=30000)),
        deadline=deadline,
    )

    # 结构非法（schema 层）-> TX_INVALID_SCOPE，且不发 HTTP
    invalid = []
    for scope, cascade in (
        ({"kind": "node", "root_id": SID}, None),
        ({"kind": "set", "ids": [f"ses_x{i}" for i in range(257)]}, None),
        ({"kind": "node"}, {"policy": "all_in_scope", "ordering": "independent",
                            "on_missing": "fail_closed", "on_late_child": "report_only"}),
        ({"kind": "subtree", "root_id": SID},
         {"policy": "all_in_scope", "ordering": "independent",
          "on_missing": "fail_closed", "on_late_child": "inherit_and_block_parent_confirm"}),
    ):
        body = request_body(scope=scope, cascade=cascade)
        invalid.append(
            run_scenario({}, lambda fake, body=body: kernel.request_termination(body),
                         deadline=deadline)
        )
    facts["invalid"] = {"items": invalid}

    # S3：未知 MAJOR -> TX_SCHEMA_UNSUPPORTED
    facts["schema_major_request"] = run_scenario(
        {},
        lambda fake: kernel.request_termination(request_body(schema_version="2.0.0")),
        deadline=deadline,
    )

    # S1：同 request_id 由核 durable 幂等回放（不是新受理、也不是本地去重）
    async def _duplicate_flow(fake: FakeKernel) -> dict:
        body = request_body(request_id="req_tx3_dup_00000001")
        first = await kernel.request_termination(body)
        second = await kernel.request_termination(body)
        return {"first": first, "second": second, "calls": len(fake.calls)}

    _dup_state = {"count": 0}

    def _dup_route(request: httpx.Request) -> httpx.Response:
        _dup_state["count"] += 1
        if _dup_state["count"] == 1:
            return httpx.Response(202, json=accept_payload())
        return httpx.Response(
            200,
            json=accept_payload(code="TX_IDEMPOTENT_REPLAY", replayed=True),
        )

    facts["duplicate"] = run_scenario(
        {("POST", f"/session/{SID}/terminate"): _dup_route},
        _duplicate_flow,
        deadline=deadline,
    )

    # SOFT-R3-1：回放按真实 state 分派（不得硬编码 accepted / 不得误拒 pending）
    def _replay_payload(state_value: str, cause: str | None = None) -> dict:
        payload = accept_payload(code="TX_IDEMPOTENT_REPLAY", replayed=True)
        payload["state"] = state_value
        if cause is not None:
            payload["cause"] = cause
        return payload

    replay_states: dict[str, dict] = {}
    for name, state_value, cause in (
        ("accepted", "accepted", None),
        ("terminal_pending", "terminal_pending", None),
        ("failed", "failed", "execution_lost"),
        ("aborted", "aborted", "aborted"),
        ("confirmed", "confirmed", None),
        ("missing", None, None),
    ):
        payload = _replay_payload(state_value, cause) if state_value is not None else \
            accept_payload(code="TX_IDEMPOTENT_REPLAY", replayed=True)
        if state_value is None:
            payload.pop("state", None)
        replay_states[name] = run_scenario(
            {("POST", f"/session/{SID}/terminate"): httpx.Response(200, json=payload)},
            lambda fake: kernel.request_termination(request_body()),
            deadline=deadline,
        )
    facts["replay_states"] = {"items": replay_states}


    # 错误映射（含 retryable / conflict_scope）
    errs = {}
    errs["not_found"] = run_scenario(
        {
            ("POST", f"/session/{SID}/terminate"): httpx.Response(
                404, json={"code": "EUREKA_SESSION_NOT_FOUND", "message": "missing"}),
            ("GET", f"/session/{SID}/state"): httpx.Response(
                404, json={"code": "EUREKA_SESSION_NOT_FOUND", "message": "missing"}),
        },
        lambda fake: kernel.request_termination(request_body()), deadline=deadline,
    )
    errs["fenced"] = run_scenario(
        {("POST", f"/session/{SID}/terminate"): httpx.Response(
            409, json={"code": "EUREKA_FENCING_STALE", "message": "stale token"})},
        lambda fake: kernel.request_termination(request_body()), deadline=deadline,
    )
    errs["unavailable"] = run_scenario(
        {("POST", f"/session/{SID}/terminate"): httpx.Response(
            503, json={"code": "EUREKA_NOT_READY", "message": "not ready"})},
        lambda fake: kernel.request_termination(request_body()), deadline=deadline,
    )
    errs["server_error"] = run_scenario(
        {("POST", f"/session/{SID}/terminate"): httpx.Response(500, text="boom")},
        lambda fake: kernel.request_termination(request_body()), deadline=deadline,
    )
    errs["timeout"] = run_scenario(
        {("POST", f"/session/{SID}/terminate"): httpx.ReadTimeout("read timed out")},
        lambda fake: kernel.request_termination(request_body()), deadline=deadline,
    )
    errs["conflict_scope"] = run_scenario(
        {("POST", f"/session/{SID}/terminate"): httpx.Response(
            409, json={"code": "EUREKA_SESSION_CONFLICT", "message": "conflict",
                      "conflict_scope": "state_seq"})},
        lambda fake: kernel.request_termination(request_body()), deadline=deadline,
    )
    # 旧核（无 durable 路由）：terminate 404 + /state 200 -> TX_UNAVAILABLE（不得误报 NOT_FOUND）
    facts["route_missing"] = run_scenario(
        {
            ("POST", f"/session/{SID}/terminate"): httpx.Response(
                404, json={"code": "EUREKA_SESSION_NOT_FOUND", "message": "未知路径"}),
            ("GET", f"/session/{SID}/state"): httpx.Response(
                200, json=compat_state("idle", seq=-1)),
        },
        lambda fake: kernel.request_termination(request_body()), deadline=deadline,
    )
    facts["errors"] = errs

    # S2：已 confirmed 的二次终止（409 / 200 noop 两形态）-> CONFLICT + ref
    facts["conflict_409"] = run_scenario(
        {
            ("POST", f"/session/{SID}/terminate"): httpx.Response(
                409, json={"code": "EUREKA_SESSION_TERMINAL", "message": "already terminal"}
            ),
            ("GET", f"/session/{SID}/state"): httpx.Response(200, json=state_view()),
        },
        lambda fake: kernel.request_termination(request_body()), deadline=deadline,
    )
    facts["conflict_noop"] = run_scenario(
        {
            ("POST", f"/session/{SID}/terminate"): httpx.Response(
                200,
                json={"session_id": SID, "interrupt_id": "int_x", "accepted_at_ms": 1,
                      "state_at_accept": "terminal", "noop": True},
            ),
            ("GET", f"/session/{SID}/state"): httpx.Response(200, json=state_view()),
        },
        lambda fake: kernel.request_termination(request_body()), deadline=deadline,
    )

    # S5：native 五值
    native_states = {
        "idle": state_view(state="idle", active=False, accepted_at=None, confirmed_at=None),
        "running": state_view(state="running", active=True, accepted_at=None, confirmed_at=None),
        "stopping": state_view(state="stopping", terminal=pending_terminal_view(),
                               terminal_confirmed=False, active=True, confirmed_at=None),
        "terminal": state_view(),
        "unavailable": state_view(state="unavailable", terminal=none_terminal_view(),
                                  terminal_confirmed=False, active=False,
                                  unavailable_reason="read_error",
                                  accepted_at=None, confirmed_at=None),
    }
    facts["native_states"] = {
        name: run_scenario(
            {("GET", f"/session/{SID}/state"): httpx.Response(200, json=view)},
            lambda fake: kernel.fetch_session_state(SID), deadline=deadline,
        )
        for name, view in native_states.items()
    }
    broken = state_view()
    broken["terminal_confirmed"] = False
    facts["native_invalid"] = run_scenario(
        {("GET", f"/session/{SID}/state"): httpx.Response(200, json=broken)},
        lambda fake: kernel.fetch_session_state(SID), deadline=deadline,
    )
    facts["native_schema_major"] = run_scenario(
        {("GET", f"/session/{SID}/state"): httpx.Response(
            200, json=state_view(schema_version="2.0.0"))},
        lambda fake: kernel.fetch_session_state(SID), deadline=deadline,
    )
    facts["state_404"] = run_scenario(
        {("GET", f"/session/{SID}/state"): httpx.Response(
            404, json={"code": "EUREKA_SESSION_NOT_FOUND", "message": "missing"})},
        lambda fake: kernel.fetch_session_state(SID), deadline=deadline,
    )
    facts["state_500"] = run_scenario(
        {("GET", f"/session/{SID}/state"): httpx.Response(500, text="boom")},
        lambda fake: kernel.fetch_session_state(SID), deadline=deadline,
    )

    # compat /state
    facts["compat_idle"] = run_scenario(
        {("GET", f"/session/{SID}/state"): httpx.Response(200, json=compat_state("idle", seq=-1))},
        lambda fake: kernel.fetch_session_state(SID), deadline=deadline,
    )
    facts["compat_terminal"] = run_scenario(
        {
            ("GET", f"/session/{SID}/state"): httpx.Response(200, json=compat_state("terminal")),
            ("GET", "/api/event"): sse_route(
                [simple_event(0), simple_event(1, "part.text.delta"), raw_terminal_event(seq=2)]
            ),
        },
        lambda fake: kernel.fetch_session_state(SID), deadline=deadline,
    )
    facts["compat_terminal_raw"] = run_scenario(
        {
            ("GET", f"/session/{SID}/state"): httpx.Response(200, json=compat_state("terminal")),
            ("GET", "/api/event"): sse_route(
                [simple_event(0), simple_event(1), raw_terminal_event(seq=2, enriched=False)]
            ),
        },
        lambda fake: kernel.fetch_session_state(SID), deadline=deadline,
    )

    # H3：fetch_terminal 四形态
    facts["terminal_none"] = run_scenario(
        {("GET", f"/session/{SID}/state"): httpx.Response(
            200, json=state_view(state="idle", active=False, accepted_at=None, confirmed_at=None))},
        lambda fake: kernel.fetch_terminal(SID), deadline=deadline,
    )
    facts["terminal_pending"] = run_scenario(
        {("GET", f"/session/{SID}/state"): httpx.Response(
            200, json=state_view(state="stopping", terminal=pending_terminal_view(),
                                 terminal_confirmed=False, active=True, confirmed_at=None))},
        lambda fake: kernel.fetch_terminal(SID), deadline=deadline,
    )
    facts["terminal_confirmed"] = run_scenario(
        {("GET", f"/session/{SID}/state"): httpx.Response(200, json=state_view())},
        lambda fake: kernel.fetch_terminal(SID), deadline=deadline,
    )
    facts["terminal_unavailable"] = run_scenario(
        {("GET", f"/session/{SID}/state"): httpx.Response(
            200, json=state_view(state="unavailable", terminal=none_terminal_view(),
                                 terminal_confirmed=False, active=False,
                                 unavailable_reason="read_error",
                                 accepted_at=None, confirmed_at=None))},
        lambda fake: kernel.fetch_terminal(SID), deadline=deadline,
    )
    facts["terminal_stopping_none"] = run_scenario(
        {("GET", f"/session/{SID}/state"): httpx.Response(
            200, json=state_view(state="stopping", terminal=none_terminal_view(),
                                 terminal_confirmed=False, active=True, confirmed_at=None))},
        lambda fake: kernel.fetch_terminal(SID), deadline=deadline,
    )

    # replay
    facts["replay_after"] = run_scenario(
        {("GET", "/api/event"): sse_route(
            [simple_event(0), simple_event(1), raw_terminal_event(seq=2)])},
        lambda fake: kernel.replay_session_events(SID, after_seq=1), deadline=deadline,
    )
    facts["replay_all"] = run_scenario(
        {("GET", "/api/event"): sse_route(
            [raw_terminal_event(seq=0), simple_event(1), simple_event(2)])},
        lambda fake: kernel.replay_session_events(SID, after_seq=None), deadline=deadline,
    )
    facts["replay_after_terminal"] = run_scenario(
        {("GET", "/api/event"): sse_route([raw_terminal_event(seq=0), simple_event(1)])},
        lambda fake: kernel.replay_session_events(SID, after_seq=0), deadline=deadline,
    )
    facts["replay_gap"] = run_scenario(
        {("GET", "/api/event"): sse_route([simple_event(0), raw_terminal_event(seq=2)])},
        lambda fake: kernel.replay_session_events(SID, after_seq=None), deadline=deadline,
    )
    facts["replay_null_causation"] = run_scenario(
        {("GET", "/api/event"): sse_route(
            [simple_event(0), raw_terminal_event(seq=1, causation=None, correlation=None)])},
        lambda fake: kernel.replay_session_events(SID, after_seq=None), deadline=deadline,
    )
    facts["replay_empty_causation"] = run_scenario(
        {("GET", "/api/event"): sse_route(
            [simple_event(0), raw_terminal_event(seq=1, causation="", correlation=None)])},
        lambda fake: kernel.replay_session_events(SID, after_seq=None), deadline=deadline,
    )
    facts["replay_missing_fields"] = run_scenario(
        {("GET", "/api/event"): sse_route(
            [simple_event(0), raw_terminal_event(seq=1, enriched=False)])},
        lambda fake: kernel.replay_session_events(SID, after_seq=None), deadline=deadline,
    )
    facts["replay_schema_major"] = run_scenario(
        {("GET", "/api/event"): sse_route(
            [simple_event(0), raw_terminal_event(seq=1, schema_version=2)])},
        lambda fake: kernel.replay_session_events(SID, after_seq=None), deadline=deadline,
    )
    facts["replay_short_txn"] = run_scenario(
        {("GET", "/api/event"): sse_route(
            [simple_event(0), raw_terminal_event(seq=1, transaction_id="txn_x")])},
        lambda fake: kernel.replay_session_events(SID, after_seq=None), deadline=deadline,
    )
    facts["replay_empty"] = run_scenario(
        {("GET", "/api/event"): sse_route([], heartbeat_line=True)},
        lambda fake: kernel.replay_session_events(SID, after_seq=None), deadline=deadline,
    )
    facts["replay_timeout"] = run_scenario(
        {("GET", "/api/event"): httpx.ReadTimeout("read timed out")},
        lambda fake: kernel.replay_session_events(SID, after_seq=None), deadline=deadline,
    )
    facts["replay_500"] = run_scenario(
        {("GET", "/api/event"): httpx.Response(500, text="boom")},
        lambda fake: kernel.replay_session_events(SID, after_seq=None), deadline=deadline,
    )
    with mock.patch.object(kernel, "_TERMINAL_REPLAY_MAX_EVENTS", 2):
        facts["replay_truncated"] = run_scenario(
            {("GET", "/api/event"): sse_route(
                [simple_event(0), simple_event(1), simple_event(2)])},
            lambda fake: kernel.replay_session_events(SID, after_seq=None), deadline=deadline,
        )

    # 器械自检：三类端点确实被请求到
    facts["instrument"] = run_scenario(
        {
            ("POST", f"/session/{SID}/terminate"): httpx.Response(202, json=accept_payload()),
            ("GET", f"/session/{SID}/state"): httpx.Response(
                200, json=compat_state("idle", seq=-1)),
            ("GET", "/api/event"): sse_route([], heartbeat_line=True),
        },
        _instrument_flow,
        deadline=deadline,
    )

    # S7：public pycache 前后快照（不写 public；只登记事实）
    after_collect = pycache_snapshot()
    facts["pycache"] = {
        "before": _PYCACHE_BEFORE,
        "after_import": _PYCACHE_AFTER_IMPORT,
        "after_collect": after_collect,
        "ok": _PYCACHE_BEFORE == _PYCACHE_AFTER_IMPORT == after_collect,
    }
    return facts


async def _instrument_flow(fake: FakeKernel) -> dict:
    await kernel.request_termination(request_body(request_id="req_tx3_instrument_01"))
    await kernel.fetch_session_state(SID)
    await kernel.replay_session_events(SID, after_seq=None)
    return {"calls": len(fake.calls)}


# --------------------------------------------------------------------------- RED / GREEN


def _assert(cond: bool, message: str) -> None:
    if not cond:
        raise AssertionError(message)


def red_accept(f: dict) -> None:
    _assert(val(f)["state"] == "confirmed", "反事实：把 durable accepted 当 confirmed（旧形态）")


def green_accept(f: dict) -> None:
    _assert(f["ok"], f"unexpected error: {err(f)}")
    result = val(f)
    _assert(result["code"] == "TX_ACCEPTED", f"code={result['code']}")
    _assert(result["state"] == "accepted", f"state={result['state']}")
    _assert(result["transaction_id"] == TXN_ID, f"transaction_id={result['transaction_id']}")
    _assert(result["terminal_ref"] is None, "受理不得携带 terminal_ref")
    _assert(result["retryable"] is False, "TX_ACCEPTED retryable 必须 false")
    _assert(f"/session/{SID}/terminate" in paths(f), "未请求 terminate 端点")


def red_accept_no_txn(f: dict) -> None:
    _assert(f["ok"], "反事实：无 durable terminal_txn 证据仍声称 accepted")


def green_accept_no_txn(f: dict) -> None:
    _assert(not f["ok"], "无 durable 证据不得 accepted")
    _assert(err(f).get("code") == "TX_UNAVAILABLE", str(err(f)))


def red_idle_noop(f: dict) -> None:
    _assert(f["ok"], "反事实：idle/noop 仍返回 TX_ACCEPTED")


def green_idle_noop(f: dict) -> None:
    _assert(not f["ok"], "idle/noop 不得 accepted")
    _assert(err(f).get("code") == "TX_UNAVAILABLE", str(err(f)))


def red_non_node(f: dict) -> None:
    _assert(all(not item["ok"] for item in f["items"]), "反事实：非 node scope 仍被本地拒绝")


def green_non_node(f: dict) -> None:
    expected_kinds = ["subtree", "set"]
    for item, kind in zip(f["items"], expected_kinds):
        _assert(item["ok"], f"非 node scope 必须透传受理: {err(item)}")
        _assert(val(item).get("code") == "TX_ACCEPTED", str(val(item)))
        _assert(item["calls"], "非 node scope 必须到达核（不得本地窄化）")
        sent = item["calls"][0]["body"]
        _assert(sent["scope"].get("kind") == kind, f"完整 scope 未透传: {sent.get('scope')}")
        _assert(
            sent["cascade"]["policy"] in ("none", "all_in_scope"), "完整 cascade 未透传"
        )


def red_expected_passthrough(f: dict) -> None:
    _assert(all(not item["ok"] for item in f["items"]),
            "反事实：expected_* 仍被本地拒绝（未透传）")


def green_expected_passthrough(f: dict) -> None:
    fields = ("expected_fencing_token", "expected_state_seq")
    for item, field in zip(f["items"], fields):
        _assert(item["ok"], f"expected_* 必须透传受理: {err(item)}")
        _assert(val(item).get("code") == "TX_ACCEPTED", str(val(item)))
        _assert(item["calls"], "expected_* 必须到达核（不得本地拒绝）")
        sent = item["calls"][0]["body"]
        _assert(sent.get(field) is not None, f"{field} 未透传: {sent.get(field)}")


def red_invalid(f: dict) -> None:
    _assert(all(item["ok"] for item in f["items"]), "反事实：未实现的本地校验会放行非法请求")


def green_invalid(f: dict) -> None:
    for item in f["items"]:
        _assert(not item["ok"], "非法请求未被拒绝")
        _assert(err(item).get("code") == "TX_INVALID_SCOPE", f"错误码={err(item).get('code')}")
        _assert(item["calls"] == [], "非法请求不得到达核")


def red_schema_major_request(f: dict) -> None:
    _assert(f["ok"], "反事实：未知 MAJOR 请求被接受")


def green_schema_major_request(f: dict) -> None:
    _assert(not f["ok"], "未知 MAJOR 必须拒绝")
    _assert(err(f).get("code") == "TX_SCHEMA_UNSUPPORTED", str(err(f)))
    _assert(f["calls"] == [], "未知 MAJOR 不得到达核")


def red_duplicate(f: dict) -> None:
    _assert(val(f)["second"]["code"] == "TX_ACCEPTED", "反事实：durable 回放被当作新受理")


def green_duplicate(f: dict) -> None:
    _assert(f["ok"], f"unexpected error: {err(f)}")
    seen = val(f)
    _assert(seen["first"]["code"] == "TX_ACCEPTED", str(seen["first"]))
    _assert(seen["second"]["code"] == "TX_IDEMPOTENT_REPLAY", str(seen["second"]))
    _assert(seen["second"]["transaction_id"] == TXN_ID, str(seen["second"]))
    _assert(seen["calls"] == 2, f"两次请求都应到达核（durable 幂等由核判定）: calls={seen['calls']}")


def red_replay_states(f: dict) -> None:
    items = f["items"]
    _assert(items["terminal_pending"]["ok"], "反事实：terminal_pending 回放被误拒")
    _assert(items["failed"]["ok"], "反事实：failed 回放被当作 accepted（掩盖 execution_lost）")


def green_replay_states(f: dict) -> None:
    items = f["items"]
    accepted = items["accepted"]
    _assert(accepted["ok"], f"accepted 回放失败: {err(accepted)}")
    _assert(val(accepted)["code"] == "TX_IDEMPOTENT_REPLAY", str(val(accepted)))
    _assert(val(accepted)["state"] == "accepted", str(val(accepted)))

    pending = items["terminal_pending"]
    _assert(pending["ok"], f"terminal_pending 回放不得拒绝: {err(pending)}")
    _assert(val(pending)["code"] == "TX_IDEMPOTENT_REPLAY", str(val(pending)))
    _assert(val(pending)["state"] == "terminal_pending", str(val(pending)))

    for name in ("failed", "aborted"):
        item = items[name]
        _assert(not item["ok"], f"{name} 回放不得声称 accepted")
        _assert(err(item).get("code") == "TX_UNAVAILABLE", f"{name}: {err(item)}")
        _assert(name in str(err(item).get("message")), f"{name} message: {err(item)}")
    _assert("execution_lost" in str(err(items["failed"]).get("message")),
            f"failed message 未带 cause: {err(items['failed'])}")

    confirmed = items["confirmed"]
    _assert(not confirmed["ok"], "confirmed 回放不得当作 accepted")
    _assert(err(confirmed).get("code") == "TX_CONFLICT_TERMINAL_CONFIRMED",
            f"confirmed code: {err(confirmed)}")

    missing = items["missing"]
    _assert(not missing["ok"], "state 缺失不得默认 accepted")
    _assert(err(missing).get("code") == "TX_UNAVAILABLE", f"missing state: {err(missing)}")


def red_deadline(f: dict) -> None:
    _assert(not f["ok"], "反事实：deadline_ms 被拒绝（durable 路由已消费该字段）")


def green_deadline(f: dict) -> None:
    _assert(f["ok"], f"unexpected error: {err(f)}")
    _assert(val(f)["code"] == "TX_ACCEPTED", str(val(f)))
    _assert(f"/session/{SID}/terminate" in paths(f), "deadline 请求未到达核（器械自检）")


def red_route_missing(f: dict) -> None:
    _assert(f["ok"], "反事实：旧核缺失 durable 路由仍声称 accepted")


def green_route_missing(f: dict) -> None:
    _assert(not f["ok"], "旧核无 durable 路由必须 fail-closed")
    _assert(err(f).get("code") == "TX_UNAVAILABLE", str(err(f)))


def red_errors(f: dict) -> None:
    _assert(err(f["not_found"]).get("code") == "TX_UNAVAILABLE", "反事实：404 映射为 unavailable")


def green_errors(f: dict) -> None:
    not_found = err(f["not_found"])
    fenced = err(f["fenced"])
    unavailable = err(f["unavailable"])
    _assert(not_found.get("code") == "TX_NOT_FOUND", str(not_found))
    _assert(not_found.get("retryable") is False, "TX_NOT_FOUND retryable 必须 false")
    _assert(fenced.get("code") == "TX_FENCED", str(fenced))
    _assert(fenced.get("retryable") is True, "TX_FENCED retryable 必须 true")
    _assert(unavailable.get("code") == "TX_UNAVAILABLE", str(unavailable))
    _assert(unavailable.get("retryable") is True, "TX_UNAVAILABLE retryable 必须 true")
    _assert(err(f["server_error"]).get("code") == "TX_UNAVAILABLE", str(err(f["server_error"])))
    _assert(err(f["timeout"]).get("type") == "KernelTimeoutError", str(err(f["timeout"])))
    conflict = err(f["conflict_scope"])
    _assert(conflict.get("code") == "TX_INVALID_TRANSITION", str(conflict))
    _assert(conflict.get("conflict_scope") == "state_seq", str(conflict))


def red_conflict(f: dict) -> None:
    _assert(
        f["conflict_409"]["ok"] or f["conflict_noop"]["ok"],
        "反事实：已 confirmed 时二次终止仍当 accepted",
    )


def green_conflict(f: dict) -> None:
    for name in ("conflict_409", "conflict_noop"):
        outcome = f[name]
        _assert(not outcome["ok"], f"{name} 必须失败")
        error = err(outcome)
        _assert(error.get("code") == "TX_CONFLICT_TERMINAL_CONFIRMED", f"{name}: {error}")
        ref = error.get("terminal_ref")
        _assert(ref is not None, f"{name} 缺 terminal_ref")
        _assert(ref["terminal_id"] == TERM_ID and ref["terminal_event_id"] == EVT_ID, str(ref))


def red_native_states(f: dict) -> None:
    _assert(val(f["stopping"])["terminal_confirmed"] is True,
            "反事实：stopping 不得声称 confirmed")


def green_native_states(f: dict) -> None:
    for name in ("idle", "running", "stopping", "terminal", "unavailable"):
        outcome = f[name]
        _assert(outcome["ok"], f"{name}: {err(outcome)}")
        view = val(outcome)
        _assert(view["state"] == name, f"state={view['state']} != {name}")
        _assert(not validate_contract.validate_payload("state", view),
                f"{name} 契约不通过: {validate_contract.validate_payload('state', view)[:3]}")
    _assert(val(f["running"])["active"] is True, "running 必须 active=true")
    _assert(val(f["stopping"])["terminal_confirmed"] is False, "stopping 必须未确认")
    _assert(val(f["terminal"])["terminal_confirmed"] is True, "terminal 必须已确认")
    _assert(val(f["unavailable"])["unavailable_reason"] == "read_error", "unavailable 必须给原因")


def red_native_invalid(f: dict) -> None:
    _assert(f["ok"], "反事实：自相矛盾的 /state 不得被采信")


def green_native_invalid(f: dict) -> None:
    _assert(not f["ok"], "矛盾 /state 必须 fail-closed")
    _assert(err(f).get("code") == "TX_UNAVAILABLE", str(err(f)))


def green_native_schema_major(f: dict) -> None:
    _assert(not f["ok"], "未知 MAJOR /state 必须拒绝")
    _assert(err(f).get("code") == "TX_SCHEMA_UNSUPPORTED", str(err(f)))


def red_native_schema_major(f: dict) -> None:
    _assert(f["ok"], "反事实：未知 MAJOR /state 被接受")


def green_state_errors(f: dict) -> None:
    _assert(err(f["state_404"]).get("code") == "TX_NOT_FOUND", str(err(f["state_404"])))
    _assert(err(f["state_500"]).get("code") == "TX_UNAVAILABLE", str(err(f["state_500"])))


def red_compat_idle(f: dict) -> None:
    _assert(val(f)["terminal_confirmed"] is True, "反事实：idle 不得被当作 terminal")


def green_compat_idle(f: dict) -> None:
    _assert(f["ok"], f"unexpected error: {err(f)}")
    view = val(f)
    _assert(view["state"] == "idle" and view["active"] is False, str(view["state"]))
    _assert(view["terminal"]["status"] == "none", view["terminal"]["status"])
    _assert(view["terminal_confirmed"] is False, "idle 必须 terminal_confirmed=false")
    _assert(not validate_contract.validate_payload("state", view), "compat idle 契约不通过")


def red_compat_terminal(f: dict) -> None:
    _assert(val(f)["terminal_confirmed"] is False, "反事实：compat terminal 不得漏掉确认")


def green_compat_terminal(f: dict) -> None:
    _assert(f["ok"], f"unexpected error: {err(f)}")
    view = val(f)
    _assert(view["state"] == "terminal" and view["terminal_confirmed"] is True, str(view["state"]))
    terminal = view["terminal"]
    _assert(terminal["status"] == "confirmed" and terminal["integrity"] == "verified", str(terminal))
    _assert([terminal["accepted_at"], terminal["terminal_at"], terminal["confirmed_at"]] == [T0, T1, T3],
            "四时间投影错误")
    _assert(not validate_contract.validate_payload("state", view), "compat terminal 契约不通过")


def red_compat_raw(f: dict) -> None:
    _assert(f["ok"], "反事实：缺 V2 字段的终止事件不得被投影为 confirmed")


def green_compat_raw(f: dict) -> None:
    _assert(not f["ok"], "缺字段必须 fail-closed")
    _assert(err(f).get("code") == "TX_UNAVAILABLE", str(err(f)))


def red_terminal_unavailable(f: dict) -> None:
    _assert(f["ok"], "反事实：unavailable 时 fetch_terminal 返回 None（fail-open）")


def green_terminal_state(f: dict) -> None:
    _assert(f["terminal_none"]["ok"] and val(f["terminal_none"]) is None, "idle 无终止应返回 None")
    _assert(f["terminal_pending"]["ok"], str(err(f["terminal_pending"])))
    _assert(val(f["terminal_pending"])["status"] == "pending", val(f["terminal_pending"]))
    _assert(f["terminal_confirmed"]["ok"], str(err(f["terminal_confirmed"])))
    confirmed = val(f["terminal_confirmed"])
    _assert(confirmed["status"] == "confirmed", confirmed["status"])
    _assert(not validate_contract.validate_payload("view", confirmed), "TerminalView 契约不通过")
    _assert(err(f["terminal_unavailable"]).get("code") == "TX_UNAVAILABLE",
            str(err(f["terminal_unavailable"])))
    _assert(err(f["terminal_stopping_none"]).get("code") == "TX_UNAVAILABLE",
            str(err(f["terminal_stopping_none"])))


def red_terminal_stopping_none(f: dict) -> None:
    _assert(f["ok"], "反事实：stopping 无 pending 仍 fail-open 返回 None")


def red_replay_after(f: dict) -> None:
    _assert(len(val(f)) == 2, "反事实：after_seq 排他应只返回 1 条（旧形态返回 2 条）")


def green_replay_after(f: dict) -> None:
    _assert(f["ok"], f"unexpected error: {err(f)}")
    events = val(f)
    _assert(len(events) == 1 and events[0]["seq"] == 2, f"events={events}")
    _assert(not validate_contract.validate_payload("event", events[0]), "终止事件契约不通过")
    _assert(f["calls"][0]["query"]["after_seq"] == "1", "after_seq 未透传")


def green_replay_all(f: dict) -> None:
    _assert(f["ok"], f"unexpected error: {err(f)}")
    events = val(f)
    _assert(len(events) == 1 and events[0]["seq"] == 0, f"events={events}")
    _assert(f["calls"][0]["query"]["after_seq"] == "-1", "缺省重放未从流首（-1）开始")


def red_replay_after_terminal(f: dict) -> None:
    _assert(len(val(f)) == 1, "反事实：after_seq 必须严格大于（seq=0 的 terminal 不得返回）")


def green_replay_after_terminal(f: dict) -> None:
    _assert(f["ok"], f"unexpected error: {err(f)}")
    _assert(val(f) == [], f"应返回空列表，实际 {val(f)}")


def red_replay_gap(f: dict) -> None:
    _assert(f["ok"], "反事实：replay 有洞不得放行")


def green_replay_gap(f: dict) -> None:
    _assert(not f["ok"], "gap 必须显式失败")
    _assert(err(f).get("code") == "TX_REPLAY_GAP", str(err(f)))


def red_replay_null(f: dict) -> None:
    event = val(f)[0]
    _assert("causation_id" not in event and "correlation_id" not in event,
            "反事实：E-9 键必须存在")


def green_replay_null(f: dict) -> None:
    _assert(f["ok"], f"unexpected error: {err(f)}")
    event = val(f)[0]
    _assert("causation_id" in event and event["causation_id"] is None, str(event))
    _assert("correlation_id" in event and event["correlation_id"] is None, str(event))
    _assert(not validate_contract.validate_payload("event", event), "null 因果契约不通过")


def red_replay_empty_causation(f: dict) -> None:
    _assert(f["ok"], "反事实：空串 causation 不得被接受")


def green_replay_empty_causation(f: dict) -> None:
    _assert(not f["ok"], "空串 causation 必须拒绝")
    _assert(err(f).get("code") == "TX_UNAVAILABLE", str(err(f)))


def green_replay_missing(f: dict) -> None:
    _assert(not f["ok"], "缺字段必须失败")
    _assert(err(f).get("code") == "TX_UNAVAILABLE", str(err(f)))


def red_replay_schema_major(f: dict) -> None:
    _assert(f["ok"], "反事实：未知 MAJOR 终止事件被接受")


def green_replay_schema_major(f: dict) -> None:
    _assert(not f["ok"], "未知 MAJOR 终止事件必须拒绝")
    _assert(err(f).get("code") == "TX_SCHEMA_UNSUPPORTED", str(err(f)))


def green_replay_short_txn(f: dict) -> None:
    _assert(not f["ok"], "短 transaction_id 必须拒绝")
    _assert(err(f).get("code") == "TX_UNAVAILABLE", str(err(f)))


def red_replay_short_txn(f: dict) -> None:
    _assert(f["ok"], "反事实：短 transaction_id 被接受")


def red_replay_truncated(f: dict) -> None:
    value = val(f)
    _assert(isinstance(value, list) and len(value) == 2, "反事实：截断不得静默返回前缀")


def green_replay_truncated(f: dict) -> None:
    _assert(not f["ok"], "截断必须显式失败")
    _assert(err(f).get("code") == "TX_UNAVAILABLE", str(err(f)))


def green_replay_transport(f: dict) -> None:
    _assert(err(f["replay_timeout"]).get("type") == "KernelTimeoutError",
            str(err(f["replay_timeout"])))
    _assert(err(f["replay_500"]).get("code") == "TX_UNAVAILABLE", str(err(f["replay_500"])))
    _assert(f["replay_empty"]["ok"] and val(f["replay_empty"]) == [], "确认空不应报错")


def red_instrument(f: dict) -> None:
    _assert(f["calls"] == [], "反事实：fake 核未收到任何请求")


def green_instrument(f: dict) -> None:
    seen = {(call["method"], call["path"]) for call in f["calls"]}
    _assert(("POST", f"/session/{SID}/terminate") in seen, f"interrupt 未命中: {seen}")
    _assert(("GET", f"/session/{SID}/state") in seen, f"state 未命中: {seen}")
    _assert(("GET", "/api/event") in seen, f"event 未命中: {seen}")
    _assert(len(f["calls"]) == 3, f"器械自检请求数={len(f['calls'])}")


def red_pycache(f: dict) -> None:
    _assert(not f["ok"], "反事实：测试导入改写了 public pycache（S7 红线）")


def green_pycache(f: dict) -> None:
    _assert(f["ok"], f"public pycache 被改写: before={f['before']} after={f['after_collect']}")


RED = {
    "accept": red_accept,
    "accept_no_txn": red_accept_no_txn,
    "idle_noop": red_idle_noop,
    "non_node": red_non_node,
    "expected_passthrough": red_expected_passthrough,
    "invalid": red_invalid,
    "schema_major_request": red_schema_major_request,
    "deadline": red_deadline,
    "duplicate": red_duplicate,
    "replay_states": red_replay_states,
    "route_missing": red_route_missing,
    "errors": red_errors,
    "conflict": red_conflict,
    "native_states": red_native_states,
    "native_invalid": red_native_invalid,
    "native_schema_major": red_native_schema_major,
    "compat_idle": red_compat_idle,
    "compat_terminal": red_compat_terminal,
    "compat_raw": red_compat_raw,
    "terminal_unavailable": red_terminal_unavailable,
    "terminal_stopping_none": red_terminal_stopping_none,
    "replay_after": red_replay_after,
    "replay_after_terminal": red_replay_after_terminal,
    "replay_gap": red_replay_gap,
    "replay_null": red_replay_null,
    "replay_empty_causation": red_replay_empty_causation,
    "replay_schema_major": red_replay_schema_major,
    "replay_short_txn": red_replay_short_txn,
    "replay_truncated": red_replay_truncated,
    "instrument": red_instrument,
    "pycache": red_pycache,
}

GREEN = {
    "accept": green_accept,
    "accept_no_txn": green_accept_no_txn,
    "idle_noop": green_idle_noop,
    "non_node": green_non_node,
    "expected_passthrough": green_expected_passthrough,
    "invalid": green_invalid,
    "schema_major_request": green_schema_major_request,
    "deadline": green_deadline,
    "duplicate": green_duplicate,
    "replay_states": green_replay_states,
    "route_missing": green_route_missing,
    "errors": green_errors,
    "conflict": green_conflict,
    "native_states": green_native_states,
    "native_invalid": green_native_invalid,
    "native_schema_major": green_native_schema_major,
    "state_errors": green_state_errors,
    "compat_idle": green_compat_idle,
    "compat_terminal": green_compat_terminal,
    "compat_raw": green_compat_raw,
    "terminal": green_terminal_state,
    "replay_after": green_replay_after,
    "replay_all": green_replay_all,
    "replay_after_terminal": green_replay_after_terminal,
    "replay_gap": green_replay_gap,
    "replay_null": green_replay_null,
    "replay_empty_causation": green_replay_empty_causation,
    "replay_missing": green_replay_missing,
    "replay_schema_major": green_replay_schema_major,
    "replay_short_txn": green_replay_short_txn,
    "replay_truncated": green_replay_truncated,
    "replay_transport": green_replay_transport,
    "instrument": green_instrument,
    "pycache": green_pycache,
}


def _facts_for(name: str, facts: dict) -> dict:
    if name == "native_states":
        return facts["native_states"]
    if name == "native_schema_major":
        return facts["native_schema_major"]
    if name == "state_errors":
        return {"state_404": facts["state_404"], "state_500": facts["state_500"]}
    if name == "conflict":
        return {
            "conflict_409": _with_ref(facts["conflict_409"]),
            "conflict_noop": _with_ref(facts["conflict_noop"]),
        }
    if name == "terminal":
        return {
            "terminal_none": facts["terminal_none"],
            "terminal_pending": facts["terminal_pending"],
            "terminal_confirmed": facts["terminal_confirmed"],
            "terminal_unavailable": facts["terminal_unavailable"],
            "terminal_stopping_none": facts["terminal_stopping_none"],
        }
    if name == "terminal_unavailable":
        return facts["terminal_unavailable"]
    if name == "terminal_stopping_none":
        return facts["terminal_stopping_none"]
    if name == "compat_raw":
        return facts["compat_terminal_raw"]
    if name == "replay_null":
        return facts["replay_null_causation"]
    if name == "replay_missing":
        return facts["replay_missing_fields"]
    if name == "replay_schema_major":
        return facts["replay_schema_major"]
    if name == "replay_short_txn":
        return facts["replay_short_txn"]
    if name == "replay_transport":
        return {
            "replay_timeout": facts["replay_timeout"],
            "replay_500": facts["replay_500"],
            "replay_empty": facts["replay_empty"],
        }
    if name == "pycache":
        return facts["pycache"]
    return facts[name]


def _with_ref(outcome: dict) -> dict:
    result = dict(outcome)
    error = outcome.get("error") or {}
    result["terminal_ref"] = error.get("terminal_ref")
    return result


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    old_env = os.environ.get("EUREKA_KERNEL_BACKEND")
    os.environ["EUREKA_KERNEL_BACKEND"] = "opencode"
    os.environ.setdefault("EUREKA_KERNEL_BASE_URL", "http://kernel.test")
    start = time.monotonic()
    deadline = start + TOTAL_BUDGET_S
    heartbeat("start")
    try:
        facts = collect(deadline)
        heartbeat("collected", {"scenarios": len(facts)})
    finally:
        if old_env is None:
            os.environ.pop("EUREKA_KERNEL_BACKEND", None)
        else:
            os.environ["EUREKA_KERNEL_BACKEND"] = old_env

    rows: list[dict] = []
    red_hits = 0
    for name, fn in RED.items():
        if time.monotonic() > deadline:
            rows.append({"id": f"R-{name}", "phase": "RED", "passed": False,
                         "note": "total_budget_exceeded"})
            continue
        fact = _facts_for(name, facts)
        try:
            fn(fact)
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
    heartbeat("red_done", {"hit": red_hits, "total": len(RED)})

    green_pass = 0
    for name, fn in GREEN.items():
        if time.monotonic() > deadline:
            rows.append({"id": f"G-{name}", "phase": "GREEN", "passed": False,
                         "note": "total_budget_exceeded"})
            continue
        fact = _facts_for(name, facts)
        try:
            fn(fact)
        except BaseException as exc:  # noqa: BLE001
            rows.append({"id": f"G-{name}", "phase": "GREEN", "passed": False,
                         "note": f"{type(exc).__name__}: {exc}\n{traceback.format_exc()[-800:]}"})
        else:
            rows.append({"id": f"G-{name}", "phase": "GREEN", "passed": True})
            green_pass += 1
    heartbeat("green_done", {"pass": green_pass, "total": len(GREEN)})

    assertions = {
        "schema_version": "1.0.0",
        "case": "TX-3 adapter contract + red-first (review-fix batch)",
        "scenarios": sorted(facts),
        "instrument_self_check": {
            "fake_kernel_calls": {
                name: len(facts[name].get("calls", []))
                for name in sorted(facts)
                if isinstance(facts[name], dict)
            },
            "pycache": {
                "before_count": len(_PYCACHE_BEFORE),
                "after_import_count": len(_PYCACHE_AFTER_IMPORT),
                "after_collect_count": len(facts["pycache"]["after_collect"]),
                "unchanged": facts["pycache"]["ok"],
                "fact": "public/schema/terminal/__pycache__ 已存在（历史事实）；本测试入口禁用字节码写入，不再新增/改写。",
            },
        },
        "assertions": rows,
        "counts": {
            "red_hit": red_hits,
            "red_total": len(RED),
            "green_pass": green_pass,
            "green_total": len(GREEN),
        },
        "wall_actual_s": round(time.monotonic() - start, 3),
    }
    (out / "assertions.json").write_text(
        json.dumps(assertions, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    red_green = {
        "red": {"expected": "AssertionError on all", "hit": red_hits,
                "total": len(RED), "passed": red_hits == len(RED)},
        "green": {"expected": "pass on all", "passed_count": green_pass,
                  "total": len(GREEN), "passed": green_pass == len(GREEN)},
        "non_tautological": red_hits == len(RED) and green_pass == len(GREEN),
        "verdict": "PASS" if (red_hits == len(RED) and green_pass == len(GREEN)) else "FAIL",
    }
    (out / "red_green.json").write_text(
        json.dumps(red_green, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    fixture = {
        "inputs": {
            "u0_kernel_adapter.py": "sha256:"
            + hashlib.sha256(
                (MODULES / "模块0_核适配层" / "u0_kernel_adapter.py").read_bytes()
            ).hexdigest(),
            "test_u0_terminal_adapter.py": "sha256:"
            + hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        },
        "env": {"python": sys.version.split()[0], "fake": "httpx.MockTransport"},
        "note": (
            "纯本地：fake 核 HTTP（无真实核 / dev / 桥）；public schema 只读用于契约校验。"
            " pre-fix adapter 快照不可得（无 git 基线），不伪造；当前 sha256 见 inputs。"
        ),
    }
    (out / "fixture.json").write_text(
        json.dumps(fixture, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    ok = red_hits == len(RED) and green_pass == len(GREEN)
    print(json.dumps({"verdict": red_green["verdict"], "red": f"{red_hits}/{len(RED)}",
                      "green": f"{green_pass}/{len(GREEN)}"}, ensure_ascii=False))
    heartbeat("done", {"ok": ok})
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
