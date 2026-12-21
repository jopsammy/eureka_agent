# -*- coding: utf-8 -*-
"""模块17 · 注入 KernelClientPort 的传输接口测试（无生产桩 / 超时 unknown / 旧代拒收）。"""

from __future__ import annotations

import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import state_envelope as se  # noqa: E402
import m17_test_helpers as th  # noqa: E402


class FakePort:
    def __init__(self, frame=None):
        self.frame = th.make_frame() if frame is None else frame
        self.raise_exc = None
        self.calls = []

    def fetch_child_frame(self, session_id):
        self.calls.append(("fetch_child_frame", session_id))
        if self.raise_exc is not None:
            raise self.raise_exc
        return self.frame

    def fetch_session_state(self, session_id):
        self.calls.append(("fetch_session_state", session_id))
        if self.raise_exc is not None:
            raise self.raise_exc
        return self.frame


class SessionStateOnlyPort:
    def __init__(self, frame):
        self.frame = frame
        self.calls = []

    def fetch_session_state(self, session_id):
        self.calls.append(("fetch_session_state", session_id))
        return self.frame


def _provider(frame=None):
    port = FakePort(frame)
    return se.create_provider({"kernel_client": port}), port


# ---------------------------------------------------------------- port 未配置
def test_port_not_configured_is_structured_error_not_not_implemented() -> None:
    p = se.create_provider({})
    for call in (
        lambda: p.get_child_state("ses_x"),
        lambda: p.subscribe_child_state("ses_x", 0),
        lambda: p.await_child_outcome("ses_x", 10),
    ):
        with pytest.raises(se.TransportUnavailable) as ei:
            call()
        exc = ei.value
        assert isinstance(exc, se.ShadowNotAvailable)
        assert type(exc).__name__ != ("NotImplemented" + "Error")
        assert exc.reason_code == "transport_port_not_configured"
        assert exc.session_id == "ses_x"

    with pytest.raises(se.TransportUnavailable) as ei:
        se.get_child_state(p, "ses_x")
    assert ei.value.reason_code == "transport_port_not_configured"

    with pytest.raises(se.ProviderConfigError):
        se.get_child_state(None, "ses_x")  # type: ignore[arg-type]


# ---------------------------------------------------------------- get / subscribe
def test_get_child_state_reads_injected_port_and_schema_valid() -> None:
    p, port = _provider()
    env = p.get_child_state("ses_x")
    assert port.calls == [("fetch_child_frame", "ses_x")]
    assert env["session_id"] == "ses_x"
    assert env["state_rev"] == 1
    assert env["generation"] == 5
    assert env["lifecycle"] == "running"
    th.validate_envelope(env)


def test_get_child_state_falls_back_to_fetch_session_state() -> None:
    port = SessionStateOnlyPort(th.make_frame())
    p = se.create_provider({"kernel_client": port})
    env = p.get_child_state("ses_x")
    assert port.calls == [("fetch_session_state", "ses_x")]
    assert env["lifecycle"] == "running"
    th.validate_envelope(env)


def test_subscribe_initial_delta_changed_and_no_fabricated_change() -> None:
    p, _port = _provider()
    env = p.get_child_state("ses_x")
    delta = p.subscribe_child_state("ses_x", 0)
    th.validate_delta(delta)
    assert delta["since_rev"] == 0
    assert delta["state_rev"] == env["state_rev"] == 1
    assert "lifecycle" in delta["changed"]
    assert "state_rev" not in delta["changed"]
    assert delta["envelope"] == env

    quiet = p.subscribe_child_state("ses_x", 1)
    th.validate_delta(quiet)
    assert quiet["changed"] == []
    assert quiet["state_rev"] == 1
    assert quiet["envelope"] == env


def test_subscribe_increments_rev_and_changed_on_state_change() -> None:
    p, port = _provider()
    env1 = p.get_child_state("ses_x")
    assert env1["state_rev"] == 1
    changed_fields = {"session_id", "liveness", "suspend_kind"}
    port.frame = th.make_frame(liveness="suspended", suspend_kind="question",
                               terminal_resumable=None)
    delta = p.subscribe_child_state("ses_x", 1)
    th.validate_delta(delta)
    assert delta["state_rev"] == 2
    assert delta["since_rev"] == 1
    assert {"liveness", "suspend_kind"} <= set(delta["changed"])
    assert "lifecycle" not in delta["changed"]
    assert delta["envelope"]["liveness"] == "suspended"
    assert delta["envelope"]["suspend_kind"] == "question"
    th.validate_envelope(delta["envelope"])

    # 大幅落后 since_rev：保守返回全部字段（不伪造“无变化”）
    behind = p.subscribe_child_state("ses_x", 0)
    assert behind["state_rev"] == 2
    assert "lifecycle" in behind["changed"]
    th.validate_delta(behind)


def test_stale_old_generation_is_rejected_and_cache_not_overwritten() -> None:
    p, port = _provider()
    env1 = p.get_child_state("ses_x")
    assert env1["generation"] == 5
    port.frame = th.make_frame(fencing_token=4, lifecycle="completed",
                               liveness=None, terminal_reason="completed")
    with pytest.raises(se.StaleGenerationError) as ei:
        p.get_child_state("ses_x")
    assert ei.value.reason_code == "stale_generation_rejected"
    assert ei.value.current_generation == 5
    assert ei.value.delta_generation == 4

    with pytest.raises(se.StaleGenerationError):
        p.subscribe_child_state("ses_x", 1)

    # 旧代响应未覆盖新一代缓存
    port.frame = th.make_frame(fencing_token=5)
    env_again = p.get_child_state("ses_x")
    assert env_again["generation"] == 5
    assert env_again["state_rev"] == 1
    assert env_again["lifecycle"] == "running"


