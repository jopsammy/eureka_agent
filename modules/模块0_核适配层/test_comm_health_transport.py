# -*- coding: utf-8 -*-
"""模块17 #0：comm_health → TransportHealth 轴 + 采样接线 + A1/A2/A3 红先证。

上位契约：`.trae/documents/20261212_模块17_波动非死亡_连接韧性架构.md`
  §二 2.1（TransportHealth 四值冻结映射）、§八 #0（本件）、§九 INV-3。

覆盖判据：
- [映射确定性] comm 四态 → TransportHealth 四值，一态一值、可机判。
- [A1 unknown≠dead] slow→reconnecting / unknown→abnormal，**永不** → disconnected_confirmed；
  disconnected_confirmed 只由 dead（独立死亡证据）产生。
- [A2 只读缓存] `healthz_block()` 是纯缓存读，**绝不触发采样器**（采样调用计数零增量）；
  只有 `collect_once()` 才递增计数。
- [A3 阈值单点] 阈值 + threshold_version 只在 `comm_health.py`；读面带 version。
- [INV-3 transport-never-terminal] TransportHealth 值域与生命周期终态值域互斥。
- [采样接线] `wire_samplers()` 只接 canonical 五通道；桩可识别为「未接线」，桩通道 unknown≠dead。

红先证（popper-sword-coding）：
  RED = 反事实实现（①slow/unknown 误映射成 disconnected_confirmed；②healthz 触发探测）。
  GREEN = 本实现（correct mapping / pure-cache healthz）。两跑对照见变更档与返回证据。

写面：仅本测试文件；纯逻辑，无真实进程/端口/核/桥依赖；可控时钟（注入 now_ms）。
时间墙：模块级 watchdog 110s（§4.16 代码级）。
"""
from __future__ import annotations

import os
import sys
import threading
import time
from typing import Optional

import pytest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.comm_health as ch  # noqa: E402

WALL_S = 110.0
_WATCHDOG: Optional[threading.Timer] = None

NOW = 2_000_000


def setup_module() -> None:
    global _WATCHDOG
    _WATCHDOG = threading.Timer(WALL_S, lambda: os._exit(3))
    _WATCHDOG.daemon = True
    _WATCHDOG.start()


def teardown_module() -> None:
    global _WATCHDOG
    if _WATCHDOG is not None:
        _WATCHDOG.cancel()
        _WATCHDOG = None


def _fresh() -> "ch.Registry":
    return ch.Registry()


# ------------------------------------------------- 映射确定性（四态→四值）


@pytest.mark.parametrize(
    "comm_state, expected",
    [
        ("healthy", "normal"),
        ("slow", "reconnecting"),
        ("unknown", "abnormal"),
        ("dead", "disconnected_confirmed"),
    ],
)
def test_transport_mapping_deterministic(comm_state, expected):
    """comm 四态 → TransportHealth 四值，逐值确定性（§二 2.1 冻结）。"""
    assert ch.map_comm_state_to_transport(comm_state) == expected
    assert ch.TRANSPORT_HEALTH_MAP[comm_state] == expected


def test_mapping_covers_all_comm_states_and_values():
    """映射覆盖全部 comm 四态且值域恰为 TransportHealth 四值。"""
    assert set(ch.TRANSPORT_HEALTH_MAP) == {"healthy", "slow", "unknown", "dead"}
    assert set(ch.TRANSPORT_HEALTH_MAP.values()) == set(ch.TRANSPORT_HEALTH_VALUES)


# ------------------------------------------------------ A1：unknown ≠ dead


def test_unknown_maps_abnormal_never_disconnected():
    """A1：unknown（不可观测）→ abnormal，绝不 disconnected_confirmed。"""
    assert ch.map_comm_state_to_transport("unknown") == "abnormal"
    assert ch.map_comm_state_to_transport("unknown") != "disconnected_confirmed"


def test_slow_maps_reconnecting_never_disconnected():
    """慢只映射 reconnecting（主动恢复中），绝不 disconnected_confirmed。"""
    assert ch.map_comm_state_to_transport("slow") == "reconnecting"
    assert ch.map_comm_state_to_transport("slow") != "disconnected_confirmed"


