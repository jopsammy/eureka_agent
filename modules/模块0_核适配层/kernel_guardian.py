# -*- coding: utf-8 -*-
"""共享核独立看护（f36 B2 · W2：看护本体 + lease 唯一写方）。

依据（只读）：
- `.trae/specs/f36-kernel-independence/ledger/D15_canonical_lease_ports.md`（D15）
- `.trae/specs/f36-kernel-independence/ledger/B0_design.md` §4.2~§4.9

职责（W2 写面）：
1. **lease 唯一写方**：原子写 `kernel_instance.json`（契约名 `kernel_sidecar`，
   `kind:"kernel_lease"`）；`runtime_ports` 仅作为下游只读投影，本文件不写。
2. **canonical 优先**：先试 4096；仅当 canonical 被**非本工程进程**占用时，按
   4096→4115 **升序取首个空闲口**回退，并记录 `fallback{used,reason,from}`。
3. **所有权谓词操作化**（B0 §4.9）：F1 可执行路径 / F2 配置根 / F3 进程创建时刻 +
   出生证 `test_reports/kernel_birth/<pid>.json`；三态判定
   `ours / foreign-kernel / non-kernel / undecidable`，不可判定 ⇒ fail-closed。
4. **全区间收养**：guard 重启且 lease 丢失时，4096→4115 逐口归属探测；发现本工程核
   （含回退口）⇒ 收养，不 spawn 第二核；多核 ⇒ `multi_kernel_anomaly`（不杀/不改 lease）。
5. **D5 有界重试**：前 5 次严格序列 `[0,2,5,10,30]` 秒 + 后 37 次每 300s = 42 次；
   耗尽 ⇒ quiesce + 每 poll 持续 `quiesced_alert`；连续健康 10 分钟计数归零。
6. **周期二核检测**：持有效 lease 时每 12 poll（默认 5s ⇒ ≈60s）单次 `netstat -ano`
   （deadline ≤1s），只报 anomaly，不杀。
7. **无窗/护栏**：核 spawn 走 `DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP |
   CREATE_NO_WINDOW` + stdin DEVNULL + stdio 落文件；spawn 硬底 avail ≥ 3072MB
   （6144MB 仅警告，不阻断；与 `EurekaRuntimeManager.RESOURCE_GATE_MB=3072` /
   `RESOURCE_WARN_MB=6144` 同源，目标机 8GB / 可用 3.5–4.1GB 必须允许 spawn）；
   自身 RSS > 1GB 时停手；所有循环有 deadline / 有界。
8. **健康判定（U-31，2026-11-16）**：单探 1s / 间隔 0.75s / 窗口 30s（`--probe-window` 或
   `EUREKA_KERNEL_PROBE_WINDOW_S` 可配置）/ 终止前 2×3s 最终确认 / 探测显式 no-proxy /
   失败显式落事件（`health_probe_fail` / `health_probe_exhausted`）；**禁止以「跳过健康检查」代替探测**。
9. **双后端策略化（A′ W1，2026-11-20）**：`build_strategy(backend)` 选策略——
   `opencode`（旧核，4096..4115，行为逐字不变）与 `prokaryon`（新核，canonical 23336，
   `sys.executable session/server.py --host/--port/--db`）。写平面健康（`half_dead`）与
   跨后端双核检测（任一后端见另一后端 ours ⇒ 不 spawn，emit anomaly，不杀）。

纪律：不修改 `bridge_guardian.py`（只读复用 `CrossProcessLock` / `emit_event` /
无窗常量）；不写 `runtime_ports`；不杀非本工程进程；`--stop` 精确单 PID、不树杀。

测试：`test_u0_kernel_guardian.py`（fake spawn / health / port scan；不触真实 4096/8770）。
"""
from __future__ import annotations

import argparse
import ctypes
import datetime as _dt
import hashlib
import json
import os
import subprocess
import sys
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

try:  # 包导入（`python -m 模块0_核适配层.kernel_guardian`）
    from . import guardian_config as _gc
except ImportError:  # 直接脚本 / 测试把模块目录加入 sys.path 后 `import kernel_guardian`
    import guardian_config as _gc

_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_ROOT = os.path.dirname(_MODULES_DIR)

# ---- 规范端口 / 候选区间（D15：L0 canonical + L2 内部区间） ------------------------
CANONICAL_PORT = 4096
PORT_SCAN_LIMIT = 20
PORT_RANGE_END = CANONICAL_PORT + PORT_SCAN_LIMIT - 1  # 4115

# ---- 默认落点（B0 §4.3 / D15 §2.2；单点 = guardian_config） -----------------------
_KERNEL_PATHS = _gc.kernel_paths()
DEFAULT_LEASE_PATH = _KERNEL_PATHS["lease"]
DEFAULT_GUARD_PATH = _KERNEL_PATHS["guard_record"]
DEFAULT_LOCK_PATH = _KERNEL_PATHS["lock"]
DEFAULT_LAUNCH_LOCK_PATH = _KERNEL_PATHS["launch_lock"]
DEFAULT_RESET_FLAG_PATH = _KERNEL_PATHS["reset_flag"]
DEFAULT_EVENTS_PATH = _KERNEL_PATHS["events"]
DEFAULT_STDOUT_PATH = _KERNEL_PATHS["stdout"]
DEFAULT_STDERR_PATH = _KERNEL_PATHS["stderr"]
# launcher 自身（guard 进程）的 stdio 与核 stdio 分文件，避免日志互混
DEFAULT_GUARD_STDOUT_PATH = _KERNEL_PATHS["guard_stdout"]
DEFAULT_GUARD_STDERR_PATH = _KERNEL_PATHS["guard_stderr"]
DEFAULT_BIRTH_DIR = _KERNEL_PATHS["birth_dir"]

DEFAULT_KERNEL_BIN = os.path.join(
    _ROOT, "opencode", "packages", "opencode", "dist",
    "opencode-windows-x64", "bin", "opencode.exe")
DEFAULT_CONFIG_PATH = os.path.join(
    os.path.expanduser("~"), ".config", "opencode", "opencode.json")

# ---- 双后端（A′ W1）：opencode（旧核）/ prokaryon（新核，2026-11-17 起默认） ----------
# prokaryon 落点与 `start_dev.py:76-86` 同源（此处镜像常量，不 import start_dev，
# 避免把启动器副作用带进独立守护进程）。
BACKEND_OPENCODE = "opencode"
BACKEND_PROKARYON = "prokaryon"
BACKEND_AUTO = "auto"
KERNEL_BACKENDS: Tuple[str, ...] = (BACKEND_OPENCODE, BACKEND_PROKARYON)
PROKARYON_CANONICAL_PORT = 23336
PROKARYON_MODULE_DIR_NAME = "模块i_EurekaProkaryon"
PROKARYON_MODULE_DIR = os.path.join(_MODULES_DIR, PROKARYON_MODULE_DIR_NAME)
PROKARYON_SERVER = os.path.join(PROKARYON_MODULE_DIR, "session", "server.py")
PROKARYON_DEFAULT_TRUTH_DB = os.path.join(PROKARYON_MODULE_DIR, "data", "truth_eureka.db")
PROKARYON_DEFAULT_CONTRACT = os.path.join(
    PROKARYON_MODULE_DIR, "contracts", "provider_contract.json")
PROKARYON_DEFAULT_MODEL_REF = "deepseek/deepseek-v4-flash"
PROKARYON_KERNEL_DEFAULT_MODEL = "deepseek:deepseek-flash"
PROKARYON_KERNEL_MIRROR_LEGACY_LIMIT = "200"
# 写平面滞后上限（ms）；`EUREKA_KERNEL_WRITE_LAG_MS_MAX` 可覆盖。
DEFAULT_WRITE_LAG_MS_MAX = 30000

# W2 冻结的临时契约版本（O-2；W4 仅做 public/schema 公共落位）
LEASE_SCHEMA_VERSION = "1.0.0"
LEASE_SCHEMA_REV = "1.0.0"
LEASING_KIND = "kernel_lease"
GUARD_KIND = "kernel_standalone_guard"

# D5 / O-7：严格退避序列 + 有界 42 次
FAST_RETRY_DELAYS_S: Tuple[int, ...] = (0, 2, 5, 10, 30)
SLOW_RETRY_DELAY_S = 300
MAX_ATTEMPTS = 42
RETRY_RESET_HEALTHY_S = 600.0          # 连续健康 10 分钟 → 计数归零

# 资源护栏（§4.16 / B0 §八；2026-12-19 人类裁决：3072 硬底 / 6144 仅警告）
# 阈值来源：与 EurekaRuntimeManager.ts 的 RESOURCE_GATE_MB=3072 / RESOURCE_WARN_MB=6144
# 同源。目标机 8GB / 可用 3.5–4.1GB 必须允许 spawn——6144 作为硬门会把目标机永久拒之门外。
MIN_AVAIL_MB = 3072
MAX_GUARD_RSS_MB = 1024
MIN_SPAWN_AVAIL_MB = 3072
RESOURCE_WARN_MB = 6144
RESOURCE_POLICY_VERSION = 2

SECOND_KERNEL_SCAN_EVERY = 12          # 12 poll ≈ 60s（poll 默认 5s）
DEFAULT_POLL_INTERVAL_S = _gc.GUARDIAN_THRESHOLDS["kernel"]["poll_interval_s"]
DEFAULT_MISS_THRESHOLD = _gc.kernel_miss_threshold()
# C-3-C：本工程核 healthz 连续失败观察确认阈值。2026-12-15 G2 统一退役 reclaim：
# 仅用于观察/升级计数（`ours_unhealthy_confirm` / `fail_loud:ours_unhealthy_no_kill`），
# **不再据此终止存活核**（health miss ≠ death）。
OURS_UNHEALTHY_CONFIRM_THRESHOLD = 3
# U-31（2026-11-16 取证）：健康判定版本 2——短单探 + 低频 + 宽窗口 + 终止前最终确认 + no-proxy。
# 窗口标定：实测成功 spawn 就绪 1.15–1.61s（events 11-15/11-16）；故障期每次 15.79±0.05s
# 即到点判死（旧 15s 窗口无标定依据）。30s ≈ 就绪抖动上限 ×2；窗口内单探 1s、间隔 0.75s
# ⇒ 最多约 40 次探测 + 2 次最终确认（3s 超时），不会无限阻塞。
HEALTH_PROBE_POLICY_VERSION = "u31-probe/2"
DEFAULT_PROBE_WINDOW_S = 30.0
PROBE_ATTEMPT_TIMEOUT_S = 1.0
PROBE_INTERVAL_S = 0.75
FINAL_CONFIRM_ATTEMPTS = 2
FINAL_CONFIRM_TIMEOUT_S = 3.0
NETSTAT_DEADLINE_S = 1.0
PID_WAIT_DEADLINE_S = 2.0

# P4 起搏重连（2026-12-12 人类裁决）：探针瞬态失败有界退避重试（总 7 次 × 1s 间隔，固定）。
# 语义：慢 / 瞬态失败 ≠ 死——周期健康判定时对 `/api/health` 与 `/session/status` 的单次失败
# 先做有界重试，重试窗口内恢复即判健康；7 次仍失败才判 slow/unknown/degraded（交 P3 升级
# 人类路径，不 respawn / 不 terminate 活簇）。每次探测都是新建连接（urllib opener 每次新建）。
# 窗口标定：05:25 事故中业务面被大响应占持秒级到数十秒；1s × 6 ≈ 6s 重试窗，叠加单探超时
# （1s）≈ 单次判定约 13s，跨过常见瞬态抖动；7 次上限防无界（人指令 2026-12-12）。env 可覆盖。
PACING_RETRY_ATTEMPTS_ENV = "EUREKA_PACING_RETRY_ATTEMPTS"
PACING_RETRY_INTERVAL_ENV = "EUREKA_PACING_RETRY_INTERVAL_S"
DEFAULT_PACING_RETRY_ATTEMPTS = int(_gc.GUARDIAN_PACING["retry_attempts"])
DEFAULT_PACING_RETRY_INTERVAL_S = float(_gc.GUARDIAN_PACING["retry_interval_s"])


def _pacing_retry_attempts() -> int:
    try:
        value = int(str(os.environ.get(PACING_RETRY_ATTEMPTS_ENV, "")).strip())
    except (TypeError, ValueError):
        return DEFAULT_PACING_RETRY_ATTEMPTS
    return value if value >= 1 else 1


def _pacing_retry_interval_s() -> float:
    try:
        value = float(str(os.environ.get(PACING_RETRY_INTERVAL_ENV, "")).strip())
    except (TypeError, ValueError):
        return DEFAULT_PACING_RETRY_INTERVAL_S
    return value if value >= 0 else DEFAULT_PACING_RETRY_INTERVAL_S


# 核 env 消毒名单：实例偏移族 + 核寻址/配置（与 u0_bridge_standalone 同源，另加核口族）
INSTANCE_ENV_KEYS: Tuple[str, ...] = (
    "EUREKA_SPECTRUM_OFFSET",
    "EUREKA_INSTANCE_TAG",
    "EUREKA_SELF_ITERATION",
    "EUREKA_BRIDGE_SIDECAR_PATH",
    "EUREKA_BRIDGE_LOG_DIR",
    "EUREKA_BRIDGE_STDERR_PATH",
    "EUREKA_BRIDGE_GUARDIAN_EVENTS",
    "EUREKA_RUNTIME_PORTS_FILE",
    "EUREKA_LEDGER_PATH",
    "EUREKA_SUBMISSION_LEDGER_PATH",
    "EUREKA_DEV_USER_DATA",
    "EUREKA_WATCHER_HOST_ENTRY",
    "EUREKA_BRIDGE_BASE_URL",
    "EUREKA_BRIDGE_HOST",
    "EUREKA_BRIDGE_PORT",
    "EUREKA_BRIDGE_BIND_MODE",
    "EUREKA_KERNEL_PORT",
    "EUREKA_KERNEL_BASE_URL",
    "EUREKA_KERNEL_PORT_SOURCE",
    "EUREKA_KERNEL_CONFIG_PATH",
    "EUREKA_KERNEL_LEASE_PATH",
    "EUREKA_KERNEL_STANDALONE_GUARD_PATH",
    "PYTHONPATH",
    "HTTP_PROXY",
    "HTTPS_PROXY",
    "ALL_PROXY",
    "http_proxy",
    "https_proxy",
    "all_proxy",
)

# 打包态（EUREKA_USER_DATA_DIR 存在）时这些键是全局重定向，不是实例偏移族：
# 消毒保留它们，避免子进程回落到安装目录内的 dev 默认路径。
_RUNTIME_REDIRECT_ENV_KEYS: Tuple[str, ...] = (
    "EUREKA_BRIDGE_SIDECAR_PATH",
    "EUREKA_BRIDGE_LOG_DIR",
    "EUREKA_BRIDGE_STDERR_PATH",
    "EUREKA_RUNTIME_PORTS_FILE",
    "EUREKA_LEDGER_PATH",
    "EUREKA_SUBMISSION_LEDGER_PATH",
    "EUREKA_KERNEL_LEASE_PATH",
    "EUREKA_KERNEL_STANDALONE_GUARD_PATH",
)


def _runtime_redirect_active(source: Dict[str, str]) -> bool:
    return bool(str(source.get("EUREKA_USER_DATA_DIR") or "").strip())


def _strip_instance_env(env: Dict[str, str], source: Dict[str, str]) -> None:
    preserve = _runtime_redirect_active(source)
    for key in INSTANCE_ENV_KEYS:
        if preserve and key in _RUNTIME_REDIRECT_ENV_KEYS:
            continue
        env.pop(key, None)


def _resolve_truth_db(truth_db: Optional[str] = None,
                      env: Optional[Dict[str, str]] = None) -> str:
    """prokaryon truth DB：显式参数 > EUREKA_TRUTH_DB > userData 派生 > 模块默认。"""
    if truth_db:
        return truth_db
    source = dict(os.environ if env is None else env)
    explicit = str(source.get("EUREKA_TRUTH_DB") or "").strip()
    if explicit:
        return explicit
    user_data = str(source.get("EUREKA_USER_DATA_DIR") or "").strip()
    if user_data:
        return os.path.join(os.path.abspath(os.path.expanduser(user_data)),
                            "kernel", "truth_eureka.db")
    return PROKARYON_DEFAULT_TRUTH_DB


_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
_DETACHED_FLAGS = (
    (subprocess.DETACHED_PROCESS                # 0x00000008
     | subprocess.CREATE_NEW_PROCESS_GROUP      # 0x00000200
     | subprocess.CREATE_NO_WINDOW)             # 0x08000000
    if os.name == "nt" else 0
)

OWNER_OURS = "ours"
OWNER_FOREIGN_KERNEL = "foreign_kernel"
OWNER_NON_KERNEL = "non_kernel"
OWNER_UNDECIDABLE = "undecidable"


# ============================================================================
# 基础工具
# ============================================================================


def _now_iso() -> str:
    return _dt.datetime.now().astimezone().isoformat()


def atomic_write_json(path: str, payload: Dict[str, Any]) -> bool:
    """原子写 JSON（`.tmp` → `os.replace`）；失败返回 False，不抛。"""
    if not path:
        return False
    tmp = path + ".tmp"
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
        return True
    except OSError:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass
        return False


def read_json(path: str) -> Optional[dict]:
    """读 JSON；缺席/损坏/非对象 → None（不伪造）。"""
    if not path:
        return None
    try:
        with open(path, "r", encoding="utf-8") as fh:
            obj = json.load(fh)
    except (OSError, ValueError):
        return None
    return obj if isinstance(obj, dict) else None


def remove_file(path: str) -> bool:
    try:
        os.remove(path)
        return True
    except FileNotFoundError:
        return False
    except OSError:
        return False


def pid_alive(pid: Any) -> bool:
    """进程存活（Windows OpenProcess + GetExitCodeProcess；POSIX os.kill(0)）。"""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    if os.name == "nt":
        process_query_limited_information = 0x1000
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(process_query_limited_information, False, pid)
        if not handle:
            return False
        try:
            code = ctypes.c_ulong()
            ok = kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
            return bool(ok) and code.value == 259  # STILL_ACTIVE
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def stop_pid(pid: Any, *, tree: bool = False) -> bool:
    """精确终止单进程。`tree=True` 仅用于**同一已核验 PID** 的受控 `/T`（D10=B）。

    `--stop` 与默认路径一律 `tree=False`，不做树杀。
    """
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0 or pid == os.getpid():
        return False
    if os.name == "nt":
        cmd = ["taskkill", "/PID", str(pid), "/F"]
        if tree:
            cmd.append("/T")
        result = subprocess.run(cmd, capture_output=True, creationflags=_NO_WINDOW)
        return result.returncode == 0
    import signal

    try:
        os.kill(pid, signal.SIGTERM)
        return True
    except OSError:
        return False


def wait_pid_dead(pid: int, timeout_s: float = PID_WAIT_DEADLINE_S,
                  *, sleep_fn: Callable[[float], None] = time.sleep,
                  now_fn: Callable[[], float] = time.time,
                  alive_fn: Callable[[Any], bool] = pid_alive) -> bool:
    deadline = now_fn() + timeout_s
    while now_fn() < deadline:
        if not alive_fn(pid):
            return True
        sleep_fn(0.1)
    return not alive_fn(pid)


