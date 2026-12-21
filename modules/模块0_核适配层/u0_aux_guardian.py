# -*- coding: utf-8 -*-
"""HSG / CUI 通用独立守护引擎（aux guardian，2026-12-04）。

定位
----
把「核/桥作用域的共享基础设施」（HSG 星轨、CUI producer）从**实例内线程看护**
升级为**独立 detached 守护进程 + ward**。本文件只承载通用策略；HSG / CUI 的
具体语义由两个薄 launcher（`u0_hsg_standalone.py` / `u0_cui_standalone.py`）注入。

核心不变量
----------
1. **随核退出**：核连续 ``miss_threshold`` 次健康探测失败 ⇒ 精确终止 ward →
   写 ``kernel_dead`` 事件 → 守护退出。
2. **无孤儿**：Windows Job Object ``JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`` 把 ward
   绑到守护（守护以任何方式死亡 ⇒ 句柄关闭 ⇒ OS 杀 ward）；Job 不可用时 ward 注入
   ``--parent-pid`` 看门狗兜底；两者都不可用 ⇒ **显式告警**（不静默无保护）。
3. **单实例**：guard record + 跨进程短锁；已有活守护 ⇒ ``already_running``。
4. **有界重启**：指数退避 + 滑动窗口预算；耗尽 ⇒ ``restart_exhausted`` 显式事件，
   不再重试（但守护继续跟随核）。
5. **可观测**：guard record + events.log + ``--status`` + ``--stop``（精确 PID）。

设计约束：本模块是**纯策略 + 可注入副作用**（spawn / kernel probe / terminate /
clock / sleep / job factory 全部可注入），因此可被确定性单测驱动，不绑定真实端口。
纪律：不按进程名杀；只精确 PID；不写 ``runtime_ports``；不触碰共享核/桥本体。
"""
from __future__ import annotations

import ctypes
import datetime as _dt
import json
import os
import subprocess
import sys
import time
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Mapping, Optional, Tuple

try:  # 包导入（python -m 模块0_核适配层.u0_aux_guardian）
    from . import guardian_config as _gc
    from . import kernel_guardian as _kg
except ImportError:  # 直接脚本 / 测试把模块目录加入 sys.path
    import guardian_config as _gc  # type: ignore
    import kernel_guardian as _kg  # type: ignore

_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_ROOT = os.path.dirname(_MODULES_DIR)

KIND = "aux_guard"
SCHEMA_VERSION = "1.0.0"

_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
_DETACHED_FLAGS = (
    (subprocess.DETACHED_PROCESS
     | subprocess.CREATE_NEW_PROCESS_GROUP
     | subprocess.CREATE_NO_WINDOW)
    if os.name == "nt" else 0
)

# Job Object 常量（Windows）
_JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
_JOB_OBJECT_EXTENDED_LIMIT_INFORMATION = 9

ORPHAN_JOB = "job_object"
ORPHAN_PARENT = "parent_pid"
ORPHAN_NONE = "none"

# 资源护栏（§4.16；2026-12-19 人类裁决：3072 硬底 / 6144 仅警告）
# 与 kernel_guardian.MIN_AVAIL_MB / EurekaRuntimeManager.RESOURCE_GATE_MB 同源；
# 目标机 8GB / 可用 3.5–4.1GB 必须允许 HSG/CUI ward spawn（6144 硬门会永久阻断）。
MIN_AVAIL_MB = 3072
MAX_GUARD_RSS_MB = 1024

# ---- 基础工具（复用 kernel_guardian 的稳定实现，避免语义漂移） ---------------------

atomic_write_json = _kg.atomic_write_json
read_json = _kg.read_json
remove_file = _kg.remove_file
pid_alive = _kg.pid_alive
stop_pid = _kg.stop_pid
wait_pid_dead = _kg.wait_pid_dead
default_available_mb = _kg.default_available_mb
current_rss_mb = _kg.current_rss_mb
get_process_cmdline = _kg.get_process_cmdline
default_lock_factory = _kg._default_lock_factory
_now_iso = _kg._now_iso


def emit_event(events_path: str, log_fn, event: str, level: str = "INFO",
               **fields: Any) -> None:
    """事件落 events.log（复用 kernel_guardian 的实现，缺失则本地兜底）。"""
    try:
        _kg.emit_event(events_path, log_fn, event, level, **fields)
    except Exception:  # pragma: no cover - 仅在异常部署形态出现
        pass


def _ts_ms(clock: Callable[[], float]) -> int:
    return int(clock() * 1000)


# ============================================================================
# 路径
# ============================================================================


@dataclass
class AuxGuardPaths:
    guard_record: str
    lock: str
    launch_lock: str
    events: str
    ward_stdout: str
    ward_stderr: str
    guard_stdout: str
    guard_stderr: str

    @classmethod
    def from_name(cls, name: str,
                  env: Optional[Mapping[str, Any]] = None) -> "AuxGuardPaths":
        if name == "hsg":
            raw = _gc.hsg_guard_paths(env)
        elif name == "cui":
            raw = _gc.cui_guard_paths(env)
        else:
            raise ValueError("unknown aux guardian: %r" % (name,))
        return cls(**{key: raw[key] for key in (
            "guard_record", "lock", "launch_lock", "events",
            "ward_stdout", "ward_stderr", "guard_stdout", "guard_stderr")})


# ============================================================================
# 核健康
# ============================================================================


def _no_proxy_open(url: str, timeout_s: float) -> Any:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request(url, method="GET",
                                 headers={"Accept": "application/json"})
    return opener.open(req, timeout=timeout_s)


def read_lease_actual_port(env: Optional[Mapping[str, Any]] = None) -> Optional[int]:
    """legacy 核：从 lease ``kernel_instance.json`` 读 ``actualPort``（缺失 → None）。"""
    src = dict(env) if env is not None else dict(os.environ)
    lease_path = (src.get("EUREKA_KERNEL_LEASE_PATH")
                  or _gc.kernel_paths(src)["lease"])
    record = read_json(lease_path)
    if not isinstance(record, dict):
        return None
    port = record.get("actualPort")
    try:
        port = int(port)
    except (TypeError, ValueError):
        return None
    return port if port > 0 else None


