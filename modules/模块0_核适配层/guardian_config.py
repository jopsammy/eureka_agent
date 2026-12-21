# -*- coding: utf-8 -*-
"""守护 / 实例配置单点定义（W3 收尾 + W4 多开隔离）。

唯一来源（single point of definition）：
  - kernel guardian（`kernel_guardian.py`）
  - bridge standalone（`u0_bridge_standalone.py`）与栈内桥守护（`bridge_guardian.py`）
  - 编排（`start_dev.py`）

纪律：
  1. 阈值 / sidecar 落点 / 停止权 / full 隔离端口族**只在本文件定义**；各消费方
     不得就地再写常量（引用本文件或显式覆盖 env）。
  2. 本文件不改任何 `public/` 契约；lease 契约
     （`public/schema/kernel/kernel_sidecar.schema.json`，`additionalProperties:false`）
     未变更。lease TTL 以**旁路心跳文件**承载（`<lease>.ttl.json`），见
     `.trae/documents/20261121_模块0_W3收尾与多开隔离.md` §2.1。
  3. shared（默认）模式的端口 / 落点不因本文件变化；full 隔离仅在
     `EUREKA_ISOLATION=full` 时由 `start_dev` 显式注入。

导入方式：既支持 `python -m 模块0_核适配层.x`（相对导入），也支持把模块目录加入
`sys.path` 后 `import x`（测试常用）——消费方统一用 try/except 双通道。
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime
from typing import Any, Dict, Mapping, Optional

MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
MODULES_DIR = os.path.dirname(MODULE_DIR)
PROJECT_ROOT = os.path.dirname(MODULES_DIR)
DATA_LOGS_DIR = os.path.join(MODULE_DIR, "data", "logs")
RUNTIME_DIR = os.path.join(PROJECT_ROOT, "runtime")
# 兼容别名（旧名；语义 = runtime 根）
TEST_REPORTS_DIR = RUNTIME_DIR
INSTANCES_DIR = os.path.join(RUNTIME_DIR, "instances")

# ---------------------------------------------------------------------------
# 阈值单源：模块17 anyaforger-system（公开入口 anyaforger_public）
#   - 优先经公开入口读取 get_thresholds() / get_policy_thresholds() /
#     THRESHOLD_VERSION（不 import 模块17 私有实现）；
#   - 模块17 不可用时回落下方显式登记映射（值与 anyaforger-thresholds/1 一致），
#     并在 THRESHOLD_SOURCE 标明来源，绝不静默漂移。
# ---------------------------------------------------------------------------
_ANYAFORGER_FALLBACK_BASE = {
    "threshold_version": "anyaforger-thresholds/1",
    "lease_ttl_ms": 30000,
    "lease_defer_max_s": 120.0,
    "safety_progress_timeout_s": 300.0,
    "safety_run_wall_clock_s": 7200.0,
    "safety_rss_limit_mb": 4096,
    "safety_avail_floor_mb": 1024,
    "safety_check_interval_s": 5.0,
    "comm_sample_ttl_ms": 5000,
}
_ANYAFORGER_FALLBACK_POLICY = dict(
    _ANYAFORGER_FALLBACK_BASE,
    f34_guard_window_ms=900000,
    f34_transport_observe_log_interval_ms=60000,
    f34_transport_escalate_interval_ms=300000,
    guardian_kernel_miss_threshold=3,
    guardian_bridge_miss_threshold=2,
    guardian_poll_interval_s=5.0,
    guardian_pacing_retry_attempts=7,
    guardian_pacing_retry_interval_s=1.0,
    guardian_aux_miss_threshold=3,
    guardian_aux_max_restarts_per_window=5,
    guardian_aux_restart_window_s=3600.0,
)


def _load_module17_thresholds() -> tuple[Dict[str, Any], Dict[str, Any], str, str]:
    """读取模块17公开阈值入口；失败则回落显式登记映射。"""
    m17_dir = os.path.join(MODULES_DIR, "模块17_anyaforger-system")
    try:
        if m17_dir not in sys.path:
            sys.path.insert(0, m17_dir)
        import anyaforger_public as _af  # type: ignore

        base = dict(_af.get_thresholds())
        policy = dict(_af.get_policy_thresholds())
        version = str(getattr(_af, "THRESHOLD_VERSION", "") or
                      base.get("threshold_version") or
                      _ANYAFORGER_FALLBACK_BASE["threshold_version"])
        return base, policy, version, "module17:anyaforger_public"
    except Exception:  # noqa: BLE001 —— 模块17不可用时回落显式映射
        return (dict(_ANYAFORGER_FALLBACK_BASE),
                dict(_ANYAFORGER_FALLBACK_POLICY),
                _ANYAFORGER_FALLBACK_BASE["threshold_version"],
                "guardian_config:explicit_mapping(anyaforger-thresholds/1)")


_ANYAFORGER_BASE_THRESHOLDS, _ANYAFORGER_POLICY_THRESHOLDS, \
    THRESHOLD_VERSION, THRESHOLD_SOURCE = _load_module17_thresholds()

# 映射登记（显式；本地无模块17等价键的项保留本地策略常量）：
#   kernel.miss_threshold          <- guardian_kernel_miss_threshold
#   kernel.poll_interval_s         <- guardian_poll_interval_s
#   kernel.lease_ttl_ms            <- lease_ttl_ms
#   kernel.quiesce_threshold       <- 本地有界重试熔断（模块17无等价键）
#   bridge.miss_threshold          <- guardian_bridge_miss_threshold
#   bridge.poll_interval_s         <- guardian_poll_interval_s
#   bridge.quiesce_threshold       <- 本地有界重试熔断（模块17无等价键）
#   f34.window_ms                  <- f34_guard_window_ms
#   f34.observe/escalate interval  <- f34_transport_*_interval_ms
#   guardian pacing attempts/interval <- guardian_pacing_retry_attempts/interval_s
#   aux.hsg/cui miss/poll/max/window <- guardian_aux_* / guardian_poll_interval_s
F34_THRESHOLDS = {
    "window_ms": int(_ANYAFORGER_POLICY_THRESHOLDS["f34_guard_window_ms"]),
    "observe_log_interval_ms": int(
        _ANYAFORGER_POLICY_THRESHOLDS["f34_transport_observe_log_interval_ms"]),
    "escalate_interval_ms": int(
        _ANYAFORGER_POLICY_THRESHOLDS["f34_transport_escalate_interval_ms"]),
}
GUARDIAN_PACING = {
    "retry_attempts": int(
        _ANYAFORGER_POLICY_THRESHOLDS["guardian_pacing_retry_attempts"]),
    "retry_interval_s": float(
        _ANYAFORGER_POLICY_THRESHOLDS["guardian_pacing_retry_interval_s"]),
}


def threshold_version() -> str:
    """守护阈值版本（模块17 threshold_version 单源）。"""
    return THRESHOLD_VERSION


def policy_thresholds() -> Dict[str, Any]:
    """返回模块17 policy 阈值副本（含 threshold_version）。"""
    out = dict(_ANYAFORGER_POLICY_THRESHOLDS)
    out["threshold_version"] = THRESHOLD_VERSION
    return out

# ---------------------------------------------------------------------------
# 端口族（full 隔离模式偏移基底；shared 模式不使用）
# ---------------------------------------------------------------------------
CANONICAL_KERNEL_PORT = 4096
KERNEL_PORT_RANGE = (4096, 4115)
FULL_MODE_PORT_BASE = {
    "kernel": 23336,  # 与 start_dev.PROKARYON_DEFAULT_PORT 同值（start_dev 从本文件取）
    "bridge": 8770,
    "hsg": 8779,
}

# ---------------------------------------------------------------------------
# 看护阈值（单点；语义不同故不强行取同值）
# ---------------------------------------------------------------------------
GUARDIAN_THRESHOLDS = {
    "kernel": {
        "miss_threshold": int(_ANYAFORGER_POLICY_THRESHOLDS["guardian_kernel_miss_threshold"]),
        "poll_interval_s": float(_ANYAFORGER_POLICY_THRESHOLDS["guardian_poll_interval_s"]),
        "quiesce_threshold": 5,    # 本地有界重试熔断（模块17无等价键；显式登记）
        "lease_ttl_ms": int(_ANYAFORGER_BASE_THRESHOLDS["lease_ttl_ms"]),
    },
    "bridge": {
        "miss_threshold": int(_ANYAFORGER_POLICY_THRESHOLDS["guardian_bridge_miss_threshold"]),
        "poll_interval_s": float(_ANYAFORGER_POLICY_THRESHOLDS["guardian_poll_interval_s"]),
        "quiesce_threshold": 5,    # 本地有界重试熔断（模块17无等价键；显式登记）
    },
}
THRESHOLD_RATIONALE = {
    "kernel": ("阈值单源=模块17 policy（guardian_kernel_miss_threshold）；"
               "仅用于『独立死亡证据（lease pid 退出）后』的连续确认重启，"
               "存活 pid 的 health miss/slow/unknown 只升级不重启。"),
    "bridge": ("阈值单源=模块17 policy（guardian_bridge_miss_threshold）；"
               "仅用于健康 miss 的观察/升级节奏，不再以 health miss 终止存活桥；"
               "仅独立死亡证据（owned 进程退出 / sidecar 进程已死）才重启。"),
}

# ---------------------------------------------------------------------------
# 落点（sidecar / guard record / lock / events / 日志）
# ---------------------------------------------------------------------------
KERNEL_PATHS = {
    "lease": os.path.join(DATA_LOGS_DIR, "kernel_instance.json"),
    "guard_record": os.path.join(TEST_REPORTS_DIR, "kernel_standalone_guard.json"),
    "lock": os.path.join(TEST_REPORTS_DIR, "kernel_shared.lock"),
    "launch_lock": os.path.join(TEST_REPORTS_DIR, "kernel_launch.lock"),
    "reset_flag": os.path.join(TEST_REPORTS_DIR, "kernel_guard_reset.flag"),
    "events": os.path.join(TEST_REPORTS_DIR, "kernel_guardian_events.log"),
    "birth_dir": os.path.join(TEST_REPORTS_DIR, "kernel_birth"),
    "stdout": os.path.join(TEST_REPORTS_DIR, "kernel_stdout.log"),
    "stderr": os.path.join(TEST_REPORTS_DIR, "kernel_stderr.log"),
    "guard_stdout": os.path.join(TEST_REPORTS_DIR, "kernel_guardian_stdout.log"),
    "guard_stderr": os.path.join(TEST_REPORTS_DIR, "kernel_guardian_stderr.log"),
}

BRIDGE_PATHS = {
    "guard_record": os.path.join(TEST_REPORTS_DIR, "bridge_standalone_guard.json"),
    "sidecar_dir": DATA_LOGS_DIR,
    "sidecar": os.path.join(DATA_LOGS_DIR, "bridge_instance.json"),
    "stdout": os.path.join(TEST_REPORTS_DIR, "bridge_standalone_stdout.log"),
    "stderr": os.path.join(TEST_REPORTS_DIR, "bridge_standalone_stderr.log"),
    "events": os.path.join(TEST_REPORTS_DIR, "bridge_standalone_events.log"),
}

HSG_PATHS = {
    "state_dir": INSTANCES_DIR,
    "default_port": FULL_MODE_PORT_BASE["hsg"],
}

# ---------------------------------------------------------------------------
# HSG / CUI 独立守护（共享基础设施）——2026-12-04
#   - 与 kernel/bridge standalone 同族：detached 守护 + guard record + events +
#     --status/--stop（精确 PID，不按名杀）；共享模式各 1 份，full 隔离按实例派生。
#   - 路径 / 阈值 / env 键只在本文件定义；各 launcher 只读取本文件。
# ---------------------------------------------------------------------------
AUX_GUARDIAN_THRESHOLDS = {
    "hsg": {
        "miss_threshold": int(_ANYAFORGER_POLICY_THRESHOLDS["guardian_aux_miss_threshold"]),
        "poll_interval_s": float(_ANYAFORGER_POLICY_THRESHOLDS["guardian_poll_interval_s"]),
        "restart_backoff_s": (1.0, 2.0, 4.0, 8.0),  # 本地退避（模块17无等价键）
        "max_restarts_per_window": int(
            _ANYAFORGER_POLICY_THRESHOLDS["guardian_aux_max_restarts_per_window"]),
        "restart_window_s": float(
            _ANYAFORGER_POLICY_THRESHOLDS["guardian_aux_restart_window_s"]),
        "stable_reset_s": 60.0,
        "ward_startup_grace_s": 20.0,
    },
    "cui": {
        "miss_threshold": int(_ANYAFORGER_POLICY_THRESHOLDS["guardian_aux_miss_threshold"]),
        "poll_interval_s": float(_ANYAFORGER_POLICY_THRESHOLDS["guardian_poll_interval_s"]),
        "restart_backoff_s": (1.0, 2.0, 4.0, 8.0),
        "max_restarts_per_window": int(
            _ANYAFORGER_POLICY_THRESHOLDS["guardian_aux_max_restarts_per_window"]),
        "restart_window_s": float(
            _ANYAFORGER_POLICY_THRESHOLDS["guardian_aux_restart_window_s"]),
        "stable_reset_s": 60.0,
        "ward_startup_grace_s": 20.0,
        # CUI 心跳新鲜度阈值（秒）：超过即标 ward 观察不健康（只观察/升级，不 terminate）
        "status_stale_s": 60.0,
    },
}

HSG_GUARD_PATHS = {
    "guard_record": os.path.join(TEST_REPORTS_DIR, "hsg_standalone_guard.json"),
    "lock": os.path.join(TEST_REPORTS_DIR, "hsg_standalone.lock"),
    "launch_lock": os.path.join(TEST_REPORTS_DIR, "hsg_launch.lock"),
    "events": os.path.join(TEST_REPORTS_DIR, "hsg_standalone_events.log"),
    "ward_stdout": os.path.join(TEST_REPORTS_DIR, "hsg_ward_stdout.log"),
    "ward_stderr": os.path.join(TEST_REPORTS_DIR, "hsg_ward_stderr.log"),
    "guard_stdout": os.path.join(TEST_REPORTS_DIR, "hsg_guardian_stdout.log"),
    "guard_stderr": os.path.join(TEST_REPORTS_DIR, "hsg_guardian_stderr.log"),
}

CUI_GUARD_PATHS = {
    "guard_record": os.path.join(TEST_REPORTS_DIR, "cui_standalone_guard.json"),
    "lock": os.path.join(TEST_REPORTS_DIR, "cui_standalone.lock"),
    "launch_lock": os.path.join(TEST_REPORTS_DIR, "cui_launch.lock"),
    "events": os.path.join(TEST_REPORTS_DIR, "cui_standalone_events.log"),
    "ward_stdout": os.path.join(TEST_REPORTS_DIR, "cui_ward_stdout.log"),
    "ward_stderr": os.path.join(TEST_REPORTS_DIR, "cui_ward_stderr.log"),
    "guard_stdout": os.path.join(TEST_REPORTS_DIR, "cui_guardian_stdout.log"),
    "guard_stderr": os.path.join(TEST_REPORTS_DIR, "cui_guardian_stderr.log"),
}

# 共享 CUI 数据目录（shared 模式单点；full 隔离按实例派生）
CUI_SHARED_DATA_DIR = os.path.join(MODULE_DIR, "data", "cui")

HSG_GUARD_ENV_KEYS = {
    "EUREKA_HSG_GUARD_PATH": "guard_record",
    "EUREKA_HSG_GUARD_LOCK_PATH": "lock",
    "EUREKA_HSG_GUARD_LAUNCH_LOCK_PATH": "launch_lock",
    "EUREKA_HSG_GUARD_EVENTS_PATH": "events",
    "EUREKA_HSG_WARD_STDOUT_PATH": "ward_stdout",
    "EUREKA_HSG_WARD_STDERR_PATH": "ward_stderr",
    "EUREKA_HSG_GUARD_STDOUT_PATH": "guard_stdout",
    "EUREKA_HSG_GUARD_STDERR_PATH": "guard_stderr",
}
CUI_GUARD_ENV_KEYS = {
    "EUREKA_CUI_GUARD_PATH": "guard_record",
    "EUREKA_CUI_GUARD_LOCK_PATH": "lock",
    "EUREKA_CUI_GUARD_LAUNCH_LOCK_PATH": "launch_lock",
    "EUREKA_CUI_GUARD_EVENTS_PATH": "events",
    "EUREKA_CUI_WARD_STDOUT_PATH": "ward_stdout",
    "EUREKA_CUI_WARD_STDERR_PATH": "ward_stderr",
    "EUREKA_CUI_GUARD_STDOUT_PATH": "guard_stdout",
    "EUREKA_CUI_GUARD_STDERR_PATH": "guard_stderr",
}
KERNEL_BASE_URL_ENV = "EUREKA_KERNEL_BASE_URL"
CUI_DATA_DIR_ENV = "EUREKA_CUI_DATA_DIR"

# ---------------------------------------------------------------------------
# f34 守卫落点（WP-A4：full 隔离按实例派生；shared 用全局默认）
# ---------------------------------------------------------------------------
F34_EVIDENCE_DIR = os.path.join(TEST_REPORTS_DIR, "f34", "f34e")
F34_PATHS = {
    "pidfile": os.path.join(F34_EVIDENCE_DIR, "eureka_guard.pid"),
    "heartbeat": os.path.join(F34_EVIDENCE_DIR, "heartbeat.json"),
    "events": os.path.join(F34_EVIDENCE_DIR, "events.jsonl"),
    "log": os.path.join(F34_EVIDENCE_DIR, "eureka_guard.log"),
    "shared_lock": os.path.join(F34_EVIDENCE_DIR, "f34_shared.lock"),
    # grant ledger 路径键（WP-D §5.1）；本任务只登记隔离键，不实现 ledger。
    "grant": os.path.join(MODULE_DIR, "data", "logs", "time_wall_grants.json"),
}

# ---------------------------------------------------------------------------
# Madoka 状态（模块3 单一状态源）——full 隔离必须按实例派生并 seed（W3 长墙 B）
# ---------------------------------------------------------------------------
MADOKA_STATE_ENV = "EUREKA_MADOKA_STATE_PATH"
MADOKA_AUDIT_ENV = "EUREKA_MADOKA_AUDIT_PATH"
MODULE3_DIR = os.path.join(MODULES_DIR, "模块3_控制面闸门")
DEFAULT_MADOKA_STATE_PATH = os.path.join(
    MODULE3_DIR, "data", "logs", "madoka_state.json")

# ---------------------------------------------------------------------------
# 停止权（单点声明；实现见各 `--stop`）
# ---------------------------------------------------------------------------
STOP_AUTHORITY = {
    "shared_kernel": "kernel_guardian",
    "shared_bridge": "bridge_standalone",
    "instance": "start_dev",
    "note": (
        "共享核只由 kernel guardian --stop 停止；共享桥只由 bridge standalone --stop 停止；"
        "start_dev --stop 只停本实例自有进程。full 隔离模式下核/桥属本实例，"
        "start_dev 经对应 guard 的 --stop（同一单点路径参数）停止，不直接杀核。"
    ),
}

# env 覆盖键 → 落点键（与 kernel_guardian / u0_bridge_standalone 既有实现一致）
KERNEL_ENV_KEYS = {
    "EUREKA_KERNEL_LEASE_PATH": "lease",
    "EUREKA_KERNEL_STANDALONE_GUARD_PATH": "guard_record",
    "EUREKA_KERNEL_LOCK_PATH": "lock",
    "EUREKA_KERNEL_LAUNCH_LOCK_PATH": "launch_lock",
    "EUREKA_KERNEL_RESET_FLAG_PATH": "reset_flag",
    "EUREKA_KERNEL_EVENTS_PATH": "events",
    "EUREKA_KERNEL_BIRTH_DIR": "birth_dir",
    "EUREKA_KERNEL_STDOUT_PATH": "stdout",
    "EUREKA_KERNEL_STDERR_PATH": "stderr",
    "EUREKA_KERNEL_GUARD_STDOUT_PATH": "guard_stdout",
    "EUREKA_KERNEL_GUARD_STDERR_PATH": "guard_stderr",
}
BRIDGE_ENV_KEYS = {
    "EUREKA_BRIDGE_STANDALONE_GUARD_PATH": "guard_record",
    "EUREKA_BRIDGE_SIDECAR_PATH": "sidecar",
    "EUREKA_BRIDGE_STANDALONE_STDOUT": "stdout",
    "EUREKA_BRIDGE_STANDALONE_STDERR": "stderr",
    "EUREKA_BRIDGE_STANDALONE_EVENTS": "events",
}
HSG_ENV_KEY = "EUREKA_HSG_PORT"
F34_ENV_KEYS = {
    "EUREKA_F34_GUARD_PIDFILE_PATH": "pidfile",
    "EUREKA_F34_GUARD_HEARTBEAT_PATH": "heartbeat",
    "EUREKA_F34_GUARD_EVENTS_PATH": "events",
    "EUREKA_F34_GUARD_LOG_PATH": "log",
    "EUREKA_F34_GUARD_SHARED_LOCK_PATH": "shared_lock",
    "EUREKA_TIME_WALL_GRANT_PATH": "grant",
}
ISOLATION_ENV = "EUREKA_ISOLATION"
LEASE_TTL_ENV = "EUREKA_KERNEL_LEASE_TTL_MS"
USER_DATA_DIR_ENV = "EUREKA_USER_DATA_DIR"

ISOLATION_MODES = ("shared", "full")


def _env(env: Optional[Mapping[str, Any]] = None) -> Mapping[str, Any]:
    return os.environ if env is None else env


def user_data_dir(env: Optional[Mapping[str, Any]] = None) -> Optional[str]:
    """可写用户数据根（`EUREKA_USER_DATA_DIR`）；未设返回 None（保持 dev 默认）。"""
    raw = str(_env(env).get(USER_DATA_DIR_ENV) or "").strip()
    if not raw:
        return None
    return os.path.abspath(os.path.expanduser(raw))


def _data_subdir(subdir: str, env: Optional[Mapping[str, Any]] = None) -> Optional[str]:
    base = user_data_dir(env)
    if not base:
        return None
    return os.path.join(base, subdir)


def _derive_paths(defaults: Mapping[str, str], base_dir: str) -> Dict[str, str]:
    """把缺省落点整体重定基到可写目录，保留既有文件名。"""
    return {key: os.path.join(base_dir, os.path.basename(value))
            for key, value in defaults.items()}


def env_int(env: Optional[Mapping[str, Any]], key: str,
            default: int) -> int:
    raw = _env(env).get(key)
    if raw is None or raw == "":
        return int(default)
    try:
        return int(str(raw).strip())
    except (TypeError, ValueError):
        return int(default)


def env_float(env: Optional[Mapping[str, Any]], key: str,
              default: float) -> float:
    raw = _env(env).get(key)
    if raw is None or raw == "":
        return float(default)
    try:
        return float(str(raw).strip())
    except (TypeError, ValueError):
        return float(default)


def isolation_mode(env: Optional[Mapping[str, Any]] = None) -> str:
    """隔离模式：`shared`（默认）| `full`。

    非法值 fail-loud（`ValueError`）——不静默降级，避免「以为隔离了其实共享」。
    """
    raw = _env(env).get(ISOLATION_ENV)
    if raw is None or str(raw).strip() == "":
        return "shared"
    value = str(raw).strip().lower()
    if value not in ISOLATION_MODES:
        raise ValueError(
            f"{ISOLATION_ENV} 非法值 {raw!r}（合法：{list(ISOLATION_MODES)}）")
    return value


def parse_offset(env: Optional[Mapping[str, Any]] = None) -> int:
    """`EUREKA_SPECTRUM_OFFSET`（缺省 0）；非法值 → 0（与 runtime_ports 一致的宽容口径）。"""
    return env_int(env, "EUREKA_SPECTRUM_OFFSET", 0)


def lease_ttl_ms(env: Optional[Mapping[str, Any]] = None) -> int:
    """lease 旁路 TTL（毫秒）；`EUREKA_KERNEL_LEASE_TTL_MS` 优先。"""
    return max(1, env_int(env, LEASE_TTL_ENV,
                          GUARDIAN_THRESHOLDS["kernel"]["lease_ttl_ms"]))


def kernel_miss_threshold(env: Optional[Mapping[str, Any]] = None) -> int:
    return max(1, env_int(env, "EUREKA_KERNEL_MISS_THRESHOLD",
                          GUARDIAN_THRESHOLDS["kernel"]["miss_threshold"]))


def bridge_miss_threshold(env: Optional[Mapping[str, Any]] = None) -> int:
    return max(1, env_int(env, "EUREKA_BRIDGE_MISS_THRESHOLD",
                          GUARDIAN_THRESHOLDS["bridge"]["miss_threshold"]))


def lease_ttl_path(lease_path: str) -> str:
    """旁路 TTL 文件路径：`<lease>.ttl.json`（与 lease 同目录，隔离时自动分置）。"""
    return str(lease_path) + ".ttl.json"


def _resolve_paths(defaults: Mapping[str, str],
                   env_keys: Mapping[str, str],
                   env: Optional[Mapping[str, Any]] = None) -> Dict[str, str]:
    resolved = dict(defaults)
    source = _env(env)
    for env_key, field in env_keys.items():
        value = source.get(env_key)
        if value:
            resolved[field] = str(value)
    return resolved


def kernel_paths(env: Optional[Mapping[str, Any]] = None) -> Dict[str, str]:
    """kernel guardian 落点（缺省 + userData 派生 + env 覆盖）。"""
    defaults: Dict[str, str] = dict(KERNEL_PATHS)
    base_dir = _data_subdir("kernel", env)
    if base_dir:
        defaults = _derive_paths(defaults, base_dir)
    return _resolve_paths(defaults, KERNEL_ENV_KEYS, env)


def bridge_paths(env: Optional[Mapping[str, Any]] = None) -> Dict[str, str]:
    """bridge standalone 落点（缺省 + userData/log_dir 派生 + env 覆盖）。"""
    source = _env(env)
    defaults: Dict[str, str] = dict(BRIDGE_PATHS)
    log_dir = str(source.get("EUREKA_BRIDGE_LOG_DIR") or "").strip()
    base_dir = (os.path.abspath(os.path.expanduser(log_dir)) if log_dir
                else _data_subdir("bridge", env))
    if base_dir:
        defaults = _derive_paths(BRIDGE_PATHS, base_dir)
        defaults["sidecar_dir"] = base_dir
    keys = dict(BRIDGE_ENV_KEYS)
    if (str(source.get("EUREKA_BRIDGE_STDERR_PATH") or "").strip()
            and not str(source.get("EUREKA_BRIDGE_STANDALONE_STDERR") or "").strip()):
        keys["EUREKA_BRIDGE_STDERR_PATH"] = "stderr"
    return _resolve_paths(defaults, keys, env)


def f34_paths(env: Optional[Mapping[str, Any]] = None) -> Dict[str, str]:
    """f34 eureka 守卫落点（缺省 + userData 派生 + env 覆盖；full 隔离按实例派生）。"""
    defaults: Dict[str, str] = dict(F34_PATHS)
    base_dir = _data_subdir("f34", env)
    if base_dir:
        defaults = _derive_paths(defaults, base_dir)
    return _resolve_paths(defaults, F34_ENV_KEYS, env)


def seed_instance_madoka_state(instance_state_path: Optional[str],
                               global_state_path: Optional[str] = None) -> Dict[str, Any]:
    """full 隔离：把 **enabled** 的 madoka state 落到本实例路径（**不改全局**）。

    - 全局 state 可读且 `enabled=True` → 原样复制（保留 phase/tier/session/revision）；
    - 缺失 / 损坏 / 不可读 / `enabled=False` → 写 enabled 初始 state（eureka）。
    仅写 `instance_state_path`；若它与全局路径相同则拒绝（防误改全局）。
    """
    if not instance_state_path:
        return {"seeded": False, "reason": "no_instance_path"}
    global_path = str(global_state_path or DEFAULT_MADOKA_STATE_PATH)
    instance_path = str(instance_state_path)
    if os.path.abspath(instance_path) == os.path.abspath(global_path):
        return {"seeded": False, "reason": "instance_equals_global",
                "instancePath": instance_path}

    payload: Optional[Dict[str, Any]] = None
    source = "seed"
    try:
        with open(global_path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        if (isinstance(data, dict) and data.get("enabled") is True
                and data.get("phase") in ("eureka", "chatbox")):
            payload = dict(data)
            source = "global"
    except (OSError, ValueError, UnicodeDecodeError):
        payload = None

    if payload is None:
        payload = {
            "enabled": True,
            "phase": "eureka",
            "tier": None,
            "session_id": None,
            "revision": 0,
            "updated_at": datetime.now().astimezone().isoformat(),
            "actor": "full-isolation-seed",
        }

    try:
        parent = os.path.dirname(os.path.abspath(instance_path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        tmp = instance_path + f".tmp.{os.getpid()}"
        with open(tmp, "w", encoding="utf-8", newline="") as handle:
            json.dump(payload, handle, ensure_ascii=False)
        os.replace(tmp, instance_path)
    except OSError as exc:
        return {"seeded": False, "reason": f"write_failed: {exc}", "source": source}

    return {
        "seeded": True,
        "source": source,
        "instancePath": instance_path,
        "enabled": bool(payload.get("enabled")),
    }


def hsg_port(env: Optional[Mapping[str, Any]] = None) -> int:
    """HSG 端口：`EUREKA_HSG_PORT` 合法值优先，否则 `8779 + EUREKA_SPECTRUM_OFFSET`
    （与 `full_mode_ports()` 的 hsg 口径一致）。"""
    source = _env(env)
    raw = source.get(HSG_ENV_KEY)
    if raw is not None and str(raw).strip() != "":
        try:
            return max(1, int(str(raw).strip()))
        except (TypeError, ValueError):
            pass
    return max(1, int(HSG_PATHS["default_port"]) + parse_offset(env))


def hsg_state_path(port: int, env: Optional[Mapping[str, Any]] = None) -> str:
    """HSG 状态文件（每端口唯一；env HSG_STATE_DIR > HSG_DATA_DIR > userData/hsg）。"""
    source = _env(env)
    state_dir = str(source.get("EUREKA_HSG_STATE_DIR") or "").strip()
    if not state_dir:
        state_dir = str(source.get("EUREKA_HSG_DATA_DIR") or "").strip()
    if not state_dir:
        state_dir = _data_subdir("hsg", env) or HSG_PATHS["state_dir"]
    return os.path.join(os.path.abspath(os.path.expanduser(state_dir)),
                        f"hsg_{int(port)}.json")


def hsg_guard_paths(env: Optional[Mapping[str, Any]] = None) -> Dict[str, str]:
    """HSG 独立守护落点（缺省 + HSG_DATA_DIR/userData 派生 + env 覆盖）。"""
    source = _env(env)
    defaults: Dict[str, str] = dict(HSG_GUARD_PATHS)
    base_dir = str(source.get("EUREKA_HSG_DATA_DIR") or "").strip()
    base_dir = (os.path.abspath(os.path.expanduser(base_dir)) if base_dir
                else _data_subdir("hsg", env))
    if base_dir:
        defaults = _derive_paths(HSG_GUARD_PATHS, base_dir)
    return _resolve_paths(defaults, HSG_GUARD_ENV_KEYS, env)


def cui_guard_paths(env: Optional[Mapping[str, Any]] = None) -> Dict[str, str]:
    """CUI 独立守护落点（缺省 + CUI_DATA_DIR/userData 派生 + env 覆盖）。"""
    source = _env(env)
    defaults: Dict[str, str] = dict(CUI_GUARD_PATHS)
    base_dir = str(source.get("EUREKA_CUI_DATA_DIR") or "").strip()
    if not base_dir:
        base_dir = _data_subdir("cui", env)
    if base_dir:
        defaults = _derive_paths(CUI_GUARD_PATHS, os.path.abspath(os.path.expanduser(base_dir)))
    return _resolve_paths(defaults, CUI_GUARD_ENV_KEYS, env)


def aux_thresholds(name: str,
                   env: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    """HSG/CUI 守护阈值（缺省 + `EUREKA_<NAME>_GUARD_*` env 覆盖）。

    数值键：miss_threshold / poll_interval_s / max_restarts_per_window /
    restart_window_s / stable_reset_s / ward_startup_grace_s / status_stale_s。
    """
    key = str(name).strip().lower()
    if key not in AUX_GUARDIAN_THRESHOLDS:
        raise ValueError(f"unknown aux guardian: {name!r}")
    base = dict(AUX_GUARDIAN_THRESHOLDS[key])
    prefix = "EUREKA_%s_GUARD_" % key.upper()
    for field, default in list(base.items()):
        if field == "restart_backoff_s":
            continue
        raw = _env(env).get(prefix + field.upper())
        if raw is None or str(raw).strip() == "":
            continue
        try:
            base[field] = float(str(raw).strip())
        except (TypeError, ValueError):
            pass
    return base


def cui_data_dir(env: Optional[Mapping[str, Any]] = None,
                 tag: Optional[str] = None,
                 offset: int = 0,
                 isolation: Optional[str] = None) -> str:
    """CUI 共享数据目录解析（单点）。

    - `shared`（默认）：共享缺省 `CUI_SHARED_DATA_DIR`；**真正的自定义覆盖**
      （`EUREKA_CUI_DATA_DIR` 且不在 `runtime/instances/` 下）优先。
    - `full`：`<project>/runtime/instances/<tag>/cui`（按实例派生）。

    说明：显式 env 若仍指向旧的实例私有目录（含 `runtime/instances/` 或
    `test_reports/instances/`），在 shared 模式下**忽略**，避免把已过时的每实例目录当成共享目录。
    """
    src = _env(env)
    mode = isolation if isolation is not None else isolation_mode(src)
    if mode == "full":
        root = str(src.get("EUREKA_PROJECT_ROOT") or PROJECT_ROOT)
        tag_name = tag or str(src.get("EUREKA_INSTANCE_TAG") or f"dev-{int(offset)}")
        return os.path.join(root, "runtime", "instances", tag_name, "cui")
    override = str(src.get(CUI_DATA_DIR_ENV) or "").strip()
    if override:
        norm = os.path.normcase(os.path.abspath(override))
        instance_roots = [
            os.path.normcase(os.path.abspath(os.path.join(PROJECT_ROOT, "runtime", "instances"))),
            os.path.normcase(os.path.abspath(os.path.join(PROJECT_ROOT, "test_reports", "instances"))),
        ]
        if not any(norm == ir or norm.startswith(ir + os.sep) for ir in instance_roots):
            return norm
    base_dir = _data_subdir("cui", src)
    if base_dir:
        return os.path.abspath(base_dir)
    return os.path.abspath(CUI_SHARED_DATA_DIR)


def full_mode_ports(offset: int,
                    env: Optional[Mapping[str, Any]] = None) -> Dict[str, int]:
    """full 隔离模式的核/桥/HSG 端口 = base + offset（显式 env 优先）。"""
    offset = int(offset)
    ports = {
        "kernel": FULL_MODE_PORT_BASE["kernel"],
        "bridge": FULL_MODE_PORT_BASE["bridge"],
        "hsg": FULL_MODE_PORT_BASE["hsg"],
    }
    env_map = {"kernel": "EUREKA_PROKARYON_PORT", "bridge": "EUREKA_BRIDGE_PORT",
               "hsg": HSG_ENV_KEY}
    for name, base in list(ports.items()):
        raw = _env(env).get(env_map[name])
        if raw is not None and str(raw).strip() != "":
            try:
                ports[name] = int(str(raw).strip())
                continue
            except (TypeError, ValueError):
                pass
        ports[name] = int(base) + offset
    return ports


def instance_guard_env(root: str, tag: str) -> Dict[str, str]:
    """full 隔离：本实例独立的守护/寻址 env（核 lease/guard/lock、桥 sidecar/guard、truth DB）。

    全部落在 `<root>/runtime/instances/<tag>/` 下，确保两实例互不覆盖。
    """
    inst = os.path.join(root, "runtime", "instances", tag)
    kernel_dir = os.path.join(inst, "kernel")
    bridge_dir = os.path.join(inst, "bridge")
    f34_dir = os.path.join(inst, "f34")
    kernel_data = os.path.join(inst, "kernel-data")
    env = {
        "EUREKA_KERNEL_LEASE_PATH": os.path.join(kernel_dir, "kernel_instance.json"),
        "EUREKA_KERNEL_STANDALONE_GUARD_PATH": os.path.join(
            kernel_dir, "kernel_standalone_guard.json"),
        "EUREKA_KERNEL_LOCK_PATH": os.path.join(kernel_dir, "kernel_shared.lock"),
        "EUREKA_KERNEL_LAUNCH_LOCK_PATH": os.path.join(
            kernel_dir, "kernel_launch.lock"),
        "EUREKA_KERNEL_RESET_FLAG_PATH": os.path.join(
            kernel_dir, "kernel_guard_reset.flag"),
        "EUREKA_KERNEL_EVENTS_PATH": os.path.join(kernel_dir, "kernel_guardian_events.log"),
        "EUREKA_KERNEL_BIRTH_DIR": os.path.join(kernel_dir, "birth"),
        "EUREKA_KERNEL_STDOUT_PATH": os.path.join(kernel_dir, "kernel_stdout.log"),
        "EUREKA_KERNEL_STDERR_PATH": os.path.join(kernel_dir, "kernel_stderr.log"),
        "EUREKA_KERNEL_GUARD_STDOUT_PATH": os.path.join(
            kernel_dir, "kernel_guardian_stdout.log"),
        "EUREKA_KERNEL_GUARD_STDERR_PATH": os.path.join(
            kernel_dir, "kernel_guardian_stderr.log"),
        "EUREKA_BRIDGE_SIDECAR_PATH": os.path.join(bridge_dir, "bridge_instance.json"),
        "EUREKA_BRIDGE_STANDALONE_GUARD_PATH": os.path.join(
            bridge_dir, "bridge_standalone_guard.json"),
        "EUREKA_BRIDGE_STANDALONE_EVENTS": os.path.join(
            bridge_dir, "bridge_standalone_events.log"),
        "EUREKA_BRIDGE_STANDALONE_STDOUT": os.path.join(
            bridge_dir, "bridge_standalone_stdout.log"),
        "EUREKA_BRIDGE_STANDALONE_STDERR": os.path.join(
            bridge_dir, "bridge_standalone_stderr.log"),
        "EUREKA_TRUTH_DB": os.path.join(kernel_data, "truth_eureka.db"),
        # WP-A4：f34 守卫落点按实例派生——两实例互不串台（pidfile/heartbeat/
        # events/log/shared lock/grant）。
        "EUREKA_F34_GUARD_PIDFILE_PATH": os.path.join(f34_dir, "eureka_guard.pid"),
        "EUREKA_F34_GUARD_HEARTBEAT_PATH": os.path.join(f34_dir, "heartbeat.json"),
        "EUREKA_F34_GUARD_EVENTS_PATH": os.path.join(f34_dir, "events.jsonl"),
        "EUREKA_F34_GUARD_LOG_PATH": os.path.join(f34_dir, "eureka_guard.log"),
        "EUREKA_F34_GUARD_SHARED_LOCK_PATH": os.path.join(
            f34_dir, "f34_shared.lock"),
        # WP-A4b：每实例 agents.db——避免 full 隔离下 f34_e auto-discovery
        # 映射到人类 agents.db（路径可派生，不要求文件已存在）。
        "EUREKA_F34_AGENTS_DB": os.path.join(
            inst, "userData", "Data", "agents.db"),
        "EUREKA_TIME_WALL_GRANT_PATH": os.path.join(
            f34_dir, "time_wall_grants.json"),
        # G3 命令树收割审计（每实例，避免多开互相覆盖）。
        "EUREKA_BASH_KILL_AUDIT_PATH": os.path.join(
            inst, "bash_kills.jsonl"),
        # W3 长墙 B：madoka 状态源按实例派生（full 隔离不得读全局 chatbox state）。
        "EUREKA_MADOKA_STATE_PATH": os.path.join(inst, "madoka_state.json"),
        "EUREKA_MADOKA_AUDIT_PATH": os.path.join(
            inst, "madoka_state_events.jsonl"),
        # 2026-12-04：HSG/CUI 独立守护在 full 隔离下按实例派生（shared 各 1 份）。
        "EUREKA_HSG_GUARD_PATH": os.path.join(
            inst, "hsg", "hsg_standalone_guard.json"),
        "EUREKA_HSG_GUARD_LOCK_PATH": os.path.join(
            inst, "hsg", "hsg_standalone.lock"),
        "EUREKA_HSG_GUARD_LAUNCH_LOCK_PATH": os.path.join(
            inst, "hsg", "hsg_launch.lock"),
        "EUREKA_HSG_GUARD_EVENTS_PATH": os.path.join(
            inst, "hsg", "hsg_guardian_events.log"),
        "EUREKA_HSG_WARD_STDOUT_PATH": os.path.join(
            inst, "hsg", "hsg_ward_stdout.log"),
        "EUREKA_HSG_WARD_STDERR_PATH": os.path.join(
            inst, "hsg", "hsg_ward_stderr.log"),
        "EUREKA_HSG_GUARD_STDOUT_PATH": os.path.join(
            inst, "hsg", "hsg_guardian_stdout.log"),
        "EUREKA_HSG_GUARD_STDERR_PATH": os.path.join(
            inst, "hsg", "hsg_guardian_stderr.log"),
        "EUREKA_CUI_GUARD_PATH": os.path.join(
            inst, "cui", "cui_standalone_guard.json"),
        "EUREKA_CUI_GUARD_LOCK_PATH": os.path.join(
            inst, "cui", "cui_standalone.lock"),
        "EUREKA_CUI_GUARD_LAUNCH_LOCK_PATH": os.path.join(
            inst, "cui", "cui_launch.lock"),
        "EUREKA_CUI_GUARD_EVENTS_PATH": os.path.join(
            inst, "cui", "cui_guardian_events.log"),
        "EUREKA_CUI_WARD_STDOUT_PATH": os.path.join(
            inst, "cui", "cui_ward_stdout.log"),
        "EUREKA_CUI_WARD_STDERR_PATH": os.path.join(
            inst, "cui", "cui_ward_stderr.log"),
        "EUREKA_CUI_GUARD_STDOUT_PATH": os.path.join(
            inst, "cui", "cui_guardian_stdout.log"),
        "EUREKA_CUI_GUARD_STDERR_PATH": os.path.join(
            inst, "cui", "cui_guardian_stderr.log"),
        "EUREKA_CUI_DATA_DIR": os.path.join(inst, "cui"),
    }
    return env


__all__ = [
    "MODULE_DIR", "MODULES_DIR", "PROJECT_ROOT", "DATA_LOGS_DIR",
    "RUNTIME_DIR", "TEST_REPORTS_DIR", "INSTANCES_DIR",
    "CANONICAL_KERNEL_PORT", "KERNEL_PORT_RANGE", "FULL_MODE_PORT_BASE",
    "GUARDIAN_THRESHOLDS", "THRESHOLD_RATIONALE",
    "F34_THRESHOLDS", "GUARDIAN_PACING",
    "THRESHOLD_VERSION", "THRESHOLD_SOURCE", "threshold_version", "policy_thresholds",
    "KERNEL_PATHS", "BRIDGE_PATHS", "HSG_PATHS", "STOP_AUTHORITY",
    "AUX_GUARDIAN_THRESHOLDS", "HSG_GUARD_PATHS", "CUI_GUARD_PATHS",
    "CUI_SHARED_DATA_DIR", "HSG_GUARD_ENV_KEYS", "CUI_GUARD_ENV_KEYS",
    "KERNEL_BASE_URL_ENV", "CUI_DATA_DIR_ENV",
    "F34_EVIDENCE_DIR", "F34_PATHS",
    "MADOKA_STATE_ENV", "MADOKA_AUDIT_ENV", "MODULE3_DIR",
    "DEFAULT_MADOKA_STATE_PATH",
    "KERNEL_ENV_KEYS", "BRIDGE_ENV_KEYS", "HSG_ENV_KEY", "F34_ENV_KEYS",
    "ISOLATION_ENV", "LEASE_TTL_ENV", "USER_DATA_DIR_ENV", "ISOLATION_MODES",
    "user_data_dir", "env_int", "env_float", "isolation_mode", "parse_offset", "lease_ttl_ms",
    "kernel_miss_threshold", "bridge_miss_threshold", "lease_ttl_path",
    "kernel_paths", "bridge_paths", "f34_paths", "hsg_port", "hsg_state_path",
    "hsg_guard_paths", "cui_guard_paths", "aux_thresholds", "cui_data_dir",
    "full_mode_ports", "instance_guard_env", "seed_instance_madoka_state",
]
