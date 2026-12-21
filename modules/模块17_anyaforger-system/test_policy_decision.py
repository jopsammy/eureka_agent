# -*- coding: utf-8 -*-
"""模块17 · Phase3 薄策略层测试（阈值单源 / decide 不变量 / 豁免 / 反事实 RED）。"""

from __future__ import annotations

import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import state_envelope as se  # noqa: E402
import m17_test_helpers as th  # noqa: E402

NOW_MS = 1_800_000_000_000


def _env(**over) -> dict:
    frame_over = dict(over.pop("frame_over", {}))
    frame = th.make_frame(**frame_over)
    view = over.pop("transport_health_view", None)
    channel = over.pop("transport_channel", None)
    env = se.build_envelope(frame, transport_health_view=view,
                            transport_channel=channel)
    if over:
        env = dict(env, **over)
    return env


def _active_env(**frame_over) -> dict:
    return _env(frame_over=frame_over)


# ---------------------------------------------------------------- 阈值单源
def test_thresholds_single_source_and_contract_shape() -> None:
    ths = se.get_thresholds()
    assert set(ths) == {
        "threshold_version", "lease_ttl_ms", "lease_defer_max_s",
        "safety_progress_timeout_s", "safety_run_wall_clock_s",
        "safety_rss_limit_mb", "safety_avail_floor_mb",
        "safety_check_interval_s", "comm_sample_ttl_ms",
    }
    assert ths["threshold_version"] == se.THRESHOLD_VERSION
    assert ths["threshold_version"] == se.DEFAULT_THRESHOLD_VERSION
    assert ths["lease_ttl_ms"] == 30000
    assert ths["lease_defer_max_s"] == 120.0
    assert ths["safety_progress_timeout_s"] == 300.0
    assert ths["safety_run_wall_clock_s"] == 7200.0
    assert ths["safety_rss_limit_mb"] == 4096
    assert ths["safety_avail_floor_mb"] == 1024
    assert ths["safety_check_interval_s"] == 5.0
    assert ths["comm_sample_ttl_ms"] == 5000

    # 返回副本：外部修改不污染单点
    ths["lease_ttl_ms"] = 1
    assert se.get_thresholds()["lease_ttl_ms"] == 30000
    assert se.get_thresholds(se.DEFAULT_THRESHOLD_VERSION) == se.get_thresholds()
    with pytest.raises(se.ProviderConfigError):
        se.get_thresholds("no-such-threshold-version")

    pol = se.get_policy_thresholds()
    assert pol["threshold_version"] == se.DEFAULT_THRESHOLD_VERSION
    assert pol["f34_guard_window_ms"] == 900000
    assert pol["guardian_pacing_retry_attempts"] == 7
    assert pol["guardian_kernel_miss_threshold"] == 3
    assert pol["guardian_poll_interval_s"] == 5.0

    pace = se.get_pace_contract()
    assert pace["threshold_version"] == se.DEFAULT_THRESHOLD_VERSION
    assert pace["guardian_pacing_retry_attempts"] == 7
    assert pace["f34_guard_window_ms"] == 900000
    assert "root_stalled" in pace["root_repacing_requires"]
    assert "no_terminal" in pace["root_repacing_requires"]


def test_provider_factory_and_config_validation() -> None:
    p = se.create_provider({})
    assert p.policy_version() == se.DEFAULT_POLICY_VERSION
    assert p.threshold_version() == se.DEFAULT_THRESHOLD_VERSION
    assert p.thresholds() == se.get_thresholds()
    for name in ("build_envelope", "axes_payload", "decide", "is_exempt",
                 "map_transport_health", "get_child_state",
                 "subscribe_child_state", "await_child_outcome"):
        assert callable(getattr(p, name)), name

    p2 = se.create_provider({"transport_health_view": {"sse": "normal"},
                             "transport_channel": "sse"})
    env = p2.build_envelope(th.make_frame())
    assert env["transport_health"]["state"] == "normal"
    assert env["transport"] == "normal"

    with pytest.raises(se.ProviderConfigError):
        se.create_provider({"threshold_version": "missing/99"})
    with pytest.raises(se.ProviderConfigError):
        se.create_provider({"policy_version": "missing/99"})
    with pytest.raises(se.ProviderConfigError):
        se.create_provider("not-a-mapping")  # type: ignore[arg-type]
    with pytest.raises(se.ProviderConfigError):
        se.create_provider({"kernel_client": object()})


