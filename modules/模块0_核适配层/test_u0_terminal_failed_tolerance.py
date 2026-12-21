#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""事故修复 WP1 叶 · 桥/适配器 failed 终态容错（红先证 RED/GREEN）· 回归。

被测：`modules/模块0_核适配层/u0_kernel_adapter.py`
  - `_tx_terminal_event_from_raw`（durable terminal 事件路径）
  - `_tx_validate_terminal_view` / `_tx_validate_state_view`（/state 视图校验路径）
  - `_tx_validate_state_view`（由 `fetch_session_state` 原生分支委派）

语义（修复目标）：核 `reason=failed, error_code=null` 时不得判不可读；适配器应合成
合法公开码 `TX_UNAVAILABLE`（本义=无法判定/retryable），保真 `reason=failed` 与 `cause`，
不改 public 契约（`TX_UNAVAILABLE` 已在合法集合内）。

跑法（直接 pytest，单次 ≤5min）：
  python -m pytest modules/模块0_核适配层/test_u0_terminal_failed_tolerance.py -q
"""

import os
import sys

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402

SID = "ses_failtol_0000000000000001"
T0 = "2026-12-09T00:00:00.000Z"
T1 = "2026-12-09T00:00:00.010Z"
T2 = "2026-12-09T00:00:00.020Z"
T3 = "2026-12-09T00:00:00.030Z"
DIGEST = "sha256:" + "a" * 16


def _make_terminal_event(reason: str = "failed", error_code=None, cause: str = "run_failed") -> dict:
    """最小合法 V2 `session.terminal` durable 事件（data 内携各必需字段）。"""
    return {
        "type": "session.terminal",
        "aggregate_id": SID,
        "durable": True,
        "event_id": "evt_failtol_0001",
        "seq": 5,
        "schema_version": "1.0.0",
        "fencing_token": 3,
        "data": {
            "transaction_id": "txn_failtol_0001",
            "terminal_id": "term_failtol_0001",
            "idempotency_key": "idem_failtol_0001",
            "reason": reason,
            "cause": cause,
            "error_code": error_code,
            "forced": False,
            "scope_kind": "node",
            "scope_digest": DIGEST,
            "cascade_policy": "none",
            "cascade_ordering": "independent",
            "accepted_at": T0,
            "terminal_at": T1,
            "committed_at": T2,
            "confirmed_at": T3,
            "lease_id": "lease_failtol_0001",
        },
    }


def _make_failed_terminal_view(error_code=None, reason: str = "failed", cause: str = "run_failed") -> dict:
    """基于空终端视图派生一个 status=failed 的内层 TerminalView。"""
    tv = kernel._tx_empty_terminal_view(SID)
    tv["status"] = "failed"
    tv["reason"] = reason
    tv["cause"] = cause
    tv["error_code"] = error_code
    return tv


def _make_state_view(terminal: dict) -> dict:
    """state=running 的外层 SessionStateView（内含 failed 内层终端视图）。"""
    return {
        "schema_version": "1.0.0",
        "session_id": SID,
        "state_seq": 7,
        "state": "running",
        "active": True,
        "active_executor": None,
        "last_event_seq": 7,
        "last_event_id": None,
        "terminal": terminal,
        "terminal_confirmed": False,
        "accepted_at": None,
        "confirmed_at": None,
        "fencing_token": 1,
        "lease_valid": True,
        "unavailable_reason": None,
        "source": "kernel",
        "stale": False,
        "observed_at": T0,
    }


# --------------------------------------------------------------------------- GREEN


def test_event_failed_null_code_synthesized_to_unavailable():
    ev = kernel._tx_terminal_event_from_raw(SID, _make_terminal_event("failed", None))
    assert ev["reason"] == "failed"
    assert ev["cause"] == "run_failed"
    assert ev["error_code"] == "TX_UNAVAILABLE"


def test_state_view_failed_null_code_normalized_and_valid():
    view = _make_state_view(_make_failed_terminal_view(None))
    errors = kernel._tx_validate_state_view(view)
    assert errors == [], f"校验仍有错误: {errors}"
    assert view["terminal"]["error_code"] == "TX_UNAVAILABLE"
    assert view["terminal"]["status"] == "failed"


# --------------------------------------------------------------------------- 回归


def test_event_completed_keeps_error_code_none():
    ev = kernel._tx_terminal_event_from_raw(SID, _make_terminal_event("completed", None))
    assert ev["reason"] == "completed"
    assert ev["error_code"] is None


def test_event_failed_valid_code_preserved():
    ev = kernel._tx_terminal_event_from_raw(SID, _make_terminal_event("failed", "TX_FENCED"))
    assert ev["error_code"] == "TX_FENCED"


def test_state_view_failed_valid_code_preserved():
    view = _make_state_view(_make_failed_terminal_view("TX_FENCED"))
    errors = kernel._tx_validate_state_view(view)
    assert errors == [], f"校验仍有错误: {errors}"
    assert view["terminal"]["error_code"] == "TX_FENCED"


# --------------------------------------------------------------------------- run_start_seq 读面容错


def test_resolve_run_start_seq_unknown_returns_none_without_raising():
    import 模块0_核适配层.u0_http_bridge as bridge

    sid = "ses_runseq_unknown_0001"
    bridge._bp4_run_start_seq_reset()
    bridge._kernel_run_start_seq_record(sid, None)
    bridge._bp4_run_start_seq_record(sid, None)
    assert bridge._resolve_run_start_seq(sid) is None


def test_resolve_run_start_seq_takes_monotonic_max():
    import 模块0_核适配层.u0_http_bridge as bridge

    sid = "ses_runseq_max_0001"
    bridge._bp4_run_start_seq_reset()
    bridge._kernel_run_start_seq_record(sid, 9)
    bridge._bp4_run_start_seq_record(sid, 7)
    assert bridge._resolve_run_start_seq(sid) == 9
    bridge._kernel_run_start_seq_record(sid, 4)
    assert bridge._resolve_run_start_seq(sid) == 7


# --------------------------------------------------------------------------- s0601 1.2.0：model_* 命名空间


def test_event_failed_model_code_preserved():
    # 修前 RED：model_credential_missing 不匹配旧 ^TX_..$ -> helper 合成为 TX_UNAVAILABLE。
    ev = kernel._tx_terminal_event_from_raw(
        SID, _make_terminal_event("failed", "model_credential_missing")
    )
    assert ev["reason"] == "failed"
    assert ev["error_code"] == "model_credential_missing"


def test_state_view_failed_model_code_preserved_and_valid():
    view = _make_state_view(_make_failed_terminal_view("model_credential_missing"))
    errors = kernel._tx_validate_state_view(view)
    assert errors == [], f"校验仍有错误: {errors}"
    assert view["terminal"]["error_code"] == "model_credential_missing"


def test_event_failed_illegal_model_dash_synthesized():
    ev = kernel._tx_terminal_event_from_raw(SID, _make_terminal_event("failed", "model-"))
    assert ev["error_code"] == "TX_UNAVAILABLE"


def test_event_failed_illegal_snake_synthesized():
    ev = kernel._tx_terminal_event_from_raw(SID, _make_terminal_event("failed", "foo_bar"))
    assert ev["error_code"] == "TX_UNAVAILABLE"


def test_state_view_failed_illegal_model_dash_synthesized_and_valid():
    view = _make_state_view(_make_failed_terminal_view("model-"))
    errors = kernel._tx_validate_state_view(view)
    assert errors == [], f"校验仍有错误: {errors}"
    assert view["terminal"]["error_code"] == "TX_UNAVAILABLE"


def test_event_failed_old_tx_unavailable_preserved():
    ev = kernel._tx_terminal_event_from_raw(SID, _make_terminal_event("failed", "TX_UNAVAILABLE"))
    assert ev["error_code"] == "TX_UNAVAILABLE"