def default_available_mb() -> Optional[int]:
    """系统可用内存（MB）；取不到 → None（不据此误拒 spawn）。"""
    try:
        import psutil  # type: ignore
        return int(psutil.virtual_memory().available // (1024 * 1024))
    except Exception:
        pass
    if os.name == "nt":
        try:
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            status = MEMORYSTATUSEX()
            status.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return int(status.ullAvailPhys // (1024 * 1024))
        except Exception:
            pass
    return None


def current_rss_mb() -> Optional[int]:
    try:
        import psutil  # type: ignore
        return int(psutil.Process(os.getpid()).memory_info().rss // (1024 * 1024))
    except Exception:
        return None


def sha256_file(path: Optional[str]) -> Optional[str]:
    if not path:
        return None
    try:
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return None


def _norm_path(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    try:
        return os.path.normcase(os.path.realpath(os.path.expanduser(value)))
    except OSError:
        return os.path.normcase(value)


# ---- 跨进程锁 / 事件（只读复用 bridge_guardian；缺失则 fail-loud） -------------------


def _load_bridge_guardian():
    if _ROOT not in sys.path:
        sys.path.insert(0, _ROOT)
    import bridge_guardian  # noqa: WPS433 —— 只读复用，避免语义漂移
    return bridge_guardian


try:
    _BG = _load_bridge_guardian()
except Exception:  # pragma: no cover - 仅在异常部署形态出现
    _BG = None


def _default_lock_factory(path: str):
    if _BG is None:
        raise RuntimeError("bridge_guardian 不可用（PYTHONPATH 缺少工程根？）")
    return _BG.CrossProcessLock(path)


def emit_event(events_path: str, log_fn: Optional[Callable[[str, str], None]],
               event: str, level: str = "INFO", **fields: Any) -> None:
    if _BG is not None:
        try:
            _BG.emit_event(events_path, log_fn, event, level, **fields)
            return
        except Exception:
            pass
    rec = {"ts": _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S,%f")[:-3],
           "event": event, "level": level}
    rec.update(fields)
    try:
        os.makedirs(os.path.dirname(events_path), exist_ok=True)
        with open(events_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except OSError:
        pass
    if log_fn:
        try:
            log_fn("[kernel-guardian] " + json.dumps(rec, ensure_ascii=False), level)
        except Exception:
            pass


# ============================================================================
# 路径与 lease 载荷
# ============================================================================


@dataclass
class GuardPaths:
    lease: str = DEFAULT_LEASE_PATH
    guard_record: str = DEFAULT_GUARD_PATH
    lock: str = DEFAULT_LOCK_PATH
    launch_lock: str = DEFAULT_LAUNCH_LOCK_PATH
    reset_flag: str = DEFAULT_RESET_FLAG_PATH
    events: str = DEFAULT_EVENTS_PATH
    birth_dir: str = DEFAULT_BIRTH_DIR
    stdout: str = DEFAULT_STDOUT_PATH
    stderr: str = DEFAULT_STDERR_PATH
    guard_stdout: str = DEFAULT_GUARD_STDOUT_PATH
    guard_stderr: str = DEFAULT_GUARD_STDERR_PATH


def build_lease_payload(
    *,
    lease_id: str,
    guard_pid: int,
    kernel_pid: Optional[int],
    actual_port: Optional[int],
    config_path: Optional[str],
    config_hash: Optional[str],
    adopted: bool,
    fallback_used: bool,
    fallback_reason: Optional[str],
    fallback_from: Optional[int],
    state: str,
    generation: int,
    guard_seq: int,
    started_at: Optional[str],
    canonical_port: int = CANONICAL_PORT,
    identity: Optional[dict] = None,
    anomaly: Optional[str] = None,
) -> Dict[str, Any]:
    """lease 载荷。`pid` = D15 规范字段；`kernelPid` = W2 任务要求的同值冻结别名。"""
    now = _now_iso()
    return {
        "schemaVersion": LEASE_SCHEMA_VERSION,
        "kind": LEASING_KIND,
        "leaseSchemaRev": LEASE_SCHEMA_REV,
        "leaseId": lease_id,
        "guardPid": int(guard_pid),
        "pid": kernel_pid,
        "kernelPid": kernel_pid,
        "kernelHost": "127.0.0.1",
        "actualPort": actual_port,
        "canonicalPort": int(canonical_port),
        "kernelBaseUrl": ("http://127.0.0.1:%d" % actual_port) if actual_port else None,
        "configPath": config_path,
        "configHash": config_hash,
        "startedAt": started_at or now,
        "boundAtMs": int(time.time() * 1000),
        "state": state,
        "adopted": bool(adopted),
        "fallback": {
            "used": bool(fallback_used),
            "reason": fallback_reason if fallback_used else None,
            "from": fallback_from if fallback_used else None,
        },
        "generation": int(generation),
        "guardSeq": int(guard_seq),
        "asOf": now,
        "identity": identity,
        "anomaly": anomaly,
    }


def read_lease(path: str) -> Optional[dict]:
    obj = read_json(path)
    if obj is None:
        return None
    if obj.get("kind") != LEASING_KIND:
        return None
    return obj


# ============================================================================
# 所有权谓词（B0 §4.9 操作化）
# ============================================================================


def _win_process_image_path(pid: int) -> Optional[str]:
    if os.name != "nt":
        return None
    try:
        process_query_limited_information = 0x1000
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(process_query_limited_information, False, pid)
        if not handle:
            return None
        try:
            size = ctypes.c_ulong(32768)
            buf = ctypes.create_unicode_buffer(32768)
            ok = kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size))
            return buf.value if ok else None
        finally:
            kernel32.CloseHandle(handle)
    except Exception:
        return None


def _win_process_create_time(pid: int) -> Optional[float]:
    if os.name != "nt":
        return None
    try:
        process_query_limited_information = 0x1000
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(process_query_limited_information, False, pid)
        if not handle:
            return None
        try:
            class FILETIME(ctypes.Structure):
                _fields_ = [("dwLowDateTime", ctypes.c_ulong),
                            ("dwHighDateTime", ctypes.c_ulong)]

            creation, exit_t, kernel_t, user_t = (FILETIME(), FILETIME(), FILETIME(), FILETIME())
            ok = kernel32.GetProcessTimes(
                handle, ctypes.byref(creation), ctypes.byref(exit_t),
                ctypes.byref(kernel_t), ctypes.byref(user_t))
            if not ok:
                return None
            value = (creation.dwHighDateTime << 32) | creation.dwLowDateTime
            return value / 1e7 - 11644473600.0
        finally:
            kernel32.CloseHandle(handle)
    except Exception:
        return None


def get_process_exe(pid: int) -> Optional[str]:
    try:
        import psutil  # type: ignore
        return psutil.Process(pid).exe()
    except Exception:
        pass
    return _win_process_image_path(pid)


def get_process_create_time(pid: int) -> Optional[float]:
    value = _win_process_create_time(pid)
    if value is not None:
        return value
    try:
        import psutil  # type: ignore
        return float(psutil.Process(pid).create_time())
    except Exception:
        return None


def get_process_cmdline(pid: int) -> Optional[List[str]]:
    try:
        import psutil  # type: ignore
        return list(psutil.Process(pid).cmdline())
    except Exception:
        return None


@dataclass
class OwnershipResult:
    verdict: str
    fields: Dict[str, str] = field(default_factory=lambda: {"F1": "?", "F2": "?", "F3": "?"})
    exe_path: Optional[str] = None
    reason: str = ""
    config_drifted: bool = False
    identity_degraded: bool = False

    def as_dict(self) -> Dict[str, Any]:
        return {
            "verdict": self.verdict,
            "fields": dict(self.fields),
            "exePath": self.exe_path,
            "reason": self.reason,
            "configDrifted": self.config_drifted,
            "identityDegraded": self.identity_degraded,
        }


class OwnershipPredicate:
    """三字段三态判定（B0 §4.9.2 / §4.9.3 的 12 类归并）。

    F1 = 可执行路径（内在不可变，负向**否决**）
    F2 = 配置根（可变工件，**只作佐证，单独为负不否决**）
    F3 = 进程创建时刻 vs 出生证（内在不可变，负向**否决** = PID 复用）
    全不可得 / 仅单字段正向 ⇒ `undecidable`（fail-closed）。
    """

    def __init__(
        self,
        *,
        expected_exe: Optional[str] = None,
        config_path: Optional[str] = None,
        birth_dir: str = DEFAULT_BIRTH_DIR,
        lease_reader: Optional[Callable[[], Optional[dict]]] = None,
        exe_getter: Callable[[int], Optional[str]] = get_process_exe,
        create_time_getter: Callable[[int], Optional[float]] = get_process_create_time,
        cmdline_getter: Callable[[int], Optional[List[str]]] = get_process_cmdline,
        pid_alive_fn: Callable[[Any], bool] = pid_alive,
    ) -> None:
        self.expected_exe = expected_exe or os.environ.get("EUREKA_KERNEL_BIN") or DEFAULT_KERNEL_BIN
        self.config_path = config_path
        self.birth_dir = birth_dir
        self.lease_reader = lease_reader or (lambda: None)
        self.exe_getter = exe_getter
        self.create_time_getter = create_time_getter
        self.cmdline_getter = cmdline_getter
        self.pid_alive_fn = pid_alive_fn

    def birth_path(self, pid: int) -> str:
        return os.path.join(self.birth_dir, "%s.json" % pid)

    def read_birth(self, pid: int) -> Optional[dict]:
        return read_json(self.birth_path(pid))

    def _read_config_root(self, pid: int, birth: Optional[dict],
                          lease: Optional[dict]) -> str:
        sources: List[str] = []
        if birth:
            for key in ("configPath",):
                value = birth.get(key)
                if value:
                    sources.append(value)
            xdg = birth.get("xdgRoots")
            if isinstance(xdg, dict):
                sources.extend([v for v in xdg.values() if isinstance(v, str) and v])
        cmdline = self.cmdline_getter(pid) or []
        for i, token in enumerate(cmdline):
            if token in ("--config", "--cwd") and i + 1 < len(cmdline):
                sources.append(cmdline[i + 1])
            elif token.startswith("--config=") or token.startswith("--cwd="):
                sources.append(token.split("=", 1)[1])
        if lease and lease.get("pid") == pid and lease.get("configPath"):
            sources.append(str(lease["configPath"]))
        if not sources:
            return "?"
        expected = _norm_path(self.config_path)
        if expected is None:
            return "?"
        for value in sources:
            if _norm_path(value) == expected:
                return "+"
        return "-"

    def _evaluate_f2(self, pid: int, birth: Optional[dict],
                     lease: Optional[dict]) -> str:
        """F2 判据钩子（opencode = 配置根；prokaryon 覆写为命令行身份）。"""
        return self._read_config_root(pid, birth, lease)

    def evaluate(self, pid: int) -> OwnershipResult:
        try:
            pid = int(pid)
        except (TypeError, ValueError):
            return OwnershipResult(OWNER_NON_KERNEL, reason="invalid_pid")

        # 2026-12-29 评审（P0）：pid<=0 是「占用者不可判定」占位（POSIX 非 root 拿不到
        # 属主 pid 时为 0），不是「已死的非本工程进程」。必须返回 UNDECIDABLE（fail-closed），
        # 否则会走 OWNER_NON_KERNEL → 被当成外部占口 → fallback spawn 第二核 / fail_loud。
        if pid <= 0:
            return OwnershipResult(OWNER_UNDECIDABLE, reason="pid_unavailable")

        if not self.pid_alive_fn(pid):
            return OwnershipResult(OWNER_NON_KERNEL, reason="pid_not_alive")

        fields = {"F1": "?", "F2": "?", "F3": "?"}
        exe = self.exe_getter(pid)
        if exe:
            expected_norm = _norm_path(self.expected_exe)
            fields["F1"] = "+" if _norm_path(exe) == expected_norm else "-"

        birth = self.read_birth(pid)
        created = self.create_time_getter(pid)
        if created is not None and birth and birth.get("createdAtMs"):
            try:
                delta = abs(created - (float(birth["createdAtMs"]) / 1000.0))
                fields["F3"] = "+" if delta <= 2.0 else "-"
            except (TypeError, ValueError):
                fields["F3"] = "?"
        # 无出生证时 create_time 无可比对象 ⇒ F3 仍为 "?"（不可正向）

        lease = self.lease_reader()
        fields["F2"] = self._evaluate_f2(pid, birth, lease)

        # R1 决定性否决：exe 可取且 ≠ 期望
        if fields["F1"] == "-":
            basename = os.path.basename(exe or "").lower()
            verdict = OWNER_FOREIGN_KERNEL if "opencode" in basename else OWNER_NON_KERNEL
            return OwnershipResult(verdict, fields, exe_path=exe, reason="exe_mismatch")
        # R2 决定性否决：出生证存在且创建时刻偏差 > 2s（PID 复用）
        if fields["F3"] == "-":
            return OwnershipResult(OWNER_NON_KERNEL, fields, exe_path=exe, reason="pid_reuse")
        # 正向判定（对齐 §4.9.3 矩阵 1/2/3/4/7 行）：
        #   F1+ ∧ (F3+ ∨ F2+)  ⇒ ours（F2- ∧ F3+ = configDrifted；F3? = degraded）
        #   F1? ∧ F2+ ∧ F3+    ⇒ ours（degraded）
        # 其余（5/6/8/9/10 行）⇒ 不可判定 fail-closed。
        if fields["F1"] == "+" and (fields["F3"] == "+" or fields["F2"] == "+"):
            return OwnershipResult(
                OWNER_OURS, fields, exe_path=exe,
                reason="f1_plus_support",
                config_drifted=fields["F2"] == "-",
                identity_degraded=(fields["F2"] != "+" or fields["F3"] != "+"))
        if fields["F1"] == "?" and fields["F2"] == "+" and fields["F3"] == "+":
            return OwnershipResult(
                OWNER_OURS, fields, exe_path=exe,
                reason="f2_f3_positive", identity_degraded=True,
                config_drifted=False)
        # R5 其余 ⇒ 不可判定 fail-closed
        return OwnershipResult(OWNER_UNDECIDABLE, fields, exe_path=exe,
                               reason="insufficient_identity")


def _cmdline_flag_value(cmdline: List[str], flag: str) -> Optional[str]:
    """从 argv 取 `--flag value` / `--flag=value` 的值；缺失 → None。"""
    for i, token in enumerate(cmdline):
        token = str(token)
        if token == flag and i + 1 < len(cmdline):
            return str(cmdline[i + 1])
        if token.startswith(flag + "="):
            return token.split("=", 1)[1]
    return None


class ProkaryonOwnershipPredicate(OwnershipPredicate):
    """prokaryon（新核）所有权谓词——复用 F1/F2/F3 三态与旧 verdict 常量。

    - F1+ ⇔ `norm(exe) == norm(sys.executable)`（新核以 python 运行 `session/server.py`）
    - F2+ ⇔ cmdline 同时含模块目录名、`session/server.py`、`--port <canonical>`；
      若 `truth_db` 已配置且 cmdline 含 `--db`，其值须 `norm` 相等
    - F3 沿用出生证 createTime（与旧谓词同一实现）

    判定矩阵与旧谓词逐字一致（F1− ⇒ basename 含 opencode = foreign_kernel，否则
    non_kernel；F1+ ∧ (F3+ ∨ F2+) ⇒ ours；F1? ∧ F2+ ∧ F3+ ⇒ ours degraded；其余
    undecidable）。
    """

    def __init__(
        self,
        *,
        expected_exe: Optional[str] = None,
        canonical_port: int = PROKARYON_CANONICAL_PORT,
        truth_db: Optional[str] = None,
        module_dir_name: str = PROKARYON_MODULE_DIR_NAME,
        **kwargs: Any,
    ) -> None:
        kwargs.pop("config_path", None)  # prokaryon 不以 opencode 配置根作佐证
        super().__init__(expected_exe=expected_exe or sys.executable, **kwargs)
        self.canonical_port = int(canonical_port)
        self.truth_db = truth_db
        self.module_dir_name = module_dir_name

    def _evaluate_f2(self, pid: int, birth: Optional[dict],
                     lease: Optional[dict]) -> str:
        cmdline_raw = self.cmdline_getter(pid)
        if not cmdline_raw:
            return "?"
        cmdline = [str(part) for part in cmdline_raw]
        joined = " ".join(cmdline).replace("\\", "/")
        if self.module_dir_name not in joined:
            return "-"
        if "session/server.py" not in joined:
            return "-"
        port_value = _cmdline_flag_value(cmdline, "--port")
        try:
            if port_value is None or int(port_value) != self.canonical_port:
                return "-"
        except (TypeError, ValueError):
            return "-"
        db_value = _cmdline_flag_value(cmdline, "--db")
        if self.truth_db and db_value is not None:
            if _norm_path(db_value) != _norm_path(self.truth_db):
                return "-"
        return "+"


# ============================================================================
# D5 重试预算（纯逻辑，供 fake clock 测试）
# ============================================================================


class RetryBudget:
    """42 次有界重试预算（前 5 快按严格序列，后 37 慢每 5 分钟）。"""

    def __init__(self) -> None:
        self.total = 0
        self.fast_used = 0
        self.slow_used = 0
        self.quiesced = False
        self.healthy_since: Optional[float] = None

    def delay_for_next_attempt(self) -> Optional[int]:
        if self.quiesced:
            return None
        if self.total < len(FAST_RETRY_DELAYS_S):
            return FAST_RETRY_DELAYS_S[self.total]
        return SLOW_RETRY_DELAY_S

    def record_failure(self) -> bool:
        """记录一次失败尝试；返回是否已耗尽（quiesced）。"""
        if self.quiesced:
            return True
        self.total += 1
        self.fast_used = min(self.total, len(FAST_RETRY_DELAYS_S))
        self.slow_used = max(0, self.total - len(FAST_RETRY_DELAYS_S))
        if self.total >= MAX_ATTEMPTS:
            self.quiesced = True
        return self.quiesced

    def mark_healthy(self, now: float) -> bool:
        """连续健康计时；满 10 分钟归零。返回本次是否发生归零。"""
        if self.healthy_since is None:
            self.healthy_since = now
            return False
        if now - self.healthy_since >= RETRY_RESET_HEALTHY_S:
            self.total = 0
            self.fast_used = 0
            self.slow_used = 0
            self.quiesced = False
            self.healthy_since = now
            return True
        return False

    def mark_unhealthy(self) -> None:
        self.healthy_since = None

    def snapshot(self) -> Dict[str, Any]:
        return {
            "fastUsed": self.fast_used,
            "slowUsed": self.slow_used,
            "total": self.total,
            "max": MAX_ATTEMPTS,
            "quiesced": self.quiesced,
            "nextDelayS": self.delay_for_next_attempt(),
        }


# ============================================================================
# 端口扫描 / 健康探针 / env 消毒
# ============================================================================


def parse_netstat_listeners(text: str,
                            ports: Optional[List[int]] = None) -> List[dict]:
    """解析 `netstat -ano` 的 LISTENING 行（**locale 无关**）。

    不依赖本地化的状态词（中文 Windows 下为「侦听」）：LISTENING 的判据 =
    远端端口为 0（`0.0.0.0:0` / `[::]:0`）。TIME_WAIT / ESTABLISHED 等远端
    端口非 0，自然排除。

    `ports=None` ⇒ 旧区间 4096–4115（**默认行为逐字不变**）；显式 `ports`
    时只保留集合内端口（prokaryon = `[canonical]`）。pid>0。
    """
    if ports is None:
        port_filter: Optional[set] = None
        low, high = CANONICAL_PORT, PORT_RANGE_END
    else:
        port_filter = {int(p) for p in ports}
        low, high = CANONICAL_PORT, PORT_RANGE_END
    seen = set()
    entries: List[dict] = []
    for line in (text or "").splitlines():
        parts = line.split()
        if len(parts) < 5 or parts[0].upper() not in ("TCP", "TCPV6"):
            continue
        try:
            local_port = int(parts[1].rsplit(":", 1)[1])
            foreign_port = int(parts[2].rsplit(":", 1)[1])
            pid = int(parts[4])
        except (IndexError, ValueError):
            continue
        if foreign_port != 0 or pid <= 0:
            continue
        if port_filter is not None:
            if local_port not in port_filter:
                continue
        elif not (low <= local_port <= high):
            continue
        key = (local_port, pid)
        if key in seen:
            continue
        seen.add(key)
        entries.append({"port": local_port, "pid": pid, "state": "LISTENING"})
    return entries


def default_port_scan(timeout_s: float = max(3.0, NETSTAT_DEADLINE_S),
                      *, ports: Optional[List[int]] = None) -> Optional[List[dict]]:
    """单次 `netstat -ano` 快照（一次调用，不逐口循环；deadline 默认 3s）。

    返回 `[{"port": int, "pid": int, "state": "LISTENING"}]`；`ports=None` ⇒ 仅
    4096–4115（**旧行为**），显式 `ports` ⇒ 只保留该集合（prokaryon = `[canonical]`）。
    IPv4/IPv6 同 (port,pid) 去重。失败 → None（调用方按不可判定处理）。

    **二进制捕获 + 显式 ANSI 解码**：实测 detached/sanitized 环境下 `text=True`
    偶发空输出（locale/编码边界），二进制 + `errors=replace` 更稳；状态词本地化
    由 `parse_netstat_listeners` 的远端端口=0 判据吸收。
    """
    if os.name != "nt":
        # Linux 移植（2026-12-25）：POSIX 分支用 psutil.net_connections 取
        # LISTEN 快照，语义与 Windows `netstat -ano` 版对齐：
        #   ports=None ⇒ 旧区间 4096–4115；显式 ports ⇒ 只保留该集合；
        #   IPv4/IPv6 同 (port,pid) 去重；失败 → None（不静默空表）。
        # 非 root 时非本用户进程的 pid 取不到（psutil 给 None）⇒ **保留 pid=0 占位**
        # （与 Windows netstat 版「丢弃 pid<=0」不同，是有意取舍）：
        #   `_identify(pid<=0)` / `OwnershipPredicate.evaluate(pid<=0)` 返回
        #   OWNER_UNDECIDABLE（fail-closed），startup_decision 落 `undecidable` 不放行；
        #   `lease_is_valid` 的 owner 比对忽略 pid<=0（不因「看不到 owner」误报 mismatch）；
        #   `_scan_cross_backend` 跳过 pid<=0（跨后端只报不杀）。
        # 2026-12-29 评审（P0）：旧版把 pid=0 直接送进 evaluate → pid_not_alive →
        # OWNER_NON_KERNEL，undecidable 永远到不了。现已在 evaluate/_identify 前置判定。
        # timeout_s（评审）：Linux 上 psutil.net_connections 会遍历 /proc/*/fd，无超时墙；
        # 用线程 + join(timeout) 包一层时限，超时按不可判定（None）返回。
        try:
            import psutil  # type: ignore
        except Exception:
            return None
        def _collect():
            try:
                return psutil.net_connections(kind="tcp")
            except Exception:
                return None
        conns = None
        if timeout_s and timeout_s > 0:
            import threading
            box = {}
            def _run():
                box["v"] = _collect()
            th = threading.Thread(target=_run, name="kg-port-scan", daemon=True)
            th.start()
            th.join(float(timeout_s))
            if th.is_alive():
                return None  # 超时：不可判定
            conns = box.get("v")
        else:
            conns = _collect()
        if conns is None:
            return None
        if conns is None:
            return None
        if ports is None:
            low, high = CANONICAL_PORT, PORT_RANGE_END
            port_filter: Optional[set] = None
        else:
            port_filter = {int(p) for p in ports}
            low, high = CANONICAL_PORT, PORT_RANGE_END
        seen = set()
        entries: List[dict] = []
        for c in conns:
            if c.status != "LISTEN":
                continue
            try:
                local_port = int(c.laddr.port)
                pid = int(c.pid) if c.pid is not None else 0
            except (AttributeError, TypeError, ValueError):
                continue
            if port_filter is not None:
                if local_port not in port_filter:
                    continue
            elif not (low <= local_port <= high):
                continue
            key = (local_port, pid)
            if key in seen:
                continue
            seen.add(key)
            entries.append({"port": local_port, "pid": pid, "state": "LISTENING"})
        return entries
    try:
        # 不用 -p tcp：需同时覆盖 TCP / TCPv6（IPv4/IPv6 双栈 owner 去重）
        result = subprocess.run(
            ["netstat", "-ano"],
            capture_output=True, timeout=timeout_s,
            creationflags=_NO_WINDOW,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    import locale
    encoding = locale.getpreferredencoding(False) or "utf-8"
    text = (result.stdout or b"").decode(encoding, "replace")
    return parse_netstat_listeners(text, ports=ports)


_NO_PROXY_OPENER: Any = None
_NO_PROXY_OPENER_LOCK = threading.Lock()


def _get_no_proxy_opener():
    """显式 no-proxy 的 urllib opener（U-31：不让 `HTTP(S)_PROXY/ALL_PROXY` 劫持回环探测）。"""
    global _NO_PROXY_OPENER
    if _NO_PROXY_OPENER is None:
        import urllib.request

        with _NO_PROXY_OPENER_LOCK:
            if _NO_PROXY_OPENER is None:
                _NO_PROXY_OPENER = urllib.request.build_opener(
                    urllib.request.ProxyHandler({}))
    return _NO_PROXY_OPENER


def default_kernel_health_probe(port: int, timeout_s: float = 2.0
                                ) -> Tuple[Optional[dict], Optional[str]]:
    """核健康探测（详细版）：返回 `(body, error)`；`body is None` 即不健康。

    - 显式 no-proxy（`ProxyHandler({})`），不受进程/系统代理影响；
    - 非 2xx 返回 `http_status:<code>`；异常返回 `"<ExcType>: <msg>"`（不静默）。
    - 200 + 非 JSON 体 → `{}`（仍判健康，与旧行为一致）。
    """
    url = "http://127.0.0.1:%d/api/health" % int(port)
    try:
        with _get_no_proxy_opener().open(url, timeout=timeout_s) as resp:
            if not (200 <= resp.status < 300):
                return None, "http_status:%s" % (resp.status,)
            try:
                body = json.loads(resp.read().decode("utf-8", "replace") or "{}")
            except ValueError:
                body = {}
            return (body if isinstance(body, dict) else {}), None
    except Exception as exc:  # noqa: BLE001 —— 失败原因必须回传给调用方记录
        return None, "%s: %s" % (type(exc).__name__, str(exc)[:200])


def default_kernel_health_fn(port: int, timeout_s: float = 2.0) -> Optional[dict]:
    """核健康 = `GET /api/health` 2xx（opencode serve 稳定端点；不是端口 LISTENING）。"""
    body, _error = default_kernel_health_probe(port, timeout_s)
    return body


def default_kernel_status_probe(port: int, timeout_s: float = 2.0
                                ) -> Tuple[Optional[dict], Optional[str]]:
    """深健康探测（P3，2026-12-12）：`GET /session/status` 往返。

    浅 `/api/health` 在核整体变慢时仍可能 200（观测通道=故障通道）；本探测是对**核业务面**
    的独立旁路采样。返回 `(body, error)`：`body is None` = 不可观测（timeout/503/
    ConnectionAborted）—**这是 unknown，不是死**，调用方不得据此 respawn/杀进程。

    - 显式 no-proxy（`ProxyHandler({})`）；
    - 非 2xx 返回 `http_status:<code>`；异常返回 `"<ExcType>: <msg>"`（不静默）；
    体积（2026-12-12 累积超载修复）：深探只需「端点真回」，故请求
    ``/session/status?busy_only=1``（只返 busy 子集），避免 1422 会话 ~74KB 响应在
    小通道上触发 ``IncompleteRead``（原每 30s 不可观测）。``busy_only`` 是核 add-only
    查询参数；缺该参数的旧核会忽略它、仍返全表（探测语义不变）。
    """
    url = "http://127.0.0.1:%d/session/status?busy_only=1" % int(port)
    try:
        with _get_no_proxy_opener().open(url, timeout=timeout_s) as resp:
            if not (200 <= resp.status < 300):
                return None, "http_status:%s" % (resp.status,)
            try:
                body = json.loads(resp.read().decode("utf-8", "replace") or "{}")
            except ValueError:
                body = {}
            return (body if isinstance(body, dict) else {}), None
    except Exception as exc:  # noqa: BLE001 —— 失败原因必须回传给调用方记录
        return None, "%s: %s" % (type(exc).__name__, str(exc)[:200])


def default_reconcile_orphans_post(port: int, timeout_s: float = 3.0) -> Dict[str, Any]:
    """模块17 R-1 / §六-4：重启（或首启）后触发核启动孤儿对账。

    向核 ``POST /session/reconcile-orphans``（主进程 RouterService 再扇出至各 shard）。
    有界超时（默认 3s）、显式 no-proxy、**绝不抛**（失败只回 dict，绝不阻断守护主循环）。
    """
    import urllib.request as _ur

    url = "http://127.0.0.1:%d/session/reconcile-orphans" % int(port)
    try:
        req = _ur.Request(url, data=b"{}", method="POST",
                          headers={"Content-Type": "application/json"})
        with _get_no_proxy_opener().open(req, timeout=timeout_s) as resp:
            if not (200 <= resp.status < 300):
                return {"ok": False, "status": int(resp.status)}
            try:
                body = json.loads(resp.read().decode("utf-8", "replace") or "{}")
            except ValueError:
                body = {}
            return body if isinstance(body, dict) else {"ok": True}
    except Exception as exc:  # noqa: BLE001 - 触发失败不影响核/守护
        return {"ok": False, "error": "%s: %s" % (type(exc).__name__, str(exc)[:200])}


def _wrap_legacy_health_fn(fn: Callable[[int], Optional[dict]]):
    """把注入的 port-only `health_fn` 适配为详细 probe（保留异常类型）。"""
    def _probe(port: int, timeout_s: float):
        try:
            return fn(int(port)), None
        except Exception as exc:  # noqa: BLE001
            return None, "%s: %s" % (type(exc).__name__, str(exc)[:200])
    return _probe


def sanitize_kernel_env(base_env: Dict[str, str], port: int,
                        config_path: Optional[str],
                        extra: Optional[Dict[str, Any]] = None) -> Dict[str, str]:
    """核子进程 env：剔实例偏移族 → 注入 extra → 强制共享核契约（D15 / D8）。"""
    source = {str(k): str(v) for k, v in dict(base_env).items()}
    env = dict(source)
    _strip_instance_env(env, source)
    # F701-a（人类裁决）：工具调度不设固定上限——即便调用方经 `--env`/父 env 传入旧上限键，
    # 也一律不向核子进程下发（代码默认 None；防止启动链把上限重新注入）。
    for _limit_key in ("EUREKA_TASK_MAX_DEPTH", "EUREKA_MAX_TOOL_ROUNDS",
                       "EUREKA_MAX_MODEL_CALLS"):
        env.pop(_limit_key, None)
    if extra:
        env.update({str(k): str(v) for k, v in extra.items()})
    env["EUREKA_KERNEL_PORT"] = str(int(port))
    if config_path:
        env["EUREKA_KERNEL_CONFIG_PATH"] = config_path
    env["OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS"] = "true"
    env["NO_PROXY"] = "*"
    # 共享核继承本机全局 XDG 根（不隔离）；SI 不走本 guard。
    return env


# f29 WP4 / FC4：非法设置 fail-closed 采用的 env（按 mask 处理，不静默 compat）
_MASK_FAIL_CLOSED_ENV: Dict[str, str] = {"OPENCODE_DISABLE_PROJECT_CONFIG": "1"}


def resolve_eureka_config_env(root: str = _ROOT) -> Dict[str, str]:
    """f29 WP2/IN-02：生成式 eureka 核配置存在时注入 `OPENCODE_CONFIG`。

    背景：核 skill 发现只扫描 `.opencode` / `.claude` / `.agents` 与
    `config.skills.paths`；`.eureka/skills` 不在默认发现面。`opencode.eureka.json`
    以 `skills.paths = [".eureka/skills"]` 叠加（合并语义为并集，不删既有配置）。
    文件不存在 → `{}`（不改变核行为）。
    """
    path = os.path.join(root, ".eureka", "config", "opencode.eureka.json")
    if not os.path.isfile(path):
        return {}
    return {"OPENCODE_CONFIG": os.path.abspath(path)}


def resolve_mask_kernel_env(
    root: str = _ROOT,
    *,
    events_path: Optional[str] = None,
    log_fn: Optional[Callable[[str, str], None]] = None,
) -> Dict[str, str]:
    """f29 WP4 启动侧：把 eureka mask 计划翻译成核 spawn env（只读，不写文件）。

    - `<root>/.eureka/config/settings.json` 不存在 → `{}`（内置默认 = compat，不屏蔽；
      **不做全局层回退**，启动侧只认工程根单文件）；
    - 存在 → `u0_eureka_mask.build_mask_plan(root, settings=<文件内容>)` →
      `plan["kernel_env"]`（`compat` = `{}`；`mask` / `dual_projection` =
      `OPENCODE_DISABLE_PROJECT_CONFIG=1`）；
    - **非法设置 fail-closed**（策略定死）：按 `mask` 处理（返回
      `{"OPENCODE_DISABLE_PROJECT_CONFIG": "1"}`）+ emit `mask_invalid_fail_closed`，
      **不静默当 compat**；
    - 任何异常（导入/读盘/校验）不抛出：记录 ERROR + 采用 fail-closed 策略，
      guardian spawn 仍可控。
    """
    settings_path = os.path.join(root, ".eureka", "config", "settings.json")
    # 运维回滚闸：设置 EUREKA_MASK_DISABLE=1 时完全退化为 pre-WP4 行为（不注入 mask env）。
    if os.environ.get("EUREKA_MASK_DISABLE") == "1":
        if log_fn:
            try:
                log_fn("[kernel-guardian] mask disabled by EUREKA_MASK_DISABLE=1", "WARN")
            except Exception:
                pass
        return {}
    try:
        if not os.path.isfile(settings_path):
            return {}
        try:  # 包内导入（`python -m 模块0_核适配层.kernel_guardian`）
            from .u0_eureka_mask import build_mask_plan
        except ImportError:  # 直接脚本/测试 sys.path 形态
            from u0_eureka_mask import build_mask_plan  # type: ignore
        with open(settings_path, "r", encoding="utf-8") as fh:
            settings_doc = json.load(fh)
        if not isinstance(settings_doc, dict):
            raise ValueError("settings.json: not-an-object")
        plan = build_mask_plan(root, settings=settings_doc)
        env = plan.get("kernel_env") or {}
        return {str(k): str(v) for k, v in dict(env).items()}
    except Exception as exc:  # noqa: BLE001 —— fail-closed，不拖垮 guardian
        detail = repr(exc)[:500]
        try:
            if events_path:
                emit_event(events_path, log_fn, "mask_invalid_fail_closed",
                           level="ERROR", policy="fail_closed", mode="mask",
                           settingsPath=settings_path, error=detail)
            elif log_fn:
                log_fn("[kernel-guardian] mask_invalid_fail_closed policy=fail_closed "
                       "mode=mask settings=%s error=%s" % (settings_path, detail), "ERROR")
        except Exception:
            pass
        return dict(_MASK_FAIL_CLOSED_ENV)


def ensure_plugin_deps(config_path: Optional[str], *, log_fn=None,
                       root: str = _ROOT) -> bool:
    """插件依赖预置下沉（B0 §4.5；移植 TS `preseedKernelPluginDeps` 的离线语义）。

    - 目标缺失时从仓内 vendored 副本复制；
    - vendored 源也缺失 ⇒ 仅 WARN（核会自行后台安装），不阻断；
    - 复制/写声明失败 ⇒ 返回 False（调用方按 spawn 失败处理 = fail-loud）。
    """
    import shutil

    xdg = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    config_dir = os.path.join(xdg, "opencode")
    target = os.path.join(config_dir, "node_modules", "@opencode-ai", "plugin")
    if os.path.exists(target):
        return True
    vendored = os.path.join(root, ".opencode", "node_modules", "@opencode-ai", "plugin")
    vendored_pkg = os.path.join(vendored, "package.json")
    if not os.path.exists(vendored_pkg):
        if log_fn:
            log_fn("[kernel-guardian] vendored plugin 源缺失，跳过预置（核可自行安装）", "WARN")
        return True
    version = "0.0.0"
    try:
        with open(vendored_pkg, "r", encoding="utf-8") as fh:
            version = (json.load(fh) or {}).get("version") or version
    except (OSError, ValueError):
        pass
    try:
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copytree(vendored, target, dirs_exist_ok=True)
        pkg_path = os.path.join(config_dir, "package.json")
        lock_path = os.path.join(config_dir, "package-lock.json")
        if not os.path.exists(pkg_path):
            atomic_write_json(pkg_path, {
                "name": "opencode-config", "private": True,
                "dependencies": {"@opencode-ai/plugin": version},
            })
        if not os.path.exists(lock_path):
            atomic_write_json(lock_path, {
                "name": "opencode-config", "lockfileVersion": 3, "requires": True,
                "packages": {
                    "": {"name": "opencode-config",
                         "dependencies": {"@opencode-ai/plugin": version}},
                    "node_modules/@opencode-ai/plugin": {
                        "resolved": "file:vendored", "version": version},
                },
            })
        return True
    except OSError as exc:
        if log_fn:
            log_fn("[kernel-guardian] plugin 预置失败: %r" % (exc,), "ERROR")
        return False


# ============================================================================
# 后端策略（A′ W1：opencode / prokaryon）
# ============================================================================


def resolve_backend(backend: Optional[str]) -> str:
    """`auto` → 读 `EUREKA_KERNEL_BACKEND`（未设 = opencode）；非法值显式失败。"""
    raw = (backend or BACKEND_AUTO).strip().lower()
    if raw in KERNEL_BACKENDS:
        return raw
    if raw == BACKEND_AUTO:
        env_value = (os.environ.get("EUREKA_KERNEL_BACKEND") or "").strip().lower()
        return env_value if env_value in KERNEL_BACKENDS else BACKEND_OPENCODE
    raise ValueError("unknown kernel backend: %r（合法值 %s / auto）"
                     % (backend, "/".join(KERNEL_BACKENDS)))


def _write_lag_ms_max() -> int:
    try:
        return int(os.environ.get("EUREKA_KERNEL_WRITE_LAG_MS_MAX")
                   or DEFAULT_WRITE_LAG_MS_MAX)
    except (TypeError, ValueError):
        return DEFAULT_WRITE_LAG_MS_MAX


def truth_db_writable(path: Optional[str]) -> Tuple[bool, Optional[str]]:
    """写平面：truth_db 目录/文件 `os.access` 可写（未配置 = 通过）。"""
    if not path:
        return True, None
    target = os.path.abspath(os.path.expanduser(str(path)))
    parent = os.path.dirname(target) or "."
    if not os.path.isdir(parent):
        return False, "truth_db_dir_missing"
    if not os.access(parent, os.W_OK):
        return False, "truth_db_dir_not_writable"
    if os.path.exists(target) and not os.access(target, os.W_OK):
        return False, "truth_db_file_not_writable"
    return True, None


def _spawn_kernel_process(command: List[str], *, cwd: str,
                          paths: "GuardPaths",
                          env: Dict[str, str]):
    """无窗 + detached 起核；stdout/stderr 追加到 `paths.stdout/stderr`。"""
    os.makedirs(os.path.dirname(paths.stdout), exist_ok=True)
    os.makedirs(os.path.dirname(paths.stderr), exist_ok=True)
    if _BG is not None:
        # 只读复用桥的日志轮转（>5MB → .old 单备份）
        try:
            _BG.rotate_if_needed(paths.stdout)
            _BG.rotate_if_needed(paths.stderr)
        except Exception:
            pass
    out = open(paths.stdout, "a", encoding="utf-8")
    err = open(paths.stderr, "a", encoding="utf-8")
    try:
        return subprocess.Popen(
            command,
            cwd=cwd,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=out,
            stderr=err,
            creationflags=_DETACHED_FLAGS,
            close_fds=True,
        )
    finally:
        out.close()
        err.close()


class KernelBackendStrategy:
    """后端策略基类：扫描面 / 所有权 / spawn / 健康 / 写平面 / lease 配置。"""

    backend = BACKEND_OPENCODE
    other_backend = BACKEND_PROKARYON

    def __init__(
        self,
        *,
        canonical_port: int,
        port_range_end: int,
        paths: "GuardPaths",
        kernel_bin: Optional[str],
        config_path: Optional[str],
        truth_db: Optional[str],
        provider_contract: Optional[str],
        model_ref: Optional[str],
        host: str = "127.0.0.1",
    ) -> None:
        self.canonical_port = int(canonical_port)
        self.port_range_end = int(port_range_end)
        self.paths = paths
        self.kernel_bin = kernel_bin
        self.config_path = config_path
        self.truth_db = truth_db
        self.effective_truth_db = _resolve_truth_db(truth_db)
        self.provider_contract = provider_contract or PROKARYON_DEFAULT_CONTRACT
        self.model_ref = model_ref or PROKARYON_DEFAULT_MODEL_REF
        self.host = host or "127.0.0.1"
        self.scan_ports: List[int] = []
        self.other_backend_ports: List[int] = []

    # -- 扫描面 --------------------------------------------------------------
    def own_scan_ports(self) -> List[int]:
        return list(self.scan_ports)

    def other_scan_ports(self) -> List[int]:
        return list(self.other_backend_ports)

    # -- 所有权 --------------------------------------------------------------
    def build_ownership(self, *, lease_reader: Callable[[], Optional[dict]],
                        pid_alive_fn: Callable[[Any], bool] = pid_alive) -> Any:
        raise NotImplementedError

    def build_other_ownership(self, *, lease_reader: Callable[[], Optional[dict]],
                              pid_alive_fn: Callable[[Any], bool] = pid_alive) -> Any:
        raise NotImplementedError

    # -- spawn / env ---------------------------------------------------------
    def spawn_cmd(self, port: int) -> List[str]:
        raise NotImplementedError

    def spawn(self, port: int, env: Dict[str, str]):
        raise NotImplementedError

    def prepare_env(self, base_env: Dict[str, str], port: int,
                    extra: Optional[Dict[str, Any]] = None) -> Dict[str, str]:
        raise NotImplementedError

    # -- 健康 / 写平面 -------------------------------------------------------
    def accept_health(self, body: Optional[dict]) -> bool:
        return body is not None

    def write_plane_ok(self, body: Optional[dict]) -> Tuple[bool, Optional[str]]:
        return True, None

    # -- lease 配置投影 ------------------------------------------------------
    def lease_config(self) -> Tuple[Optional[str], Optional[str]]:
        return self.config_path, sha256_file(self.config_path)


class OpencodeBackendStrategy(KernelBackendStrategy):
    """旧核（opencode serve）：**行为逐字不变**。"""

    backend = BACKEND_OPENCODE
    other_backend = BACKEND_PROKARYON

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.scan_ports = list(range(self.canonical_port, self.port_range_end + 1))
        self.other_backend_ports = [PROKARYON_CANONICAL_PORT]

    def build_ownership(self, *, lease_reader, pid_alive_fn=pid_alive):
        return OwnershipPredicate(
            expected_exe=self.kernel_bin,
            config_path=self.config_path,
            birth_dir=self.paths.birth_dir,
            lease_reader=lease_reader,
            pid_alive_fn=pid_alive_fn,
        )

    def build_other_ownership(self, *, lease_reader, pid_alive_fn=pid_alive):
        return ProkaryonOwnershipPredicate(
            expected_exe=sys.executable,
            canonical_port=PROKARYON_CANONICAL_PORT,
            truth_db=None,          # 跨后端识别不做 `--db` 强校验（避免误判漏识别）
            birth_dir=self.paths.birth_dir,
            lease_reader=lease_reader,
            pid_alive_fn=pid_alive_fn,
        )

    def spawn_cmd(self, port: int) -> List[str]:
        return [str(self.kernel_bin or DEFAULT_KERNEL_BIN), "serve",
                "--port", str(int(port))]

    def spawn(self, port: int, env: Dict[str, str]):
        return _spawn_kernel_process(self.spawn_cmd(port), cwd=_ROOT,
                                     paths=self.paths, env=env)

    def prepare_env(self, base_env, port, extra=None):
        return sanitize_kernel_env(base_env, port, self.config_path, extra=extra)


class ProkaryonBackendStrategy(KernelBackendStrategy):
    """新核（`模块i_EurekaProkaryon/session/server.py`）。"""

    backend = BACKEND_PROKARYON
    other_backend = BACKEND_OPENCODE

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.scan_ports = [self.canonical_port]
        self.other_backend_ports = list(range(CANONICAL_PORT, PORT_RANGE_END + 1))

    def build_ownership(self, *, lease_reader, pid_alive_fn=pid_alive):
        return ProkaryonOwnershipPredicate(
            expected_exe=sys.executable,
            canonical_port=self.canonical_port,
            truth_db=self.truth_db,          # 显式配置时才校验 `--db`
            birth_dir=self.paths.birth_dir,
            lease_reader=lease_reader,
            pid_alive_fn=pid_alive_fn,
        )

    def build_other_ownership(self, *, lease_reader, pid_alive_fn=pid_alive):
        return OwnershipPredicate(
            expected_exe=self.kernel_bin or DEFAULT_KERNEL_BIN,
            config_path=DEFAULT_CONFIG_PATH,
            birth_dir=self.paths.birth_dir,
            lease_reader=lease_reader,
            pid_alive_fn=pid_alive_fn,
        )

    def spawn_cmd(self, port: int) -> List[str]:
        return [sys.executable, PROKARYON_SERVER, "--host", self.host,
                "--port", str(int(port)), "--db", self.effective_truth_db]

    def spawn(self, port: int, env: Dict[str, str]):
        return _spawn_kernel_process(self.spawn_cmd(port), cwd=PROKARYON_MODULE_DIR,
                                     paths=self.paths, env=env)

    def prepare_env(self, base_env, port, extra=None):
        source = {str(k): str(v) for k, v in dict(base_env).items()}
        env = dict(source)
        _strip_instance_env(env, source)
        env.update({
            "EUREKA_KERNEL_BACKEND": BACKEND_PROKARYON,
            "EUREKA_KERNEL_PORT": str(int(port)),
            "EUREKA_KERNEL_BASE_URL": "http://%s:%d" % (self.host, int(port)),
            "EUREKA_TRUTH_DB": self.effective_truth_db,
            "EUREKA_MODEL_RUNNER": "active",
            "F701_MODEL_STREAM": "1",
            # P0-core（2026-12-01）：持久化 delta 端到端流式。默认 180/48 阈值自适应——
            # 长答 istoken 流式（首可见≈模型 TTFT），短答仍单条 part.text（零额外写）。
            # 隔离核实测：长答首可见 p50 3.88s(OFF) → 0.94s(ON)。阈值 env 不覆盖，保留
            # execution.py 默认常量为回退基线。回滚 = 删除本行并重启核。
            "EUREKA_DELTA_SINK": "1",
            # P1a-6（2026-12-01）：SSE 交付量化下调。首可见后的逐帧交付受
            # 核 SSE 轮询 / router 全局合并 / child 发现三处周期量化拉长（默认
            # 50/50/0.5s）。下调至 20/20/0.15 收紧尾部（隔离实测见
            # test_reports/perf_resp_20261130/wave2/leafC/）。均 env 可覆盖：
            # 回滚 = 删除这 4 行并重启核（回落 http_api.py:267 / router.py:271/275/243 缺省）。
            "EUREKA_SSE_POLL_MS": "20",
            "EUREKA_ROUTER_GLOBAL_COALESCE_TTL_MS": "20",
            "EUREKA_ROUTER_GLOBAL_REFRESH_MS": "20",
            "EUREKA_ROUTER_DISCOVERY_INTERVAL_S": "0.15",
            # P1a-6 主导杠杆（2026-12-01 group lead 批准）：SSE 交付量化的**主导杠杆**
            # 是 delta 写合并周期 EUREKA_DELTA_FLUSH_MS（execution.py:130 默认 120ms），
            # 非上面的 poll/router 旋钮（session 级 SSE 不走 router 全局合并）。隔离实测
            # 120->20：核交付 p50 ~152->~42ms、桥 ~207->~76ms，delta 行数无显著放大
            # （受模型 chunk 节拍支配 ~22 vs ~19-21/轮），正确性/RSS 全绿。可逆：置回 120
            # 或删除本行并重启核。证据见 test_reports/perf_resp_20261130/wave2/leafC/。
            "EUREKA_DELTA_FLUSH_MS": "20",
            "EUREKA_MODEL_REF": self.model_ref,
            "EUREKA_PROVIDER_CONTRACT": self.provider_contract,
            "EUREKA_KERNEL_DEFAULT_MODEL": PROKARYON_KERNEL_DEFAULT_MODEL,
            "EUREKA_KERNEL_MIRROR_LEGACY_LIMIT": PROKARYON_KERNEL_MIRROR_LEGACY_LIMIT,
            # 本地兜底 provider 凭证：本地 llama 忽略 key，但核凭证门要求非空；
            # 缺失时补 dummy（尊重既有 env）。端口由 EUREKA_LOCAL_PORT 注入。
            "EUREKA_LOCAL_API_KEY": os.environ.get("EUREKA_LOCAL_API_KEY", "dummy"),
            "PYTHONPATH": _MODULES_DIR,
            "PYTHONUTF8": "1",
            "NO_PROXY": "*",
        })
        return env

    def accept_health(self, body: Optional[dict]) -> bool:
        if not isinstance(body, dict):
            return False
        return bool(body.get("ok")) and bool(body.get("ready"))

    def write_plane_ok(self, body: Optional[dict]) -> Tuple[bool, Optional[str]]:
        lag: Any = None
        if isinstance(body, dict):
            counters = body.get("counters")
            if isinstance(counters, dict):
                lag = counters.get("event_append_lag_ms")
            if lag is None:
                lag = body.get("event_append_lag_ms")
        if isinstance(lag, (int, float)) and lag > _write_lag_ms_max():
            # `event_append_lag_ms` = now - last_append_at_ms（gateway.py:281-285），
            # 是「距上次落账的空闲时长」，**不是**写平面 backlog 滞后——空闲越久它越大。
            # 真正的在途写积压 = `counters.queue_depth`（gateway.py:288，enter/exit
            # 括住每次请求处理）。故 lag 超限时以 queue_depth 为 gate：
            #   - depth > 0      ⇒ 存在在途写积压 = 真实写平面卡死，仍判 half_dead；
            #   - depth == 0     ⇒ 空闲（无在途写），不判写滞后，继续 truth_db 检查；
            #   - depth 缺失/None/非合法 int（无法判定是否有在途写）⇒ 保守判 False，
            #     不掩盖潜在真实写故障。
            depth = self._extract_queue_depth(body)
            if not (isinstance(depth, int) and not isinstance(depth, bool)):
                return False, "event_append_lag_ms_exceeded"
            if depth > 0:
                return False, "event_append_lag_ms_exceeded"
        ok, reason = truth_db_writable(self.effective_truth_db)
        if not ok:
            return False, reason
        return True, None

    @staticmethod
    def _extract_queue_depth(body: Optional[dict]) -> Any:
        """取在途写积压深度：先看 ``body['counters']``，回退看 ``body`` 顶层。"""
        if not isinstance(body, dict):
            return None
        counters = body.get("counters")
        if isinstance(counters, dict):
            depth = counters.get("queue_depth")
            if depth is not None:
                return depth
        return body.get("queue_depth")

    def lease_config(self) -> Tuple[Optional[str], Optional[str]]:
        return self.provider_contract, sha256_file(self.provider_contract)


def build_strategy(backend: Optional[str] = BACKEND_OPENCODE, *,
                   canonical_port: Optional[int] = None,
                   port_range_end: Optional[int] = None,
                   paths: Optional[GuardPaths] = None,
                   kernel_bin: Optional[str] = None,
                   config_path: Optional[str] = None,
                   truth_db: Optional[str] = None,
                   provider_contract: Optional[str] = None,
                   model_ref: Optional[str] = None,
                   host: str = "127.0.0.1") -> KernelBackendStrategy:
    """按后端构造策略（CLI / 守护共用单一入口）。"""
    resolved = resolve_backend(backend)
    paths = paths or GuardPaths()
    if canonical_port is None:
        canonical = (PROKARYON_CANONICAL_PORT if resolved == BACKEND_PROKARYON
                     else CANONICAL_PORT)
    else:
        canonical = int(canonical_port)
    if port_range_end is not None:
        range_end = int(port_range_end)
    elif resolved == BACKEND_PROKARYON:
        range_end = canonical
    else:
        range_end = PORT_RANGE_END
    cls = ProkaryonBackendStrategy if resolved == BACKEND_PROKARYON else OpencodeBackendStrategy
    return cls(
        canonical_port=canonical,
        port_range_end=range_end,
        paths=paths,
        kernel_bin=kernel_bin,
        config_path=config_path,
        truth_db=truth_db,
        provider_contract=provider_contract,
        model_ref=model_ref,
        host=host,
    )


def f34_guard_status(env: Optional[Dict[str, str]] = None, *,
                     now_ms: Optional[int] = None) -> Dict[str, Any]:
    """只读 f34-E 守卫存活块（add-only；供 `--status` / healthz 可见）。

    不 import f34 相关模块（避免共享核守护被守卫侧导入副作用拖累）：只读 pidfile /
    heartbeat，按 heartbeat 自带 tickMs/staleFactor 判新鲜。异常一律折为 observing=false。
    """
    try:
        if _gc.isolation_mode(env or os.environ) == "full":
            return {"enabled": False, "reason": "full_isolation_owned_by_start_dev"}
        paths = _gc.f34_paths(env or os.environ)
        pidfile = read_json(paths.get("pidfile", "")) or {}
        pid = pidfile.get("pid")
        alive = bool(pid and pid_alive(pid))
        heartbeat = read_json(paths.get("heartbeat", "")) or {}
        as_of = heartbeat.get("asOfMs")
        try:
            tick = int(heartbeat.get("tickMs") or 5000)
            factor = int(heartbeat.get("staleFactor") or 3)
        except (TypeError, ValueError):
            tick, factor = 5000, 3
        now = int(now_ms if now_ms is not None else time.time() * 1000)
        age = (now - int(as_of)) if isinstance(as_of, (int, float)) else None
        fresh = bool(
            alive and age is not None and 0 <= age <= tick * factor
            and str(heartbeat.get("state") or "") != "stopped")
        return {
            "enabled": True,
            "present": bool(pidfile),
            "alive": alive,
            "fresh": fresh,
            "pid": pid,
            "pidfile": paths.get("pidfile"),
            "heartbeatPath": paths.get("heartbeat"),
            "heartbeatAgeMs": age,
            "heartbeatLimitMs": tick * factor,
            "state": "running" if fresh else ("degraded" if alive else "absent"),
        }
    except Exception as exc:  # noqa: BLE001 —— 观测面异常绝不外抛
        return {"enabled": False, "observing": False,
                "reason": f"{type(exc).__name__}: {exc}"[:200]}


def build_f34_supervisor(paths: GuardPaths, *, canonical_port: Optional[int],
                         backend: str, env: Dict[str, str]) -> Optional[Any]:
    """按核守护上下文构造 f34-E 守卫 supervisor（导入/组装失败 → None，不阻断核看护）。"""
    try:
        try:
            from . import f34_guard_supervisor as sup_mod
        except ImportError:
            import f34_guard_supervisor as sup_mod  # type: ignore
        f34_paths = _gc.f34_paths(env)
        raw_max = str(env.get("EUREKA_F34_MAX_SESSIONS") or "").strip()
        max_sessions = int(raw_max) if raw_max.isdigit() and int(raw_max) > 0 else None
        return sup_mod.F34GuardSupervisor(
            paths=f34_paths,
            env=env,
            lease_path=paths.lease,
            bridge_sidecar=env.get("EUREKA_BRIDGE_SIDECAR_PATH") or None,
            canonical_port=canonical_port,
            kernel_protocol=backend,
            max_sessions=max_sessions,
        )
    except Exception:
        return None


def stop_f34_guard(env: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """核 `--stop` 时同步停 f34-E 守卫（精确 PID，不按名杀；异常折为 status）。"""
    try:
        try:
            from . import f34_guard_supervisor as sup_mod
        except ImportError:
            import f34_guard_supervisor as sup_mod  # type: ignore
        paths = _gc.f34_paths(env or os.environ)
        return sup_mod.F34GuardSupervisor(paths=paths, enabled=True).stop()
    except Exception as exc:  # noqa: BLE001
        return {"stopped": False, "reason": f"{type(exc).__name__}: {exc}"[:200]}


def _f34_supervise_enabled(mode: str, env: Dict[str, str]) -> bool:
    if mode == "on":
        return True
    if mode == "off":
        return False
    try:
        if _gc.isolation_mode(env) == "full":
            return False
    except ValueError:
        # 非法隔离值：不因观测配置拖垮核守护；按共享默认处理（fail-open 仅限本观测面）。
        pass
    flag = str(env.get("EUREKA_F34_GUARD_SUPERVISE", "")).strip().lower()
    return flag not in ("0", "false", "off", "no")


# ============================================================================
# 看护本体
# ============================================================================


class KernelGuardian:
    """共享核看护：单实例互斥 / lease 唯一写方 / 收养 / 回退 / 有界重试 / 二核检测。"""

    def __init__(
        self,
        *,
        paths: Optional[GuardPaths] = None,
        canonical_port: Optional[int] = None,
        port_range_end: Optional[int] = None,
        kernel_bin: Optional[str] = None,
        config_path: Optional[str] = None,
        env: Optional[Dict[str, str]] = None,
        backend: str = BACKEND_OPENCODE,
        truth_db: Optional[str] = None,
        provider_contract: Optional[str] = None,
        model_ref: Optional[str] = None,
        host: str = "127.0.0.1",
        spawn_fn: Optional[Callable[[int, Dict[str, str]], Any]] = None,
        health_fn: Optional[Callable[[int], Optional[dict]]] = None,
        health_probe_fn: Optional[Callable[[int, float],
                                           Tuple[Optional[dict], Optional[str]]]] = None,
        port_scan_fn: Optional[Callable[[], Optional[List[dict]]]] = None,
        other_port_scan_fn: Optional[Callable[[], Optional[List[dict]]]] = None,
        ownership: Optional[Any] = None,
        lock_factory: Optional[Callable[[str], Any]] = None,
        lock: Optional[Any] = None,
        pid_alive_fn: Callable[[Any], bool] = pid_alive,
        stop_pid_fn: Callable[..., bool] = stop_pid,
        wait_pid_dead_fn: Optional[Callable[[int], bool]] = None,
        sleep_fn: Callable[[float], None] = time.sleep,
        now_fn: Callable[[], float] = time.time,
        poll_interval_s: float = DEFAULT_POLL_INTERVAL_S,
        miss_threshold: int = DEFAULT_MISS_THRESHOLD,
        probe_window_s: float = DEFAULT_PROBE_WINDOW_S,
        probe_attempt_timeout_s: float = PROBE_ATTEMPT_TIMEOUT_S,
        probe_interval_s: float = PROBE_INTERVAL_S,
        second_kernel_scan_every: int = SECOND_KERNEL_SCAN_EVERY,
        avail_mb_fn: Optional[Callable[[], Optional[int]]] = default_available_mb,
        rss_mb_fn: Optional[Callable[[], Optional[int]]] = current_rss_mb,
        plugin_preseed_fn: Optional[Callable[..., bool]] = None,
        mask_env_fn: Optional[Callable[[], Dict[str, str]]] = None,
        # P3（2026-12-12，变更档 20261212_模块0_看护守护slow非dead.md）：
        # 深健康探针（/session/status）与 comm_health 旁路采样，均可注入用于红先证。
        deep_status_probe_fn: Optional[Callable[[int, float],
                                                Tuple[Optional[dict], Optional[str]]]] = None,
        comm_snapshot_fn: Optional[Callable[[], Dict[str, dict]]] = None,
        comm_report_fn: Optional[Callable[..., None]] = None,
        # 模块17 R-1：重启（首启/spawn）成功后触发核启动孤儿对账（默认 POST 核端点）。
        orphan_reconcile_fn: Optional[Callable[[int], Any]] = None,
        log_fn: Optional[Callable[[str, str], None]] = None,
        healthz_port: int = 0,
        f34_supervisor: Optional[Any] = None,
    ) -> None:
        self.paths = paths or GuardPaths()
        self.backend = resolve_backend(backend)
        self.kernel_bin = kernel_bin or os.environ.get("EUREKA_KERNEL_BIN") or DEFAULT_KERNEL_BIN
        self.config_path = config_path or os.environ.get(
            "EUREKA_KERNEL_CONFIG_PATH") or DEFAULT_CONFIG_PATH
        self.truth_db = truth_db
        self.provider_contract = provider_contract
        self.model_ref = model_ref
        self.host = host or "127.0.0.1"
        self.env = dict(env if env is not None else os.environ)

        self.strategy = build_strategy(
            self.backend,
            canonical_port=canonical_port,
            port_range_end=port_range_end,
            paths=self.paths,
            kernel_bin=self.kernel_bin,
            config_path=self.config_path,
            truth_db=truth_db,
            provider_contract=provider_contract,
            model_ref=model_ref,
            host=self.host,
        )
        self.canonical_port = self.strategy.canonical_port
        self.port_range_end = self.strategy.port_range_end

        if port_scan_fn is not None:
            self.port_scan_fn = port_scan_fn
        elif self.backend == BACKEND_OPENCODE:
            self.port_scan_fn = default_port_scan   # 旧路径逐字不变
        else:
            self.port_scan_fn = lambda: default_port_scan(  # noqa: E731
                ports=self.strategy.own_scan_ports())
        if other_port_scan_fn is not None:
            self._other_port_scan_fn: Optional[Callable[[], Optional[List[dict]]]] = (
                other_port_scan_fn)
        elif port_scan_fn is None:
            self._other_port_scan_fn = lambda: default_port_scan(  # noqa: E731
                ports=self.strategy.other_scan_ports())
        else:
            # 注入扫描时默认不做真实跨后端扫描（避免单测触真实 netstat）
            self._other_port_scan_fn = None

        self.spawn_fn = spawn_fn or self.strategy.spawn
        self.health_fn = health_fn or default_kernel_health_fn
        # 详细探测通道：默认 no-proxy + 短超时 + 错误类型；注入 health_fn 时自动适配。
        if health_probe_fn is not None:
            self.health_probe_fn = health_probe_fn
        elif health_fn is not None:
            self.health_probe_fn = _wrap_legacy_health_fn(health_fn)
        else:
            self.health_probe_fn = default_kernel_health_probe
        # P3（2026-12-12）：深健康探针（/session/status）。注入优先；否则若调用方注入了
        # health_fn/health_probe_fn（既有单测均为注入态），回退同一注入探针 → 深==浅、
        # 既有行为零变化；生产构造（guardian main / u0_kernel_standalone）不注入 health_fn，
        # 走真实 `default_kernel_status_probe`。
        self._health_probe_injected = health_probe_fn is not None or health_fn is not None
        if deep_status_probe_fn is not None:
            self.deep_status_probe_fn = deep_status_probe_fn
        elif self._health_probe_injected:
            self.deep_status_probe_fn = self.health_probe_fn
        else:
            self.deep_status_probe_fn = default_kernel_status_probe
        # comm_health 旁路采样仅在「生产态」或「显式注入 comm_*」时启用——
        # 既有注入 health_fn 的单测不触 real comm_health 全局态（零副作用）。
        self._comm_snapshot_fn = comm_snapshot_fn
        self._comm_report_fn = comm_report_fn
        self._comm_enabled = (
            (not self._health_probe_injected)
            or (comm_snapshot_fn is not None)
            or (comm_report_fn is not None)
        )
        # 模块17 R-1：孤儿对账触发（默认真实 POST；注入单测用 recorder 覆盖）。
        # 仅生产态或显式注入时生效——注入 health_fn 的 legacy 单测不触真实网络。
        self._orphan_reconcile_fn = orphan_reconcile_fn or default_reconcile_orphans_post
        self._orphan_reconcile_explicit = orphan_reconcile_fn is not None
        self.kernel_deep_health: str = "unknown"  # ok | slow | unknown
        self._last_slow_escalate_at: float = float("-inf")
        self.ownership = ownership or self.strategy.build_ownership(
            lease_reader=lambda: read_lease(self.paths.lease),
            pid_alive_fn=pid_alive_fn,
        )
        self.other_ownership = self.strategy.build_other_ownership(
            lease_reader=lambda: read_lease(self.paths.lease),
            pid_alive_fn=pid_alive_fn,
        )
        self.lock_factory = lock_factory or _default_lock_factory
        self._lock = lock
        self.lock_acquired = False
        self.pid_alive_fn = pid_alive_fn
        self.stop_pid_fn = stop_pid_fn
        self.wait_pid_dead_fn = wait_pid_dead_fn or (
            lambda pid: wait_pid_dead(pid, sleep_fn=sleep_fn, now_fn=now_fn,
                                      alive_fn=pid_alive_fn))
        self.sleep_fn = sleep_fn
        self.now_fn = now_fn
        self.poll_interval_s = float(poll_interval_s)
        self.miss_threshold = int(miss_threshold)
        self.probe_window_s = float(probe_window_s)
        self.probe_attempt_timeout_s = max(0.05, float(probe_attempt_timeout_s))
        self.probe_interval_s = max(0.05, float(probe_interval_s))
        self.second_kernel_scan_every = max(1, int(second_kernel_scan_every))
        self.avail_mb_fn = avail_mb_fn
        self.rss_mb_fn = rss_mb_fn
        self.plugin_preseed_fn = plugin_preseed_fn or ensure_plugin_deps
        self.mask_env_fn = mask_env_fn or (
            lambda: {
                **resolve_eureka_config_env(_ROOT),
                **resolve_mask_kernel_env(_ROOT, events_path=self.paths.events,
                                          log_fn=self.log_fn),
            })
        self.log_fn = log_fn
        self.healthz_port = int(healthz_port or 0)
        # wave-6：可选 f34-E 守卫看护（None = 不启用；单测直建默认安全）。
        self.f34_supervisor = f34_supervisor
        self._f34_last_state: Optional[str] = None

        self.pid = os.getpid()
        self.seq = 0
        self.state = "starting"
        self.running = False
        self.current_port: Optional[int] = None
        self.lease_id: Optional[str] = None
        self.generation = 0
        self.adopted = False
        self.fallback: Dict[str, Any] = {"used": False, "reason": None, "from": None}
        self.anomaly: Optional[str] = None
        self.retry = RetryBudget()
        self.started_at_ms = int(self.now_fn() * 1000)
        self._lease: Optional[dict] = None
        self._consec_miss = 0
        self._next_attempt_at = 0.0
        # C-3-C：按 (port, pid) 记录「本工程核但 healthz 连续失败」的确认计数。
        # 实例态（不用全局变量）：guard 重启即清零 ⇒ 宁可不杀，也不误杀。
        self._ours_unhealthy_counts: Dict[Tuple[int, int], int] = {}
        self._quiesced_healthy_since: Optional[float] = None
        self._last_health_stats: Dict[str, Any] = {}
        self._last_anomaly_emit_at = float("-inf")  # 首次异常必报（不受时钟起点影响）
        self._last_fail_loud: Optional[str] = None
        self.stopping = False
        self._health_server = None

    # ---- 基础观测 -------------------------------------------------------------

    def _emit(self, event: str, level: str = "INFO", **fields: Any) -> None:
        emit_event(self.paths.events, self.log_fn, event, level, **fields)

    def _log(self, message: str, level: str = "INFO") -> None:
        try:
            print("[kernel-guardian %s] %s" % (
                _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), message), flush=True)
        except Exception:
            pass
        if self.log_fn:
            try:
                self.log_fn(message, level)
            except Exception:
                pass

    def _write_guard_record(self) -> bool:
        payload = {
            "schemaVersion": LEASE_SCHEMA_VERSION,
            "kind": GUARD_KIND,
            "pid": self.pid,
            "backend": self.backend,
            "state": self.state,
            "leaseId": self.lease_id,
            "canonicalPort": self.canonical_port,
            "actualPort": self.current_port,
            "sidecarPath": self.paths.lease,
            "leasePath": self.paths.lease,
            "lockPath": self.paths.lock,
            "eventsPath": self.paths.events,
            "startedAtMs": self.started_at_ms,
            "heartbeatAtMs": int(self.now_fn() * 1000),
            "asOf": _now_iso(),
            "pollIntervalMs": int(self.poll_interval_s * 1000),
            "seq": self.seq,
            "retry": self.retry.snapshot(),
            "adopted": self.adopted,
            "fallback": dict(self.fallback),
            "anomaly": self.anomaly,
            "quiesced": self.retry.quiesced,
            "resourcePolicyVersion": RESOURCE_POLICY_VERSION,
            "spawnGateMb": MIN_SPAWN_AVAIL_MB,
            "warnBelowMb": RESOURCE_WARN_MB,
        }
        return atomic_write_json(self.paths.guard_record, payload)

    def lease_ttl_path(self) -> str:
        """旁路 TTL 心跳文件路径（`<lease>.ttl.json`；不改 lease 契约）。"""
        return _gc.lease_ttl_path(self.paths.lease)

    def _write_lease_ttl(self) -> bool:
        """原子写旁路 TTL 心跳；失败只 WARN/emit，不拖垮看护。"""
        if not self._lease:
            return False
        try:
            payload = {
                "schema": "eureka-kernel-lease-ttl/v1",
                "kind": "kernel_lease_ttl",
                "leaseId": self._lease.get("leaseId"),
                "guardPid": int(self.pid),
                "generation": int(self._lease.get("generation") or 0),
                "ttlMs": int(_gc.lease_ttl_ms()),
                "renewedAtMs": int(self.now_fn() * 1000),
                "asOf": _now_iso(),
                "state": self._lease.get("state"),
            }
            return atomic_write_json(self.lease_ttl_path(), payload)
        except Exception as exc:  # noqa: BLE001 —— 续约失败不得使看护崩
            self._emit("lease_ttl_write_failed", level="WARN", error=repr(exc)[:300])
            return False

    def _write_lease(self, *, state: Optional[str] = None) -> bool:
        if not self._lease:
            return False
        if state:
            self._lease["state"] = state
        self._lease["guardPid"] = self.pid
        self._lease["guardSeq"] = self.seq
        self._lease["asOf"] = _now_iso()
        self._lease["anomaly"] = self.anomaly
        if self.retry.quiesced:
            self._lease["state"] = "quiesced"
        ok = atomic_write_json(self.paths.lease, self._lease)
        if ok:
            if not self._write_lease_ttl():
                self._emit("lease_ttl_write_failed", level="WARN",
                           path=self.lease_ttl_path())
        return ok

    # ---- 运行期锁 / pidfile ---------------------------------------------------

    def acquire_runtime_lock(self) -> bool:
        if self._lock is None:
            self._lock = self.lock_factory(self.paths.lock)
        try:
            self.lock_acquired = bool(self._lock.acquire())
        except Exception:
            self.lock_acquired = False
        return self.lock_acquired

    def release_runtime_lock(self) -> None:
        if self._lock is not None and self.lock_acquired:
            try:
                self._lock.release()
            except Exception:
                pass
        self.lock_acquired = False

    def _clear_stale_guard_record(self) -> None:
        record = read_json(self.paths.guard_record)
        if not record:
            return
        old_pid = record.get("pid")
        if old_pid and int(old_pid) != self.pid and self.pid_alive_fn(old_pid):
            # 锁已由本进程取得 ⇒ 该记录不是活 guard（PID 复用/陈旧文件）
            self._emit("stale_guard_record", level="WARN",
                       path=self.paths.guard_record, pid=old_pid)
        remove_file(self.paths.guard_record)

    # ---- lease 校验 -----------------------------------------------------------

    def _lease_config(self) -> Tuple[Optional[str], Optional[str]]:
        """lease `configPath/configHash` 投影（opencode = config；prokaryon = 契约）。"""
        try:
            return self.strategy.lease_config()
        except Exception:  # noqa: BLE001 —— 投影失败不拖垮看护
            return self.config_path, sha256_file(self.config_path)

    # ---- P3 深健康（2026-12-12，变更档 20261212_模块0_看护守护slow非dead.md） -------
    def _probe_deep_status(self, port: int, timeout_s: Optional[float] = None,
                           *, retry: bool = True
                           ) -> Tuple[bool, Optional[float], Optional[str]]:
        """`/session/status` 旁路采样（自带超时）。返回 ``(ok, rtt_ms, error)``。

        ``ok=False`` + ``error`` = 不可观测（timeout/503/ConnectionAborted）——**不是死**。
        `retry=True`（默认）：瞬态失败做 7×1s 有界退避重试（每次新建连接）；重试窗口内恢复
        即判 ok，7 次仍失败才返回不可观测。
        """
        timeout = float(self.probe_attempt_timeout_s if timeout_s is None else timeout_s)
        attempts = _pacing_retry_attempts() if retry else 1
        interval = _pacing_retry_interval_s()
        last_error: Optional[str] = None
        for attempt in range(1, attempts + 1):
            started = self.now_fn()
            try:
                body, error = self.deep_status_probe_fn(int(port), timeout)
            except Exception as exc:  # noqa: BLE001 —— 探针异常也必须记录（→ unknown）
                body, error = None, "%s: %s" % (type(exc).__name__, str(exc)[:200])
            rtt_ms = max(0.0, self.now_fn() - started) * 1000.0
            if body is not None:
                return True, rtt_ms, None
            last_error = error or "status_probe_none"
            if attempt < attempts:
                self.sleep_fn(interval)
        return False, None, last_error

    def _comm_snapshot(self) -> Dict[str, dict]:
        """读 comm_health 快照（纯缓存读，绝不触发同步探测）。"""
        if not self._comm_enabled:
            return {}
        if self._comm_snapshot_fn is not None:
            try:
                return self._comm_snapshot_fn() or {}
            except Exception:  # noqa: BLE001
                return {}
        try:
            from . import comm_health as _ch
        except Exception:  # noqa: BLE001
            try:
                import comm_health as _ch  # type: ignore
            except Exception:
                return {}
        try:
            return _ch.snapshot() or {}
        except Exception:  # noqa: BLE001
            return {}

    def _report_comm_rtt(self, ok: bool, rtt_ms: Optional[float],
                         error: Optional[str]) -> None:
        """旁路采样上报 `guardian_to_kernel`（§4.16 短周期单发）。"""
        if not self._comm_enabled:
            return
        if self._comm_report_fn is not None:
            try:
                self._comm_report_fn(ok=ok, rtt_ms=rtt_ms, error=error)
            except Exception:  # noqa: BLE001
                pass
            return
        try:
            from . import comm_health as _ch
        except Exception:  # noqa: BLE001
            try:
                import comm_health as _ch  # type: ignore
            except Exception:
                return
        try:
            if ok:
                _ch.report_rtt("guardian_to_kernel", rtt_ms)
            else:
                _ch.report_unobservable("guardian_to_kernel", error or "unobservable")
        except Exception:  # noqa: BLE001
            pass

    def _comm_backend(self):
        """生产态的真实 ``comm_health`` 模块（注入态返回 None，避免分裂全局态）。"""
        if self._comm_snapshot_fn is not None or self._comm_report_fn is not None:
            return None
        try:
            from . import comm_health as _ch
            return _ch
        except Exception:  # noqa: BLE001
            try:
                import comm_health as _ch  # type: ignore
                return _ch
            except Exception:  # noqa: BLE001
                return None

    def _report_comm_peer_alive(self, alive: bool) -> None:
        """旁路采样：对端进程存活证据（alive=True ⇒ 链 A 永不据此判死）。"""
        ch = self._comm_backend()
        if ch is None:
            return
        try:
            ch.report_peer_alive("guardian_to_kernel", bool(alive))
        except Exception:  # noqa: BLE001
            pass

    def _report_comm_death(self, reason: str) -> None:
        """独立死亡证据上报（进程退出）→ comm dead ⇒ TransportHealth disconnected_confirmed。"""
        ch = self._comm_backend()
        if ch is None:
            return
        try:
            ch.report_death("guardian_to_kernel", reason)
        except Exception:  # noqa: BLE001
            pass

    def _report_comm_revive(self) -> None:
        """恢复：清除死亡证据（防 dead 粘滞，健康后重新判定）。"""
        ch = self._comm_backend()
        if ch is None:
            return
        try:
            ch.report_revive("guardian_to_kernel")
        except Exception:  # noqa: BLE001
            pass

    def _trigger_orphan_reconcile(self, port: int) -> None:
        """模块17 R-1：重启/首启成功后触发核启动孤儿对账（有界、不抛、生产态生效）。"""
        if not self._comm_enabled and not self._orphan_reconcile_explicit:
            return
        fn = self._orphan_reconcile_fn
        if fn is None:
            return
        try:
            result = fn(int(port))
        except Exception as exc:  # noqa: BLE001 - 触发失败绝不拖垮 spawn
            self._emit("startup_orphan_reconcile_error", level="WARN",
                       port=int(port), error=repr(exc)[:200])
            return
        ok = True
        if isinstance(result, dict):
            ok = bool(result.get("ok", True))
        self._emit("startup_orphan_reconcile", level="INFO" if ok else "WARN",
                   port=int(port), ok=ok,
                   result=result if isinstance(result, dict) else None)

    def _deep_health_ok(self, port: int) -> Tuple[bool, Optional[str]]:
        """P3 深健康：``/session/status`` 真回 ∧ comm 通道非 unhealthy。

        慢/不可观测 ⇒ ``(False, reason)``，**不判死**（调用方不得据此 respawn/kill）。
        """
        ok, rtt_ms, error = self._probe_deep_status(int(port))
        self._report_comm_rtt(ok, rtt_ms, error)
        if not ok:
            self.kernel_deep_health = "unknown"
            return False, "status_unobservable:%s" % (error or "unknown")
        for channel_id in ("guardian_to_kernel", "bridge_to_kernel"):
            rec = self._comm_snapshot().get(channel_id) or {}
            # 无采样数据（sampled_at_ms is None）的通道不可判 → 跳过（不得据此判 unhealthy）。
            if rec.get("sampled_at_ms") is None:
                continue
            state = rec.get("state")
            if state in ("slow", "unknown", "dead"):
                self.kernel_deep_health = (
                    "slow" if state == "slow" else ("unknown" if state == "unknown" else "unknown"))
                return False, "comm:%s=%s" % (channel_id, state)
        self.kernel_deep_health = "ok"
        return True, None

    def _escalate_slow(self, reason: str) -> None:
        """慢/不可观测升级（节流落事件）；**不 respawn、不 terminate**。

        节流窗 = ``max(5s, poll_interval_s × 6)``（≈ 6 个 poll 周期，防每 poll 刷屏；
        沿用同文件 `_raise_anomaly` 同形节流），非标定「判死/复活」窗口。
        """
        now = self.now_fn()
        if now - self._last_slow_escalate_at < max(5.0, self.poll_interval_s * 6):
            return
        self._last_slow_escalate_at = now
        self._emit("kernel_slow_unobservable", level="WARN",
                   port=self.current_port, reason=reason,
                   deepHealth=self.kernel_deep_health,
                   policy="slow_is_not_dead")

    def _body_acceptable(self, body: Optional[dict]) -> Tuple[bool, Optional[str]]:
        """统一健康判据：HTTP 2xx（由探针保证）+ 后端 accept + 写平面。"""
        if body is None:
            return False, "health_probe_none"
        if not self.strategy.accept_health(body):
            return False, "half_dead_not_ready"
        ok, reason = self.strategy.write_plane_ok(body)
        if not ok:
            return False, reason or "half_dead_write_plane"
        return True, None

    def _health_ok(self, body: Optional[dict]) -> bool:
        return self._body_acceptable(body)[0]

    def lease_is_valid(self, lease: Optional[dict]) -> bool:
        if not lease:
            return False
        if lease.get("kind") != LEASING_KIND or lease.get("state") != "ready":
            return False
        pid = lease.get("pid")
        port = lease.get("actualPort")
        if not isinstance(pid, int) or not isinstance(port, int):
            return False
        if not (self.canonical_port <= port <= self.port_range_end):
            return False
        if not self.pid_alive_fn(pid):
            return False
        # D15 §4.6：lease.pid 必须与端口 owner 一致；owner 不可得时不以它否决
        # （healthz + pid 已成立；netstat 瞬态缺席不应造成无谓回收）
        scan = self._port_scan()
        if scan is not None:
            # 2026-12-29 评审（P0）：pid<=0 是「看不到 owner」的占位，不能拿它做
            # mismatch 判定（否则 POSIX 非 root 下有效 lease 会被误判 lease_owner_mismatch）。
            owners = {int(e.get("pid", -1)) for e in scan
                      if int(e.get("port", -1)) == port and int(e.get("pid", -1)) > 0}
            if owners and pid not in owners:
                self._emit("lease_owner_mismatch", level="WARN", port=port,
                           leasePid=pid, owners=sorted(owners))
                return False
        return self._health_ok(self.health_fn(port))

    def _clear_ours_unhealthy(self, *, port: Optional[int] = None,
                              pid: Optional[int] = None) -> None:
        """C-3-C：清零确认计数。带 (port,pid) 时只清该键，否则全清。

        清零条件：healthz 恢复 / pid 或端口变化 / ours 消失 / reclaim 完成。
        """
        if port is None or pid is None:
            self._ours_unhealthy_counts.clear()
            return
        self._ours_unhealthy_counts.pop((int(port), int(pid)), None)

    def _drop_stale_lease(self, lease: Optional[dict]) -> None:
        """删除已判定为陈旧的 lease 文件（C-3-C 确认期由调用方决定是否调用）。"""
        if lease is None:
            return
        remove_file(self.paths.lease)
        self._lease = None
        self.lease_id = None

    def _lease_into_memory(self, lease: dict) -> None:
        self._clear_ours_unhealthy()
        self._lease = dict(lease)
        self.lease_id = lease.get("leaseId") or str(uuid.uuid4())
        self._lease["leaseId"] = self.lease_id
        self.current_port = int(lease["actualPort"])
        self.adopted = bool(lease.get("adopted"))
        fb = lease.get("fallback") or {}
        self.fallback = {
            "used": bool(fb.get("used")),
            "reason": fb.get("reason"),
            "from": fb.get("from"),
        }
        try:
            self.generation = int(lease.get("generation") or 0)
        except (TypeError, ValueError):
            self.generation = 0
        self.state = "ready"
        self.running = True
        self.retry.mark_healthy(self.now_fn())

    # ---- 启动决策（D15 §2.3 / B0 §4.4） ---------------------------------------

    def startup_decision(self) -> Dict[str, Any]:
        """返回 `attach|adopt|spawn|fail_loud|undecidable|multi_kernel|wait`。"""
        now = self.now_fn()
        if now < self._next_attempt_at:
            return {"action": "wait", "reason": "retry_backoff",
                    "nextAttemptInS": round(self._next_attempt_at - now, 3)}

        lease = read_lease(self.paths.lease)
        if lease and self.lease_is_valid(lease):
            self._clear_ours_unhealthy()
            return {"action": "attach", "lease": lease,
                    "port": int(lease["actualPort"]), "pid": lease.get("pid")}
        stale_lease: Optional[dict] = None
        if lease:
            self._emit("stale_lease", level="WARN", path=self.paths.lease,
                       leaseId=lease.get("leaseId"), pid=lease.get("pid"),
                       actualPort=lease.get("actualPort"), state=lease.get("state"))
            # C-3-C：先不删。若该 lease 正指向「本工程核但 healthz 失败」的唯一
            # listener，确认期必须保留寻址依据；非该分支在判定后即清（见下）。
            stale_lease = lease

        scan = self._port_scan()
        if scan == []:
            # 实测：detached 启动瞬间 netstat 偶发空快照（随后恢复正常）。
            # 空快照不得直接当作「端口全空闲」⇒ 短重试一次，避免抢占已被占用的 canonical。
            self.sleep_fn(0.25)
            retry = self._port_scan()
            if retry:
                scan = retry
                self._emit("startup_scan_retry", level="DEBUG",
                           count=len(retry))
        self._emit("startup_scan", level="DEBUG",
                   count=(None if scan is None else len(scan)),
                   ports=(None if scan is None else
                          sorted({int(e.get("port", -1)) for e in scan})))
        if scan is None:
            self._drop_stale_lease(stale_lease)
            return {"action": "fail_loud", "reason": "port_scan_unavailable"}

        occupied: Dict[int, List[Tuple[int, str]]] = {}
        for entry in scan:
            try:
                port = int(entry.get("port"))
                pid = int(entry.get("pid") or 0)
            except (TypeError, ValueError):
                continue
            if not (self.canonical_port <= port <= self.port_range_end):
                continue
            result = self._identify(pid)
            occupied.setdefault(port, []).append((pid, result.verdict))
            if result.verdict == OWNER_UNDECIDABLE:
                self._emit("undecidable_owner", level="WARN", port=port,
                           pid=pid, fields=result.fields, reason=result.reason)

        ours: List[Tuple[int, int]] = []
        for port, owners in occupied.items():
            for pid, verdict in owners:
                if verdict == OWNER_OURS:
                    ours.append((port, pid))

        if len(ours) > 1:
            self._drop_stale_lease(stale_lease)
            self._clear_ours_unhealthy()
            return {"action": "multi_kernel", "reason": "multiple_ours",
                    "listeners": [{"port": p, "pid": q} for p, q in ours]}

        if len(ours) == 1:
            port, pid = ours[0]
            key = (int(port), int(pid))
            # pid / 端口变化：只保留当前 (port,pid) 的计数，其余键作废。
            for stale_key in list(self._ours_unhealthy_counts):
                if stale_key != key:
                    self._ours_unhealthy_counts.pop(stale_key, None)
            if self._health_ok(self.health_fn(port)):
                # healthz 恢复 ⇒ 计数清零（下一次故障重新从 1 开始）。
                self._drop_stale_lease(stale_lease)
                self._clear_ours_unhealthy()
                return {"action": "adopt", "port": port, "pid": pid,
                        "reason": "full_range_adopt",
                        "fallbackUsed": port != self.canonical_port}
            lease_matches = False
            if stale_lease is not None:
                try:
                    lease_matches = (int(stale_lease.get("pid")) == key[1]
                                     and int(stale_lease.get("actualPort")) == key[0])
                except (TypeError, ValueError):
                    lease_matches = False
            if not lease_matches:
                # lease 指向的不是这台待确认的核 ⇒ 陈旧文件，照常清掉。
                self._drop_stale_lease(stale_lease)
            else:
                # 确认期保留的 lease 同步进内存，供事件/guard 记录追溯 leaseId。
                self._lease = dict(stale_lease)
                self.lease_id = stale_lease.get("leaseId")
            count = self._ours_unhealthy_counts.get(key, 0) + 1
            self._ours_unhealthy_counts[key] = count
            threshold = OURS_UNHEALTHY_CONFIRM_THRESHOLD
            # 不静默：每次失败都落确认计数（前两次 fail_loud 保留现场，不杀）。
            self._emit("ours_unhealthy_confirm", level="WARN", port=port,
                       pid=pid, confirmCount=count, threshold=threshold)
            if count < threshold:
                return {"action": "fail_loud",
                        "reason": "ours_unhealthy_confirming",
                        "port": port, "pid": pid,
                        "confirmCount": count, "threshold": threshold}
            # 2026-12-15 G2 统一不杀：健康失败不是死亡证据 ⇒ 只升级/等待人类，
            # 不再 reclaim/终止存活核（旧 C-f36-8 reclaim 路径退役）。
            self._emit("ours_unhealthy_no_kill_escalated", level="ERROR",
                       port=port, pid=pid, confirmCount=count,
                       threshold=threshold, awaitingHumanDecision=True,
                       humanDecisionState="awaiting_human_arbitration")
            return {"action": "fail_loud", "reason": "ours_unhealthy_no_kill",
                    "port": port, "pid": pid,
                    "confirmCount": count, "threshold": threshold,
                    "awaitingHumanDecision": True}

        # ours 消失（或从未存在）⇒ 计数清零。
        self._drop_stale_lease(stale_lease)
        self._clear_ours_unhealthy()

        # 跨后端双核（F-5 / P1-3）：另一后端已有本工程核 ⇒ 绝不 spawn 第二核。
        cross = self._scan_cross_backend()
        if cross:
            return {"action": "cross_backend_kernel",
                    "reason": "other_backend_ours",
                    "listeners": cross}

        canonical_owners = occupied.get(self.canonical_port, [])
        if canonical_owners:
            verdicts = {v for _, v in canonical_owners}
            if OWNER_UNDECIDABLE in verdicts:
                return {"action": "undecidable", "reason": "canonical_occupant_undecidable",
                        "port": self.canonical_port}
            # canonical 被非本工程进程占用 ⇒ 升序首个空闲回退
            canonical_reason = "canonical_occupied_by_non_kernel"
        else:
            canonical_reason = None

        for port in range(self.canonical_port, self.port_range_end + 1):
            if port in occupied:
                continue
            fallback_used = port != self.canonical_port
            if fallback_used and canonical_reason is None:
                # canonical 空闲时不应先跳到更高口（防御性：理论不可达）
                canonical_reason = "canonical_occupied_by_non_kernel"
            return {
                "action": "spawn",
                "port": port,
                "reason": canonical_reason if fallback_used else "canonical_free",
                "fallbackUsed": fallback_used,
                "fallbackReason": canonical_reason if fallback_used else None,
                "fallbackFrom": self.canonical_port if fallback_used else None,
            }

        return {"action": "fail_loud", "reason": "no_free_port_in_range"}

    def _identify(self, pid: int) -> OwnershipResult:
        try:
            if int(pid) <= 0:
                return OwnershipResult(OWNER_UNDECIDABLE, reason="pid_unavailable")
        except (TypeError, ValueError):
            return OwnershipResult(OWNER_UNDECIDABLE, reason="invalid_pid")
        try:
            result = self.ownership.evaluate(pid)
        except Exception as exc:  # 谓词异常 = 不可判定（fail-closed）
            return OwnershipResult(OWNER_UNDECIDABLE, reason="predicate_error:%r" % (exc,))
        if isinstance(result, str):
            return OwnershipResult(result)
        if isinstance(result, dict):
            return OwnershipResult(
                result.get("verdict", OWNER_UNDECIDABLE),
                result.get("fields") or {"F1": "?", "F2": "?", "F3": "?"},
                result.get("exePath"), result.get("reason", ""),
                bool(result.get("configDrifted")),
                bool(result.get("identityDegraded")),
            )
        return result

    def _port_scan(self) -> Optional[List[dict]]:
        try:
            return self.port_scan_fn()
        except Exception as exc:
            self._emit("port_scan_error", level="WARN", error=repr(exc))
            return None

    def _identify_other(self, pid: int) -> OwnershipResult:
        """以**另一后端**的所有权谓词判定（跨后端双核检测）。"""
        try:
            result = self.other_ownership.evaluate(pid)
        except Exception as exc:  # noqa: BLE001
            return OwnershipResult(OWNER_UNDECIDABLE,
                                   reason="predicate_error:%r" % (exc,))
        if isinstance(result, str):
            return OwnershipResult(result)
        return result

    def _scan_cross_backend(self) -> List[dict]:
        """扫描另一后端端口，返回判定为 `ours` 的监听者（不杀/不改 lease）。"""
        if self._other_port_scan_fn is None:
            return []
        try:
            entries = self._other_port_scan_fn()
        except Exception as exc:  # noqa: BLE001
            self._emit("cross_backend_scan_error", level="WARN", error=repr(exc))
            return []
        if not entries:
            return []
        wanted = {int(p) for p in self.strategy.other_scan_ports()}
        found: List[dict] = []
        for entry in entries:
            try:
                port = int(entry.get("port"))
                pid = int(entry.get("pid") or 0)
            except (TypeError, ValueError):
                continue
            if port not in wanted or pid <= 0:
                continue
            result = self._identify_other(pid)
            if result.verdict == OWNER_OURS:
                found.append({"port": port, "pid": pid,
                              "backend": self.strategy.other_backend,
                              "fields": result.fields})
        return found

    def _raise_cross_backend(self, listeners: Any = None) -> None:
        """跨后端双核异常：只报不杀（与 `multi_kernel_anomaly` 同节流）。"""
        now = self.now_fn()
        if now - self._last_anomaly_emit_at < max(5.0, self.poll_interval_s * 6):
            return
        self._last_anomaly_emit_at = now
        self._emit("cross_backend_kernel_anomaly", level="ERROR",
                   backend=self.backend, otherBackend=self.strategy.other_backend,
                   listeners=listeners, leaseId=self.lease_id,
                   actualPort=self.current_port)

    # ---- 决策执行 -------------------------------------------------------------

    def apply_decision(self, decision: Dict[str, Any]) -> bool:
        action = decision.get("action")
        if action == "attach":
            lease = decision["lease"]
            self._lease_into_memory(lease)
            self._write_lease(state="ready")
            self._emit("attach", port=self.current_port, pid=lease.get("pid"),
                       leaseId=self.lease_id)
            return True
        if action == "adopt":
            self._adopt(int(decision["port"]), int(decision["pid"]))
            return self.running
        if action == "spawn":
            return self._spawn_and_bind(
                int(decision["port"]),
                fallback_used=bool(decision.get("fallbackUsed")),
                fallback_reason=decision.get("fallbackReason"),
                fallback_from=decision.get("fallbackFrom"),
            )
        if action == "multi_kernel":
            self._raise_anomaly("multi_kernel", decision.get("listeners"))
            self.state = "degraded"
            return False
        if action == "cross_backend_kernel":
            # 任一见另一后端本工程核 ⇒ 不 spawn、不杀；显式异常 + degraded。
            self._raise_cross_backend(decision.get("listeners"))
            self.state = "degraded"
            return False
        if action == "undecidable":
            self._last_fail_loud = "undecidable"
            self.state = "degraded"
            self._emit("undecidable", level="ERROR",
                       port=decision.get("port"), reason=decision.get("reason"))
            return False
        if action == "fail_loud":
            self._last_fail_loud = decision.get("reason")
            self.state = "degraded"
            extra: Dict[str, Any] = {}
            if "confirmCount" in decision:
                extra["confirmCount"] = decision.get("confirmCount")
                extra["threshold"] = decision.get("threshold")
            self._emit("fail_loud", level="ERROR", reason=decision.get("reason"),
                       port=decision.get("port"), pid=decision.get("pid"),
                       **extra)
            return False
        if action == "wait":
            return False
        self._emit("unknown_decision", level="ERROR", decision=decision)
        return False

    def _raise_anomaly(self, kind: str, listeners: Any = None) -> None:
        self.anomaly = kind
        now = self.now_fn()
        if now - self._last_anomaly_emit_at < max(5.0, self.poll_interval_s * 6):
            return
        self._last_anomaly_emit_at = now
        self._emit("multi_kernel_anomaly", level="ERROR", kind=kind,
                   listeners=listeners, leaseId=self.lease_id,
                   actualPort=self.current_port)

    def _adopt(self, port: int, pid: int) -> None:
        now = self.now_fn()
        self._clear_ours_unhealthy()
        lease_id = str(uuid.uuid4())
        self.lease_id = lease_id
        self.generation += 1
        self.current_port = int(port)
        self.adopted = True
        fallback_used = int(port) != self.canonical_port
        self.fallback = {
            "used": fallback_used,
            "reason": "canonical_occupied_by_non_kernel" if fallback_used else None,
            "from": self.canonical_port if fallback_used else None,
        }
        self.state = "ready"
        self.running = True
        self._consec_miss = 0
        self.retry.mark_healthy(now)
        lease_config_path, lease_config_hash = self._lease_config()
        self._lease = build_lease_payload(
            lease_id=lease_id, guard_pid=self.pid, kernel_pid=int(pid),
            actual_port=int(port), config_path=lease_config_path,
            config_hash=lease_config_hash, adopted=True,
            fallback_used=fallback_used,
            fallback_reason=self.fallback["reason"],
            fallback_from=self.fallback["from"],
            state="ready", generation=self.generation, guard_seq=self.seq,
            started_at=_now_iso(), canonical_port=self.canonical_port,
        )
        self._write_lease(state="ready")
        self._emit("adopt", port=port, pid=pid, leaseId=lease_id,
                   adopted=True, fallbackUsed=fallback_used)

    def _resolve_mask_env_for_spawn(self) -> Dict[str, str]:
        """f29 WP4：mask env 注入点（`compat` 返回 `{}`）；异常 → fail-closed。"""
        try:
            return dict(self.mask_env_fn() or {})
        except Exception as exc:  # noqa: BLE001 —— 不拖垮 guardian
            self._emit("mask_invalid_fail_closed", level="ERROR",
                       policy="fail_closed", mode="mask", error=repr(exc)[:500])
            return dict(_MASK_FAIL_CLOSED_ENV)

    def _spawn_and_bind(self, port: int, *, fallback_used: bool = False,
                        fallback_reason: Optional[str] = None,
                        fallback_from: Optional[int] = None,
                        event_ok: str = "spawn_ok") -> bool:
        now = self.now_fn()
        # 资源门（§4.16）：不满足不 spawn（不叠加负载）
        try:
            avail = self.avail_mb_fn() if self.avail_mb_fn else None
        except Exception:
            avail = None
        if avail is not None and avail < MIN_SPAWN_AVAIL_MB:
            self._emit("spawn_gate_denied", level="ERROR", availMB=avail,
                       requiredMB=MIN_SPAWN_AVAIL_MB,
                       warnBelowMb=RESOURCE_WARN_MB,
                       policyVersion=RESOURCE_POLICY_VERSION)
            self._record_failure(now, reason="spawn_gate")
            return False
        try:
            rss = self.rss_mb_fn() if self.rss_mb_fn else None
        except Exception:
            rss = None
        if rss is not None and rss > MAX_GUARD_RSS_MB:
            self._emit("resource_abort", level="ERROR", rssMB=rss,
                       limitMB=MAX_GUARD_RSS_MB)
            self._record_failure(now, reason="guard_rss")
            return False

        try:
            preseed_ok = bool(self.plugin_preseed_fn(self.config_path, log_fn=self.log_fn))
        except TypeError:
            preseed_ok = bool(self.plugin_preseed_fn())
        if not preseed_ok:
            self._emit("plugin_preseed_failed", level="ERROR")
            self._record_failure(now, reason="plugin_preseed")
            return False

        mask_extra = self._resolve_mask_env_for_spawn()
        env = sanitize_kernel_env(self.env, port, self.config_path, extra=mask_extra)
        # A′/W1 修正（2026-12-01，响应延迟调优）：后端策略专属 env 必须在**真实 spawn 路径**
        # 生效。此前 `_spawn_and_bind` 只调用 `sanitize_kernel_env`，`strategy.prepare_env`
        # 从未被调用 = 惰性死代码 ⇒ prokaryon 的 EUREKA_PROVIDER_CONTRACT / EUREKA_MODEL_REF /
        # EUREKA_MODEL_RUNNER / F701_MODEL_STREAM / EUREKA_DELTA_SINK 等**从未注入核子进程**
        # （旧核能跑仅因启动环境经 self.env 透传了部分键；重启即在缺 env 的核上暴露 model 失败）。
        # 合并策略：先 sanitize（含 mask），再叠加 strategy.prepare_env（prokaryon 专属；
        # opencode 的 prepare_env == sanitize 幂等，无副作用）。失败不拖垮 spawn（记事件）。
        try:
            strat_env = self.strategy.prepare_env(self.env, port, extra=mask_extra)
            if isinstance(strat_env, dict):
                env.update({str(k): str(v) for k, v in strat_env.items()})
        except Exception as exc:  # noqa: BLE001 —— 策略 env 失败不得拖垮 spawn
            self._emit("prepare_env_failed", level="ERROR", error=repr(exc)[:300])
        lease_id = str(uuid.uuid4())
        self._emit("spawn", port=port, fallbackUsed=fallback_used,
                   fallbackReason=fallback_reason,
                   maskEnvKeys=[k for k in ("OPENCODE_DISABLE_PROJECT_CONFIG",
                                            "EUREKA_MASK_MODE",
                                            "EUREKA_MASK_SOURCES_READONLY")
                                if k in env])
        proc = None
        pid: Optional[int] = None
        try:
            proc = self.spawn_fn(int(port), env)
            pid = getattr(proc, "pid", None)
            if pid is None and isinstance(proc, dict):
                pid = proc.get("pid")
        except Exception as exc:
            self._emit("spawn_error", level="ERROR", port=port, error=repr(exc))
        if pid is None:
            self._emit("spawn_fail", level="ERROR", port=port, reason="no_pid")
            self._record_failure(now, reason="spawn_fail")
            return False

        # 出生证在 Popen 成功后**立即**写（不等 health）：guard 在探活窗口内崩溃时，
        # 重启后的所有权谓词仍能凭 F1+F3 识别该核并收养，避免留下不可判定的孤儿。
        created = get_process_create_time(int(pid))
        self._write_birth_cert(int(pid), int(port), lease_id,
                               created_at_ms=int(created * 1000) if created else 0)

        body = self._wait_healthy(int(port), self.probe_window_s)
        if body is None:
            stats = dict(self._last_health_stats or {})
            self._terminate_spawned(int(pid), int(port))
            self._emit("spawn_fail", level="ERROR", port=port, pid=pid,
                       reason="health_timeout",
                       attempts=stats.get("attempts"),
                       lastError=stats.get("lastError"),
                       lastElapsedMs=stats.get("lastElapsedMs"),
                       confirmError=stats.get("confirmError"),
                       windowS=stats.get("windowS", self.probe_window_s),
                       policy=HEALTH_PROBE_POLICY_VERSION)
            self._record_failure(now, reason="health_timeout")
            return False

        self.lease_id = lease_id
        self.generation += 1
        self.current_port = int(port)
        self.adopted = False
        self.fallback = {
            "used": bool(fallback_used),
            "reason": fallback_reason if fallback_used else None,
            "from": fallback_from if fallback_used else None,
        }
        self.state = "ready"
        self.running = True
        self._consec_miss = 0
        self._last_fail_loud = None
        self._clear_ours_unhealthy()
        self.retry.mark_healthy(now)

        lease_config_path, lease_config_hash = self._lease_config()
        self._lease = build_lease_payload(
            lease_id=lease_id, guard_pid=self.pid, kernel_pid=int(pid),
            actual_port=int(port), config_path=lease_config_path,
            config_hash=lease_config_hash, adopted=False,
            fallback_used=bool(fallback_used),
            fallback_reason=fallback_reason if fallback_used else None,
            fallback_from=fallback_from if fallback_used else None,
            state="ready", generation=self.generation, guard_seq=self.seq,
            started_at=_now_iso(), canonical_port=self.canonical_port,
        )
        self._write_lease(state="ready")
        self._emit(event_ok, port=port, pid=pid, leaseId=lease_id,
                   fallbackUsed=bool(fallback_used),
                   fallbackReason=fallback_reason if fallback_used else None)
        # 模块17 R-1 / §六-4：重启（首启/spawn）成功后触发核启动孤儿对账。
        self._trigger_orphan_reconcile(int(port))
        return True

    def _write_birth_cert(self, pid: int, port: int, lease_id: str,
                          created_at_ms: int) -> None:
        lease_config_path, lease_config_hash = self._lease_config()
        fallback_exe = (sys.executable if self.backend == BACKEND_PROKARYON
                        else self.kernel_bin)
        payload = {
            "pid": pid,
            "createdAtMs": created_at_ms,
            "exePath": get_process_exe(pid) or fallback_exe,
            "configPath": lease_config_path,
            "xdgRoots": {
                "XDG_CONFIG_HOME": os.environ.get("XDG_CONFIG_HOME", ""),
                "XDG_DATA_HOME": os.environ.get("XDG_DATA_HOME", ""),
                "XDG_CACHE_HOME": os.environ.get("XDG_CACHE_HOME", ""),
                "XDG_STATE_HOME": os.environ.get("XDG_STATE_HOME", ""),
            },
            "configHash": lease_config_hash,
            "leaseId": lease_id,
            "canonicalPort": self.canonical_port,
            "actualPort": port,
        }
        os.makedirs(self.paths.birth_dir, exist_ok=True)
        atomic_write_json(os.path.join(self.paths.birth_dir, "%s.json" % pid), payload)

    def _probe_health(self, port: int,
                      timeout_s: Optional[float] = None, *, retry: bool = False
                      ) -> Tuple[Optional[dict], Dict[str, Any]]:
        """详细探测：返回 `(body, info)`；`info` 带端口/超时/耗时/错误类型（不静默）。

        `retry=True`（周期健康判定路径）：瞬态失败做 7×1s 有界退避重试（每次新建连接），
        重试窗口内恢复即返回 body。`retry=False`（spawn 等待 `_wait_healthy`）：单次探测，
        由调用方既有的窗口/最终确认机制负责重试（避免叠加放大）。
        """
        timeout_s = float(self.probe_attempt_timeout_s if timeout_s is None else timeout_s)
        attempts = _pacing_retry_attempts() if retry else 1
        interval = _pacing_retry_interval_s()
        last_info: Dict[str, Any] = {}
        for attempt in range(1, attempts + 1):
            started = self.now_fn()
            error: Optional[str] = None
            body: Optional[dict] = None
            try:
                body, error = self.health_probe_fn(int(port), timeout_s)
            except Exception as exc:  # noqa: BLE001 —— 注入探针异常也必须记录
                body, error = None, "%s: %s" % (type(exc).__name__, str(exc)[:200])
            if body is not None and not isinstance(body, dict):
                body = {}
            if body is None and not error:
                error = "health_probe_none"
            info = {
                "port": int(port),
                "timeoutS": round(timeout_s, 3),
                "elapsedMs": int(max(0.0, self.now_fn() - started) * 1000),
                "error": error,
            }
            if body is not None:
                return body, info
            last_info = info
            if attempt < attempts:
                self.sleep_fn(interval)
        return None, last_info

    def _wait_healthy(self, port: int, timeout_s: float) -> Optional[dict]:
        """有界等待核健康：短单探 + 低频轮询 + 终止前最终确认（U-31）。

        - 常规窗口：单探 `probe_attempt_timeout_s`（默认 1s），间隔 `probe_interval_s`
          （默认 0.75s）；双重有界（deadline + 迭代上限，防注入时钟不前进）。
        - 窗口耗尽 ≠ 立即判死：以 `FINAL_CONFIRM_TIMEOUT_S`（默认 3s）连续探测
          `FINAL_CONFIRM_ATTEMPTS`（默认 2）次；任一失败才返回 None（判死）。
        - 任何失败均落事件（首探失败 + 耗尽汇总），不静默。
        """
        timeout_s = max(0.0, float(timeout_s))
        interval = max(0.05, float(self.probe_interval_s))
        deadline = self.now_fn() + timeout_s
        max_iters = max(1, int(timeout_s / interval) + 2)
        attempts = 0
        first_error_logged = False
        last: Dict[str, Any] = {}
        self._last_health_stats = {}
        for _ in range(max_iters):
            body, info = self._probe_health(int(port))
            attempts += 1
            last = info
            if body is not None:
                ok, reject_reason = self._body_acceptable(body)
                if ok:
                    return body
                # 写平面 / ready 不成立 = half_dead：不返回健康，计入失败。
                info = dict(info)
                info["error"] = "half_dead:%s" % (reject_reason,)
                last = info
                self._emit("half_dead", level="WARN", port=int(port),
                           reason=reject_reason)
            if not first_error_logged:
                first_error_logged = True
                self._emit("health_probe_fail", level="WARN", **info,
                           attempt=attempts, windowS=round(timeout_s, 3),
                           policy=HEALTH_PROBE_POLICY_VERSION)
            if self.stopping or self.now_fn() >= deadline:
                break
            remaining = deadline - self.now_fn()
            self.sleep_fn(min(interval, max(0.0, remaining)))

        # 终止前最终确认：连续多次更长超时探测；成功 ⇒ 保留/adopt，不杀。
        confirm_body: Optional[dict] = None
        confirm_error: Optional[str] = None
        confirm_attempts = 0
        for i in range(max(0, int(FINAL_CONFIRM_ATTEMPTS))):
            if self.stopping:
                confirm_error = "stopping"
                break
            body, info = self._probe_health(int(port), timeout_s=FINAL_CONFIRM_TIMEOUT_S)
            confirm_attempts += 1
            last = info
            if body is None:
                confirm_error = info.get("error")
                break
            ok, reject_reason = self._body_acceptable(body)
            if not ok:
                confirm_error = "half_dead:%s" % (reject_reason,)
                self._emit("half_dead", level="WARN", port=int(port),
                           reason=reject_reason)
                break
            confirm_body = body
            if i + 1 < FINAL_CONFIRM_ATTEMPTS:
                self.sleep_fn(interval)
        if confirm_body is not None and confirm_error is None:
            self._emit("health_final_confirm_ok", level="WARN",
                       port=int(port), attempts=attempts,
                       confirmAttempts=confirm_attempts,
                       windowS=round(timeout_s, 3),
                       confirmTimeoutS=FINAL_CONFIRM_TIMEOUT_S,
                       policy=HEALTH_PROBE_POLICY_VERSION)
            return confirm_body

        self._last_health_stats = {
            "attempts": attempts,
            "lastError": last.get("error"),
            "lastElapsedMs": last.get("elapsedMs"),
            "windowS": round(timeout_s, 3),
            "confirmAttempts": confirm_attempts,
            "confirmError": confirm_error,
            "confirmTimeoutS": FINAL_CONFIRM_TIMEOUT_S,
        }
        self._emit("health_probe_exhausted", level="ERROR", port=int(port),
                   **self._last_health_stats,
                   policy=HEALTH_PROBE_POLICY_VERSION)
        return None

    def _terminate_spawned(self, pid: int, port: int) -> None:
        """精确单 PID；2s 后同口仍被同一 PID 占 ⇒ 受控 `/T`（D10=B）。"""
        if not self.pid_alive_fn(pid):
            return
        try:
            self.stop_pid_fn(pid)
        except TypeError:
            self.stop_pid_fn(pid, tree=False)
        if self.wait_pid_dead_fn(pid):
            return
        # 二次窗口：仍活且仍占同口 ⇒ 同一已核验 PID 的受控树杀
        if self._port_owned_by(port, pid):
            try:
                self.stop_pid_fn(pid, tree=True)
            except TypeError:
                self.stop_pid_fn(pid)
            self.wait_pid_dead_fn(pid)
            self._emit("tree_kill_verified", level="WARN", pid=pid, port=port)

    def _port_owned_by(self, port: int, pid: int) -> bool:
        scan = self._port_scan()
        if not scan:
            return False
        return any(int(e.get("port", -1)) == int(port)
                   and int(e.get("pid", -1)) == int(pid) for e in scan)

    # ---- 失败 / 重试 ----------------------------------------------------------

    def _record_failure(self, now: float, *, reason: str) -> None:
        quiesced = self.retry.record_failure()
        self._emit("respawn_fail", level="ERROR", reason=reason,
                   total=self.retry.total, max=MAX_ATTEMPTS,
                   quiesced=quiesced)
        if quiesced:
            self.state = "quiesced"
            self.running = False
            if self._lease:
                self._write_lease(state="quiesced")
            self._emit("quiesce", level="ERROR", total=self.retry.total,
                       max=MAX_ATTEMPTS)
            return
        delay = self.retry.delay_for_next_attempt() or 0
        self._next_attempt_at = now + float(delay)
        self.state = "degraded"

    def _respawn_port_guard(self, port: int) -> Optional[str]:
        """重起前同口占用检查：本工程核/不可判定 ⇒ 阻断（不 spawn 第二核）。"""
        scan = self._port_scan()
        if scan is None:
            return None                     # 枚举不可得：交给 bind 失败兜底（同口不会双 listener）
        owners = {int(e.get("pid", -1)) for e in scan
                  if int(e.get("port", -1)) == int(port)}
        owners.discard(os.getpid())
        if not owners:
            return None
        for pid in sorted(owners):
            verdict = self._identify(pid).verdict
            if verdict == OWNER_OURS:
                return "second_kernel_detected"
            if verdict == OWNER_UNDECIDABLE:
                return "undecidable_owner"
        return "port_occupied_by_non_kernel"

    def _respawn(self, now: float) -> bool:
        if self.retry.quiesced:
            return False
        if now < self._next_attempt_at:
            return False
        # 锁内二次确认（单 guard 已持锁；防御外部恢复）。
        # 必须同时满足「lease.pid 仍存活」——防端口被外部进程复用后 healthz 假健康。
        lease_pid = (self._lease or {}).get("pid")
        if (self.current_port is not None and lease_pid
                and self.pid_alive_fn(lease_pid)
                and self._health_ok(self.health_fn(self.current_port))):
            self._consec_miss = 0
            self.retry.mark_healthy(now)
            self._emit("respawn_skipped_healthy", port=self.current_port)
            return True
        prev_port = self.current_port
        if prev_port is None:
            return False

        # 跨后端双核：另一后端已有本工程核 ⇒ 绝不 respawn 第二核。
        cross = self._scan_cross_backend()
        if cross:
            self._raise_cross_backend(cross)
            self._record_failure(now, reason="cross_backend_kernel")
            return False

        # 先精确清掉 lease 记录的旧核 PID（单 PID；必要时同一 PID 受控 /T），
        # 再确认同口未被第二核/未知进程占用——否则绝不 spawn（防第二核）。
        old_pid = (self._lease or {}).get("pid")
        if old_pid and self.pid_alive_fn(old_pid):
            self._terminate_spawned(int(old_pid), int(prev_port))
        blocked = self._respawn_port_guard(int(prev_port))
        if blocked is not None:
            if blocked == "second_kernel_detected":
                self._raise_anomaly("multi_kernel",
                                    [{"port": prev_port, "pid": "unknown"}])
            else:
                self._emit("respawn_blocked", level="ERROR", port=prev_port,
                           reason=blocked)
            self._record_failure(now, reason=blocked)
            return False

        self._emit("respawn", port=prev_port, attempt=self.retry.total + 1,
                   delayS=self.retry.delay_for_next_attempt())
        ok = self._spawn_and_bind(
            int(prev_port),
            fallback_used=bool(self.fallback.get("used")),
            fallback_reason=self.fallback.get("reason"),
            fallback_from=self.fallback.get("from"),
            event_ok="respawn_ok",
        )
        return ok

    # ---- 周期二核检测（O-8 / B0 §4.9.4） --------------------------------------

    def second_kernel_scan(self) -> Optional[List[dict]]:
        if not self._lease or self._lease.get("state") != "ready":
            return None
        scan = self._port_scan()
        if scan is None:
            self._emit("second_kernel_scan_unavailable", level="WARN")
            return None
        main_port = self._lease.get("actualPort")
        main_pid = self._lease.get("pid")
        findings: List[dict] = []
        found_multi = False
        for entry in scan:
            try:
                port = int(entry.get("port"))
                pid = int(entry.get("pid") or 0)
            except (TypeError, ValueError):
                continue
            if port == main_port or pid == main_pid:
                continue
            result = self._identify(pid)
            item = {"port": port, "pid": pid, "verdict": result.verdict,
                    "fields": result.fields}
            findings.append(item)
            if result.verdict == OWNER_OURS:
                # 只报 anomaly：不杀、不收养、不改 lease
                found_multi = True
                self._raise_anomaly("multi_kernel", findings)
            elif result.verdict == OWNER_UNDECIDABLE:
                self._emit("undecidable_owner", level="WARN", port=port,
                           pid=pid, fields=result.fields, reason=result.reason)
            else:
                self._emit("foreign_listener", port=port, pid=pid,
                           verdict=result.verdict)
        if not found_multi and self.anomaly == "multi_kernel":
            self.anomaly = None
        # 联合视图：另一后端的本工程核同样计为跨后端双核异常（只报不杀）。
        cross = self._scan_cross_backend()
        if cross:
            findings.extend(cross)
            self._raise_cross_backend(cross)
        return findings

    # ---- 单次 poll ------------------------------------------------------------

    def _consume_reset_request(self) -> bool:
        """人类恢复入口（D5）：消费 `--reset` 请求文件，清零预算并重新做启动决策。"""
        if not os.path.exists(self.paths.reset_flag):
            return False
        remove_file(self.paths.reset_flag)
        was_quiesced = self.retry.quiesced
        healthy_ready = self.running and self.state == "ready" and self._consec_miss == 0
        self.retry.total = 0
        self.retry.fast_used = 0
        self.retry.slow_used = 0
        self.retry.quiesced = False
        self.retry.healthy_since = None
        self._quiesced_healthy_since = None
        self._next_attempt_at = 0.0
        self._consec_miss = 0
        if was_quiesced or not healthy_ready:
            self.running = False
            self.state = "degraded"
            if self._lease:
                self._write_lease(state="degraded")
        self._emit("retry_reset", level="INFO", reason="manual_reset")
        return True

    def poll_once(self) -> bool:
        """内核判定一次 + f34 守卫 ensure（后者异常绝不拖累前者）。"""
        try:
            return self._poll_kernel_once()
        finally:
            self._tick_f34_supervisor()

    def _tick_f34_supervisor(self) -> None:
        supervisor = self.f34_supervisor
        if supervisor is None or self.stopping:
            return
        try:
            kernel_ready = bool(self.running and self.state == "ready")
            status = supervisor.tick(kernel_ready=kernel_ready) or {}
            state = str(status.get("state") or "")
            if state and state != self._f34_last_state:
                level = "INFO" if state == "running" else (
                    "ERROR" if state in ("blocked", "error") else "WARN")
                self._emit("f34_guard_" + state, level=level,
                           f34Guard=status)
                self._f34_last_state = state
        except Exception as exc:  # noqa: BLE001 —— 守卫看护异常绝不拖累核看护
            self._emit("f34_guard_supervisor_error", level="WARN", error=repr(exc))

    def _poll_kernel_once(self) -> bool:
        now = self.now_fn()
        self.seq += 1

        if self.stopping:
            return False

        self._consume_reset_request()

        if self.retry.quiesced:
            self.state = "quiesced"
            # 人类可能已手工恢复核：连续健康 10 分钟仍允许计数归零并恢复看护
            healthy = (self.current_port is not None
                       and self._health_ok(self.health_fn(self.current_port)))
            if healthy:
                if self._quiesced_healthy_since is None:
                    self._quiesced_healthy_since = now
                elif now - self._quiesced_healthy_since >= RETRY_RESET_HEALTHY_S:
                    self.retry.total = 0
                    self.retry.fast_used = 0
                    self.retry.slow_used = 0
                    self.retry.quiesced = False
                    self.retry.healthy_since = now
                    self._quiesced_healthy_since = None
                    self.state = "ready"
                    self.running = True
                    if self._lease:
                        self._write_lease(state="ready")
                    self._emit("retry_reset", level="INFO", reason="quiesced_healthy_10m")
            else:
                self._quiesced_healthy_since = None
            self._emit("quiesced_alert", level="ERROR",
                       total=self.retry.total, max=MAX_ATTEMPTS)
            self._write_guard_record()
            if self._lease and self.retry.quiesced:
                self._write_lease(state="quiesced")
            return bool(self.running)

        if not self.running or self.current_port is None:
            if now < self._next_attempt_at:
                self._write_guard_record()
                return False
            decision = self.startup_decision()
            self.apply_decision(decision)
            self._write_guard_record()
            return bool(self.running)

        # running：健康 / 判死 / 二核检测（lease.pid 必须仍存活；防端口被复用后假健康）
        lease_pid = (self._lease or {}).get("pid")
        pid_ok = bool(lease_pid) and self.pid_alive_fn(lease_pid)
        # 模块17 #1（§四 / §六）+ G2 统一不杀：**存活 pid 一律不 respawn**（不因 comm
        # 是否接线分叉）；慢/未知/health miss 只升级，仅 lease pid 退出（独立死亡证据）
        # 后按 miss 阈值 respawn。
        if pid_ok:
            # 周期健康判定：瞬态失败先做 7×1s 有界重试（慢 ≠ 死），再判 slow/unknown。
            body, probe = self._probe_health(int(self.current_port), retry=True)
            self._report_comm_peer_alive(True)
        else:
            body = None
            probe = {"port": self.current_port, "timeoutS": None,
                     "elapsedMs": None, "error": "lease_pid_dead"}
            # 独立死亡证据：进程退出 → comm dead（TransportHealth disconnected_confirmed）。
            self._report_comm_death("lease_pid_dead")
        healthy = False
        half_dead_reason: Optional[str] = None
        deep_unhealthy_reason: Optional[str] = None
        if pid_ok:
            if body is not None:
                shallow_ok, half_dead_reason = self._body_acceptable(body)
                if shallow_ok:
                    # P3 深健康闸门（2026-12-12）：浅 /api/health 通过 ≠ 健康——
                    # 慢/不可观测（/session/status 超时 或 comm 通道 unhealthy）不判健康。
                    deep_ok, deep_reason = self._deep_health_ok(int(self.current_port))
                    if deep_ok:
                        healthy = True
                    else:
                        deep_unhealthy_reason = deep_reason
                elif half_dead_reason:
                    self._emit("half_dead", level="WARN", port=self.current_port,
                               reason=half_dead_reason)
                    # 进程活但写平面/ready 失败 = abnormal（非确死）→ 不重启。
                    deep_unhealthy_reason = "half_dead:%s" % (half_dead_reason,)
            else:
                # 浅探不可达但进程仍活：旁路采样记不可观测（slow/unknown）。
                # **不累计 miss、不 respawn**（观测=故障通道修复点）。
                self._report_comm_rtt(False, None, probe.get("error"))
                deep_unhealthy_reason = "shallow_unreachable:%s" % (
                    probe.get("error") or "unknown")
            if not healthy and deep_unhealthy_reason is None:
                deep_unhealthy_reason = "probe_unacceptable"
        if healthy:
            self._consec_miss = 0
            self._last_fail_loud = None
            self._clear_ours_unhealthy()
            self.state = "ready"
            self._report_comm_revive()
            if self.retry.mark_healthy(now):
                self._emit("retry_reset", level="INFO")
            self._write_lease(state="ready")
            if self.seq % self.second_kernel_scan_every == 0:
                self.second_kernel_scan()
        elif deep_unhealthy_reason is not None:
            # P3/#1：慢/不可观测 ≠ 死。升级事件 + 保持 running；
            # **不累计 miss、不 respawn、不 terminate**（活进程不被当死杀掉）。
            self._consec_miss = 0
            self._last_fail_loud = None
            self._escalate_slow(deep_unhealthy_reason)
        else:
            # 确死（pid 退出）或 comm_health 未接线的 legacy 注入路径。
            self._consec_miss += 1
            self.retry.mark_unhealthy()
            # 消费方不应再看到 ready：核缺失期间 lease 显式降级（仍需 health+pid 校验）
            if self._lease and self._lease.get("state") == "ready":
                self._write_lease(state="degraded")
            self._emit("probe_miss", level="WARN", port=self.current_port,
                       miss=self._consec_miss, threshold=self.miss_threshold,
                       error=("half_dead:%s" % (half_dead_reason,)
                              if half_dead_reason else probe.get("error")),
                       elapsedMs=probe.get("elapsedMs"),
                       timeoutS=probe.get("timeoutS"),
                       policy=HEALTH_PROBE_POLICY_VERSION)
            if self._consec_miss >= self.miss_threshold:
                self._respawn(now)
        self._write_guard_record()
        return self.running

    # ---- 主循环 / 停机 --------------------------------------------------------

    def run(self) -> int:
        try:
            locked = self.acquire_runtime_lock()
        except Exception as exc:
            self._emit("lock_error", level="ERROR", lockPath=self.paths.lock,
                       error=repr(exc))
            self._log("跨进程锁不可用（fail-loud）: %r" % (exc,), "ERROR")
            return 2
        if not locked:
            self._emit("already_running", level="ERROR", lockPath=self.paths.lock)
            self._log("已有 guard 持有跨进程锁，拒绝启动（单 guard 纪律）", "ERROR")
            return 3
        try:
            self._clear_stale_guard_record()
            if not self._write_guard_record():
                self._emit("guard_record_write_failed", level="ERROR",
                           path=self.paths.guard_record)
                self._log("guard pidfile 不可写（fail-loud）", "ERROR")
                return 2
            if self.healthz_port:
                self._start_health_server()
            self._log("共享核看护就绪 pid=%d canonical=%d lock=%s" % (
                self.pid, self.canonical_port, self.paths.lock))
            while not self.stopping:
                self.poll_once()
                if self.stopping:
                    break
                self.sleep_fn(self.poll_interval_s)
        except KeyboardInterrupt:
            self._log("接收中断，停止看护")
        finally:
            self._shutdown()
        return 0

    def _shutdown(self) -> None:
        self.stopping = True
        self._emit("stopping", pid=self.pid)
        if self.f34_supervisor is not None:
            try:
                result = self.f34_supervisor.stop() or {}
                self._emit("f34_guard_stopped", **result)
            except Exception as exc:  # noqa: BLE001
                self._emit("f34_guard_stop_error", level="WARN", error=repr(exc))
        if self._lease and self._lease.get("state") == "ready":
            self._write_lease(state="stopped")
        if self._health_server is not None:
            try:
                self._health_server.shutdown()
            except Exception:
                pass
            self._health_server = None
        remove_file(self.paths.guard_record)
        self.release_runtime_lock()

    # ---- 可选 healthz HTTP 面 --------------------------------------------------

    def _start_health_server(self) -> None:
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

        guardian = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                if self.path.split("?")[0] not in ("/healthz", "/status"):
                    self.send_response(404)
                    self.end_headers()
                    return
                payload = guardian.status_snapshot(probe_kernel=False)
                body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, fmt, *args):  # 静默：不污染 stdout
                return

        server = ThreadingHTTPServer(("127.0.0.1", self.healthz_port), Handler)
        server.daemon_threads = True
        thread = threading.Thread(target=server.serve_forever, daemon=True,
                                  name="kernel-guard-healthz")
        thread.start()
        self._health_server = server
        self._emit("healthz_listen", port=self.healthz_port)

    def status_snapshot(self, *, probe_kernel: bool = False) -> Dict[str, Any]:
        lease = read_lease(self.paths.lease)
        kernel_health = None
        if probe_kernel and lease and isinstance(lease.get("actualPort"), int):
            kernel_health = self.health_fn(int(lease["actualPort"])) is not None
        return {
            "schemaVersion": LEASE_SCHEMA_VERSION,
            "kind": GUARD_KIND,
            "guardPid": self.pid,
            "backend": self.backend,
            "state": self.state,
            "leaseId": self.lease_id,
            "canonicalPort": self.canonical_port,
            "actualPort": self.current_port,
            "adopted": self.adopted,
            "fallback": dict(self.fallback),
            "anomaly": self.anomaly,
            "quiesced": self.retry.quiesced,
            "retry": self.retry.snapshot(),
            "seq": self.seq,
            "heartbeatAtMs": int(self.now_fn() * 1000),
            "leaseState": (lease or {}).get("state"),
            "leasePid": (lease or {}).get("pid"),
            "kernelHealthy": kernel_health,
            # P3（2026-12-12）：深健康（/session/status + comm_health）独立暴露——
            # 慢/不可观测 ⇒ slow/unknown（不是健康，也不是死）。
            "kernelDeepHealth": self.kernel_deep_health,
            "f34Guard": (
                self.f34_supervisor.status()
                if self.f34_supervisor is not None
                else f34_guard_status(self.env)
            ),
        }

    # ---- 生产 spawn -----------------------------------------------------------

    def _default_spawn_fn(self, port: int, env: Dict[str, str]):
        """兼容入口：委派给当前后端策略（opencode argv 逐字不变）。"""
        return self.strategy.spawn(port, env)


# ============================================================================
# status / stop
# ============================================================================


def classify_freshness(now_ms: int, heartbeat_ms: Optional[int],
                       poll_interval_ms: int) -> str:
    """互斥三段：d<=2×poll fresh；2×<d<=3× stale_warn；d>3× blind；缺失 blind。"""
    if not isinstance(heartbeat_ms, (int, float)) or heartbeat_ms <= 0:
        return "blind"
    poll = max(1, int(poll_interval_ms or 5000))
    delta = int(now_ms - heartbeat_ms)
    if delta < 0:
        # 未来心跳 = 时钟不可信；fail-closed 判 blind（不得因 clamp 成 fresh）。
        return "blind"
    if delta <= 2 * poll:
        return "fresh"
    if delta <= 3 * poll:
        return "stale_warn"
    return "blind"


def status_report(paths: Optional[GuardPaths] = None,
                  *, health_fn: Optional[Callable[[int], Optional[dict]]] = None,
                  now_ms: Optional[int] = None,
                  pid_alive_fn: Callable[[Any], bool] = pid_alive) -> Dict[str, Any]:
    paths = paths or GuardPaths()
    record = read_json(paths.guard_record)
    lease = read_lease(paths.lease)
    now_ms = int(now_ms if now_ms is not None else time.time() * 1000)
    if not record:
        return {
            "guardPresent": False,
            "guardPath": paths.guard_record,
            "backend": None,
            "lease": lease,
            "leasePresent": lease is not None,
            "freshness": "blind",
            "f34Guard": f34_guard_status(now_ms=now_ms),
        }
    guard_pid = record.get("pid")
    alive = bool(pid_alive_fn(guard_pid))
    heartbeat = record.get("heartbeatAtMs")
    freshness = classify_freshness(
        now_ms, heartbeat, int(record.get("pollIntervalMs") or 5000))
    kernel_health = None
    if health_fn is not None:
        port = None
        if lease and isinstance(lease.get("actualPort"), int):
            port = int(lease["actualPort"])
        elif isinstance(record.get("actualPort"), int):
            port = int(record["actualPort"])
        if port is not None:
            kernel_health = health_fn(port) is not None
    return {
        "guardPresent": True,
        "guardPath": paths.guard_record,
        "backend": record.get("backend"),
        "guard": {
            "pid": guard_pid,
            "backend": record.get("backend"),
            "alive": alive,
            "state": record.get("state"),
            "startedAtMs": record.get("startedAtMs"),
            "heartbeatAtMs": heartbeat,
            "seq": record.get("seq"),
            "retry": record.get("retry"),
            "anomaly": record.get("anomaly"),
            "quiesced": record.get("quiesced"),
            "resourcePolicyVersion": record.get("resourcePolicyVersion") or 0,
            "spawnGateMb": record.get("spawnGateMb"),
            "warnBelowMb": record.get("warnBelowMb"),
        },
        "leasePresent": lease is not None,
        "lease": {
            "leaseId": (lease or {}).get("leaseId"),
            "state": (lease or {}).get("state"),
            "pid": (lease or {}).get("pid"),
            "actualPort": (lease or {}).get("actualPort"),
            "canonicalPort": (lease or {}).get("canonicalPort"),
            "adopted": (lease or {}).get("adopted"),
            "fallback": (lease or {}).get("fallback"),
            "asOf": (lease or {}).get("asOf"),
        } if lease else None,
        "kernelHealthy": kernel_health,
        "freshness": freshness,
        "nowMinusHeartbeatMs": (now_ms - int(heartbeat)) if isinstance(heartbeat, (int, float)) else None,
        "f34Guard": f34_guard_status(now_ms=now_ms),
    }


def _looks_like_guard(pid: int) -> bool:
    """pidfile 的 PID 可能是复用后的无关进程；能取到 cmdline 时必须含 kernel_guardian。"""
    cmdline = get_process_cmdline(pid)
    if not cmdline:
        return True                    # 取不到不作为否决（保持既有 stop 语义）
    return any("kernel_guardian" in str(part) for part in cmdline)


def stop_flow(paths: Optional[GuardPaths] = None, *,
              pid_alive_fn: Callable[[Any], bool] = pid_alive,
              stop_pid_fn: Callable[..., bool] = stop_pid,
              wait_pid_dead_fn: Optional[Callable[[int], bool]] = None) -> Dict[str, Any]:
    """`--stop`：仅在 guard pidfile 存在时动作；精确单 PID，**不树杀**。"""
    paths = paths or GuardPaths()
    record = read_json(paths.guard_record)
    if record is None:
        return {"stopped": False, "reason": "no_guard_pidfile",
                "guardPath": paths.guard_record}
    guard_pid = record.get("pid")
    guard_killed = False
    guard_identity_ok = True
    if guard_pid and pid_alive_fn(guard_pid):
        guard_identity_ok = _looks_like_guard(int(guard_pid))
        if not guard_identity_ok:
            # PID 复用：不动该进程；移除陈旧 pidfile（否则下次 launcher 会误判 alive）
            removed = remove_file(paths.guard_record)
            return {"stopped": False, "reason": "guard_identity_mismatch",
                    "guardPath": paths.guard_record, "guardPid": guard_pid,
                    "guardKilled": False, "pidfileRemoved": removed}
        guard_killed = bool(stop_pid_fn(guard_pid))
        if wait_pid_dead_fn:
            wait_pid_dead_fn(int(guard_pid))

    kernel_pid = None
    kernel_killed = False
    lease = read_lease(paths.lease)
    lease_owned_by_guard = bool(lease and lease.get("guardPid") == guard_pid)
    if (lease_owned_by_guard and isinstance(lease.get("pid"), int)
            and pid_alive_fn(lease["pid"])):
        kernel_pid = int(lease["pid"])
        kernel_killed = bool(stop_pid_fn(kernel_pid))
        if wait_pid_dead_fn:
            wait_pid_dead_fn(kernel_pid)

    remove_file(paths.guard_record)
    # 只删本 guard 的 lease；若 lease 属于另一个 guard，不得误删（停手不越权）
    lease_removed = False
    if lease_owned_by_guard:
        lease_removed = remove_file(paths.lease)
    return {
        "stopped": True,
        "guardPath": paths.guard_record,
        "guardPid": guard_pid,
        "guardKilled": guard_killed,
        "kernelPid": kernel_pid,
        "kernelKilled": kernel_killed,
        "leaseRemoved": lease_removed,
        "leaseOwnedByGuard": lease_owned_by_guard,
    }


# ============================================================================
# CLI
# ============================================================================


def _env_float(name: str, fallback: float) -> float:
    """env 浮点覆盖（非法值回退默认，不阻断启动）。"""
    try:
        return float(os.environ.get(name) or fallback)
    except (TypeError, ValueError):
        return float(fallback)


def _parse_env_pairs(pairs: Optional[List[str]]) -> Dict[str, str]:
    env: Dict[str, str] = {}
    for item in pairs or []:
        if "=" not in item:
            raise SystemExit("--env 须为 KEY=VALUE: %r" % item)
        key, value = item.split("=", 1)
        env[key] = value
    return env


def build_paths_from_args(args: argparse.Namespace) -> GuardPaths:
    return GuardPaths(
        lease=args.lease or os.environ.get("EUREKA_KERNEL_LEASE_PATH") or DEFAULT_LEASE_PATH,
        guard_record=(args.guard_path or os.environ.get(
            "EUREKA_KERNEL_STANDALONE_GUARD_PATH") or DEFAULT_GUARD_PATH),
        lock=args.lock or os.environ.get("EUREKA_KERNEL_LOCK_PATH") or DEFAULT_LOCK_PATH,
        launch_lock=args.launch_lock or DEFAULT_LAUNCH_LOCK_PATH,
        reset_flag=getattr(args, "reset_flag", None) or DEFAULT_RESET_FLAG_PATH,
        events=args.events or DEFAULT_EVENTS_PATH,
        birth_dir=args.birth_dir or DEFAULT_BIRTH_DIR,
        stdout=args.stdout or DEFAULT_STDOUT_PATH,
        stderr=args.stderr or DEFAULT_STDERR_PATH,
        guard_stdout=getattr(args, "guard_stdout", None) or DEFAULT_GUARD_STDOUT_PATH,
        guard_stderr=getattr(args, "guard_stderr", None) or DEFAULT_GUARD_STDERR_PATH,
    )


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="kernel_guardian",
        description="共享核独立看护（f36 W2）：lease 唯一写方 + canonical 优先 + 有界重试")
    parser.add_argument("--status", action="store_true", help="只读状态（不触发动作）")
    parser.add_argument("--stop", action="store_true", help="停 guard + 其核（精确单 PID）")
    parser.add_argument("--restart", action="store_true", help="先停再常驻（需人类显式执行）")
    parser.add_argument("--reset", action="store_true",
                        help="写重置请求（清零 D5 42 次预算；不杀 guard/核）")
    parser.add_argument("--port", type=int, default=None,
                        help="canonical 端口（opencode 缺省 4096；prokaryon 缺省 23336）")
    parser.add_argument("--backend", choices=(BACKEND_AUTO, *KERNEL_BACKENDS),
                        default=BACKEND_AUTO,
                        help="核后端（auto = 读 EUREKA_KERNEL_BACKEND，未设 = opencode）")
    parser.add_argument("--truth-db", default=None, help="prokaryon truth DB（--db）")
    parser.add_argument("--provider-contract", default=None,
                        help="prokaryon provider 契约路径（lease configPath）")
    parser.add_argument("--model-ref", default=None, help="prokaryon model ref")
    parser.add_argument("--host", default="127.0.0.1", help="prokaryon 绑定 host")
    parser.add_argument("--lease", default=None, help="lease 路径")
    parser.add_argument("--guard-path", default=None, help="guard pidfile/heartbeat 路径")
    parser.add_argument("--lock", default=None, help="跨进程锁路径")
    parser.add_argument("--launch-lock", default=None, help="launcher 锁路径")
    parser.add_argument("--reset-flag", default=None, help="重置请求文件路径")
    parser.add_argument("--events", default=None, help="事件日志路径")
    parser.add_argument("--birth-dir", default=None, help="出生证目录")
    parser.add_argument("--stdout", default=None, help="核 stdout 落盘")
    parser.add_argument("--stderr", default=None, help="核 stderr 落盘")
    parser.add_argument("--guard-stdout", default=None, help="guard 自身 stdout 落盘")
    parser.add_argument("--guard-stderr", default=None, help="guard 自身 stderr 落盘")
    parser.add_argument("--log-dir", default=None, help="（兼容）日志目录")
    parser.add_argument("--miss-threshold", type=int, default=DEFAULT_MISS_THRESHOLD)
    parser.add_argument("--poll-interval", type=float, default=DEFAULT_POLL_INTERVAL_S)
    parser.add_argument("--probe-window", type=float,
                        default=_env_float("EUREKA_KERNEL_PROBE_WINDOW_S",
                                           DEFAULT_PROBE_WINDOW_S))
    parser.add_argument("--healthz-port", type=int, default=0,
                        help="guard 自身 healthz HTTP 口（缺省 0=关闭）")
    parser.add_argument("--f34-guard", choices=("auto", "on", "off"), default="auto",
                        help="f34-E eureka 守卫看护（auto=shared 启用/full 关闭；on/off 强制）")
    parser.add_argument("--kernel-bin", default=None, help="核可执行路径")
    parser.add_argument("--config", default=None, help="共享 config 绝对路径")
    parser.add_argument("--env", action="append", default=[],
                        help="消毒后注入核子进程的 KEY=VALUE（可重复）")
    args = parser.parse_args(argv)

    if args.log_dir and not args.stdout:
        args.stdout = os.path.join(args.log_dir, "kernel_stdout.log")
    if args.log_dir and not args.stderr:
        args.stderr = os.path.join(args.log_dir, "kernel_stderr.log")

    paths = build_paths_from_args(args)

    if args.status:
        def _health(port: int):
            return default_kernel_health_fn(port)
        report = status_report(paths, health_fn=_health)
        print(json.dumps(report, ensure_ascii=False))
        return 0

    if args.reset:
        atomic_write_json(paths.reset_flag, {
            "requestedAt": _now_iso(), "requestedBy": os.getpid(),
        })
        print(json.dumps({"resetRequested": True,
                          "resetFlag": paths.reset_flag}, ensure_ascii=False))
        if not (args.stop or args.restart):
            return 0

    if args.stop or args.restart:
        report = stop_flow(
            paths,
            wait_pid_dead_fn=lambda pid: wait_pid_dead(pid, 2.0),
        )
        # wave-6：核退 → f34-E 守卫跟随（精确 PID；共享核停则守卫无看护对象）。
        if not args.status:
            report["f34Guard"] = stop_f34_guard()
        print(json.dumps(report, ensure_ascii=False))
        if not args.restart:
            return 0

    config_path = args.config or os.environ.get(
        "EUREKA_KERNEL_CONFIG_PATH") or DEFAULT_CONFIG_PATH
    backend = resolve_backend(args.backend)
    canonical_port = args.port
    if canonical_port is None and backend == BACKEND_PROKARYON:
        canonical_port = PROKARYON_CANONICAL_PORT
    guardian = KernelGuardian(
        paths=paths,
        canonical_port=canonical_port,
        backend=backend,
        truth_db=args.truth_db,
        provider_contract=args.provider_contract,
        model_ref=args.model_ref,
        host=args.host,
        kernel_bin=args.kernel_bin,
        config_path=config_path,
        env=dict(os.environ),
        poll_interval_s=args.poll_interval,
        miss_threshold=args.miss_threshold,
        probe_window_s=args.probe_window,
        healthz_port=args.healthz_port,
        log_fn=lambda message, level="INFO": None,
    )
    if args.env:
        guardian.env.update(_parse_env_pairs(args.env))
    if _f34_supervise_enabled(args.f34_guard, guardian.env):
        supervisor = build_f34_supervisor(
            paths, canonical_port=guardian.canonical_port,
            backend=guardian.backend, env=guardian.env)
        if supervisor is not None:
            guardian.f34_supervisor = supervisor
            guardian._emit("f34_guard_supervisor_enabled",
                           mode=args.f34_guard, backend=guardian.backend)
        else:
            guardian._emit("f34_guard_supervisor_unavailable", level="WARN",
                           mode=args.f34_guard)
    return guardian.run()


if __name__ == "__main__":
    sys.exit(main())