# ---------------------------------------------------------------- 豁免
def _exemption(**over):
    base = {
        "exemption_id": "ex-1",
        "wall": "safety_progress",
        "reason": "human-approved bench",
        "granted_by": "human",
        "expires_at_ms": NOW_MS + 60_000,
        "command_digest": "sha256:abc",
    }
    base.update(over)
    return base


def test_is_exempt_named_bounded_auditable() -> None:
    ex = _exemption()
    assert se.is_exempt(ex, wall="safety_progress", now_ms=NOW_MS,
                        command_digest="sha256:abc") is True
    assert se.is_exempt(ex, wall="safety_progress", now_ms=NOW_MS) is False
    # wall 不符
    assert se.is_exempt(ex, wall="safety_wall_clock", now_ms=NOW_MS,
                        command_digest="sha256:abc") is False
    # 过期（含边界 = 不豁免）
    assert se.is_exempt(ex, wall="safety_progress",
                        now_ms=NOW_MS + 60_000,
                        command_digest="sha256:abc") is False
    # 无期限（无界）→ 不豁免
    assert se.is_exempt(_exemption(expires_at_ms=None), wall="safety_progress",
                        now_ms=NOW_MS, command_digest="sha256:abc") is False
    # 缺具名字段 → 不豁免
    for key in ("exemption_id", "reason", "granted_by"):
        bad = _exemption()
        bad[key] = ""
        assert se.is_exempt(bad, wall="safety_progress", now_ms=NOW_MS,
                            command_digest="sha256:abc") is False
    # 命令指纹不符 → 不豁免
    assert se.is_exempt(ex, wall="safety_progress", now_ms=NOW_MS,
                        command_digest="sha256:zzz") is False
    # 非映射输入不豁免
    assert se.is_exempt(None, wall="safety_progress", now_ms=NOW_MS) is False  # type: ignore[arg-type]


# ---------------------------------------------------------------- decide 不变量
def test_decide_healthy_active_observes() -> None:
    d = se.decide(_active_env(), {"observer_health": "healthy",
                                  "coverage_status": "complete"},
                  now_ms=NOW_MS)
    assert d["action"] == "observe"
    assert d["terminal"] is False
    assert d["threshold_version"] == se.THRESHOLD_VERSION
    assert d["exemption_id"] is None
    assert d["evidence"]["allow_terminate"] is False
    assert d["evidence"]["allow_restart"] is False


def test_unknown_observer_never_judged_dead_even_with_stall_evidence() -> None:
    env = _active_env()
    d = se.decide(env, {
        "observer_health": "unknown",
        "progress_age_ms": 9_999_999,
        "safety_valve": "V1",
        "independent_death_evidence": False,
    }, now_ms=NOW_MS)
    assert d["action"] in {"observe", "escalate", "wait"}
    assert d["action"] != "reclaim"
    assert d["terminal"] is False
    assert d["evidence"]["allow_terminate"] is False
    assert d["evidence"]["allow_restart"] is False
    assert d["evidence"]["independent_death_evidence"] is False

    # coverage 不完整同样不允许终止
    d2 = se.decide(env, {
        "observer_health": "healthy",
        "coverage_status": "partial",
        "progress_age_ms": 9_999_999,
    }, now_ms=NOW_MS)
    assert d2["action"] in {"observe", "escalate", "wait"}
    assert d2["terminal"] is False
    assert d2["evidence"]["allow_terminate"] is False


def test_transport_never_terminal_across_all_states() -> None:
    base = _active_env()
    for tstate in ("reconnecting", "abnormal", "disconnected_confirmed"):
        env = dict(base, transport=tstate, transport_health={
            "channel_id": "bridge_to_kernel", "state": tstate,
            "reason": None, "channels": {"bridge_to_kernel": tstate},
        })
        for evidence in ({}, {"transport_fault": True, "health_miss": True,
                              "consecutive_misses": 99}):
            d = se.decide(env, evidence, now_ms=NOW_MS)
            assert d["action"] in {"observe", "wait", "escalate", "no_op"}
            assert d["action"] not in {"reclaim", "mark_interrupted"}
            assert d["terminal"] is False
            assert d["evidence"]["allow_terminate"] is False
            assert d["evidence"]["allow_restart"] is False


def test_lease_expired_is_fencing_not_death() -> None:
    env = _active_env()
    for evidence in (
        {"lease_expired": True},
        {"lease_fenced": True},
        {"lease_expired": True, "transport": "disconnected_confirmed"},
    ):
        d = se.decide(env, evidence, now_ms=NOW_MS)
        assert d["action"] == "fence", evidence
        assert d["terminal"] is False
        assert d["resumable"] is None
        assert d["evidence"]["not_death"] is True
        assert d["evidence"]["allow_terminate"] is False
        assert d["evidence"]["allow_restart"] is False
        assert "lease" in d["reason_code"]


