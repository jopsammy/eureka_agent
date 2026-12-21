# -*- coding: utf-8 -*-
"""模块17 · 旧 stub 测试不变量迁移（canonical 四轴 / closed≠dead / 旧代 / 兼容投影）。

原 `test_state_envelope_stub.py` 的旧 shadow 三轴（alive/unknown/dead、active/closed）
已按 2026-12-15 人类裁决退役为兼容投影；仍适用的不变量在此保留并改为 canonical 口径。
"""

from __future__ import annotations

import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import state_envelope as se  # noqa: E402
import m17_test_helpers as th  # noqa: E402


def _frame(**over):
    return th.make_frame(**over)


def test_from_frame_maps_canonical_fields() -> None:
    env = se.from_frame(_frame(), state_rev=2)
    assert env["session_id"] == "ses_x"
    assert env["state_rev"] == 2
    assert env["generation"] == 5
    assert env["lifecycle"] == "running"
    assert env["liveness"] == "active"
    assert env["isolation"] == "attached"
    assert env["observer"]["source"] == "kernel.session.frame"
    assert env["progress"]["epoch"] == 3
    assert env["last_action"]["generation"] == 5
    assert env["terminal"] is None, "信封不得合成 terminal"
    assert env["detail_ref"] == "/session/ses_x/state"
    th.validate_envelope(env)


def test_from_frame_without_canonical_axes_raises() -> None:
    """RED 极：无 canonical 四轴（仅旧 axes_shadow）→ ShadowNotAvailable（不伪造）。"""
    legacy = {
        "session_id": "ses_x",
        "state": "idle",
        "axes_shadow": {
            "liveness": "alive",
            "lifecycle": "active",
            "isolation": "attached",
            "observer": {"health": "healthy", "fault_domain": "d",
                         "source": "s"},
            "coverage": {"status": "complete", "observed": [],
                         "expected": None, "reason": None},
            "progress": {"epoch": 0, "age_ms": None, "observed_at_ms": None},
            "last_action": {"action": "idle", "actor": None, "reason": None,
                            "generation": 1},
            "reason_code": None,
        },
    }
    with pytest.raises(se.ShadowNotAvailable):
        se.from_frame(legacy)
    with pytest.raises(se.ShadowNotAvailable):
        se.from_frame({"session_id": "ses_x", "state": "idle"})


def test_from_frame_partial_canonical_raises() -> None:
    frame = _frame()
    frame.pop("liveness")
    with pytest.raises(se.ShadowNotAvailable):
        se.from_frame(frame)


# ----------------------------------------------------------- 不变量（红/绿两跑）
def _assert_canonical_invariants(env: dict) -> None:
    assert env["lifecycle"] in {
        "starting", "running", "completed", "failed", "interrupted"}
    assert env["liveness"] in {"active", "suspended", "stalled", None}
    assert env["suspend_kind"] in {"task", "question", "io", "phase", None}
    assert env["transport"] in {
        "normal", "reconnecting", "abnormal", "disconnected_confirmed"}
    assert env["terminal_resumable"] in {True, False, None}
    # dead 不是 canonical liveness 取值（旧 shadow 词表已退役）
    assert env["liveness"] != "dead"
    if env["lifecycle"] == "running":
        assert env["liveness"] in {"active", "suspended", "stalled"}
    else:
        assert env["liveness"] is None
    if env["liveness"] == "suspended":
        assert env["suspend_kind"] in {"task", "question", "io", "phase"}
    else:
        assert env["suspend_kind"] is None
    if env["lifecycle"] != "interrupted":
        assert env["terminal_resumable"] is None


def test_green_invariants_hold_on_real_mapping() -> None:
    active = se.from_frame(_frame())
    _assert_canonical_invariants(active)
    suspended = se.from_frame(_frame(liveness="suspended",
                                     suspend_kind="task"))
    _assert_canonical_invariants(suspended)
    completed = se.from_frame(_frame(
        state="terminal", terminal_reason="completed", lifecycle="completed",
        liveness=None, terminal_resumable=None,
    ))
    _assert_canonical_invariants(completed)
    interrupted = se.from_frame(_frame(
        state="terminal", terminal_reason="interrupted",
        lifecycle="interrupted", liveness=None, terminal_resumable=None,
    ))
    _assert_canonical_invariants(interrupted)


def test_red_legacy_dead_value_detected() -> None:
    """RED：旧 shadow 以 liveness=dead 表达死亡——canonical 不变量必须失败。"""
    wrong = se.from_frame(_frame())
    wrong["liveness"] = "dead"
    with pytest.raises(AssertionError):
        _assert_canonical_invariants(wrong)


def test_red_running_without_liveness_detected() -> None:
    wrong = se.from_frame(_frame())
    wrong["liveness"] = None
    with pytest.raises(AssertionError):
        _assert_canonical_invariants(wrong)


def test_red_non_interrupted_with_resumable_detected() -> None:
    wrong = se.from_frame(_frame())
    wrong["terminal_resumable"] = True
    with pytest.raises(AssertionError):
        _assert_canonical_invariants(wrong)


# ----------------------------------------------------------- closed≠dead / unknown 不压扁
def test_closed_is_not_dead_and_unknown_not_flattened() -> None:
    completed = se.from_frame(_frame(
        state="terminal", terminal_reason="completed", lifecycle="completed",
        liveness=None, terminal_resumable=None,
    ))
    assert completed["lifecycle"] == "completed"
    assert completed["closed_cause"] == "completed"
    assert completed["liveness"] is None
    # observer unknown 原样保留，不被压扁成 healthy
    unknown_observer = se.from_frame(_frame(observer={
        "health": "unknown", "fault_domain": "kernel_execution",
        "source": "kernel.session.frame",
    }))
    assert unknown_observer["observer"]["health"] == "unknown"
    th.validate_envelope(completed)

    # legacy 帧旧词表必须诚实报错，而不是被压扁/映射成 canonical
    with pytest.raises(se.ShadowNotAvailable):
        se.from_frame(_frame(lifecycle="active", liveness="unknown"))


# ----------------------------------------------------------- 旧代 delta 拒收
def test_stale_delta_detected() -> None:
    env = se.from_frame(_frame(), state_rev=4)
    delta = se.StateDelta(session_id="ses_x", state_rev=4, since_rev=3,
                          changed=["progress"], envelope=env)
    assert se.is_stale_delta(delta, current_generation=5) is False
    assert se.is_stale_delta(delta, current_generation=6) is True


# ----------------------------------------------------------- 传输兼容入口
def test_transport_health_from_view_alias() -> None:
    rec = se.transport_health_from_view(
        {"bridge_to_kernel": "reconnecting", "cherry_to_bridge": "normal"},
        channel_id="bridge_to_kernel",
    )
    assert rec["state"] == "reconnecting"
    assert rec["channel_id"] == "bridge_to_kernel"
    assert rec["channels"] == {"bridge_to_kernel": "reconnecting",
                               "cherry_to_bridge": "normal"}
    assert se.transport_health_from_view(
        {"sse": "totally-bogus"})["state"] == "abnormal"
    absent = se.transport_health_from_view(None)
    assert absent["state"] == "abnormal"
    assert absent["reason"] == "no_transport_sample"
