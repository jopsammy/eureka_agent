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
   CREATE_NO_WINDOW` + stdin DEVNULL + stdio 落文件；spawn 门 avail ≥ 6144MB；
   自身 RSS > 1GB 时停手；所有循环有 deadline / 有界。
8. **健康判定（U-31，2026-11-16）**：单探 1s / 间隔 0.75s / 窗口 30s（`--probe-window` 或
   `EUREKA_KERNEL_PROBE_WINDOW_S` 可配置）/ 终止前 2×3s 最终确认 / 探测显式 no-proxy /
   失败显式落事件（`health_probe_fail` / `health_probe_exhausted`）；**禁止以「跳过健康检查」代替探测**。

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

_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_ROOT = os.path.dirname(_MODULES_DIR)

# ---- 规范端口 / 候选区间（D15：L0 canonical + L2 内部区间） ------------------------
CANONICAL_PORT = 4096
PORT_SCAN_LIMIT = 20
PORT_RANGE_END = CANONICAL_PORT + PORT_SCAN_LIMIT - 1  # 4115

# ---- 默认落点（B0 §4.3 / D15 §2.2） ----------------------------------------------
DEFAULT_LEASE_PATH = os.path.join(_MODULE_DIR, "data", "logs", "kernel_instance.json")
DEFAULT_GUARD_PATH = os.path.join(_ROOT, "test_reports", "kernel_standalone_guard.json")
DEFAULT_LOCK_PATH = os.path.join(_ROOT, "test_reports", "kernel_shared.lock")
DEFAULT_LAUNCH_LOCK_PATH = os.path.join(_ROOT, "test_reports", "kernel_launch.lock")
DEFAULT_RESET_FLAG_PATH = os.path.join(_ROOT, "test_reports", "kernel_reset.request")
DEFAULT_EVENTS_PATH = os.path.join(_ROOT, "test_reports", "kernel_standalone_events.log")
DEFAULT_STDOUT_PATH = os.path.join(_ROOT, "test_reports", "kernel_stdout.log")
DEFAULT_STDERR_PATH = os.path.join(_ROOT, "test_reports", "kernel_stderr.log")
# launcher 自身（guard 进程）的 stdio 与核 stdio 分文件，避免日志互混
DEFAULT_GUARD_STDOUT_PATH = os.path.join(_ROOT, "test_reports", "kernel_guardian_stdout.log")
DEFAULT_GUARD_STDERR_PATH = os.path.join(_ROOT, "test_reports", "kernel_guardian_stderr.log")
DEFAULT_BIRTH_DIR = os.path.join(_ROOT, "test_reports", "kernel_birth")

DEFAULT_KERNEL_BIN = os.path.join(
    _ROOT, "opencode", "packages", "opencode", "dist",
    "opencode-windows-x64", "bin", "opencode.exe")
DEFAULT_CONFIG_PATH = os.path.join(
    os.path.expanduser("~"), ".config", "opencode", "opencode.json")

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

# 资源护栏（§4.16 / B0 §八）
MIN_AVAIL_MB = 6144
MAX_GUARD_RSS_MB = 1024
MIN_SPAWN_AVAIL_MB = 6144

SECOND_KERNEL_SCAN_EVERY = 12          # 12 poll ≈ 60s（poll 默认 5s）
DEFAULT_POLL_INTERVAL_S = 5.0
DEFAULT_MISS_THRESHOLD = 3
# C-3-C：本工程核 healthz 连续失败确认阈值（连续计数，未满不杀）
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

    def evaluate(self, pid: int) -> OwnershipResult:
        try:
            pid = int(pid)
        except (TypeError, ValueError):
            return OwnershipResult(OWNER_NON_KERNEL, reason="invalid_pid")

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
        fields["F2"] = self._read_config_root(pid, birth, lease)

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


def parse_netstat_listeners(text: str) -> List[dict]:
    """解析 `netstat -ano` 的 LISTENING 行（**locale 无关**）。

    不依赖本地化的状态词（中文 Windows 下为「侦听」）：LISTENING 的判据 =
    远端端口为 0（`0.0.0.0:0` / `[::]:0`）。TIME_WAIT / ESTABLISHED 等远端
    端口非 0，自然排除。仅保留 4096–4115、pid>0。
    """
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
        if not (CANONICAL_PORT <= local_port <= PORT_RANGE_END):
            continue
        key = (local_port, pid)
        if key in seen:
            continue
        seen.add(key)
        entries.append({"port": local_port, "pid": pid, "state": "LISTENING"})
    return entries


def default_port_scan(timeout_s: float = max(3.0, NETSTAT_DEADLINE_S)) -> Optional[List[dict]]:
    """单次 `netstat -ano` 快照（一次调用，不逐口循环；deadline 默认 3s）。

    返回 `[{"port": int, "pid": int, "state": "LISTENING"}]`，仅 4096–4115；
    IPv4/IPv6 同 (port,pid) 去重。失败 → None（调用方按不可判定处理）。

    **二进制捕获 + 显式 ANSI 解码**：实测 detached/sanitized 环境下 `text=True`
    偶发空输出（locale/编码边界），二进制 + `errors=replace` 更稳；状态词本地化
    由 `parse_netstat_listeners` 的远端端口=0 判据吸收。
    """
    if os.name != "nt":
        return None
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
    return parse_netstat_listeners(text)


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
    env = {str(k): str(v) for k, v in dict(base_env).items()}
    for key in INSTANCE_ENV_KEYS:
        env.pop(key, None)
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
# 看护本体
# ============================================================================


class KernelGuardian:
    """共享核看护：单实例互斥 / lease 唯一写方 / 收养 / 回退 / 有界重试 / 二核检测。"""

    def __init__(
        self,
        *,
        paths: Optional[GuardPaths] = None,
        canonical_port: int = CANONICAL_PORT,
        port_range_end: int = PORT_RANGE_END,
        kernel_bin: Optional[str] = None,
        config_path: Optional[str] = None,
        env: Optional[Dict[str, str]] = None,
        spawn_fn: Optional[Callable[[int, Dict[str, str]], Any]] = None,
        health_fn: Optional[Callable[[int], Optional[dict]]] = None,
        health_probe_fn: Optional[Callable[[int, float],
                                           Tuple[Optional[dict], Optional[str]]]] = None,
        port_scan_fn: Optional[Callable[[], Optional[List[dict]]]] = None,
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
        log_fn: Optional[Callable[[str, str], None]] = None,
        healthz_port: int = 0,
    ) -> None:
        self.paths = paths or GuardPaths()
        self.canonical_port = int(canonical_port)
        self.port_range_end = int(port_range_end)
        self.kernel_bin = kernel_bin or os.environ.get("EUREKA_KERNEL_BIN") or DEFAULT_KERNEL_BIN
        self.config_path = config_path or os.environ.get(
            "EUREKA_KERNEL_CONFIG_PATH") or DEFAULT_CONFIG_PATH
        self.env = dict(env if env is not None else os.environ)

        self.spawn_fn = spawn_fn or self._default_spawn_fn
        self.health_fn = health_fn or default_kernel_health_fn
        # 详细探测通道：默认 no-proxy + 短超时 + 错误类型；注入 health_fn 时自动适配。
        if health_probe_fn is not None:
            self.health_probe_fn = health_probe_fn
        elif health_fn is not None:
            self.health_probe_fn = _wrap_legacy_health_fn(health_fn)
        else:
            self.health_probe_fn = default_kernel_health_probe
        self.port_scan_fn = port_scan_fn or default_port_scan
        self.ownership = ownership or OwnershipPredicate(
            expected_exe=self.kernel_bin,
            config_path=self.config_path,
            birth_dir=self.paths.birth_dir,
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
        }
        return atomic_write_json(self.paths.guard_record, payload)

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
        return atomic_write_json(self.paths.lease, self._lease)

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
            owners = {int(e.get("pid", -1)) for e in scan
                      if int(e.get("port", -1)) == port}
            if owners and pid not in owners:
                self._emit("lease_owner_mismatch", level="WARN", port=port,
                           leasePid=pid, owners=sorted(owners))
                return False
        return self.health_fn(port) is not None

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
            if self.health_fn(port) is not None:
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
            # C-f36-8（2026-10-21 人类裁决）：连续确认达阈值 ⇒ 回收该 PID 并重建。
            return {"action": "reclaim", "reason": "ours_unhealthy",
                    "port": port, "pid": pid,
                    "confirmCount": count, "threshold": threshold}

        # ours 消失（或从未存在）⇒ 计数清零。
        self._drop_stale_lease(stale_lease)
        self._clear_ours_unhealthy()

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
        if action == "reclaim":
            return self._reclaim_unhealthy(int(decision["port"]),
                                           int(decision["pid"]),
                                           reason=decision.get("reason"),
                                           confirm_count=decision.get("confirmCount"))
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
        self._lease = build_lease_payload(
            lease_id=lease_id, guard_pid=self.pid, kernel_pid=int(pid),
            actual_port=int(port), config_path=self.config_path,
            config_hash=sha256_file(self.config_path), adopted=True,
            fallback_used=fallback_used,
            fallback_reason=self.fallback["reason"],
            fallback_from=self.fallback["from"],
            state="ready", generation=self.generation, guard_seq=self.seq,
            started_at=_now_iso(),
        )
        self._write_lease(state="ready")
        self._emit("adopt", port=port, pid=pid, leaseId=lease_id,
                   adopted=True, fallbackUsed=fallback_used)

    def _reclaim_unhealthy(self, port: int, pid: int,
                           *, reason: Optional[str] = None,
                           confirm_count: Optional[int] = None) -> bool:
        """C-f36-8：回收已确认属于本工程但 healthz 失败的核，下一 poll 重建。

        不在此处直接 spawn：清空内存态并立即解除退避，让 `startup_decision`
        重新走 canonical/回退判定，保证 leaseId/端口/所有权记录一致。
        """
        self._emit("reclaim_unhealthy", level="WARN", port=port, pid=pid,
                   reason=reason, confirmCount=confirm_count,
                   leaseId=self.lease_id)
        try:
            self._terminate_spawned(int(pid), int(port))
        except Exception as exc:  # 停不掉 ⇒ fail-loud，不留半回收态
            self._last_fail_loud = "reclaim_failed"
            self.state = "degraded"
            self._emit("reclaim_failed", level="ERROR", port=port, pid=pid,
                       error=repr(exc))
            return False
        if self.pid_alive_fn(int(pid)):
            self._last_fail_loud = "reclaim_failed"
            self.state = "degraded"
            self._emit("reclaim_failed", level="ERROR", port=port, pid=pid,
                       error="pid_alive_after_stop")
            return False
        remove_file(self.paths.lease)
        self._lease = None
        self.lease_id = None
        self.current_port = None
        self.running = False
        self.adopted = False
        self._consec_miss = 0
        self._next_attempt_at = self.now_fn()
        self._clear_ours_unhealthy(port=port, pid=pid)
        self._emit("reclaim_done", level="WARN", port=port, pid=pid)
        return False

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
                       requiredMB=MIN_SPAWN_AVAIL_MB)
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

        env = sanitize_kernel_env(self.env, port, self.config_path,
                                  extra=self._resolve_mask_env_for_spawn())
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

        self._lease = build_lease_payload(
            lease_id=lease_id, guard_pid=self.pid, kernel_pid=int(pid),
            actual_port=int(port), config_path=self.config_path,
            config_hash=sha256_file(self.config_path), adopted=False,
            fallback_used=bool(fallback_used),
            fallback_reason=fallback_reason if fallback_used else None,
            fallback_from=fallback_from if fallback_used else None,
            state="ready", generation=self.generation, guard_seq=self.seq,
            started_at=_now_iso(),
        )
        self._write_lease(state="ready")
        self._emit(event_ok, port=port, pid=pid, leaseId=lease_id,
                   fallbackUsed=bool(fallback_used),
                   fallbackReason=fallback_reason if fallback_used else None)
        return True

    def _write_birth_cert(self, pid: int, port: int, lease_id: str,
                          created_at_ms: int) -> None:
        payload = {
            "pid": pid,
            "createdAtMs": created_at_ms,
            "exePath": get_process_exe(pid) or self.kernel_bin,
            "configPath": self.config_path,
            "xdgRoots": {
                "XDG_CONFIG_HOME": os.environ.get("XDG_CONFIG_HOME", ""),
                "XDG_DATA_HOME": os.environ.get("XDG_DATA_HOME", ""),
                "XDG_CACHE_HOME": os.environ.get("XDG_CACHE_HOME", ""),
                "XDG_STATE_HOME": os.environ.get("XDG_STATE_HOME", ""),
            },
            "configHash": sha256_file(self.config_path),
            "leaseId": lease_id,
            "canonicalPort": self.canonical_port,
            "actualPort": port,
        }
        os.makedirs(self.paths.birth_dir, exist_ok=True)
        atomic_write_json(os.path.join(self.paths.birth_dir, "%s.json" % pid), payload)

    def _probe_health(self, port: int,
                      timeout_s: Optional[float] = None) -> Tuple[Optional[dict], Dict[str, Any]]:
        """单次详细探测：返回 `(body, info)`；`info` 带端口/超时/耗时/错误类型（不静默）。"""
        timeout_s = float(self.probe_attempt_timeout_s if timeout_s is None else timeout_s)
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
        return body, info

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
                return body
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
                and self.health_fn(self.current_port) is not None):
            self._consec_miss = 0
            self.retry.mark_healthy(now)
            self._emit("respawn_skipped_healthy", port=self.current_port)
            return True
        prev_port = self.current_port
        if prev_port is None:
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
        now = self.now_fn()
        self.seq += 1

        if self.stopping:
            return False

        self._consume_reset_request()

        if self.retry.quiesced:
            self.state = "quiesced"
            # 人类可能已手工恢复核：连续健康 10 分钟仍允许计数归零并恢复看护
            healthy = (self.current_port is not None
                       and self.health_fn(self.current_port) is not None)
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
        if pid_ok:
            body, probe = self._probe_health(int(self.current_port))
        else:
            body = None
            probe = {"port": self.current_port, "timeoutS": None,
                     "elapsedMs": None, "error": "lease_pid_dead"}
        if body is not None:
            self._consec_miss = 0
            self._last_fail_loud = None
            self._clear_ours_unhealthy()
            self.state = "ready"
            if self.retry.mark_healthy(now):
                self._emit("retry_reset", level="INFO")
            self._write_lease(state="ready")
            if self.seq % self.second_kernel_scan_every == 0:
                self.second_kernel_scan()
        else:
            self._consec_miss += 1
            self.retry.mark_unhealthy()
            # 消费方不应再看到 ready：核缺失期间 lease 显式降级（仍需 health+pid 校验）
            if self._lease and self._lease.get("state") == "ready":
                self._write_lease(state="degraded")
            self._emit("probe_miss", level="WARN", port=self.current_port,
                       miss=self._consec_miss, threshold=self.miss_threshold,
                       error=probe.get("error"),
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
        }

    # ---- 生产 spawn -----------------------------------------------------------

    def _default_spawn_fn(self, port: int, env: Dict[str, str]):
        os.makedirs(os.path.dirname(self.paths.stdout), exist_ok=True)
        os.makedirs(os.path.dirname(self.paths.stderr), exist_ok=True)
        if _BG is not None:
            # 只读复用桥的日志轮转（>5MB → .old 单备份）
            try:
                _BG.rotate_if_needed(self.paths.stdout)
                _BG.rotate_if_needed(self.paths.stderr)
            except Exception:
                pass
        out = open(self.paths.stdout, "a", encoding="utf-8")
        err = open(self.paths.stderr, "a", encoding="utf-8")
        try:
            return subprocess.Popen(
                [self.kernel_bin, "serve", "--port", str(int(port))],
                cwd=_ROOT,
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
            "lease": lease,
            "leasePresent": lease is not None,
            "freshness": "blind",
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
        "guard": {
            "pid": guard_pid,
            "alive": alive,
            "state": record.get("state"),
            "startedAtMs": record.get("startedAtMs"),
            "heartbeatAtMs": heartbeat,
            "seq": record.get("seq"),
            "retry": record.get("retry"),
            "anomaly": record.get("anomaly"),
            "quiesced": record.get("quiesced"),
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
    parser.add_argument("--port", type=int, default=CANONICAL_PORT,
                        help="canonical 端口（缺省 4096）")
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
        print(json.dumps(report, ensure_ascii=False))
        if not args.restart:
            return 0

    config_path = args.config or os.environ.get(
        "EUREKA_KERNEL_CONFIG_PATH") or DEFAULT_CONFIG_PATH
    guardian = KernelGuardian(
        paths=paths,
        canonical_port=args.port,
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
    return guardian.run()


if __name__ == "__main__":
    sys.exit(main())