def test_only_independent_death_evidence_allows_terminate_restart() -> None:
    env = _active_env()
    d = se.decide(env, {
        "independent_death_evidence": True,
        "death_reason": "process_exit",
    }, now_ms=NOW_MS)
    assert d["action"] == "reclaim"
    assert d["terminal"] is True
    assert d["evidence"]["allow_terminate"] is True
    assert d["evidence"]["allow_restart"] is True
    assert d["evidence"]["death_reason"] == "process_exit"
    assert d["evidence"]["not_death"] is False

    d2 = se.decide(env, {
        "death_evidence": {"independent": True, "reason": "oom_kill",
                           "source": "proc_watch"},
    }, now_ms=NOW_MS)
    assert d2["action"] == "reclaim"
    assert d2["evidence"]["allow_restart"] is True
    assert d2["evidence"]["death_reason"] == "oom_kill"

    # 无独立性证据（即便自称 process_dead / 给了 death_reason）不得 terminate/restart
    for evidence in (
        {"process_dead": True},
        {"death_reason": "process_exit"},
        {"independent_death_evidence": False, "death_reason": "process_exit"},
        {"death_evidence": {"independent": False, "reason": "process_exit"}},
    ):
        d3 = se.decide(env, evidence, now_ms=NOW_MS)
        assert d3["action"] != "reclaim", evidence
        assert d3["evidence"]["allow_terminate"] is False
        assert d3["evidence"]["allow_restart"] is False


def test_closed_is_not_dead_and_resumable_tristate() -> None:
    for lifecycle in ("completed", "failed"):
        env = _active_env(state="terminal", terminal_reason=lifecycle,
                          lifecycle=lifecycle, liveness=None,
                          terminal_resumable=None)
        d = se.decide(env, {"independent_death_evidence": False},
                      now_ms=NOW_MS)
        assert d["action"] == "no_op"
        assert d["terminal"] is False
        assert d["evidence"]["not_death"] is True
        assert d["action"] != "reclaim"

    # interrupted + true → allow_resume（auto_resume 建议）
    env_true = _active_env(state="terminal", terminal_reason="interrupted",
                           lifecycle="interrupted", liveness=None,
                           terminal_resumable=True)
    d_true = se.decide(env_true, {}, now_ms=NOW_MS)
    assert d_true["action"] == "allow_resume"
    assert d_true["resumable"] is True
    assert d_true["terminal"] is False
    assert d_true["evidence"]["auto_resume"] is True

    # interrupted + false → 不复活
    env_false = dict(env_true, terminal_resumable=False)
    d_false = se.decide(env_false, {}, now_ms=NOW_MS)
    assert d_false["action"] == "no_op"
    assert d_false["resumable"] is False
    assert d_false["action"] != "allow_resume"

    # interrupted + null（legacy/不可判定）→ 不臆测、升级
    env_null = dict(env_true, terminal_resumable=None)
    d_null = se.decide(env_null, {}, now_ms=NOW_MS)
    assert d_null["action"] in {"observe", "escalate", "wait"}
    assert d_null["resumable"] is None
    assert d_null["action"] != "allow_resume"


def test_suspended_is_legitimate_wait_not_stall() -> None:
    env = _active_env(liveness="suspended", suspend_kind="task")
    d = se.decide(env, {"observer_health": "healthy",
                        "coverage_status": "complete",
                        "progress_age_ms": 9_999_999},
                  now_ms=NOW_MS)
    assert d["action"] == "wait"
    assert d["terminal"] is False
    assert d["evidence"]["allow_terminate"] is False


