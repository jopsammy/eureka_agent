# -*- coding: utf-8 -*-
"""模块17 · canonical StateEnvelope 契约测试（schema 1.0.0 双向 + 四轴/三态/null 派生）。"""

from __future__ import annotations

import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import state_envelope as se  # noqa: E402
import m17_test_helpers as th  # noqa: E402


def test_build_envelope_schema_valid_and_fields() -> None:
    env = se.build_envelope(th.make_frame(), state_rev=2)
    assert env["session_id"] == "ses_x"
    assert env["state_rev"] == 2
    assert env["generation"] == 5
    assert env["lifecycle"] == "running"
    assert env["liveness"] == "active"
    assert env["suspend_kind"] is None
    assert env["terminal_resumable"] is None
    assert env["isolation"] == "attached"
    assert env["observer"]["source"] == "kernel.session.frame"
    assert env["progress"]["epoch"] == 3
    assert env["last_action"]["generation"] == 5
    assert env["terminal"] is None, "信封不得合成 terminal"
    assert env["detail_ref"] == "/session/ses_x/state"
    assert env["transport_health"]["state"] == env["transport"]
    th.validate_envelope(env)


def test_schema_rejects_invalid_canonical_combinations() -> None:
    base = se.build_envelope(th.make_frame())
    th.validate_envelope(base)

    # running + liveness=null
    bad = dict(base, lifecycle="running", liveness=None, suspend_kind=None)
    th.validate_invalid_envelope(bad)

    # liveness=active + suspend_kind=task（非 suspended 必须 null）
    bad2 = dict(base, lifecycle="running", liveness="active", suspend_kind="task")
    th.validate_invalid_envelope(bad2)

    # completed + terminal_resumable=true（仅 interrupted 可三态）
    bad3 = dict(base, lifecycle="completed", liveness=None, suspend_kind=None,
                terminal_resumable=True)
    th.validate_invalid_envelope(bad3)

    # 旧 shadow 枚举 dead / alive 不得通过
    bad4 = dict(base, liveness="dead")
    th.validate_invalid_envelope(bad4)
    bad5 = dict(base, lifecycle="closed")
    th.validate_invalid_envelope(bad5)

    # 非法 transport
    bad6 = dict(base, transport="dead")
    th.validate_invalid_envelope(bad6)

    # 缺必填 / 多字段
    bad7 = dict(base)
    bad7.pop("reason_code")
    th.validate_invalid_envelope(bad7)
    bad8 = dict(base, unexpected="x")
    th.validate_invalid_envelope(bad8)


def test_suspended_requires_suspend_kind_and_is_schema_valid() -> None:
    env = se.build_envelope(th.make_frame(
        lifecycle="running", liveness="suspended", suspend_kind="question",
        terminal_resumable=None,
    ))
    assert env["lifecycle"] == "running"
    assert env["liveness"] == "suspended"
    assert env["suspend_kind"] == "question"
    assert env["terminal_resumable"] is None
    th.validate_envelope(env)

    bad = th.make_frame(lifecycle="running", liveness="suspended",
                        suspend_kind=None)
    with pytest.raises(se.ShadowNotAvailable):
        se.build_envelope(bad)


def test_completed_normalizes_liveness_and_keeps_closed_not_dead() -> None:
    env = se.build_envelope(th.make_frame(
        state="terminal", terminal_reason="completed", lifecycle="completed",
        liveness="active", suspend_kind=None, terminal_resumable=None,
    ))
    assert env["lifecycle"] == "completed"
    assert env["liveness"] is None
    assert env["suspend_kind"] is None
    assert env["terminal_resumable"] is None
    assert env["closed_cause"] == "completed"
    assert env["liveness"] != "dead"
    th.validate_envelope(env)


def test_interrupted_terminal_resumable_tri_state_and_legacy_null() -> None:
    for raw in (True, False, None):
        env = se.build_envelope(th.make_frame(
            state="terminal", terminal_reason="interrupted",
            lifecycle="interrupted", liveness=None, terminal_resumable=raw,
        ))
        assert env["lifecycle"] == "interrupted"
        assert env["terminal_resumable"] is raw
        assert env["liveness"] is None
        assert env["closed_cause"] == "interrupted"
        th.validate_envelope(env)

    # legacy 未回填：键缺失 → null，不臆测 false
    frame = th.make_frame(
        state="terminal", terminal_reason="interrupted",
        lifecycle="interrupted", liveness=None,
    )
    frame.pop("terminal_resumable", None)
    env = se.build_envelope(frame)
    assert env["terminal_resumable"] is None
    th.validate_envelope(env)

    # 非法三态值诚实报错
    with pytest.raises(se.ShadowNotAvailable):
        se.build_envelope(th.make_frame(lifecycle="interrupted",
                                        liveness=None,
                                        terminal_resumable="yes"))