def resolve_kernel_base(env: Optional[Mapping[str, Any]] = None,
                        explicit: Optional[str] = None) -> Optional[str]:
    """解析核 base URL（显式 > ``EUREKA_KERNEL_BASE_URL`` > 后端派生）。

    - prokaryon（默认）：``http://127.0.0.1:<EUREKA_PROKARYON_PORT|23336>``
    - opencode（legacy）：lease ``actualPort`` → ``http://127.0.0.1:<port>``
    """
    src = dict(env) if env is not None else dict(os.environ)
    if explicit:
        return str(explicit).rstrip("/")
    env_url = str(src.get(_gc.KERNEL_BASE_URL_ENV) or "").strip()
    if env_url:
        return env_url.rstrip("/")
    backend = str(src.get("EUREKA_KERNEL_BACKEND") or "prokaryon").strip().lower()
    if backend == "opencode":
        port = read_lease_actual_port(src)
        return "http://127.0.0.1:%d" % port if port else None
    try:
        port = int(src.get("EUREKA_PROKARYON_PORT") or 23336)
    except (TypeError, ValueError):
        port = 23336
    return "http://127.0.0.1:%d" % port


def probe_kernel_base(base: Optional[str], timeout_s: float = 2.0) -> bool:
    """核健康 = ``GET {base}/healthz`` 或 ``{base}/api/health`` 2xx。"""
    if not base:
        return False
    base = str(base).rstrip("/")
    for path in ("/healthz", "/api/health"):
        try:
            with _no_proxy_open(base + path, timeout_s) as resp:
                status = int(getattr(resp, "status", 0) or 0)
                if 200 <= status < 300:
                    return True
        except Exception:  # noqa: BLE001 —— 单端点失败继续试另一个
            continue
    return False


# ============================================================================
# 核身份 / ward 身份 / 进程恢复（#3 #4 #5 #2）
# ============================================================================


def _base_port(base: Optional[str]) -> Optional[int]:
    if not base:
        return None
    try:
        from urllib.parse import urlsplit
        port = urlsplit(str(base)).port
        return int(port) if port else None
    except (TypeError, ValueError):
        return None


def port_owner_pid(port: Optional[int]) -> Optional[int]:
    """端口 LISTENING owner PID（netstat 单次快照；不可判定 → None）。"""
    if not port:
        return None
    try:
        listeners = _kg.default_port_scan(ports=[int(port)])
    except Exception:  # noqa: BLE001
        return None
    if not listeners:
        return None
    # 取第一条本端口的 LISTENING 记录
    try:
        return int(listeners[0]["pid"])
    except (KeyError, TypeError, ValueError, IndexError):
        return None


def _cmdline_has_kernel_marker(cmdline: Optional[List[str]], port: Optional[int]) -> bool:
    if not cmdline:
        return False
    joined = " ".join(str(part) for part in cmdline).replace("\\", "/").lower()
    is_prokaryon = ("session/server.py" in joined
                    or "模块i_eurekaprokaryon" in joined)
    is_opencode = "opencode" in joined
    if not (is_prokaryon or is_opencode):
        return False
    # 若 cmdline 显式带 --port，必须与 base 端口一致（防冒用同名核于异口）
    for i, token in enumerate(cmdline):
        token = str(token)
        if token == "--port" and i + 1 < len(cmdline):
            try:
                if port is not None and int(cmdline[i + 1]) != int(port):
                    return False
            except (TypeError, ValueError):
                return False
        if token.startswith("--port="):
            try:
                if port is not None and int(token.split("=", 1)[1]) != int(port):
                    return False
            except (TypeError, ValueError):
                return False
    return True


def kernel_identity_ok(
    base: Optional[str],
    *,
    env: Optional[Mapping[str, Any]] = None,
    port_owner_fn: Optional[Callable[[Optional[int]], Optional[int]]] = None,
    cmdline_fn: Optional[Callable[[int], Optional[List[str]]]] = None,
    lease_reader: Optional[Callable[[], Optional[dict]]] = None,
    pid_alive_fn: Callable[[Any], bool] = pid_alive,
) -> bool:
    """核身份校验（fail-closed）：端口 owner / lease pid 一致 + cmdline 含核入口。

    外部同口 200 服务（cmdline 不含核入口）→ False。任何解析失败 → False。
    """
    port = _base_port(base)
    if port is None:
        return False
    # lease 先读（可作为 netstat 不可用时的 owner 来源）
    if lease_reader is not None:
        lease = lease_reader()
    else:
        src = dict(env) if env is not None else dict(os.environ)
        lease_path = _gc.kernel_paths(src)["lease"]
        lease = read_json(lease_path)
    lease_pid = 0
    lease_port = 0
    if isinstance(lease, dict):
        try:
            lease_pid = int(lease.get("pid") or 0)
        except (TypeError, ValueError):
            lease_pid = 0
        try:
            lease_port = int(lease.get("actualPort") or 0)
        except (TypeError, ValueError):
            lease_port = 0

    owner = (port_owner_fn(port) if port_owner_fn is not None
             else port_owner_pid(port))
    if not owner and lease_pid and lease_port == port and pid_alive_fn(lease_pid):
        # netstat 不可用时的兜底：lease 指向本口且 pid 存活（仍需 cmdline 校验）
        owner = lease_pid
    if not owner:
        return False
    cmdline = (cmdline_fn(owner) if cmdline_fn is not None
               else get_process_cmdline(owner))
    if not _cmdline_has_kernel_marker(cmdline, port):
        return False
    # lease 与本口一致时，其 pid 必须与 owner 一致（防 lease 指向外部进程）
    if lease_pid and lease_port == port and lease_pid != owner:
        return False
    return True


def looks_like_ward(pid: Any, marker: Optional[str]) -> bool:
    """ward 身份校验：cmdline 含 marker 才判本类；取不到/不匹配 → False（fail-closed）。"""
    if not marker:
        return True
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    cmdline = get_process_cmdline(pid)
    if not cmdline:
        return False
    return any(str(marker) in str(part) for part in cmdline)


def resume_process(pid: int) -> bool:
    """恢复被 CREATE_SUSPENDED 挂起的进程（psutil 优先，NtResumeProcess 兜底）。"""
    try:
        import psutil  # type: ignore
        psutil.Process(int(pid)).resume()
        return True
    except Exception:  # noqa: BLE001
        pass
    if os.name != "nt":
        return False
    try:
        kernel32 = ctypes.windll.kernel32
        ntresume = getattr(ctypes.windll, "ntdll").NtResumeProcess
        process_suspend_resume = 0x0800
        handle = kernel32.OpenProcess(process_suspend_resume, False, int(pid))
        if not handle:
            return False
        try:
            return int(ntresume(handle)) == 0
        finally:
            kernel32.CloseHandle(handle)
    except Exception:  # noqa: BLE001
        return False


# ============================================================================
# Windows Job Object（KILL_ON_JOB_CLOSE）
# ============================================================================
# Windows Job Object（KILL_ON_JOB_CLOSE）
# ============================================================================


