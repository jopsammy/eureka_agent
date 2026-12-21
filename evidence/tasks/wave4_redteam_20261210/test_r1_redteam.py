# -*- coding: utf-8 -*-
"""wave-4B red-team · R1 终态 error_code 契约（独立对抗用例，红先证/可证伪）。

被测真相源：
  modules/模块i_EurekaProkaryon/event/store.py
    - _assert_terminal_error_code_contract(reason, error_code)  （唯一强制点，append/terminal 共用）
    - EventStore.append()  type==session.terminal 分支前置校验
    - EventStore.terminal()
    - _terminal_cause()    failed 缺码 fail-closed（不再 run_failed 兜底）

本文件是 wave-4B 的**独立红队集**（不改产品码、只追加），与 wave-1 的
session/test_failed_terminal_error_code.py 不重复：
  - 直写 append 四向（failed+null / 非法码 / completed+码 / 合法 TX_*+model_*）；
  - 红先证的「移除强制」等价变体（mock 掉强制点 + 恢复 run_failed 兜底）证明断言能红；
  - _terminal_cause 的变异体对照证明其 fail-closed 非恒真。

运行（工程根）：
  python -m pytest test_reports/wave4_redteam_20261210/test_r1_redteam.py -q
"""
from __future__ import annotations

import os
import shutil
import sqlite3
import sys
import tempfile
import time
import uuid
from unittest import mock

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
_MODULES = os.path.join(_REPO, "modules")
if _MODULES not in sys.path:
    sys.path.insert(0, _MODULES)

from 模块i_EurekaProkaryon.event import store as store_module  # noqa: E402
from 模块i_EurekaProkaryon.event.store import (  # noqa: E402
    EventStore,
    EventStoreError,
    _terminal_cause,
)


# ---------------------------------------------------------------------------
# 夹具
# ---------------------------------------------------------------------------
@pytest.fixture()
def store():
    root = tempfile.mkdtemp(prefix="w4b_r1_")
    s = EventStore(os.path.join(root, "prokaryon.db"))
    try:
        yield s
    finally:
        s.close()
        shutil.rmtree(root, ignore_errors=True)


def _grant_lease(s: EventStore, session_id: str, token: int = 1) -> None:
    conn = sqlite3.connect(s.db_path, timeout=5)
    try:
        now = int(time.time() * 1000)
        conn.execute(
            "INSERT INTO aep_lease (session_id, executor_id, shard_id, fencing_token, state,"
            " acquired_at_ms, expires_at_ms, updated_at_ms) VALUES (?,?,?,?,?,?,?,?)"
            " ON CONFLICT(session_id) DO UPDATE SET"
            "   fencing_token = excluded.fencing_token,"
            "   state = excluded.state,"
            "   updated_at_ms = excluded.updated_at_ms",
            (session_id, "exec-w4b", "shard-1", token, "active", now, now + 30000, now),
        )
        conn.commit()
    finally:
        conn.close()


def _fresh_agg(s: EventStore) -> str:
    agg = "ses_" + uuid.uuid4().hex[:20]
    _grant_lease(s, agg, 1)
    s.append({"event_id": "evt_" + uuid.uuid4().hex[:20], "aggregate_id": agg,
              "seq": None, "type": "session.created", "data": {"session_id": agg},
              "durable": True, "fencing_token": 1, "appended_at_ms": None})
    return agg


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


# ---------------------------------------------------------------------------
# GREEN：现实现对四类绕过/合法码的行为
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("error_code", [None, "", "   "])
def test_append_failed_blank_or_null_code_rejected(store, error_code):
    """攻击①：直写 append failed + 空/None code → 必拒（EUREKA_BAD_REQUEST）。"""
    agg = _fresh_agg(store)
    with pytest.raises(EventStoreError) as exc:
        store.append(_terminal_env(agg, reason="failed", error_code=error_code))
    assert exc.value.code == "EUREKA_BAD_REQUEST"
    assert store.terminal_event(agg) is None, "不得落空码 failed 终态"