def test_missing_canonical_fields_raises_shadow_not_available() -> None:
    # 旧 shadow 三轴帧（无 canonical 顶层四轴）不得被接受
    legacy = {
        "session_id": "ses_x",
        "state": "busy",
        "axes_shadow": {
            "liveness": "alive",
            "lifecycle": "active",
            "isolation": "attached",
            "observer": {"health": "healthy", "fault_domain": "d",
                         "source": "s"},
            "coverage": {"status": "complete", "observed": [], "expected": None,
                         "reason": None},
            "progress": {"epoch": 1, "age_ms": 1, "observed_at_ms": 1},
            "last_action": {"action": "run", "actor": "kernel",
                            "reason": None, "generation": 5},
            "reason_code": None,
        },
    }
    with pytest.raises(se.ShadowNotAvailable):
        se.from_frame(legacy)

    # 旧 shadow 枚举出现在 canonical 字段上也必须拒绝
    for bad_lifecycle, bad_liveness in (("closed", "alive"),
                                        ("active", "unknown"),
                                        ("active", "dead")):
        with pytest.raises(se.ShadowNotAvailable):
            se.build_envelope(th.make_frame(lifecycle=bad_lifecycle,
                                            liveness=bad_liveness))

    # running 缺 liveness 不伪造 active
    with pytest.raises(se.ShadowNotAvailable):
        se.build_envelope(th.make_frame(lifecycle="running", liveness=None))
    # 无 lifecycle
    with pytest.raises(se.ShadowNotAvailable):
        se.build_envelope({"session_id": "ses_x", "liveness": "active"})
    # 空 session_id
    with pytest.raises(se.ShadowNotAvailable):
        se.build_envelope(th.make_frame(session_id=""))
    # 非 dict
    with pytest.raises(TypeError):
        se.build_envelope(["not-a-frame"])  # type: ignore[arg-type]


def test_legacy_shadow_is_compat_aux_only_not_canonical() -> None:
    frame = th.make_frame()
    frame["axes_shadow"] = {
        "lifecycle": "closed",
        "liveness": "dead",
        "observer": {"health": "degraded", "fault_domain": "legacy",
                     "source": "shadow"},
        "coverage": {"status": "partial", "observed": ["a"], "expected": None,
                     "reason": "legacy"},
    }
    env = se.build_envelope(frame)
    # canonical 轴来自顶层四轴；shadow 不得改写
    assert env["lifecycle"] == "running"
    assert env["liveness"] == "active"
    assert env["observer"]["source"] == "kernel.session.frame"
    th.validate_envelope(env)


def test_transport_axis_mapping_and_never_terminal() -> None:
    for state in ("normal", "reconnecting", "abnormal",
                  "disconnected_confirmed"):
        axis = se.map_transport_health({"bridge_to_kernel": state},
                                       channel_id="bridge_to_kernel")
        assert axis["state"] == state
        assert axis["channel_id"] == "bridge_to_kernel"
        assert axis["channels"] == {"bridge_to_kernel": state}

    # 非法值 / 缺失 → abnormal，绝不 disconnected_confirmed
    bad = se.map_transport_health({"sse": "totally-bogus"}, channel_id="sse")
    assert bad["state"] == "abnormal"
    assert bad["state"] != "disconnected_confirmed"
    absent = se.map_transport_health(None)
    assert absent["state"] == "abnormal"
    assert absent["reason"] == "no_transport_sample"
    missing = se.map_transport_health({"a": "normal"}, channel_id="sse")
    assert missing["state"] == "abnormal"
    assert missing["reason"] == "no_transport_sample"

    # 传输降级永不改变 lifecycle
    for state in ("reconnecting", "abnormal", "disconnected_confirmed"):
        env = se.build_envelope(
            th.make_frame(),
            transport_health_view={"bridge_to_kernel": state},
            transport_channel="bridge_to_kernel",
        )
        assert env["lifecycle"] == "running"
        assert env["liveness"] == "active"
        assert env["transport"] == state
        assert env["transport_health"]["state"] == state
        th.validate_envelope(env)


def test_from_frame_alias_builds_canonical_envelope() -> None:
    env = se.from_frame(th.make_frame(), state_rev=4)
    assert env["state_rev"] == 4
    assert env["lifecycle"] == "running"
    th.validate_envelope(env)


def test_canonical_axes_payload_matches_140_schema() -> None:
    env = se.build_envelope(th.make_frame())
    axes = se.canonical_axes(env)
    required = {
        "lifecycle", "liveness", "suspend_kind", "transport",
        "terminal_resumable", "observer", "coverage", "progress",
        "isolation", "generation", "last_action", "reason_code", "terminal",
    }
    assert required <= set(axes)
    assert set(axes) <= required | {"transport_health"}
    assert axes["lifecycle"] == env["lifecycle"]
    assert axes["transport"] == env["transport"]
    assert axes["generation"] == env["generation"]
    th.validate_axes(axes)


def test_is_stale_delta_and_legacy_projection() -> None:
    env = se.build_envelope(th.make_frame(), state_rev=4)
    delta = se.StateDelta(session_id="ses_x", state_rev=4, since_rev=3,
                          changed=["progress"], envelope=env)
    assert se.is_stale_delta(delta, current_generation=5) is False
    assert se.is_stale_delta(delta, current_generation=6) is True

    # 兼容投影：canonical 是唯一真相；closed≠dead；死亡仅死亡原因终态
    completed = se.build_envelope(th.make_frame(
        state="terminal", terminal_reason="completed", lifecycle="completed",
        liveness=None,
    ))
    legacy = se.to_legacy_shadow_projection(completed)
    assert legacy["lifecycle"] == "closed"
    assert legacy["liveness"] == "alive"
    assert legacy["liveness"] != "dead"

    dead_cause = se.build_envelope(th.make_frame(
        state="terminal", terminal_reason="process_exit",
        lifecycle="interrupted", liveness=None, terminal_resumable=None,
    ))
    legacy_dead = se.to_legacy_shadow_projection(dead_cause)
    assert legacy_dead["lifecycle"] == "closed"
    assert legacy_dead["liveness"] == "dead"
