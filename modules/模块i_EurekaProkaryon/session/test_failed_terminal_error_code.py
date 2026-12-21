#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""reason=failed 终态必须携带非空、目录内 error_code（红先证 + 回归资产）。

背景（事故 2026-12-09 23:29:04-05）：GN-004 / root 两条 `session.terminal` 为
`reason=failed, error_code=null, cause=run_failed`，`failed_shard_id=shard-1`。
`failed_shard_id` 仅由 `session/router.py::_recover` 写入 ⇒ 直接生产者 = `_recover`
（shard dead 恢复），而非 `_fail_locked`。另有 `_fail_locked`（内部失败）与
`_ensure_turn_terminal`（安全阀）也走 `_terminate_locked(reason="failed")` 未带码。

RED（修复前）：`_fail_locked` / `_terminate_locked(failed)` / `_recover` 产出
`error_code is None`；`EventStore.terminal(reason="failed")` 缺码也照落（cause 兜底 run_failed）。
GREEN（修复后）：全部为目录内非空 `TX_*`；store 对 failed 缺码 fail-closed。

本文件仅进程内：FakeEventPort + 逻辑 Pool + 直接调用内部方法；无 dev / 无真核 / 无桥 / 无 live。
"""
from __future__ import annotations

import os
import shutil
import sqlite3
import sys
import tempfile
import time
import types
import uuid

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
for _path in (_HERE, _AEP_DIR, _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from errors import ExecutionError  # noqa: E402
from execution import ExecutionService, TERMINAL_ERROR_CODES  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402
from router import RouterService, SessionMeta  # noqa: E402

from 模块i_EurekaProkaryon.event.store import (  # noqa: E402
    EventStore,
    EventStoreError,
    _terminal_cause,
)


def _make_service() -> tuple[ExecutionService, FakeEventPort, AepController]:
    port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1), manage_processes=False)
    controller = AepController(port, executor_id="exec", pool=pool)
    config = ExecConfig.from_env(env={
        "EUREKA_INSTANCE_ID": "inst-failed-code-test",
        "EUREKA_AEP_CONTROL": "1",
    })
    service = ExecutionService(port=port, pool=pool, controller=controller, config=config)
    return service, port, controller


def _new_session(service: ExecutionService) -> tuple[str, object]:
    status, body = service.create_session({"agent": "eureka",
                                           "model": {"provider": "p", "model_id": "m"}})
    assert status == 201, body
    sid = body["session_id"]
    return sid, service._sessions[sid]


def _terminal(port: FakeEventPort, sid: str) -> dict:
    rows = port.fetch_events(session_id=sid, after_seq=-1, limit=5000)
    terms = [r for r in rows if r["type"] == "session.terminal"]
    assert len(terms) == 1, [r["type"] for r in rows]
    return terms[0]


def _assert_catalog_code(code) -> None:
    assert isinstance(code, str) and code, f"failed 终态缺少 error_code: {code!r}"
    assert code in TERMINAL_ERROR_CODES, f"error_code 不在目录内: {code!r}"


# ---------------------------------------------------------------------------
# 1) _fail_locked：内部 ExecutionError（EUREKA_* 命名空间）必须映射为目录 TX_* 码
# ---------------------------------------------------------------------------
def test_fail_locked_maps_execution_error_to_catalog_code():
    service, port, _ = _make_service()
    sid, sess = _new_session(service)

    service._fail_locked(sess, ExecutionError("EUREKA_SHARD_DOWN", "injected shard down"))

    term = _terminal(port, sid)
    assert term["data"]["reason"] == "failed"
    _assert_catalog_code(term["data"]["error_code"])
    assert term["data"]["error_code"] == "TX_UNAVAILABLE"
    # 保留真实失败语义（源码可取证），不伪装 completed
    details = term["data"].get("error_details") or {}
    assert details.get("source_code") == "EUREKA_SHARD_DOWN", details


# ---------------------------------------------------------------------------
# 2) _terminate_locked(failed) 缺码 → 目录默认码（兜 _ensure_turn_terminal 等去码路径）
# ---------------------------------------------------------------------------
def test_terminate_locked_failed_without_code_defaults_to_catalog():
    service, port, _ = _make_service()
    sid, sess = _new_session(service)

    service._terminate_locked(sess, "failed")  # 无 error_code

    term = _terminal(port, sid)
    assert term["data"]["reason"] == "failed"
    _assert_catalog_code(term["data"]["error_code"])


# ---------------------------------------------------------------------------
# 3) router._recover（本次事故直接生产者）：shard dead 失败终态必须带目录码
# ---------------------------------------------------------------------------
class _DeadPool:
    """shard-1 判死、无存活分片（跳过 _recover 的重放分支，聚焦终态写）。"""

    def refresh(self):
        return ["shard-1"]

    def dead_shards(self):
        return {"shard-1"}

    def alive_shards(self):
        return []

    def mark_state(self, session_id, state):  # noqa: ANN001
        return None


class _RecoverPort(FakeEventPort):
    """router._recover 以 shard_id= 调 release；生产 GatewayEventPort 接受，测试双补容。"""

    def release(self, *, session_id, executor_id, fencing_token, shard_id=None):  # noqa: ANN001
        return super().release(session_id=session_id, executor_id=executor_id,
                               fencing_token=fencing_token)


def test_recover_writes_interrupted_resumable_without_error_code():
    """W5 分叉1=A：shard 确认 dead → _recover 写 interrupted(resumable=True)，
    不再写 failed/TX_UNAVAILABLE（非 failed 不得携带 error_code/error_details）。"""
    port = _RecoverPort()
    sid = "ses_" + uuid.uuid4().hex[:20]
    lease = port.acquire(session_id=sid, executor_id="exec-shard-1",
                         shard_id="shard-1", ttl_ms=30000)
    # 在飞事实：一条流式事件（宿主 shard-1 仍在落事件）
    port.append(_delta_env(sid, lease.fencing_token))

    meta = SessionMeta(
        session_id=sid, agent="eureka", model={"provider": "p", "model_id": "m"},
        created_at_ms=0, shard_id="shard-1", state="busy",
        fencing_token=int(lease.fencing_token),
    )
    # 以最小 shim 调用未绑定方法（_recover 仅用 self.port / self.pool / _closed_terminal）
    shim = types.SimpleNamespace(port=port, pool=_DeadPool())
    shim._closed_terminal = RouterService._closed_terminal
    RouterService._recover(shim, meta)

    term = _terminal(port, sid)
    assert term["data"]["reason"] == "interrupted"
    assert term["data"]["resumable"] is True
    assert term["data"]["failed_shard_id"] == "shard-1"
    assert term["data"].get("error_code") is None
    assert term["data"].get("error_details") is None


def _delta_env(sid: str, token: int):
    from event_port import Envelope
    return Envelope(aggregate_id=sid, type="part.text.delta",
                    data={"message_id": "msg_x", "text": "x"}, fencing_token=int(token))


# ---------------------------------------------------------------------------
# 4) event/store.py：failed 缺 error_code 必须 fail-closed（不再静默落 null）
# ---------------------------------------------------------------------------
def _grant_lease(store: EventStore, session_id: str, token: int,
                 state: str = "active") -> None:
    conn = sqlite3.connect(store.db_path, timeout=5)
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


def test_store_rejects_failed_terminal_without_error_code():
    root = tempfile.mkdtemp(prefix="f701_failed_code_")
    store = EventStore(os.path.join(root, "prokaryon.db"))
    agg = "ses_" + uuid.uuid4().hex[:20]
    try:
        _grant_lease(store, agg, 1)
        store.append({"event_id": "evt_" + uuid.uuid4().hex[:20], "aggregate_id": agg,
                      "seq": None, "type": "session.created", "data": {"session_id": agg},
                      "durable": True, "fencing_token": 1, "appended_at_ms": None})
        # 缺码 → fail-closed
        with pytest.raises(EventStoreError) as exc:
            store.terminal(agg, reason="failed", fencing_token=1)
        assert exc.value.code == "EUREKA_BAD_REQUEST", exc.value.code
        assert store.terminal_event(agg) is None, "不得落 null error_code 的 failed 终态"

        # 带目录码 → 正常落账，cause 取真实码（非 run_failed 兜底）
        stored = store.terminal(agg, reason="failed", fencing_token=1,
                                error_code="TX_UNAVAILABLE")
        assert stored["data"]["error_code"] == "TX_UNAVAILABLE"
        assert stored["data"]["cause"] == "TX_UNAVAILABLE", stored["data"].get("cause")
    finally:
        store.close()
        shutil.rmtree(root, ignore_errors=True)


# ---------------------------------------------------------------------------
# 5) R1 红先证：绕过 terminal() 直写 append(session.terminal, failed+null) 必须被拒
#    （RED 修复前：append 无 failed 校验，静默落 null error_code）
# ---------------------------------------------------------------------------
def _terminal_env(agg: str, *, reason: str, error_code, token: int = 1) -> dict:
    return {
        "event_id": "evt_" + uuid.uuid4().hex[:20],
        "aggregate_id": agg,
        "seq": None,
        "type": "session.terminal",
        "data": {
            "session_id": agg,
            "reason": reason,
            "error_code": error_code,
            "fencing_token": token,
            "interrupt_id": None,
            "final_message_id": None,
            "failed_shard_id": None,
        },
        "durable": True,
        "fencing_token": token,
        "appended_at_ms": None,
    }


def test_store_append_direct_failed_null_rejected():
    root = tempfile.mkdtemp(prefix="f701_append_guard_")
    store = EventStore(os.path.join(root, "prokaryon.db"))
    agg = "ses_" + uuid.uuid4().hex[:20]
    try:
        _grant_lease(store, agg, 1)
        store.append({"event_id": "evt_" + uuid.uuid4().hex[:20], "aggregate_id": agg,
                      "seq": None, "type": "session.created", "data": {"session_id": agg},
                      "durable": True, "fencing_token": 1, "appended_at_ms": None})
        # 直写 append 绕过 terminal() → failed+null 必须 fail-closed，不得静默落 null。
        with pytest.raises(EventStoreError) as exc:
            store.append(_terminal_env(agg, reason="failed", error_code=None))
        assert exc.value.code == "EUREKA_BAD_REQUEST", exc.value.code
        assert store.terminal_event(agg) is None, "不得落 null error_code 的 failed 终态"
    finally:
        store.close()
        shutil.rmtree(root, ignore_errors=True)


# ---------------------------------------------------------------------------
# 6) R1 红先证：terminal(failed, error_code 非法形态) 必须被拒
#    （RED 修复前：terminal 仅校验非空字符串，TOOL_ROUND_LIMIT 这类非 TX_*/model_* 会照落）
# ---------------------------------------------------------------------------
def test_store_terminal_failed_invalid_pattern_rejected():
    root = tempfile.mkdtemp(prefix="f701_terminal_pattern_")
    store = EventStore(os.path.join(root, "prokaryon.db"))
    agg = "ses_" + uuid.uuid4().hex[:20]
    try:
        _grant_lease(store, agg, 1)
        store.append({"event_id": "evt_" + uuid.uuid4().hex[:20], "aggregate_id": agg,
                      "seq": None, "type": "session.created", "data": {"session_id": agg},
                      "durable": True, "fencing_token": 1, "appended_at_ms": None})
        with pytest.raises(EventStoreError) as exc:
            store.terminal(agg, reason="failed", fencing_token=1,
                           error_code="TOOL_ROUND_LIMIT")
        assert exc.value.code == "EUREKA_BAD_REQUEST", exc.value.code
        assert store.terminal_event(agg) is None
    finally:
        store.close()
        shutil.rmtree(root, ignore_errors=True)


# ---------------------------------------------------------------------------
# 7) R1 GREEN：failed 携带 model_* 命名空间合法码 → 正常落账，cause 取真实码
# ---------------------------------------------------------------------------
def test_store_append_failed_model_namespace_accepted():
    root = tempfile.mkdtemp(prefix="f701_model_ns_")
    store = EventStore(os.path.join(root, "prokaryon.db"))
    agg = "ses_" + uuid.uuid4().hex[:20]
    try:
        _grant_lease(store, agg, 1)
        store.append({"event_id": "evt_" + uuid.uuid4().hex[:20], "aggregate_id": agg,
                      "seq": None, "type": "session.created", "data": {"session_id": agg},
                      "durable": True, "fencing_token": 1, "appended_at_ms": None})
        stored = store.append(_terminal_env(agg, reason="failed", error_code="model_http_500"))
        assert stored["data"]["error_code"] == "model_http_500"
        assert stored["data"]["cause"] == "model_http_500", stored["data"].get("cause")
    finally:
        store.close()
        shutil.rmtree(root, ignore_errors=True)


# ---------------------------------------------------------------------------
# 8) R1 红先证：_terminal_cause 对 failed 缺码不得再兜底 "run_failed"，必须 fail-closed
#    （RED 修复前：返回 "run_failed" 掩盖缺码）
# ---------------------------------------------------------------------------
def test_terminal_cause_failed_without_code_fails_closed():
    with pytest.raises(ValueError):
        _terminal_cause("failed", None, None)
    assert _terminal_cause("failed", None, "TX_UNAVAILABLE") == "TX_UNAVAILABLE"
    assert _terminal_cause("failed", None, "model_http_500") == "model_http_500"