def test_append_failed_noncontract_pattern_rejected(store):
    """攻击②：非法码 TOOL_ROUND_LIMIT（非 TX_*/model_*）→ 必拒。"""
    agg = _fresh_agg(store)
    with pytest.raises(EventStoreError) as exc:
        store.append(_terminal_env(agg, reason="failed", error_code="TOOL_ROUND_LIMIT"))
    assert exc.value.code == "EUREKA_BAD_REQUEST"
    assert store.terminal_event(agg) is None


def test_append_completed_with_code_rejected(store):
    """攻击③：reason=completed 却带 error_code → 双向钉死，必拒。"""
    agg = _fresh_agg(store)
    with pytest.raises(EventStoreError) as exc:
        store.append(_terminal_env(agg, reason="completed", error_code="TX_UNAVAILABLE"))
    assert exc.value.code == "EUREKA_BAD_REQUEST"
    assert store.terminal_event(agg) is None


@pytest.mark.parametrize("code", ["model_http_500", "model_timeout", "TX_UNAVAILABLE",
                                  "TX_STOP_TIMEOUT", "TX_COMMIT_FAILED"])
def test_append_failed_legal_codes_accepted(store, code):
    """合法码（model_* 命名空间 + TX_* 目录）→ 放行，cause 取真实码（非 run_failed）。"""
    agg = _fresh_agg(store)
    stored = store.append(_terminal_env(agg, reason="failed", error_code=code))
    assert stored["data"]["error_code"] == code
    assert stored["data"]["cause"] == code


def test_terminal_failed_blank_rejected(store):
    """便捷入口 terminal() 同样 fail-closed。"""
    agg = _fresh_agg(store)
    with pytest.raises(EventStoreError) as exc:
        store.terminal(agg, reason="failed", fencing_token=1)
    assert exc.value.code == "EUREKA_BAD_REQUEST"
    assert store.terminal_event(agg) is None


def test_terminal_cause_failed_no_code_raises():
    """_terminal_cause failed 缺码 → ValueError（不再 run_failed 兜底）。"""
    with pytest.raises(ValueError):
        _terminal_cause("failed", None, None)


# ---------------------------------------------------------------------------
# 红先证：「移除强制」等价变体 —— 证明上述断言非恒真
# ---------------------------------------------------------------------------
def test_red_first_removed_enforcement_equivalent(store):
    """移除强制（no-op 强制点）+ 恢复 run_failed 兜底 = 修复前等价变体。

    在该变体下，failed+null 直写**被放行** → 证明现实现的 pytest.raises 断言能红；
    这不是同义反复，而是对「强制点确实在起作用」的消融实证（手法7 变因对照）。
    """
    agg = _fresh_agg(store)
    no_guard = lambda reason, error_code: None  # noqa: E731  （移除强制）
    run_failed = lambda reason, interrupt_id, error_code: "run_failed"  # noqa: E731  （旧兜底）
    with mock.patch.object(store_module, "_assert_terminal_error_code_contract", no_guard), \
            mock.patch.object(store_module, "_terminal_cause", run_failed):
        stored = store.append(_terminal_env(agg, reason="failed", error_code=None))
    # 反事实：缺少强制时，空码 failed 竟被落库（cause=run_failed）——断言本应捕获这一状态。
    assert stored["data"]["error_code"] is None
    assert stored["data"]["cause"] == "run_failed"
    # 对照：该落库正是现实现（带强制）会以 EventStoreError 拒绝的同一载荷。
    agg2 = _fresh_agg(store)
    with pytest.raises(EventStoreError):
        store.append(_terminal_env(agg2, reason="failed", error_code=None))


def test_red_first_terminal_cause_mutant():
    """_terminal_cause 变异体：lenient 版对 failed+None 返回 run_failed（不抛），
    现实现抛 ValueError —— 直接证明现断言可被证伪而非恒真。"""
    lenient = lambda reason, iid, code: "run_failed"  # noqa: E731
    assert lenient("failed", None, None) == "run_failed"   # 变异体：能返回
    with pytest.raises(ValueError):
        _terminal_cause("failed", None, None)              # 现实现：能红（缺码必抛）