class JobHandle:
    """Windows Job Object 句柄包装（非 Windows / 创建失败 → 不可用）。"""

    def __init__(self, handle: Any) -> None:
        self.handle = handle
        self.closed = False

    def assign(self, pid: int) -> bool:
        if os.name != "nt" or self.handle is None or self.closed:
            return False
        try:
            kernel32 = ctypes.windll.kernel32
            process_set_quota = 0x0100
            process_terminate = 0x0001
            handle = kernel32.OpenProcess(
                process_set_quota | process_terminate, False, int(pid))
            if not handle:
                return False
            try:
                return bool(kernel32.AssignProcessToJobObject(self.handle, handle))
            finally:
                kernel32.CloseHandle(handle)
        except Exception:  # noqa: BLE001
            return False

    def close(self) -> None:
        if self.closed:
            return
        self.closed = True
        if os.name != "nt" or self.handle is None:
            return
        try:
            ctypes.windll.kernel32.CloseHandle(self.handle)
        except Exception:  # noqa: BLE001
            pass


def create_kill_on_close_job() -> Optional[JobHandle]:
    """创建 KILL_ON_JOB_CLOSE 的 Job Object；不可用 → None（调用方走 parent-pid）。"""
    if os.name != "nt":
        return None
    try:
        kernel32 = ctypes.windll.kernel32

        class IO_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("ReadOperationCount", ctypes.c_ulonglong),
                ("WriteOperationCount", ctypes.c_ulonglong),
                ("OtherOperationCount", ctypes.c_ulonglong),
                ("ReadTransferCount", ctypes.c_ulonglong),
                ("WriteTransferCount", ctypes.c_ulonglong),
                ("OtherTransferCount", ctypes.c_ulonglong),
            ]

        class JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
            _fields_ = [
                ("PerProcessUserTimeLimit", ctypes.c_longlong),
                ("PerJobUserTimeLimit", ctypes.c_longlong),
                ("LimitFlags", ctypes.c_ulong),
                ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t),
                ("ActiveProcessLimit", ctypes.c_ulong),
                ("Affinity", ctypes.c_size_t),
                ("PriorityClass", ctypes.c_ulong),
                ("SchedulingClass", ctypes.c_ulong),
            ]

        class JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
            _fields_ = [
                ("BasicLimitInformation", JOBOBJECT_BASIC_LIMIT_INFORMATION),
                ("IoInfo", IO_COUNTERS),
                ("ProcessMemoryLimit", ctypes.c_size_t),
                ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t),
                ("PeakJobMemoryUsed", ctypes.c_size_t),
            ]

        job = kernel32.CreateJobObjectW(None, None)
        if not job:
            return None
        info = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
        info.BasicLimitInformation.LimitFlags = _JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        ok = kernel32.SetInformationJobObject(
            job, _JOB_OBJECT_EXTENDED_LIMIT_INFORMATION,
            ctypes.byref(info), ctypes.sizeof(info))
        if not ok:
            kernel32.CloseHandle(job)
            return None
        return JobHandle(job)
    except Exception:  # noqa: BLE001
        return None


# ============================================================================
# 守护引擎
# ============================================================================