def test_unknown_input_is_conservative_abnormal():
    """越域/未知输入保守归 abnormal，永不 disconnected_confirmed。"""
    assert ch.map_comm_state_to_transport("bogus") == "abnormal"
    assert ch.map_comm_state_to_transport("bogus") != "disconnected_confirmed"


def test_disconnected_only_from_death_evidence():
    """disconnected_confirmed 只由 comm dead（独立死亡证据）产生。"""
    r = _fresh()
    # 无证据：从未采样 → unknown → abnormal（非 disconnected）
    r.register_channel("c")
    view = r.transport_health_map(now_ms=NOW)
    assert view["c"] == "abnormal"

    # 慢（可通但降级）→ reconnecting（非 disconnected）
    r.report_rtt("c", ch.SLOW_RTT_MS + 1000.0, ok=True, at_ms=NOW)
    assert r.transport_health_map(now_ms=NOW + 10)["c"] == "reconnecting"

    # 独立死亡证据 → dead → disconnected_confirmed
    r.report_death("c", "peer_process_exited", at_ms=NOW + 20)
    assert r.transport_health_map(now_ms=NOW + 30)["c"] == "disconnected_confirmed"


# ------------------------------------------------------ A2：healthz 纯缓存读


def test_healthz_block_never_triggers_sampler():
    """A2：healthz_block 是纯缓存读，绝不触发采样器（调用计数零增量）。"""
    r = _fresh()
    calls = {"n": 0}

    def _sampler() -> "ch.SampleResult":
        calls["n"] += 1
        return ch.SampleResult(ok=True, rtt_ms=5.0)

    r.register_channel("c")
    r.register_sampler("c", _sampler)

    # 多次 healthz 读：不得调用采样器
    for _ in range(5):
        r.healthz_block(now_ms=NOW)
    assert calls["n"] == 0, "A2 违反：healthz_block 触发了采样器"
    assert r.sampler_invocations() == 0

    # 只有 collect_once（消费方节奏）才推进采样
    r.collect_once(now_ms=NOW)
    assert calls["n"] == 1
    assert r.sampler_invocations() == 1


def test_transport_health_view_is_pure_cache_read():
    """transport_health_view 亦为纯缓存读，不触发探测。"""
    r = _fresh()
    calls = {"n": 0}

    def _sampler() -> "ch.SampleResult":
        calls["n"] += 1
        return ch.SampleResult(ok=True, rtt_ms=5.0)

    r.register_channel("c")
    r.register_sampler("c", _sampler)
    r.transport_health_map(now_ms=NOW)
    r.transport_health_map(now_ms=NOW)
    assert calls["n"] == 0


# ------------------------------------------------------ 读面映射（每通道）


def test_transport_view_contains_all_channels_and_values():
    r = _fresh()
    ch.install_stub_samplers(r)
    # 桩未采样 → unknown → abnormal（绝不 disconnected）
    view = r.transport_health_map(now_ms=NOW)
    assert set(view) == set(ch.CANONICAL_CHANNEL_IDS)
    assert all(v == "abnormal" for v in view.values())
    assert all(v != "disconnected_confirmed" for v in view.values())


def test_module_level_transport_health_view_wrapper():
    """模块级便捷函数委托默认注册表。"""
    ch.reset()
    try:
        ch.register_channel("c", peer="p")
        ch.report_rtt("c", 10.0, ok=True, at_ms=NOW)
        view = ch.transport_health_view(now_ms=NOW + 5)
        assert view["c"] == "normal"
    finally:
        ch.reset()


# ------------------------------------------------------ INV-3：传输≠终态


def test_transport_values_disjoint_from_terminal():
    """INV-3：TransportHealth 值域与生命周期终态值域互斥。"""
    terminal = {"completed", "failed", "interrupted"}
    assert not (set(ch.TRANSPORT_HEALTH_VALUES) & terminal)
    for state in ("healthy", "slow", "unknown", "dead"):
        assert ch.map_comm_state_to_transport(state) not in terminal


