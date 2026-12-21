# -*- coding: utf-8 -*-
"""W3 守护单点收敛：bridge standalone / 栈内 bridge_guardian 默认值来源套件。

范围（不启动任何进程）：
- C1 单点一致：standalone.DEFAULT_MISS_THRESHOLD / DEFAULT_GUARD_PATH 与
  `guardian_config` 一致。
- C2 env 覆盖在**模块默认值**生效（真红点）：改前 standby 硬编码 2、不读 env。
- C3 栈内 legacy：`SHARED_MISS_THRESHOLD` 收敛为单点值（2，原 3）。
- C4 guard pidfile 解析顺序：CLI > env > 单点缺省。

运行：python -m pytest modules/模块0_核适配层/test_bridge_guardian_config.py -q
"""
from __future__ import annotations

import importlib
import os
import sys

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
_ROOT = os.path.dirname(_PACKAGE_ROOT)
for _p in (_ROOT, _PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bridge_guardian  # noqa: E402
import 模块0_核适配层.guardian_config as gc  # noqa: E402
import 模块0_核适配层.u0_bridge_standalone as standalone  # noqa: E402


def test_c1_single_point_consistency() -> None:
    assert standalone.DEFAULT_MISS_THRESHOLD == gc.bridge_miss_threshold({})
    assert standalone.DEFAULT_MISS_THRESHOLD == \
        gc.GUARDIAN_THRESHOLDS["bridge"]["miss_threshold"]
    assert standalone.DEFAULT_GUARD_PATH == gc.BRIDGE_PATHS["guard_record"]
    assert standalone.DEFAULT_POLL_INTERVAL_S == \
        gc.GUARDIAN_THRESHOLDS["bridge"]["poll_interval_s"]
    assert standalone.DEFAULT_EVENTS_PATH == gc.BRIDGE_PATHS["events"]
    assert standalone.DEFAULT_GUARD_STDOUT_PATH == gc.BRIDGE_PATHS["stdout"]


def test_c2_env_override_reaches_module_default(monkeypatch) -> None:
    monkeypatch.setenv("EUREKA_BRIDGE_MISS_THRESHOLD", "4")
    try:
        module = importlib.reload(standalone)
        assert module.DEFAULT_MISS_THRESHOLD == 4, (
            "C2 红点：模块默认值必须由单点 bridge_miss_threshold() 读取，"
            "env 覆盖须生效（改前硬编码 2）")
    finally:
        monkeypatch.delenv("EUREKA_BRIDGE_MISS_THRESHOLD", raising=False)
        module = importlib.reload(standalone)
    assert module.DEFAULT_MISS_THRESHOLD == \
        gc.GUARDIAN_THRESHOLDS["bridge"]["miss_threshold"]


def test_c3_legacy_shared_miss_threshold_converged() -> None:
    assert bridge_guardian.SHARED_MISS_THRESHOLD == \
        gc.GUARDIAN_THRESHOLDS["bridge"]["miss_threshold"]
    assert bridge_guardian.SHARED_MISS_THRESHOLD == 2
    assert bridge_guardian.QUIESCE_THRESHOLD == \
        gc.GUARDIAN_THRESHOLDS["bridge"]["quiesce_threshold"]
    assert bridge_guardian.EVENTS_PATH == gc.bridge_paths({})["events"]


def test_c5_module17_threshold_single_source() -> None:
    _m17 = os.path.join(os.path.dirname(_PACKAGE_ROOT), "modules",
                        "模块17_anyaforger-system")
    if _m17 not in sys.path:
        sys.path.insert(0, _m17)
    import anyaforger_public as af

    base = af.get_thresholds()
    policy = af.get_policy_thresholds()
    assert gc.THRESHOLD_VERSION == af.THRESHOLD_VERSION == base["threshold_version"]
    assert gc.THRESHOLD_SOURCE == "module17:anyaforger_public"
    assert gc.GUARDIAN_THRESHOLDS["kernel"]["miss_threshold"] == \
        policy["guardian_kernel_miss_threshold"]
    assert gc.GUARDIAN_THRESHOLDS["kernel"]["poll_interval_s"] == \
        policy["guardian_poll_interval_s"]
    assert gc.GUARDIAN_THRESHOLDS["kernel"]["lease_ttl_ms"] == base["lease_ttl_ms"]
    assert gc.GUARDIAN_THRESHOLDS["bridge"]["miss_threshold"] == \
        policy["guardian_bridge_miss_threshold"]
    assert gc.GUARDIAN_THRESHOLDS["bridge"]["poll_interval_s"] == \
        policy["guardian_poll_interval_s"]
    assert gc.F34_THRESHOLDS["window_ms"] == policy["f34_guard_window_ms"]
    assert gc.F34_THRESHOLDS["observe_log_interval_ms"] == \
        policy["f34_transport_observe_log_interval_ms"]
    assert gc.F34_THRESHOLDS["escalate_interval_ms"] == \
        policy["f34_transport_escalate_interval_ms"]
    assert gc.GUARDIAN_PACING["retry_attempts"] == \
        policy["guardian_pacing_retry_attempts"]
    assert gc.GUARDIAN_PACING["retry_interval_s"] == \
        policy["guardian_pacing_retry_interval_s"]
    for name in ("hsg", "cui"):
        thr = gc.AUX_GUARDIAN_THRESHOLDS[name]
        assert thr["miss_threshold"] == policy["guardian_aux_miss_threshold"]
        assert thr["poll_interval_s"] == policy["guardian_poll_interval_s"]
        assert thr["max_restarts_per_window"] == \
            policy["guardian_aux_max_restarts_per_window"]
        assert thr["restart_window_s"] == policy["guardian_aux_restart_window_s"]
    assert gc.policy_thresholds()["threshold_version"] == af.THRESHOLD_VERSION
    assert gc.threshold_version() == af.THRESHOLD_VERSION


def test_c6_executor_defaults_read_module17_mapping() -> None:
    import f34_eureka_guard as eg
    import f34_hang_guard as hg
    import kernel_guardian as kg

    assert hg.DEFAULT_WINDOW_MS == gc.F34_THRESHOLDS["window_ms"]
    assert eg.DEFAULT_PACING_RETRY_ATTEMPTS == gc.GUARDIAN_PACING["retry_attempts"]
    assert eg.DEFAULT_PACING_RETRY_INTERVAL_S == \
        gc.GUARDIAN_PACING["retry_interval_s"]
    assert kg.DEFAULT_PACING_RETRY_ATTEMPTS == gc.GUARDIAN_PACING["retry_attempts"]
    assert kg.DEFAULT_PACING_RETRY_INTERVAL_S == \
        gc.GUARDIAN_PACING["retry_interval_s"]


def test_c4_guard_path_resolution_order(tmp_path, monkeypatch) -> None:
    cli = str(tmp_path / "cli_guard.json")
    env_value = str(tmp_path / "env_guard.json")
    resolve = getattr(standalone, "resolve_guard_path", None)
    if resolve is None:  # 等价私有名兜底
        resolve = getattr(standalone, "_resolve_guard_path")
    assert resolve(cli, {"EUREKA_BRIDGE_STANDALONE_GUARD_PATH": env_value}) == cli
    assert resolve(None, {"EUREKA_BRIDGE_STANDALONE_GUARD_PATH": env_value}) == env_value
    assert resolve(None, {}) == standalone.DEFAULT_GUARD_PATH
    monkeypatch.setenv("EUREKA_BRIDGE_STANDALONE_GUARD_PATH", env_value)
    assert resolve() == env_value