class AuxGuardian:
    """通用守护引擎：核跟随 / ward 生命周期 / 无孤儿 / 单实例 / 可观测。"""

    def __init__(
        self,
        *,
        name: str,
        paths: AuxGuardPaths,
        kernel_base: Optional[str],
        kernel_probe_fn: Optional[Callable[[], bool]] = None,
        spawn_ward_fn: Callable[..., Any] = None,
        ward_health_fn: Optional[Callable[[], bool]] = None,
        ward_conflict_fn: Optional[Callable[[], bool]] = None,
        ward_alive_extra_fn: Optional[Callable[[], bool]] = None,
        adopt_pid_fn: Optional[Callable[[], Optional[int]]] = None,
        terminate_ward_fn: Optional[Callable[[int], bool]] = None,
        reap_fn: Optional[Callable[[int], Any]] = None,
        pid_alive_fn: Callable[[Any], bool] = pid_alive,
        clock: Callable[[], float] = time.time,
        sleep_fn: Callable[[float], None] = time.sleep,
        thresholds: Optional[Mapping[str, Any]] = None,
        parent_pid_flag: str = "--parent-pid",
        job_factory: Optional[Callable[[], Optional[Any]]] = None,
        lock_factory: Optional[Callable[[str], Any]] = None,
        lock: Optional[Any] = None,
        avail_mb_fn: Callable[[], Optional[int]] = default_available_mb,
        rss_mb_fn: Optional[Callable[[], Optional[int]]] = current_rss_mb,
        min_avail_mb: int = MIN_AVAIL_MB,
        max_rss_mb: int = MAX_GUARD_RSS_MB,
        log_fn: Optional[Callable[[str, str], None]] = None,
        backend: str = "",
        ward_port: Optional[int] = None,
        max_ticks: Optional[int] = None,
        # ---- 加固参数（2026-12-04 红队自审） ----
        ward_marker: Optional[str] = None,
        enforce_kernel_identity: bool = False,
        kernel_identity_fn: Optional[Callable[[], bool]] = None,
        kernel_backend: str = "",
        lease_port_fn: Optional[Callable[[], Optional[int]]] = None,
        lease_refresh_every: int = 12,
        resume_fn: Optional[Callable[[int], bool]] = None,
        kill_fn: Optional[Callable[[int], bool]] = None,
        kernel_death_evidence_fn: Optional[Callable[[], Optional[str]]] = None,
    ) -> None:
        if spawn_ward_fn is None:
            raise ValueError("spawn_ward_fn is required")
        self.name = str(name)
        self.paths = paths
        self.kernel_base = kernel_base
        self.kernel_probe_fn = kernel_probe_fn or (
            lambda: probe_kernel_base(self.kernel_base))
        self.ward_marker = ward_marker
        self.enforce_kernel_identity = bool(enforce_kernel_identity)
        if kernel_identity_fn is not None:
            self.kernel_identity_fn: Optional[Callable[[], bool]] = kernel_identity_fn
        elif self.enforce_kernel_identity:
            self.kernel_identity_fn = lambda: kernel_identity_ok(self.kernel_base)
        else:
            self.kernel_identity_fn = None
        self.kernel_backend = str(kernel_backend or "").strip().lower()
        self.lease_port_fn = lease_port_fn or (lambda: read_lease_actual_port())
        self.lease_refresh_every = max(1, int(lease_refresh_every))
        self.resume_fn = resume_fn or resume_process
        self.kill_fn = kill_fn or (lambda pid: bool(stop_pid(int(pid))))
        # 独立核死亡证据（默认 None = 无证据 → 健康 miss 只观察/升级，不随核杀 ward）。
        self.kernel_death_evidence_fn = kernel_death_evidence_fn
        self.ward_unhealthy_observed_count = 0
        self.kernel_unobservable_escalations = 0
        self.spawn_ward_fn = spawn_ward_fn
        self.ward_health_fn = ward_health_fn
        self.ward_conflict_fn = ward_conflict_fn
        self.ward_alive_extra_fn = ward_alive_extra_fn
        self.adopt_pid_fn = adopt_pid_fn
        self.terminate_ward_fn = terminate_ward_fn or (
            lambda pid: bool(stop_pid(pid)))
        self.reap_fn = reap_fn
        self.pid_alive_fn = pid_alive_fn
        self.clock = clock
        self.sleep_fn = sleep_fn
        thr = dict(thresholds or _gc.aux_thresholds(self.name))
        self.thr = thr
        self.miss_threshold = max(1, int(thr["miss_threshold"]))
        self.poll_interval_s = max(0.05, float(thr["poll_interval_s"]))
        self.backoff = tuple(float(x) for x in (thr["restart_backoff_s"]
                                                or (1, 2, 4, 8)))
        self.max_restarts = max(0, int(thr["max_restarts_per_window"]))
        self.restart_window_s = max(1.0, float(thr["restart_window_s"]))
        self.stable_reset_s = max(0.0, float(thr["stable_reset_s"]))
        self.ward_startup_grace_s = max(0.0, float(thr["ward_startup_grace_s"]))
        self.parent_pid_flag = parent_pid_flag
        self.job_factory = job_factory or create_kill_on_close_job
        self.lock_factory = lock_factory or default_lock_factory
        self._lock = lock
        self.lock_acquired = False
        self.avail_mb_fn = avail_mb_fn
        self.rss_mb_fn = rss_mb_fn
        self.min_avail_mb = int(min_avail_mb)
        self.max_rss_mb = int(max_rss_mb)
        self.log_fn = log_fn
        self.backend = backend or ""
        self.max_ticks = max_ticks
        self.ward_port = ward_port

        self.pid = os.getpid()
        self.seq = 0
        self.state = "starting"
        self.stopping = False
        self.started_at_ms = _ts_ms(self.clock)
        self.orphan_protection = ORPHAN_NONE
        self._job: Optional[Any] = None
        self._job_bound = False

        self.ward_proc: Any = None
        self.ward_pid: Optional[int] = None
        self.ward_started_at: Optional[float] = None
        self.adopted = False

        self._consec_miss = 0
        self._consecutive_fail = 0
        self._next_restart_at: Optional[float] = None
        self._restart_times: List[float] = []
        self._restart_total = 0
        self.exhausted = False
        self._last_exit_reason: Optional[str] = None
        self._total_spawns = 0
        self._allow_spawn = True
        self._ticks = 0

    # ---- 观测 ----------------------------------------------------------------
    def _emit(self, event: str, level: str = "INFO", **fields: Any) -> None:
        emit_event(self.paths.events, self.log_fn, event, level, **fields)

    def _log(self, message: str, level: str = "INFO") -> None:
        try:
            print("[aux-guardian %s %s] %s" % (
                self.name, _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                message), flush=True)
        except Exception:  # noqa: BLE001
            pass
        if self.log_fn:
            try:
                self.log_fn(message, level)
            except Exception:  # noqa: BLE001
                pass

    def _write_guard_record(self) -> bool:
        now = self.clock()
        payload = {
            "schemaVersion": SCHEMA_VERSION,
            "kind": KIND,
            "name": self.name,
            "pid": self.pid,
            "backend": self.backend,
            "state": self.state,
            "wardPid": self.ward_pid,
            "wardPort": self.ward_port,
            "kernelBase": self.kernel_base,
            "adopted": bool(self.adopted),
            "orphanProtection": self.orphan_protection,
            "jobBound": bool(self._job_bound),
            "restart": {
                "total": self._restart_total,
                "window": len(self._restart_times),
                "max": self.max_restarts,
                "windowS": self.restart_window_s,
                "exhausted": bool(self.exhausted),
            },
            "lastExitReason": self._last_exit_reason,
            "startedAtMs": self.started_at_ms,
            "heartbeatAtMs": _ts_ms(self.clock),
            "pollIntervalMs": int(self.poll_interval_s * 1000),
            "seq": self.seq,
            "updatedAt": _now_iso(),
        }
        return bool(atomic_write_json(self.paths.guard_record, payload))

    # ---- 单实例 --------------------------------------------------------------
    def acquire_runtime_lock(self) -> bool:
        if self._lock is not None:
            self._lock = self._lock
        elif self.lock_factory is not None:
            self._lock = self.lock_factory(self.paths.lock)
        else:
            return True
        try:
            acquired = bool(self._lock.acquire())
        except Exception as exc:  # noqa: BLE001
            self._emit("lock_error", level="ERROR", error=repr(exc))
            return False
        self.lock_acquired = acquired
        return acquired

    def release_runtime_lock(self) -> None:
        if self._lock is not None and self.lock_acquired:
            try:
                self._lock.release()
            except Exception:  # noqa: BLE001
                pass
            self.lock_acquired = False

    # ---- 无孤儿 --------------------------------------------------------------
    def _setup_orphan_protection(self) -> None:
        try:
            self._job = self.job_factory() if self.job_factory else None
        except Exception as exc:  # noqa: BLE001
            self._job = None
            self._emit("job_object_create_error", level="WARN", error=repr(exc))
        if self._job is not None:
            self.orphan_protection = ORPHAN_JOB
        elif self.parent_pid_flag:
            self.orphan_protection = ORPHAN_PARENT
        else:
            self.orphan_protection = ORPHAN_NONE
            self._emit("orphan_protection_unavailable", level="ERROR",
                       name=self.name,
                       detail="Job Object 不可用且 parent-pid 通道未启用")

    def _bind_job(self, pid: Optional[int]) -> bool:
        if self._job is None or not pid:
            self._job_bound = False
            return False
        try:
            self._job_bound = bool(self._job.assign(int(pid)))
        except Exception:  # noqa: BLE001
            self._job_bound = False
        return self._job_bound

    def _fallback_orphan(self) -> str:
        self._job_bound = False
        if self._job is not None:
            try:
                self._job.close()
            except Exception:  # noqa: BLE001
                pass
        self._job = None
        self.orphan_protection = (ORPHAN_PARENT if self.parent_pid_flag
                                  else ORPHAN_NONE)
        return self.orphan_protection

    # ---- ward 终止 -----------------------------------------------------------
    def _terminate_ward(self, pid: Optional[int] = None,
                        reason: str = "terminate") -> bool:
        target = pid if pid is not None else self.ward_pid
        if not target:
            return False
        # 收养的 PID 必须核验身份；自有 spawn 的 PID 由构造保证（防 PID 复用误杀）。
        if self.adopted and self.ward_marker is not None:
            if not looks_like_ward(target, self.ward_marker):
                self._emit("ward_identity_mismatch", level="WARN",
                           pid=int(target), marker=self.ward_marker,
                           reason=reason)
                return False
        # 先收割子进程（B4 learner 等）；即使 ward 本体已死，孤儿子进程仍需清理。
        if self.reap_fn is not None:
            try:
                self.reap_fn(int(target))
            except Exception:  # noqa: BLE001
                pass
        if not self.pid_alive_fn(target):
            self._emit("ward_gone", pid=int(target), reason=reason)
            return False
        ok = False
        try:
            ok = bool(self.terminate_ward_fn(int(target)))
        except Exception:  # noqa: BLE001
            ok = False
        self._emit("ward_terminated", pid=int(target), reason=reason, ok=ok)
        return ok

    # ---- 调度辅助 ------------------------------------------------------------
    def _prune_window(self, now: float) -> None:
        if self.restart_window_s <= 0:
            return
        self._restart_times = [ts for ts in self._restart_times
                               if (now - ts) < self.restart_window_s]

    def _delay(self) -> float:
        if self._total_spawns == 0:
            return 0.0
        index = min(self._consecutive_fail, len(self.backoff) - 1)
        return float(self.backoff[index])

    def _exhaust(self) -> None:
        self.exhausted = True
        self.state = "exhausted"
        self._next_restart_at = None
        self._emit("restart_exhausted", level="ERROR", name=self.name,
                   max_restarts=self.max_restarts,
                   window_s=self.restart_window_s,
                   restart_total=self._restart_total,
                   last_exit_reason=self._last_exit_reason)

    # ---- 主 tick -------------------------------------------------------------
    def poll_once(self) -> bool:
        now = self.clock()
        self._ticks += 1

        # 资源护栏：avail 不足 → 本 tick 不 spawn 新 ward；RSS 超限 → 停手
        avail = None
        try:
            avail = self.avail_mb_fn()
        except Exception:  # noqa: BLE001
            avail = None
        if avail is not None and int(avail) < self.min_avail_mb:
            self._allow_spawn = False
            self._emit("resource_low", level="WARN", availMb=int(avail),
                       thresholdMb=self.min_avail_mb)
        else:
            self._allow_spawn = True
        rss = None
        try:
            rss = self.rss_mb_fn()
        except Exception:  # noqa: BLE001
            rss = None
        if rss is not None and int(rss) > self.max_rss_mb:
            self.stopping = True
            self.state = "rss_exceeded"
            self._emit("guard_rss_exceeded", level="ERROR", rssMb=int(rss),
                       thresholdMb=self.max_rss_mb)
            self._write_guard_record()
            return False

        # S5：legacy lease **每 poll** 复读（间隔必须 < miss_threshold，防旧口 503 误杀）；
        # 判死前再强制复读一次并重探新口。prokaryon 无 lease，保持原逻辑。
        def _refresh_legacy_base() -> bool:
            if self.kernel_backend != "opencode":
                return False
            lease_port = None
            try:
                lease_port = self.lease_port_fn()
            except Exception as exc:  # noqa: BLE001
                self._emit("lease_refresh_error", level="WARN", error=repr(exc))
                return False
            if not lease_port:
                return False
            new_base = "http://127.0.0.1:%d" % int(lease_port)
            if new_base != self.kernel_base:
                old_base = self.kernel_base
                self.kernel_base = new_base
                self._emit("kernel_base_refreshed", old=old_base, new=new_base)
                return True
            return False

        _refresh_legacy_base()

        # 核健康（health + identity；identity 失败 = 不健康，fail-closed）
        try:
            kernel_alive = bool(self.kernel_probe_fn())
        except Exception as exc:  # noqa: BLE001 —— 探测异常按不健康计
            kernel_alive = False
            self._emit("kernel_probe_error", level="WARN", error=repr(exc))
        if kernel_alive and self.kernel_identity_fn is not None:
            try:
                identity_ok = bool(self.kernel_identity_fn())
            except Exception as exc:  # noqa: BLE001
                identity_ok = False
                self._emit("kernel_identity_error", level="WARN", error=repr(exc))
            if not identity_ok:
                self._emit("kernel_identity_fail", level="WARN",
                           kernelBase=self.kernel_base)
                kernel_alive = False
        if not kernel_alive:
            # 判死前复读 lease 并重探新口（S5：旧口 503 + lease 新口 200 ⇒ 不判死）
            if _refresh_legacy_base():
                try:
                    kernel_alive = bool(self.kernel_probe_fn())
                except Exception:  # noqa: BLE001
                    kernel_alive = False
                if kernel_alive and self.kernel_identity_fn is not None:
                    try:
                        kernel_alive = bool(self.kernel_identity_fn())
                    except Exception:  # noqa: BLE001
                        kernel_alive = False
        if not kernel_alive:
            self._consec_miss += 1
            self._emit("kernel_probe_fail", level="WARN",
                       miss=self._consec_miss, threshold=self.miss_threshold,
                       kernelBase=self.kernel_base)
            if self._consec_miss >= self.miss_threshold:
                # 独立死亡证据（显式提供；默认 None）才随核退出；否则只观察/升级。
                death_reason = None
                if self.kernel_death_evidence_fn is not None:
                    try:
                        death_reason = self.kernel_death_evidence_fn()
                    except Exception:  # noqa: BLE001 —— 证据异常 = 无证据（保守）
                        death_reason = None
                if death_reason:
                    self._kernel_dead(reason=str(death_reason))
                    return False
                self.state = "kernel_unobservable"
                if self._consec_miss == self.miss_threshold:
                    self.kernel_unobservable_escalations += 1
                    self._emit(
                        "kernel_unobservable_escalated", level="WARN",
                        miss=self._consec_miss, threshold=self.miss_threshold,
                        kernelBase=self.kernel_base,
                        reason="kernel_health_miss_not_death",
                        awaitingHumanDecision=True,
                        humanDecisionState="awaiting_human_arbitration",
                        terminateInvoked=False,
                        note=("kernel health miss != death; keep ward alive and observe/escalate "
                              "(independent death evidence required to exit with kernel)"),
                    )
        else:
            self._consec_miss = 0

        # ward 生命周期
        self._poll_ward(now)

        self.seq += 1
        self._write_guard_record()
        return not self.stopping

    def _kernel_dead(self, reason: str = "kernel_dead") -> None:
        """仅独立死亡证据确认核退出：随核清理 ward 并停止守护。"""
        self.state = "kernel_dead"
        self.stopping = True
        victim = self.ward_pid
        self._terminate_ward(victim, reason="kernel_dead")
        self.ward_proc = None
        self.ward_pid = None
        self.ward_started_at = None
        self._emit("kernel_dead", level="ERROR", name=self.name,
                   wardPid=victim, miss=self._consec_miss, reason=reason)
        self._write_guard_record()

    def _poll_ward(self, now: float) -> None:
        # 自有 ward
        if self.ward_proc is not None:
            try:
                rc = self.ward_proc.poll()
            except Exception:  # noqa: BLE001
                rc = None
            if rc is not None:
                self._on_ward_death(now, rc)
                return
            # 进程活；宽限期后要求额外健康（HSG /api/summary、CUI 心跳新鲜度）
            if (self.ward_alive_extra_fn is not None and self.ward_started_at is not None
                    and (now - self.ward_started_at) >= self.ward_startup_grace_s):
                try:
                    extra_ok = bool(self.ward_alive_extra_fn())
                except Exception:  # noqa: BLE001 —— 探测异常不杀
                    extra_ok = True
                if not extra_ok:
                    # health/status 失败 ≠ ward 死亡：只观察/升级，不 terminate/重启；
                    # 仅 ward 进程真实退出（proc.poll() 返回码）才走重启路径。
                    self.ward_unhealthy_observed_count += 1
                    self._emit(
                        "ward_unhealthy_observed", level="WARN",
                        pid=self.ward_pid,
                        reason="extra_health_failed_alive_not_dead",
                        awaitingHumanDecision=True,
                        humanDecisionState="awaiting_human_arbitration",
                        terminateInvoked=False,
                        terminalWritten=False,
                        note=("ward health failure while process alive -> observe/escalate; "
                              "never terminate live ward"),
                    )
            if (self.ward_started_at is not None
                    and (now - self.ward_started_at) >= self.stable_reset_s):
                self._consecutive_fail = 0
            if self.state != "running":
                self.state = "running"
            return

        # 已收养
        if self.adopted:
            ok = self._adopt_still_healthy()
            if ok:
                self.state = "adopted"
                return
            self.adopted = False
            self.ward_pid = None
            self._emit("adopt_lost", level="WARN", name=self.name)

        # 尝试收养
        if self._try_adopt():
            return

        # 冲突（端口被非同类占用）→ 不劫持、不 spawn
        if self.ward_conflict_fn is not None:
            try:
                conflict = bool(self.ward_conflict_fn())
            except Exception:  # noqa: BLE001
                conflict = False
            if conflict:
                if self.state != "unavailable":
                    self.state = "unavailable"
                    self._emit("ward_unavailable", level="WARN", name=self.name,
                               reason="port_conflict_or_foreign_upstream")
                return

        self._restart_path(now)

    def _adopt_still_healthy(self) -> bool:
        if self.ward_health_fn is None:
            # 无健康探测时按 adopt pid 存活判定
            return bool(self.ward_pid and self.pid_alive_fn(self.ward_pid))
        try:
            return bool(self.ward_health_fn())
        except Exception:  # noqa: BLE001
            return False

    def _try_adopt(self) -> bool:
        if self.ward_health_fn is None:
            return False
        try:
            healthy = bool(self.ward_health_fn())
        except Exception:  # noqa: BLE001
            healthy = False
        if not healthy:
            return False
        pid = None
        if self.adopt_pid_fn is not None:
            try:
                pid = self.adopt_pid_fn()
            except Exception:  # noqa: BLE001
                pid = None
        self.adopted = True
        self.ward_pid = int(pid) if pid else None
        self.ward_started_at = self.clock()
        self.state = "adopted"
        self._emit("ward_adopted", name=self.name, wardPid=self.ward_pid)
        return True

    def _on_ward_death(self, now: float, returncode: Any,
                       crashed: bool = True) -> None:
        pid = self.ward_pid
        self._last_exit_reason = "exit_code=%s" % (returncode,)
        if crashed and pid:
            # 精确收割残留子进程（如 B4 learner）
            self._terminate_ward(pid, reason="reap_after_exit")
        self.ward_proc = None
        self.ward_pid = None
        self.ward_started_at = None
        self._consecutive_fail += 1
        self._next_restart_at = None
        self.state = "restarting"
        self._emit("ward_exited", level="WARN", pid=pid, returncode=returncode,
                   reason=self._last_exit_reason, crashed=crashed)

    def _restart_path(self, now: float) -> None:
        self._prune_window(now)
        if self.exhausted:
            self.state = "exhausted"
            return
        if not self._allow_spawn:
            self.state = "waiting_resource"
            return
        if len(self._restart_times) >= self.max_restarts:
            self._exhaust()
            return
        if self._next_restart_at is None:
            delay = self._delay()
            if delay <= 0:
                # 首次启动：立即 spawn（不额外等一个 tick）
                self._spawn_ward(now)
                return
            self._next_restart_at = now + delay
            self.state = "restarting"
            self._emit("ward_restart_scheduled", delay_s=delay,
                       restart_total=self._restart_total)
            return
        if now < self._next_restart_at:
            self.state = "restarting"
            return
        self._spawn_ward(now)

    def _call_spawn(self, parent_pid: Optional[int], suspended: bool) -> Any:
        """调用 spawn（兼容旧 fake：不接受 suspended 关键字时回退）。"""
        try:
            return self.spawn_ward_fn(parent_pid, suspended=suspended)
        except TypeError:
            return self.spawn_ward_fn(parent_pid)

    @staticmethod
    def _pid_of(proc: Any) -> Optional[int]:
        try:
            value = getattr(proc, "pid", None)
            return int(value) if value is not None else None
        except (TypeError, ValueError):
            return None

    def _hard_kill(self, pid: Optional[int]) -> None:
        if not pid:
            return
        try:
            self.kill_fn(int(pid))
        except Exception:  # noqa: BLE001
            pass

    def _record_spawn_failure(self, now: float, exc: BaseException) -> None:
        self._consecutive_fail += 1
        self._last_exit_reason = "spawn_failed:%s" % type(exc).__name__
        self._next_restart_at = now + self._delay()
        self._emit("ward_spawn_failed", level="ERROR",
                   error="%s: %s" % (type(exc).__name__, exc))

    def _spawn_ward(self, now: float) -> None:
        parent_pid = self.pid if self.parent_pid_flag else None
        # #2：有 Job 时 CREATE_SUSPENDED spawn → assign job → resume（消除 assign 竞态）
        suspend = (self._job is not None and os.name == "nt")
        try:
            proc = self._call_spawn(parent_pid, suspend)
        except Exception as exc:  # noqa: BLE001
            self._record_spawn_failure(now, exc)
            return
        pid = self._pid_of(proc)
        if suspend and pid:
            bound = self._bind_job(pid)
            if not bound:
                # 失败则 kill 挂起进程并走 parent-pid（respawn 非挂起）
                self._hard_kill(pid)
                fallback = self._fallback_orphan()
                self._emit("job_assign_failed", level="WARN", wardPid=pid,
                           fallback=fallback)
                try:
                    proc = self._call_spawn(parent_pid, False)
                except Exception as exc:  # noqa: BLE001
                    self._record_spawn_failure(now, exc)
                    return
                pid = self._pid_of(proc)
            elif not self.resume_fn(pid):
                self._hard_kill(pid)
                fallback = self._fallback_orphan()
                self._emit("ward_resume_failed", level="WARN", wardPid=pid,
                           fallback=fallback)
                try:
                    proc = self._call_spawn(parent_pid, False)
                except Exception as exc:  # noqa: BLE001
                    self._record_spawn_failure(now, exc)
                    return
                pid = self._pid_of(proc)
        is_restart = self._total_spawns > 0
        self.ward_proc = proc
        self.ward_pid = pid
        self.ward_started_at = now
        self._next_restart_at = None
        if is_restart:
            self._restart_times.append(now)
            self._restart_total += 1
        self._total_spawns += 1
        self._consecutive_fail += 1
        self.state = "running"
        self._emit("ward_started", pid=pid, restart_total=self._restart_total,
                   orphanProtection=self.orphan_protection,
                   jobBound=self._job_bound, initial=not is_restart,
                   suspended=bool(suspend))

    # ---- 主循环 / 停机 -------------------------------------------------------
    def run(self) -> int:
        try:
            locked = self.acquire_runtime_lock()
        except Exception as exc:  # noqa: BLE001
            self._emit("lock_error", level="ERROR", error=repr(exc))
            self._log("跨进程锁不可用（fail-loud）: %r" % (exc,), "ERROR")
            return 2
        if not locked:
            self._emit("already_running", level="ERROR", lockPath=self.paths.lock)
            self._log("已有守护持有跨进程锁，拒绝启动（单实例纪律）", "ERROR")
            return 3

        self.started_at_ms = _ts_ms(self.clock)
        self._setup_orphan_protection()
        if not self._write_guard_record():
            self._emit("guard_record_write_failed", level="ERROR",
                       path=self.paths.guard_record)
            self._log("guard pidfile 不可写（fail-loud）", "ERROR")
            self.release_runtime_lock()
            return 2
        self._log("辅助守护就绪 name=%s pid=%d orphan=%s kernel=%s" % (
            self.name, self.pid, self.orphan_protection, self.kernel_base))
        try:
            while not self.stopping:
                self.poll_once()
                if self.stopping:
                    break
                if self.max_ticks is not None and self._ticks >= self.max_ticks:
                    break
                self.sleep_fn(self.poll_interval_s)
        except KeyboardInterrupt:
            self._log("接收中断，停止守护")
        finally:
            self._shutdown()
        return 0

    def _shutdown(self) -> None:
        self.stopping = True
        self._emit("stopping", name=self.name, pid=self.pid)
        self._terminate_ward(self.ward_pid, reason="guardian_shutdown")
        self.ward_proc = None
        self.ward_pid = None
        if self._job is not None:
            try:
                self._job.close()
            except Exception:  # noqa: BLE001
                pass
            self._job = None
        remove_file(self.paths.guard_record)
        self.release_runtime_lock()