# ------------------------------------------------------ A3：阈值单点


def test_threshold_single_point_and_version():
    """A3：阈值与 threshold_version 在 comm_health 单点，读面带版本。"""
    assert ch.THRESHOLD_VERSION
    for name in (
        "SLOW_RTT_MS",
        "SLOW_WRITE_BLOCK_MS",
        "RATE_WINDOW_MS",
        "HEALTHY_SUCCESS_RATE",
        "UNKNOWN_AFTER_MS",
        "DEAD_REFUSAL_THRESHOLD",
    ):
        assert hasattr(ch, name), name
    r = _fresh()
    r.register_channel("c")
    block = r.healthz_block(now_ms=NOW)
    assert block["threshold_version"] == ch.THRESHOLD_VERSION


# ------------------------------------------------------ 采样接线（P3/P4）


def test_wire_samplers_attaches_real_and_detects_unwired():
    r = _fresh()
    ch.install_stub_samplers(r)
    # 初始全为未接线桩
    assert set(r.unwired_channels()) == set(ch.CANONICAL_CHANNEL_IDS)

    real = {
        "cherry_to_bridge": lambda: ch.SampleResult(ok=True, rtt_ms=8.0),
        "bridge_to_kernel": lambda: ch.SampleResult(ok=True, rtt_ms=12.0),
    }
    ch.wire_samplers(real, registry=r)

    assert r.has_wired_sampler("cherry_to_bridge")
    assert r.has_wired_sampler("bridge_to_kernel")
    assert not r.has_wired_sampler("sse")
    assert set(r.unwired_channels()) == {"f34_to_kernel", "sse", "guardian_to_kernel"}

    r.collect_once(now_ms=NOW)
    view = r.transport_health_map(now_ms=NOW + 5)
    assert view["cherry_to_bridge"] == "normal"
    assert view["bridge_to_kernel"] == "normal"
    # 未接线通道仍 unknown → abnormal（非 disconnected）
    assert view["sse"] == "abnormal"


def test_wire_samplers_rejects_noncanonical():
    r = _fresh()
    with pytest.raises(ValueError):
        ch.wire_samplers({"not_a_channel": lambda: ch.SampleResult(ok=True)}, registry=r)


def test_wire_samplers_rejects_noncallable():
    r = _fresh()
    with pytest.raises(TypeError):
        ch.wire_samplers({"sse": object()}, registry=r)  # type: ignore[dict-item]


def test_stub_sampler_marked_and_not_wired():
    sampler = ch.make_sampler_stub("sse")
    assert ch.is_stub_sampler(sampler)
    assert not ch.is_stub_sampler(lambda: ch.SampleResult(ok=True))


def test_collect_interval_is_sample_base():
    assert ch.collect_interval_ms() == ch.DEFAULT_SAMPLE_INTERVAL_MS


def test_transport_health_axis_uses_module17_public_mapping():
    """comm_health.transport_health_axis 经模块17公开 map_transport_health 映射/校验。"""
    r = _fresh()
    r.register_channel("c")
    r.report_rtt("c", 10.0, ok=True, at_ms=NOW)
    r.register_channel("u")
    axis = r.transport_health_axis(now_ms=NOW + 5, channel_id="c")
    assert isinstance(axis, dict)
    assert axis["channel_id"] == "c"
    assert axis["state"] == "normal"
    assert axis["channels"]["c"] == "normal"
    assert axis["channels"]["u"] == "abnormal"
    assert axis["channels"]["u"] != "disconnected_confirmed"
    # healthz_block add-only 附带同一 A 轴。
    block = r.healthz_block(now_ms=NOW + 5)
    assert block["transport_health"]["channels"]["c"] == "normal"
    assert block["transport_health"]["channels"]["u"] == "abnormal"
    provider = ch.get_transport_provider()
    assert provider is not None, "模块17 provider 应可经公开工厂构造"
    assert callable(getattr(provider, "map_transport_health", None))