def test_newer_generation_bumps_rev() -> None:
    p, port = _provider()
    assert p.get_child_state("ses_x")["state_rev"] == 1
    port.frame = th.make_frame(fencing_token=6)
    delta = p.subscribe_child_state("ses_x", 1)
    assert delta["state_rev"] == 2
    assert "generation" in delta["changed"]
    assert delta["envelope"]["generation"] == 6
    th.validate_delta(delta)


def test_port_failure_and_invalid_frame_are_structured_errors() -> None:
    p, port = _provider()
    port.raise_exc = RuntimeError("boom")
    with pytest.raises(se.TransportUnavailable) as ei:
        p.get_child_state("ses_x")
    exc = ei.value
    assert exc.reason_code == "transport_fetch_failed"
    assert type(exc).__name__ != ("NotImplemented" + "Error")
    assert isinstance(exc, se.ShadowNotAvailable)

    p2, port2 = _provider(frame={"session_id": "ses_x"})  # 缺 canonical 四轴
    with pytest.raises(se.TransportUnavailable) as ei2:
        p2.get_child_state("ses_x")
    assert ei2.value.reason_code == "transport_invalid_frame"
    assert isinstance(ei2.value, se.ShadowNotAvailable)

    p3, port3 = _provider(frame="not-a-mapping")
    with pytest.raises(se.TransportUnavailable) as ei3:
        p3.get_child_state("ses_x")
    assert ei3.value.reason_code == "transport_invalid_frame"


# ---------------------------------------------------------------- await
def test_await_timeout_returns_unknown_with_last_complete_envelope() -> None:
    p, _port = _provider()
    outcome = p.await_child_outcome("ses_x", 20)
    assert outcome["outcome"] == "unknown"
    assert outcome["outcome"] != "failed"
    assert outcome["reason_code"] == "await_timeout"
    assert outcome["envelope"]["session_id"] == "ses_x"
    assert outcome["envelope"]["lifecycle"] == "running"
    th.validate_child_outcome(outcome)

    zero = p.await_child_outcome("ses_x", 0)
    assert zero["outcome"] == "unknown"
    assert zero["envelope"]["lifecycle"] == "running"
    th.validate_child_outcome(zero)


def test_await_closed_is_not_dead_and_death_cause_is_dead() -> None:
    p, port = _provider()
    for lifecycle, reason in (("completed", "completed"),
                              ("failed", "failed")):
        port.frame = th.make_frame(
            state="terminal", terminal_reason=reason, lifecycle=lifecycle,
            liveness=None, terminal_resumable=None,
        )
        res = p.await_child_outcome("ses_x", 10)
        assert res["outcome"] == "closed", lifecycle
        assert res["reason_code"] == reason
        assert res["envelope"]["lifecycle"] == lifecycle
        th.validate_child_outcome(res)

    port.frame = th.make_frame(
        state="terminal", terminal_reason="process_exit",
        lifecycle="interrupted", liveness=None, terminal_resumable=None,
    )
    dead = p.await_child_outcome("ses_x", 10)
    assert dead["outcome"] == "dead"
    assert dead["reason_code"] == "process_exit"
    th.validate_child_outcome(dead)


def test_await_superseded_and_isolated_outcome() -> None:
    p, port = _provider()
    port.frame = th.make_frame(isolation="superseded")
    res = p.await_child_outcome("ses_x", 10)
    assert res["outcome"] == "superseded"
    assert res["envelope"]["isolation"] == "superseded"
    th.validate_child_outcome(res)


def test_await_keeps_cached_envelope_when_fetch_fails() -> None:
    p, port = _provider()
    cached = p.get_child_state("ses_x")
    assert cached["state_rev"] == 1
    port.raise_exc = RuntimeError("bridge down")
    res = p.await_child_outcome("ses_x", 0)
    assert res["outcome"] == "unknown"
    assert res["reason_code"] == "await_timeout"
    assert res["envelope"] == cached
    th.validate_child_outcome(res)


def test_await_fetch_failure_without_cache_is_structured_error() -> None:
    p, port = _provider()
    port.raise_exc = RuntimeError("down")
    with pytest.raises(se.TransportUnavailable) as ei:
        p.await_child_outcome("ses_x", 0)
    assert ei.value.reason_code == "transport_fetch_failed"
    assert type(ei.value).__name__ != ("NotImplemented" + "Error")


# ---------------------------------------------------------------- public wrappers / methods
def test_public_transport_functions_delegate_to_provider() -> None:
    p, port = _provider()
    env = se.get_child_state(p, "ses_x")
    assert env["session_id"] == "ses_x"
    th.validate_envelope(env)

    delta = se.subscribe_child_state(p, "ses_x", 0)
    assert delta["state_rev"] == env["state_rev"]
    th.validate_delta(delta)

    d = p.decide(envelope=env, evidence={"lease_expired": True},
                 now_ms=1_000, exemptions=[])
    assert d["action"] == "fence"
    assert p.is_exempt({"exemption_id": "x", "wall": "w", "reason": "r",
                        "granted_by": "g", "expires_at_ms": 2_000},
                       wall="w", now_ms=1_000) is True
    axis = p.map_transport_health({"sse": "reconnecting"})
    assert axis["state"] == "reconnecting"
    assert p.axes_payload(env)["lifecycle"] == "running"

    port.frame = th.make_frame(
        state="terminal", terminal_reason="completed", lifecycle="completed",
        liveness=None, terminal_resumable=None,
    )
    outcome = se.await_child_outcome(p, "ses_x", 10)
    assert outcome["outcome"] == "closed"
    th.validate_child_outcome(outcome)