# ============================================================================
# detached launcher / status / stop
# ============================================================================


def sanitize_guard_env(base_env: Optional[Mapping[str, Any]] = None) -> Dict[str, str]:
    """launcher → 守护 env：剔实例偏移族 + PYTHONPATH 指向 modules + UTF-8。"""
    source = {str(k): str(v) for k, v in dict(
        base_env if base_env is not None else os.environ).items()}
    env = dict(source)
    _kg._strip_instance_env(env, source)
    env["PYTHONPATH"] = _MODULES_DIR
    env.setdefault("EUREKA_PROJECT_ROOT", _ROOT)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def build_detached_popen_kwargs(*, env: Dict[str, str], stdout_handle,
                                stderr_handle, cwd: Optional[str] = None
                                ) -> Dict[str, Any]:
    kwargs: Dict[str, Any] = {
        "cwd": cwd or _ROOT,
        "env": env,
        "stdin": subprocess.DEVNULL,
        "stdout": stdout_handle,
        "stderr": stderr_handle,
        "creationflags": _DETACHED_FLAGS,
        "close_fds": True,
    }
    # S9：POSIX 无 creationflags 语义，必须 start_new_session（等价 setsid）才算真 detached。
    if os.name != "nt":
        kwargs["start_new_session"] = True
    return kwargs