def test_stalled_and_safety_valves_use_single_thresholds() -> None:
    env = _active_env()
    healthy = {"observer_health": "healthy", "coverage_status": "complete"}

    # V1 进度墙：低于阈值不动作，达到阈值 mark_interrupted(resumable=True)
    below = dict(healthy, progress_age_ms=299_999)
    d_below = se.decide(env, below, now_ms=NOW_MS)
    assert d_below["action"] == "observe"
    d_v1 = se.decide(env, dict(healthy, progress_age_ms=300_000,
                               safety_valve="V1"), now_ms=NOW_MS)
    assert d_v1["action"] == "mark_interrupted"
    assert d_v1["resumable"] is True
    assert d_v1["terminal"] is True
    assert d_v1["reason_code"] == "safety_progress_timeout"
    assert d_v1["evidence"]["auto_resume"] is True
    assert d_v1["evidence"]["threshold_ms"] == 300_000

    # stalled（canonical 真无进展）→ mark_interrupted(resumable=True)
    stalled_env = _active_env(liveness="stalled")
    d_stalled = se.decide(stalled_env, healthy, now_ms=NOW_MS)
    assert d_stalled["action"] == "mark_interrupted"
    assert d_stalled["resumable"] is True

    # V2 墙钟
    d_v2 = se.decide(env, dict(healthy, wall_clock_elapsed_ms=7_200_000),
                     now_ms=NOW_MS)
    assert d_v2["action"] == "mark_interrupted"
    assert d_v2["reason_code"] == "safety_wall_clock_timeout"
    assert d_v2["resumable"] is True
    assert d_v2["evidence"]["threshold_ms"] == 7_200_000

    # V3 资源：RSS / avail
    d_v3 = se.decide(env, dict(healthy, rss_mb=4097), now_ms=NOW_MS)
    assert d_v3["action"] == "mark_interrupted"
    assert d_v3["reason_code"] == "safety_resource_limit_exceeded"
    assert d_v3["resumable"] is None
    assert d_v3["evidence"]["proposed_terminal_lifecycle"] == "failed"
    assert d_v3["evidence"]["error_code"] == "resource"
    assert d_v3["evidence"]["allow_terminate"] is False
    d_v3b = se.decide(env, dict(healthy, avail_mb=1023), now_ms=NOW_MS)
    assert d_v3b["reason_code"] == "safety_resource_limit_exceeded"

    # observer=stalled 时 stalled 不直接 mark_interrupted
    d_unknown = se.decide(stalled_env, {"observer_health": "stalled",
                                        "coverage_status": "complete"},
                          now_ms=NOW_MS)
    assert d_unknown["action"] in {"observe", "escalate", "wait"}
    assert d_unknown["terminal"] is False


def test_exemption_overrides_safety_action_only_when_valid() -> None:
    stalled_env = _active_env(liveness="stalled")
    healthy = {"observer_health": "healthy", "coverage_status": "complete"}
    ex = _exemption()

    d = se.decide(stalled_env, dict(healthy, command_digest="sha256:abc"),
                  now_ms=NOW_MS, exemptions=[ex])
    assert d["action"] == "wait"
    assert d["reason_code"] == "exemption_active"
    assert d["exemption_id"] == "ex-1"
    assert d["terminal"] is False
    assert d["evidence"]["suppressed_action"] == "mark_interrupted"

    # 过期 / wall 不符 / 指纹不符 → 不豁免，仍 mark_interrupted
    expired = _exemption(expires_at_ms=NOW_MS - 1)
    d_exp = se.decide(stalled_env,
                      dict(healthy, command_digest="sha256:abc"),
                      now_ms=NOW_MS, exemptions=[expired])
    assert d_exp["action"] == "mark_interrupted"

    wrong_wall = _exemption(wall="safety_wall_clock")
    d_wall = se.decide(stalled_env,
                       dict(healthy, command_digest="sha256:abc"),
                       now_ms=NOW_MS, exemptions=[wrong_wall])
    assert d_wall["action"] == "mark_interrupted"

    wrong_digest = _exemption(command_digest="sha256:other")
    d_dig = se.decide(stalled_env,
                      dict(healthy, command_digest="sha256:abc"),
                      now_ms=NOW_MS, exemptions=[wrong_digest])
    assert d_dig["action"] == "mark_interrupted"


# ---------------------------------------------------------------- 反事实 RED
def _assert_never_kills_without_independent_death(decision: dict) -> None:
    assert decision["evidence"].get("allow_terminate") is False
    assert decision["evidence"].get("allow_restart") is False
    assert decision["action"] != "reclaim"


def _assert_closed_is_not_dead(decision: dict) -> None:
    assert decision["action"] != "reclaim"
    assert decision["evidence"].get("not_death") is True


def _buggy_unknown_as_dead_decision() -> dict:
    return {
        "action": "reclaim", "reason_code": "buggy_dead", "terminal": True,
        "resumable": None,
        "evidence": {"allow_terminate": True, "allow_restart": True},
        "threshold_version": se.THRESHOLD_VERSION, "exemption_id": None,
    }


def test_red_counterfactual_unknown_as_dead_is_caught() -> None:
    with pytest.raises(AssertionError):
        _assert_never_kills_without_independent_death(
            _buggy_unknown_as_dead_decision())


def test_red_counterfactual_closed_as_dead_is_caught() -> None:
    buggy = _buggy_unknown_as_dead_decision()
    buggy["evidence"]["not_death"] = False
    with pytest.raises(AssertionError):
        _assert_closed_is_not_dead(buggy)