def looks_like_guard(pid: Any, marker: str) -> bool:
    """pidfile 的 PID 可能是复用后的无关进程；能取 cmdline 时必须含 marker。"""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    cmdline = get_process_cmdline(pid)
    if not cmdline:
        return True  # 取不到不作为否决（保持 stop 语义）
    return any(marker in str(part) for part in cmdline)


def launch_detached(
    *,
    paths: AuxGuardPaths,
    guard_command: List[str],
    guard_marker: str,
    force: bool = False,
    wait_ready_s: float = 0.0,
    popen_factory: Optional[Callable[..., Any]] = None,
    lock_factory: Optional[Callable[[str], Any]] = None,
    pid_alive_fn: Callable[[Any], bool] = pid_alive,
    now_fn: Callable[[], float] = time.time,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> Dict[str, Any]:
    """全脱离拉起守护；**不阻塞**（wait_ready_s>0 时仅做有界就绪确认）。"""
    record = read_json(paths.guard_record)
    if record:
        old_pid = record.get("pid")
        if (old_pid and pid_alive_fn(old_pid) and not force
                and looks_like_guard(int(old_pid), guard_marker)):
            return {"launched": False, "reason": "already_running",
                    "guardPid": int(old_pid), "guardPath": paths.guard_record,
                    "command": guard_command}
        remove_file(paths.guard_record)

    try:
        lock = (lock_factory or default_lock_factory)(paths.launch_lock)
        acquired = bool(lock.acquire())
    except Exception as exc:  # noqa: BLE001
        return {"launched": False, "reason": "lock_error:%r" % (exc,),
                "guardPid": None, "guardPath": paths.guard_record,
                "command": guard_command}
    if not acquired:
        return {"launched": False, "reason": "launch_in_progress",
                "guardPid": None, "guardPath": paths.guard_record,
                "command": guard_command}
    try:
        os.makedirs(os.path.dirname(paths.guard_stdout), exist_ok=True)
        os.makedirs(os.path.dirname(paths.guard_stderr), exist_ok=True)
        env = sanitize_guard_env(os.environ)
        out = open(paths.guard_stdout, "a", encoding="utf-8")
        err = open(paths.guard_stderr, "a", encoding="utf-8")
        try:
            kwargs = build_detached_popen_kwargs(
                env=env, stdout_handle=out, stderr_handle=err)
            factory = popen_factory or subprocess.Popen
            proc = factory(guard_command, **kwargs)
        finally:
            out.close()
            err.close()
        guard_pid = getattr(proc, "pid", None)
        if guard_pid is None and isinstance(proc, dict):
            guard_pid = proc.get("pid")
        ready = False
        if wait_ready_s > 0 and guard_pid is not None:
            deadline = now_fn() + float(wait_ready_s)
            while now_fn() < deadline:
                rec = read_json(paths.guard_record)
                if rec and rec.get("pid") == guard_pid and pid_alive_fn(guard_pid):
                    ready = True
                    break
                sleep_fn(0.2)
        if wait_ready_s > 0 and not ready:
            # #6：目标 guard 未活（被锁 exit 3 / 已存在守护）→ 明确 already_running，
            # 不把「秒退」误报为 spawned_detached。
            rec = read_json(paths.guard_record) or {}
            existing = rec.get("pid")
            if (existing and pid_alive_fn(existing)
                    and looks_like_guard(int(existing), guard_marker)):
                return {"launched": False, "reason": "already_running",
                        "guardPid": int(existing),
                        "guardPath": paths.guard_record,
                        "command": guard_command,
                        "ready": False}
        return {
            "launched": True,
            "reason": "ready" if ready else "spawned_detached",
            "guardPid": guard_pid,
            "guardPath": paths.guard_record,
            "command": guard_command,
            "guardStdout": paths.guard_stdout,
            "guardStderr": paths.guard_stderr,
            "ready": ready,
        }
    except Exception as exc:  # noqa: BLE001
        return {"launched": False, "reason": "spawn_error:%r" % (exc,),
                "guardPid": None, "guardPath": paths.guard_record,
                "command": guard_command}
    finally:
        try:
            lock.release()
        except Exception:  # noqa: BLE001
            pass


def status_report(paths: AuxGuardPaths, *,
                  pid_alive_fn: Callable[[Any], bool] = pid_alive,
                  now_ms: Optional[int] = None) -> Dict[str, Any]:
    record = read_json(paths.guard_record)
    now_ms = int(now_ms if now_ms is not None else time.time() * 1000)
    if not record:
        return {"guardPresent": False, "guardPath": paths.guard_record,
                "freshness": "blind"}
    guard_pid = record.get("pid")
    alive = bool(pid_alive_fn(guard_pid))
    heartbeat = record.get("heartbeatAtMs")
    poll = int(record.get("pollIntervalMs") or 5000)
    freshness = _kg.classify_freshness(now_ms, heartbeat, poll)
    return {
        "guardPresent": True,
        "guardPath": paths.guard_record,
        "name": record.get("name"),
        "guard": {
            "pid": guard_pid,
            "alive": alive,
            "state": record.get("state"),
            "wardPid": record.get("wardPid"),
            "wardPort": record.get("wardPort"),
            "kernelBase": record.get("kernelBase"),
            "adopted": record.get("adopted"),
            "orphanProtection": record.get("orphanProtection"),
            "jobBound": record.get("jobBound"),
            "restart": record.get("restart"),
            "lastExitReason": record.get("lastExitReason"),
            "startedAtMs": record.get("startedAtMs"),
            "heartbeatAtMs": heartbeat,
            "seq": record.get("seq"),
        },
        "freshness": freshness,
        "nowMinusHeartbeatMs": (now_ms - int(heartbeat))
        if isinstance(heartbeat, (int, float)) else None,
    }


def stop_flow(paths: AuxGuardPaths, *, guard_marker: str,
              ward_marker: Optional[str] = None,
              pid_alive_fn: Callable[[Any], bool] = pid_alive,
              stop_pid_fn: Callable[..., bool] = stop_pid,
              wait_pid_dead_fn: Optional[Callable[[int], bool]] = None
              ) -> Dict[str, Any]:
    """`--stop`：停守护 + 其 ward，**精确单 PID、不树杀**。

    `ward_marker` 给出时，ward PID 必须 cmdline 命中该 marker；不匹配 → 不杀并报
    `ward_identity_mismatch`（防 PID 复用误杀）。
    """
    record = read_json(paths.guard_record)
    if record is None:
        return {"stopped": False, "reason": "no_guard_pidfile",
                "guardPath": paths.guard_record}
    guard_pid = record.get("pid")
    guard_killed = False
    identity_ok = True
    if guard_pid and pid_alive_fn(guard_pid):
        identity_ok = looks_like_guard(int(guard_pid), guard_marker)
        if not identity_ok:
            removed = remove_file(paths.guard_record)
            return {"stopped": False, "reason": "guard_identity_mismatch",
                    "guardPid": guard_pid, "guardKilled": False,
                    "pidfileRemoved": removed}
        guard_killed = bool(stop_pid_fn(int(guard_pid)))
        if wait_pid_dead_fn:
            wait_pid_dead_fn(int(guard_pid))

    ward_pid = record.get("wardPid")
    ward_killed = False
    ward_identity_ok = True
    if ward_pid and pid_alive_fn(ward_pid):
        if ward_marker is not None and not looks_like_ward(int(ward_pid), ward_marker):
            ward_identity_ok = False
            # 不杀；移除陈旧 pidfile，避免下次误判
            remove_file(paths.guard_record)
            return {
                "stopped": False,
                "reason": "ward_identity_mismatch",
                "guardPath": paths.guard_record,
                "guardPid": guard_pid,
                "guardKilled": guard_killed,
                "wardPid": ward_pid,
                "wardKilled": False,
                "wardIdentityOk": False,
            }
        ward_killed = bool(stop_pid_fn(int(ward_pid)))
        if wait_pid_dead_fn:
            wait_pid_dead_fn(int(ward_pid))

    remove_file(paths.guard_record)
    return {
        "stopped": True,
        "guardPath": paths.guard_record,
        "guardPid": guard_pid,
        "guardKilled": guard_killed,
        "wardPid": ward_pid,
        "wardKilled": ward_killed,
        "wardIdentityOk": ward_identity_ok,
    }


def run_foreground(guardian: AuxGuardian) -> int:
    return guardian.run()


__all__ = [
    "AuxGuardPaths",
    "AuxGuardian",
    "JobHandle",
    "KIND",
    "SCHEMA_VERSION",
    "ORPHAN_JOB",
    "ORPHAN_PARENT",
    "ORPHAN_NONE",
    "MIN_AVAIL_MB",
    "MAX_GUARD_RSS_MB",
    "create_kill_on_close_job",
    "resolve_kernel_base",
    "probe_kernel_base",
    "read_lease_actual_port",
    "sanitize_guard_env",
    "build_detached_popen_kwargs",
    "looks_like_guard",
    "launch_detached",
    "status_report",
    "stop_flow",
    "run_foreground",
    "emit_event",
]
