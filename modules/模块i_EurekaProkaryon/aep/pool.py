"""AEP 池：三模式入口（adaptive / manual / fixed）+ 真进程分片管理。

拓扑（A0）：`gateway（event/ 包）` ← `shard_worker 子进程 × N` ← `exec router（主进程）`。

- `manage_processes=True`（默认，主进程用）：`spawn_shard()` 拉起**独立 OS 子进程**
  （`python -m 模块i_EurekaProkaryon.aep.shard_worker`，`127.0.0.1:0` 随机端口，无窗），
  `pid/port` 为真实值。
- `manage_processes=False`（shard worker 自用 / 纯策略单测）：逻辑分片，不 spawn。
- 模式等价：`fixed` ⇔ `manual ∧ min=max=target`，或显式 `mode=fixed`（三处等价、可机判）。
- 缩容只停 `sessions_active == 0` 的分片；有活跃 session 的分片先标 draining（交接后移除）。
"""

from __future__ import annotations

import json
import math
import os
import queue
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from errors import ExecutionError
from job_object import assign_process, close_job, create_kill_on_close_job

MODES = ("adaptive", "manual", "fixed")
_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
_MODULE_DIR = str(Path(__file__).resolve().parent.parent)


def read_rss_bytes(pid: int) -> int:
    """尽力读取进程 RSS（Windows working set / POSIX statm）。失败返回 0（[UNMEASURED]）。"""
    try:
        if os.name != "nt":
            with open(f"/proc/{pid}/statm", "r", encoding="utf-8") as handle:
                pages = int(handle.read().split()[1])
            return pages * os.sysconf("SC_PAGE_SIZE")
        import ctypes
        from ctypes import wintypes

        class ProcessMemoryCounters(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        handle = kernel32.OpenProcess(0x1000, False, int(pid))
        if not handle:
            return 0
        try:
            counters = ProcessMemoryCounters()
            counters.cb = ctypes.sizeof(counters)
            if psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
                return int(counters.WorkingSetSize)
            return 0
        finally:
            kernel32.CloseHandle(handle)
    except Exception:
        return 0


SELF_RSS_CEIL_MB = 1024


def read_avail_mb() -> int | None:
    """尽力读取系统可用物理内存（MB）；失败返回 None（[UNMEASURED]，不冒充 0）。"""
    try:
        if os.name == "nt":
            import ctypes

            class _MemStatus(ctypes.Structure):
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

            status = _MemStatus()
            status.dwLength = ctypes.sizeof(_MemStatus)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return None
            return int(int(status.ullAvailPhys) // (1024 * 1024))
        with open("/proc/meminfo", "r", encoding="utf-8") as handle:
            for line in handle:
                if line.startswith("MemAvailable:"):
                    return int(int(line.split()[1]) // 1024)
        return None
    except Exception:
        return None


def _as_int(value, default: int) -> int:
    try:
        return int(str(value).strip())
    except Exception:
        return default


def _as_float(value, default: float) -> float:
    try:
        return float(str(value).strip())
    except Exception:
        return default


def _pick(env: dict, *names, default=None):
    for name in names:
        raw = env.get(name)
        if raw is not None and str(raw).strip() != "":
            return raw
    return default


@dataclass
class PoolConfig:
    mode: str = "adaptive"
    min_shards: int = 1
    max_shards: int = 8
    target_sessions_per_shard: int = 16
    mem_watermark_mb: int = 8192
    avail_floor_mb: int = 6144
    scale_cooldown_ms: int = 5000
    scale_deadband_pct: float = 0.2
    watermark_pct: float = 0.75
    high_watermark: float = 0.75
    low_watermark: float = 0.25
    target_shards: int | None = None
    # 声明并发会话数 N：fixed 模式下分片数 = max(min_shards, ceil(N / target))。
    # 缺省 None = 沿用既有 min/max/target 语义（不派生、不扩缩）。
    declared_n: int | None = None
    # place() 无空闲槽时的有界等待（毫秒）；超时才 409（fail-closed 保留）。
    place_wait_ms: int = 5000
    # 启动 wait-ready 总预算（毫秒）；超时 → EUREKA_POOL_NOT_READY。
    ready_timeout_ms: int = 30000
    # 启动并发 spawn 上限（0 = 自动，仅受 shard 数与本机资源门约束）。
    spawn_concurrency_max: int = 0
    # 单 shard 启动峰值内存估算（MB），用于把可用内存折算成安全并发度。
    spawn_shard_mb: int = 96
    # fixed 的分片数是否由 declared_n 派生（观测字段，normalize 时置位）。
    derived_from_n: bool = False

    @classmethod
    def from_env(cls, env: dict | None = None, json_data: dict | None = None) -> "PoolConfig":
        env = dict(os.environ if env is None else env)
        data = dict(json_data or {})
        cfg = cls()
        raw_mode = _pick(env, "AEP_MODE", "EUREKA_AEP_MODE", default=data.get("mode", cfg.mode))
        cfg.mode = str(raw_mode).strip().lower()
        cfg.min_shards = _as_int(_pick(env, "AEP_MIN", "EUREKA_AEP_MIN_SHARDS",
                                       default=data.get("min_shards", cfg.min_shards)), cfg.min_shards)
        cfg.max_shards = _as_int(_pick(env, "AEP_MAX", "EUREKA_AEP_MAX_SHARDS",
                                       default=data.get("max_shards", cfg.max_shards)), cfg.max_shards)
        cfg.target_sessions_per_shard = _as_int(_pick(
            env, "AEP_TARGET_SESSIONS_PER_SHARD", "EUREKA_AEP_TARGET_SESSIONS_PER_SHARD",
            default=data.get("target_sessions_per_shard", cfg.target_sessions_per_shard)),
            cfg.target_sessions_per_shard)
        cfg.mem_watermark_mb = _as_int(_pick(env, "AEP_WATERMARK", "EUREKA_AEP_MEM_WATERMARK_MB",
                                             default=data.get("mem_watermark_mb", cfg.mem_watermark_mb)),
                                       cfg.mem_watermark_mb)
        cfg.avail_floor_mb = _as_int(_pick(env, "EUREKA_AEP_AVAIL_FLOOR_MB",
                                           default=data.get("avail_floor_mb", cfg.avail_floor_mb)),
                                     cfg.avail_floor_mb)
        cfg.scale_cooldown_ms = _as_int(_pick(env, "AEP_COOLDOWN_MS", "EUREKA_AEP_SCALE_COOLDOWN_MS",
                                              default=data.get("scale_cooldown_ms", cfg.scale_cooldown_ms)),
                                        cfg.scale_cooldown_ms)
        cfg.scale_deadband_pct = _as_float(_pick(env, "EUREKA_AEP_SCALE_DEADBAND_PCT",
                                                 default=data.get("scale_deadband_pct",
                                                                  cfg.scale_deadband_pct)),
                                           cfg.scale_deadband_pct)
        cfg.watermark_pct = _as_float(_pick(env, "EUREKA_AEP_WATERMARK_PCT",
                                            default=data.get("watermark_pct", cfg.watermark_pct)),
                                      cfg.watermark_pct)
        cfg.high_watermark = _as_float(_pick(env, "EUREKA_AEP_HIGH_WATERMARK",
                                             default=data.get("high_watermark",
                                                              cfg.watermark_pct)),
                                       cfg.high_watermark)
        cfg.low_watermark = _as_float(_pick(env, "EUREKA_AEP_LOW_WATERMARK",
                                            default=data.get("low_watermark", cfg.low_watermark)),
                                      cfg.low_watermark)
        raw_target = _pick(env, "AEP_TARGET", "EUREKA_AEP_TARGET_SHARDS",
                           default=data.get("target_shards", cfg.target_shards))
        cfg.target_shards = None if raw_target is None else _as_int(raw_target, 0)
        raw_n = _pick(env, "EUREKA_N", "EUREKA_DECLARED_N", "AEP_DECLARED_N",
                      default=data.get("declared_n", data.get("n", cfg.declared_n)))
        cfg.declared_n = None if raw_n is None else _as_int(raw_n, 0)
        if cfg.declared_n is not None and cfg.declared_n < 1:
            cfg.declared_n = None
        cfg.place_wait_ms = _as_int(
            _pick(env, "EUREKA_PLACE_WAIT_MS",
                  default=data.get("place_wait_ms", cfg.place_wait_ms)),
            cfg.place_wait_ms)
        cfg.ready_timeout_ms = _as_int(
            _pick(env, "EUREKA_POOL_READY_TIMEOUT_MS",
                  default=data.get("ready_timeout_ms", cfg.ready_timeout_ms)),
            cfg.ready_timeout_ms)
        cfg.spawn_concurrency_max = _as_int(
            _pick(env, "EUREKA_AEP_SPAWN_CONCURRENCY_MAX",
                  default=data.get("spawn_concurrency_max", cfg.spawn_concurrency_max)),
            cfg.spawn_concurrency_max)
        cfg.spawn_shard_mb = _as_int(
            _pick(env, "EUREKA_AEP_SPAWN_SHARD_MB",
                  default=data.get("spawn_shard_mb", cfg.spawn_shard_mb)),
            cfg.spawn_shard_mb)
        cfg.normalize()
        return cfg

    def normalize(self) -> "PoolConfig":
        if self.mode not in MODES:
            raise ValueError(f"mode 必须是 {MODES} 之一，实际 {self.mode!r}")
        if self.min_shards < 1:
            raise ValueError("min_shards 必须 >= 1")
        if self.max_shards < self.min_shards:
            raise ValueError("max_shards 必须 >= min_shards")
        if self.target_sessions_per_shard < 1:
            raise ValueError("target_sessions_per_shard 必须 >= 1")
        if not (0.0 < float(self.high_watermark) <= 1.0):
            raise ValueError("high_watermark 必须在 (0, 1] 内")
        if not (0.0 <= float(self.low_watermark) < 1.0):
            raise ValueError("low_watermark 必须在 [0, 1) 内")
        if float(self.high_watermark) <= float(self.low_watermark):
            raise ValueError("high_watermark 必须 > low_watermark")
        if self.scale_cooldown_ms < 0:
            raise ValueError("scale_cooldown_ms 必须 >= 0")
        self.place_wait_ms = max(0, int(self.place_wait_ms))
        self.ready_timeout_ms = max(0, int(self.ready_timeout_ms))
        self.spawn_concurrency_max = max(0, int(self.spawn_concurrency_max))
        self.spawn_shard_mb = max(1, int(self.spawn_shard_mb))
        if self.declared_n is not None:
            self.declared_n = int(self.declared_n)
            if self.declared_n < 1:
                raise ValueError("declared_n 必须 >= 1")
        if self.mode == "fixed":
            # 声明 N 且未显式钉 target 时，fixed 分片数由 N 派生（随后保持定值、
            # 不进入自动扩缩）。显式 target_shards 视为人类/夹具已钉死，优先沿用。
            # 注意幂等：normalize 会把 target_shards 回填为派生的定值，二次
            # normalize（Pool.__init__ 会再调一次）必须仍识别为「由 N 派生」。
            if self.declared_n is not None and (self.target_shards is None or
                                                self.derived_from_n):
                per = max(1, int(self.target_sessions_per_shard))
                # +1 headroom: 闭环高翻台率下 terminal 槽释放存在短暂滞后，容量需覆盖在途会话
                pinned = max(int(self.min_shards), int(math.ceil(self.declared_n / per)) + 1)
                self.derived_from_n = True
            else:
                pinned = max(self.min_shards, min(self.max_shards, self._declared_target()))
                self.derived_from_n = False
            self.min_shards = pinned
            self.max_shards = pinned
            self.target_shards = pinned
        return self

    def _declared_target(self) -> int:
        if self.target_shards is not None:
            return int(self.target_shards)
        return int(self.max_shards)

    @property
    def effective_mode(self) -> str:
        if self.mode == "fixed":
            return "fixed"
        if self.mode == "manual" and self.min_shards == self.max_shards and \
                self._declared_target() == self.min_shards:
            return "fixed"
        return self.mode

    @property
    def signature(self) -> tuple:
        return (self.effective_mode, self.min_shards, self.max_shards, self._declared_target())

    def initial_n(self) -> int:
        """起始分片数。

        - `fixed`：`min == max == target`，不扩缩；
        - `manual`：按 min/max/target 夹取；
        - `adaptive`：**起始必须留至少 1 个 headroom**
          （`max(min_shards, min(target, max_shards - 1))`；`min_shards < max_shards` 时恒有 headroom≥1）。
        """
        if self.effective_mode == "fixed":
            return self.min_shards
        declared = self._declared_target()
        if self.effective_mode == "manual":
            return max(self.min_shards, min(self.max_shards, declared))
        if self.max_shards - self.min_shards <= 0:
            return self.min_shards
        return max(self.min_shards, min(declared, self.max_shards - 1))


@dataclass
class PoolStats:
    avail_mb: int | None = None
    total_rss_mb: float | None = None
    session_total: int = 0
    session_active: int = 0
    agent_count: int = 0
    event_rate_per_s: float = 0.0
    queue_depth: int = 0
    cpu_pct: float | None = None
    p95_latency_ms: float | None = None


@dataclass
class Decision:
    n_target: int
    reason: str
    cooldown_hit: bool = False
    fallback_fixed: bool = False
    changed: bool = False


@dataclass
class ShardHandle:
    shard_id: str
    pid: int
    port: int = 0
    proc: Any = None
    started_at_ms: int = 0
    draining: bool = False
    dead: bool = False
    sessions: dict[str, str] = field(default_factory=dict, repr=False)
    # W3：探活去抖状态（healthy/suspect/dead）。suspect = 有未恢复的待确认探活失败。
    suspect: bool = False
    probe_fail_count: int = 0
    probe_first_fail_mono: float | None = None
    # W4：最近被 adopt / bind 的时间戳（毫秒，供缩容保护；仅时间戳）。
    last_adopted_ms: int | None = None
    last_bound_ms: int | None = None

    @property
    def active_sessions(self) -> int:
        return sum(1 for state in self.sessions.values() if state != "terminal")

    @property
    def total_sessions(self) -> int:
        return len(self.sessions)

    def snapshot(self) -> dict:
        return {
            "shard_id": self.shard_id,
            "pid": int(self.pid),
            "port": int(self.port),
            "sessions_active": self.active_sessions,
            "rss_bytes": int(read_rss_bytes(self.pid)),
            "sessions_total": self.total_sessions,
            "draining": bool(self.draining),
            "dead": bool(self.dead),
            "started_at_ms": int(self.started_at_ms),
        }


# soak L-BM（2026-12-05）：`_scale_events` 保留窗口上限。旧实现只 append 从不裁剪，
# 长期扩缩容下无限增长。保留最近 N 条供观测；累计总数/方向数改用独立单调计数器，
# 不因窗口裁剪而失真（健康检查 counters 语义保持「累计总数」）。
_SCALE_EVENTS_MAX = 512


class Pool:
    def __init__(self, config: PoolConfig | None = None, *, manage_processes: bool = True,
                 shard_ids: Iterable[str] | None = None, gateway_url: str | None = None,
                 write_token: str | None = None, spawn_timeout_s: float = 25.0,
                 worker_env: dict | None = None, clock=None, pid: int | None = None,
                 avail_probe=None, rss_probe=None, mono_clock=None) -> None:
        self.config = (config or PoolConfig()).normalize()
        self._clock = clock or (lambda: int(time.time() * 1000))
        self._mono_clock = mono_clock or time.monotonic
        self._pid = int(pid if pid is not None else os.getpid())
        self._avail_probe = avail_probe or read_avail_mb
        self._rss_probe = rss_probe or read_rss_bytes
        self.manage_processes = bool(manage_processes)
        self.gateway_url = gateway_url
        self.write_token = write_token
        self.spawn_timeout_s = float(spawn_timeout_s)
        self.worker_env = dict(worker_env or {})
        self._lock = threading.RLock()
        self._shards: dict[str, ShardHandle] = {}
        self._spawn_timings_ms: list[float] = []
        self._next_index = 1
        self._n_target = self.config.initial_n()
        self._last_scale_ms = 0
        self._last_direction = 0
        self._thrash_total = 0
        self._scale_events: list[dict] = []
        # soak L-BM：累计单调计数器（不随保留窗口裁剪变化）。
        self._scale_events_seen = 0
        self._directional_events_seen = 0
        self.migrations_total = 0
        # W3：累计 mark_dead 观测计数（显式 mark_dead + debounced dead + 进程死亡观测）。
        self.mark_dead_total = 0
        # G7：healthz 无锁健康快照缓存（仅 snapshot_nonblocking 持锁刷新时更新）。
        self._snapshot_cache: dict | None = None
        # G18：router meta 外部引用探针（回调 shard_id -> 引用计数/布尔）；不改变池内语义。
        self._shard_reference_probe = None
        # Job Object（Windows）：持句柄，核死亡即杀全部 shard（根因修复）。
        # 非 Windows / ctypes 失败 -> None（spawn 照常，仅缺 OS 级兜底）。
        self._job = None
        self.job_assign_failures = 0

        if shard_ids:
            for shard_id in shard_ids:
                self._shards[shard_id] = ShardHandle(
                    shard_id=shard_id, pid=self._pid, port=0,
                    started_at_ms=self._clock(),
                )
            self._n_target = len(self._shards)
            self._record_scale(0, len(self._shards), "adopt", False, 0)
            self._ensure_job()
        elif self.manage_processes:
            self._ensure_ready()
            self._ensure_job()
            # 并发 spawn：锁内只分配 ID / 登记，Popen+等就绪放锁外并发执行；
            # 全部拉起后统一 wait-ready。任一 shard 失败 → shutdown 清理已起进程。
            try:
                self._spawn_shards_concurrent(self._n_target)
                # 启动 wait-ready：**全部**分片 HTTP 可服务后才返回；超时明确失败，
                # 不静默开窗（避免 router 早于 shard 可服务而把启动竞态记成 SHARD_DOWN）。
                self.wait_ready(self.config.ready_timeout_ms)
            except Exception:
                self.shutdown()
                raise
        else:
            self._ensure_shards(self._n_target, first=True)

    # ------------------------------------------------------------- properties
    @property
    def shards(self) -> list[ShardHandle]:
        with self._lock:
            return [self._shards[key] for key in sorted(self._shards, key=self._sort_key)]

    @staticmethod
    def _sort_key(shard_id: str):
        try:
            return (0, int(shard_id.rsplit("-", 1)[1]))
        except Exception:
            return (1, shard_id)

    def _ensure_ready(self) -> None:
        if not self.gateway_url or not self.write_token:
            raise ExecutionError("EUREKA_NOT_READY",
                                 "进程池需要网关地址与写 token（EUREKA_GATEWAY_WRITE_URL / "
                                 "EUREKA_PROKARYON_WRITE_TOKEN）")

    def _ensure_job(self) -> None:
        """惰性创建（每个 Pool 一次）kill-on-close job；非 Windows / 失败 -> None。"""
        if not self.manage_processes or self._job is not None:
            return
        try:
            self._job = create_kill_on_close_job()
        except Exception:  # noqa: BLE001 - job 失败不得阻断池创建
            self._job = None

    def _bind_proc_to_job(self, proc) -> None:
        """把刚 spawn 的 shard 纳入 job；失败仅计数降级，不破坏 spawn。"""
        job = self._job
        if job is None:
            return
        try:
            ok = assign_process(job, proc.pid)
        except Exception:  # noqa: BLE001
            ok = False
        if not ok:
            with self._lock:
                self.job_assign_failures += 1

    # ------------------------------------------------------------ subprocess
    def _worker_cmd(self, shard_id: str) -> list[str]:
        """分片启动命令。

        入口用模块全名 ``模块i_EurekaProkaryon.aep.shard_worker``：打包态 embeddable
        Python 的 ``._pth`` 隔离模式不把 cwd 加入 ``sys.path``（PYTHONPATH 也被忽略），
        仅 ``..\\modules`` 使 ``模块i_EurekaProkaryon`` 可解析；裸 ``aep.shard_worker``
        只在 dev/源码 cwd 自动进入 ``sys.path`` 时成立。``cwd=_MODULE_DIR`` 与 env 保持原语义。
        """
        return [sys.executable, "-m", "模块i_EurekaProkaryon.aep.shard_worker",
                "--shard-id", shard_id, "--host", "127.0.0.1", "--port", "0"]

    def _worker_environment(self) -> dict:
        env = dict(os.environ)
        env.update({
            "EUREKA_GATEWAY_WRITE_URL": str(self.gateway_url or ""),
            "EUREKA_PROKARYON_WRITE_TOKEN": str(self.write_token or ""),
            "EUREKA_AEP_CONTROL": "0",
            "EUREKA_SHARD_CONTROL": "1",
            "PYTHONIOENCODING": "utf-8",
        })
        env.update(self.worker_env)
        return env

    def spawn_shard(self, shard_id: str | None = None) -> ShardHandle:
        # 锁内只做 ID 分配与去重判定；Popen+等就绪放锁外，完成后再回锁登记。
        with self._lock:
            target = shard_id or self._next_shard_id_locked()
            if target in self._shards:
                return self._shards[target]
            if not self.manage_processes:
                handle = ShardHandle(shard_id=target, pid=self._pid,
                                     started_at_ms=self._clock())
                self._shards[target] = handle
                return handle
        handle = self._spawn_shard_proc(target)
        with self._lock:
            existing = self._shards.get(target)
            if existing is not None:
                # 竞态：期间已被别处登记，丢弃本次并保留既有。
                self._kill_proc(handle.proc)
                return existing
            self._shards[target] = handle
        self._start_stderr_drain(handle)
        return handle

    def _spawn_shard_proc(self, shard_id: str) -> ShardHandle:
        """锁外拉起单个分片并等其可服务；失败时清理该进程并抛出。"""
        self._ensure_ready()
        self._ensure_job()
        proc = subprocess.Popen(
            self._worker_cmd(shard_id),
            cwd=_MODULE_DIR,
            env=self._worker_environment(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=_NO_WINDOW,
        )
        # 立即纳入 job（早于等就绪）：核在等就绪期间死亡也能兜底杀 shard。
        # assign 失败只计数降级，不破坏 spawn（shard 仍可用）。
        self._bind_proc_to_job(proc)
        try:
            ready = self._await_ready(proc, shard_id)
        except Exception:
            self._kill_proc(proc)
            raise
        handle = ShardHandle(shard_id=shard_id, pid=int(ready["pid"]),
                             port=int(ready["port"]), proc=proc,
                             started_at_ms=self._clock())
        if handle.pid != proc.pid:
            self._kill_proc(proc)
            raise ExecutionError("EUREKA_SHARD_DOWN",
                                 f"分片上报 pid 与子进程不符: {handle.pid} != {proc.pid}")
        return handle

    def _spawn_concurrency(self, count: int) -> int:
        """把可用内存折算成安全并发度（0/None 不阻断，按上限放行）。"""
        total = max(1, int(count))
        cap = int(getattr(self.config, "spawn_concurrency_max", 0) or 0)
        if cap > 0:
            total = min(total, cap)
        avail = self._avail_probe()
        if avail is not None:
            floor = int(self.config.avail_floor_mb)
            if int(avail) <= floor:
                # 低于工程资源门 → 退化为串行，不并发放大峰值，也不硬失败。
                return 1
            per = max(1, int(getattr(self.config, "spawn_shard_mb", 96) or 96))
            total = min(total, max(1, int((int(avail) - floor) // per)))
        return max(1, total)

    def _spawn_shards_concurrent(self, count: int) -> list[ShardHandle]:
        """并发拉起 ``count`` 个分片，全部成功才登记；任一失败清理全部已起进程。

        先锁内批量分配 ID（避免并发分配撞号），再以线程池并发执行
        ``Popen + _await_ready``（含 ``_await_serviceable``），最后回锁按分配顺序登记。
        """
        if count <= 0:
            return []
        with self._lock:
            targets = [self._next_shard_id_locked() for _ in range(count)]
        workers = self._spawn_concurrency(count)

        def _run(target: str) -> tuple[str, ShardHandle | None, float, BaseException | None]:
            start = time.monotonic()
            try:
                handle = self._spawn_shard_proc(target)
                return target, handle, (time.monotonic() - start) * 1000.0, None
            except BaseException as exc:  # noqa: BLE001 - 交回主线程统一处置
                return target, None, (time.monotonic() - start) * 1000.0, exc

        outcomes = []
        with ThreadPoolExecutor(max_workers=workers,
                                thread_name_prefix="pool-spawn") as executor:
            futures = [executor.submit(_run, target) for target in targets]
            for target, future in zip(targets, futures):
                shard_id, handle, elapsed_ms, exc = future.result()
                outcomes.append((shard_id, handle, elapsed_ms, exc))

        errors = [(sid, exc) for (sid, handle, _ms, exc) in outcomes if exc is not None]
        if errors:
            for (_sid, handle, _ms, _exc) in outcomes:
                if handle is not None and handle.proc is not None:
                    self._kill_proc(handle.proc)
            raise errors[0][1]

        handles: list[ShardHandle] = []
        timings: list[float] = []
        with self._lock:
            for (sid, handle, elapsed_ms, _exc) in outcomes:
                if handle is None:
                    continue
                existing = self._shards.get(sid)
                if existing is not None:
                    self._kill_proc(handle.proc)
                    continue
                self._shards[sid] = handle
                handles.append(handle)
                timings.append(elapsed_ms)
            self._spawn_timings_ms.extend(timings)
        for handle in handles:
            # F701-a：持续排空 stderr，避免 PIPE 填满阻塞 shard。
            self._start_stderr_drain(handle)
        return handles

    @property
    def spawn_timings_ms(self) -> list[float]:
        """每个分片 spawn→可服务的真实耗时（毫秒），按登记顺序。"""
        with self._lock:
            return list(self._spawn_timings_ms)


    def _start_stderr_drain(self, handle: "ShardHandle") -> None:
        proc = getattr(handle, "proc", None)
        stream = None if proc is None else proc.stderr
        if stream is None:
            return
        shard_id = handle.shard_id

        def _drain() -> None:
            try:
                for _line in stream:  # 阻塞读直到 EOF（进程退出/流关闭）
                    pass
            except Exception:  # noqa: BLE001 —— 排水失败不影响主路径
                pass

        threading.Thread(target=_drain, name=f"stderr-drain-{shard_id}", daemon=True).start()

    def _next_shard_id_locked(self) -> str:
        while True:
            candidate = f"shard-{self._next_index}"
            self._next_index += 1
            if candidate not in self._shards:
                return candidate

    def _await_ready(self, proc: subprocess.Popen, shard_id: str) -> dict:
        results: "queue.Queue[Any]" = queue.Queue(maxsize=1)

        def _reader() -> None:
            line = proc.stdout.readline() if proc.stdout is not None else ""
            results.put(line)

        thread = threading.Thread(target=_reader, name=f"ready-{shard_id}", daemon=True)
        thread.start()
        deadline = time.monotonic() + self.spawn_timeout_s
        line = None
        while time.monotonic() < deadline:
            try:
                line = results.get(timeout=0.1)
                break
            except queue.Empty:
                if proc.poll() is not None:
                    break
        if line is None:
            stderr = ""
            try:
                stderr = proc.stderr.read() if proc.stderr is not None else ""
            except Exception:  # noqa: BLE001
                stderr = ""
            raise ExecutionError("EUREKA_SHARD_DOWN",
                                 f"分片 {shard_id} 启动未在 {self.spawn_timeout_s}s 内就绪",
                                 details={"stderr_tail": stderr[-800:]})
        payload = _parse_ready(line)
        if payload is None or payload.get("event") != "ready" or payload.get("shard_id") != shard_id:
            raise ExecutionError("EUREKA_SHARD_DOWN", f"分片 {shard_id} 就绪协议非法",
                                 details={"line": line.strip()[:200]})
        # ready 行只证明进程/端口已起；再等 HTTP /healthz 通过，才是**可服务**。
        self._await_serviceable(proc, shard_id, int(payload.get("port") or 0))
        return payload

    def _await_serviceable(self, proc: subprocess.Popen, shard_id: str, port: int) -> None:
        deadline = time.monotonic() + self.spawn_timeout_s
        while True:
            if proc.poll() is not None:
                try:
                    stderr = proc.stderr.read() if proc.stderr is not None else ""
                except Exception:  # noqa: BLE001
                    stderr = ""
                raise ExecutionError("EUREKA_SHARD_DOWN",
                                     f"分片 {shard_id} 在可服务前退出",
                                     details={"stderr_tail": stderr[-800:]})
            if port > 0 and self._probe_healthz(port, timeout_s=1.0):
                return
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise ExecutionError(
                    "EUREKA_SHARD_DOWN",
                    f"分片 {shard_id} 在 {self.spawn_timeout_s}s 内未通过 /healthz")
            time.sleep(min(0.05, max(0.0, remaining)))

    def _probe_healthz(self, port: int, timeout_s: float = 1.0) -> bool:
        """GET /healthz 2xx = 分片可服务；任何连接/HTTP 失败 = 不可服务。"""
        import http.client
        if not port:
            return False
        conn = None
        try:
            conn = http.client.HTTPConnection("127.0.0.1", int(port),
                                             timeout=max(0.05, float(timeout_s)))
            conn.request("GET", "/healthz", headers={"Connection": "close"})
            response = conn.getresponse()
            response.read()
            return 200 <= int(response.status) < 300
        except Exception:  # noqa: BLE001 - 探测失败 = 未就绪
            return False
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:  # noqa: BLE001
                    pass

    def _serviceable_now(self, handle: "ShardHandle | None", timeout_s: float) -> bool:
        """不计 dead 标记的可服务判定（进程活[受管] + /healthz 通过）。

        - 受管池：``proc`` 缺失或已退出 ⇒ 不可服务（真死，**绝不复活**）；
        - 探测必须走 ``/healthz``（不得只凭本地标记）；
        - 纯逻辑分片（无端口）⇒ 不可服务（无法探活，不臆测）。
        """
        if handle is None:
            return False
        proc = handle.proc
        if self.manage_processes and (proc is None or proc.poll() is not None):
            return False
        port = int(handle.port)
        if port <= 0:
            return False
        return self._probe_healthz(port, timeout_s=timeout_s)

    def _managed_proc_exited(self, handle: "ShardHandle | None") -> bool:
        """受管进程是否确死（仅 manage_processes 池；逻辑分片 proc=None 不作死亡）。"""
        if not self.manage_processes or handle is None:
            return False
        proc = handle.proc
        if proc is None:
            return True
        try:
            return proc.poll() is not None
        except Exception:  # noqa: BLE001 - poll 异常按已退出处理（fail-closed）
            return True

    def _health_state_locked(self, handle: "ShardHandle | None") -> str:
        if handle is None:
            return "dead"
        if handle.dead:
            return "dead"
        if self._managed_proc_exited(handle):
            return "dead"
        if handle.suspect:
            return "suspect"
        return "healthy"

    def health_state(self, shard_id: str) -> str:
        """分片健康三态（纯读内存 + 进程 poll，不触网络）。

        - ``dead``：handle 缺失 / handle.dead / 受管进程已退出；
        - ``suspect``：有未恢复的待确认探活失败；
        - ``healthy``：其余。
        """
        with self._lock:
            return self._health_state_locked(self._shards.get(shard_id))

    def health_snapshot(self) -> dict:
        """健康三态分类快照：``{"healthy": [...], "suspect": [...], "dead": [...]}``。"""
        out: dict[str, list[str]] = {"healthy": [], "suspect": [], "dead": []}
        with self._lock:
            for shard_id in sorted(self._shards, key=self._sort_key):
                out[self._health_state_locked(self._shards[shard_id])].append(shard_id)
        return out

    def health_snapshot_nonblocking(self) -> dict:
        """G7：不等待 pool 锁的健康三态快照（锁不可得时回退缓存/空分类）。"""
        acquired = False
        try:
            acquired = self._lock.acquire(blocking=False)
        except Exception:  # noqa: BLE001
            acquired = False
        if acquired:
            try:
                out: dict[str, list[str]] = {"healthy": [], "suspect": [], "dead": []}
                for shard_id in sorted(self._shards, key=self._sort_key):
                    out[self._health_state_locked(self._shards[shard_id])].append(shard_id)
                return out
            finally:
                try:
                    self._lock.release()
                except Exception:  # noqa: BLE001
                    pass
        out = {"healthy": [], "suspect": [], "dead": []}
        cache = getattr(self, "_snapshot_cache", None)
        if isinstance(cache, dict) and isinstance(cache.get("shards"), list):
            for item in cache.get("shards"):
                if not isinstance(item, dict):
                    continue
                sid = item.get("shard_id")
                health = item.get("health")
                if isinstance(sid, str) and health in out:
                    out[health].append(sid)
        return out

    @staticmethod
    def _probe_thresholds() -> tuple[int, float]:
        """探活判死阈值（默认连续 3 次失败且跨 >=6.0s；env 可覆写）。"""
        count = max(1, _as_int(os.environ.get("EUREKA_POOL_PROBE_FAIL_THRESHOLD"),
                               _as_int(os.environ.get("EUREKA_POOL_PROBE_FAIL_N"), 3)))
        span = max(0.0, _as_float(os.environ.get("EUREKA_POOL_PROBE_FAIL_SPAN_S"), 6.0))
        return count, span

    def probe_shard(self, shard_id: str, *, timeout_s: float = 2.0) -> str:
        """主动探活（进程 poll + /healthz）并返回 ``healthy`` / ``suspect`` / ``dead``。

        探活超时预算 clamp 到 >=2.0s。去抖判死：受管进程确死立即 dead；
        探活失败只在「连续失败 >=3 且距首败 >=6.0s」才置 dead，单次/两次失败仅 suspect。
        探活成功清失败计数/首败/suspect 并清 ``handle.dead``（去粘性复活）。
        """
        timeout_s = max(2.0, float(timeout_s))
        with self._lock:
            handle = self._shards.get(shard_id)
        if handle is None:
            return "dead"
        if self.manage_processes:
            proc = handle.proc
            exited = proc is None
            if not exited:
                try:
                    exited = proc.poll() is not None
                except Exception:  # noqa: BLE001
                    exited = True
            if exited:
                with self._lock:
                    cur = self._shards.get(shard_id)
                    if cur is handle:
                        was_dead = cur.dead
                        cur.dead = True
                        cur.suspect = False
                        cur.probe_fail_count = 0
                        cur.probe_first_fail_mono = None
                        if not was_dead:
                            self.mark_dead_total += 1
                return "dead"
        port = int(handle.port)
        if port <= 0:
            if self.manage_processes:
                with self._lock:
                    cur = self._shards.get(shard_id)
                    if cur is handle:
                        cur.suspect = True
                return "suspect"
            # 无受管进程（逻辑分片无端口）：无法探活，保持旧 serviceable=False 语义。
            return "dead"
        ok = self._probe_healthz(port, timeout_s=timeout_s)
        now_mono = float(self._mono_clock())
        with self._lock:
            cur = self._shards.get(shard_id)
            if cur is not handle:
                return self._health_state_locked(cur)
            if ok:
                cur.dead = False
                cur.suspect = False
                cur.probe_fail_count = 0
                cur.probe_first_fail_mono = None
                return "healthy"
            cur.probe_fail_count += 1
            if cur.probe_first_fail_mono is None:
                cur.probe_first_fail_mono = now_mono
            threshold, span = self._probe_thresholds()
            elapsed = now_mono - float(cur.probe_first_fail_mono)
            if cur.probe_fail_count >= threshold and elapsed >= span:
                was_dead = cur.dead
                cur.dead = True
                cur.suspect = False
                if not was_dead:
                    self.mark_dead_total += 1
                return "dead"
            cur.suspect = True
            return "suspect"

    def shard_serviceable(self, shard_id: str, timeout_s: float = 1.0) -> bool:
        """本进程记录的 shard 是否可服务（仅健康为 True）。

        与 :meth:`probe_shard` 同源（timeout 预算 clamp 到 >=2.0s），保持去粘性：
        探活成功会清 dead；真死/失败探活返回 False。
        """
        timeout_s = max(2.0, float(timeout_s))
        return self.probe_shard(shard_id, timeout_s=timeout_s) == "healthy"

    def reprobe(self, shard_id: str, *, timeout_s: float = 1.0) -> bool:
        """显式重探/复活一个曾被判死的 shard（幂等）。

        同源 :meth:`shard_serviceable`，供 ``router._recover`` 二次探活调用。
        """
        return self.shard_serviceable(shard_id, timeout_s=timeout_s)

    def wait_ready(self, timeout_ms: int | None = None, *, poll_s: float = 0.05) -> list[str]:
        """等待全部分片可服务（有界）。超时 → EUREKA_POOL_NOT_READY。

        纯逻辑池（无真实端口）无需等待；有端口的逻辑池（测试上的进程内 shard）同样按
        HTTP /healthz 判定。
        """
        handles = list(self.shards)
        if not handles:
            return []
        if all(handle.proc is None and int(handle.port) <= 0 for handle in handles):
            return [handle.shard_id for handle in handles]
        budget_ms = self.config.ready_timeout_ms if timeout_ms is None else int(timeout_ms)
        deadline = time.monotonic() + max(0, budget_ms) / 1000.0
        while True:
            pending: list[str] = []
            for handle in list(self.shards):
                if handle.dead:
                    pending.append(handle.shard_id)
                    continue
                if handle.proc is not None and handle.proc.poll() is not None:
                    handle.dead = True
                    pending.append(handle.shard_id)
                    continue
                if not self._probe_healthz(int(handle.port), timeout_s=1.0):
                    pending.append(handle.shard_id)
            if not pending:
                return [handle.shard_id for handle in handles]
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise ExecutionError(
                    "EUREKA_POOL_NOT_READY",
                    f"分片池未在 {budget_ms / 1000.0:.1f}s 内全部可服务: {sorted(pending)}",
                    details={"pending": sorted(pending), "timeout_ms": int(budget_ms)})
            time.sleep(min(max(0.01, poll_s), remaining))

    def _kill_proc(self, proc: subprocess.Popen) -> None:
        try:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)
        except Exception:  # noqa: BLE001
            pass
        finally:
            for stream in (proc.stdout, proc.stderr):
                try:
                    if stream is not None:
                        stream.close()
                except Exception:  # noqa: BLE001
                    pass

    def stop_shard(self, shard_id: str, *, timeout: float = 5.0) -> bool:
        with self._lock:
            handle = self._shards.get(shard_id)
            if handle is None or handle.proc is None:
                return False
            proc = handle.proc
        try:
            if proc.poll() is None:
                proc.terminate()
        except Exception:  # noqa: BLE001
            pass
        try:
            proc.wait(timeout=timeout)
        except Exception:  # noqa: BLE001
            self._kill_proc(proc)
        with self._lock:
            handle.dead = True
            handle.suspect = False
            handle.proc = None
            if handle.active_sessions == 0:
                self._shards.pop(shard_id, None)
        self._close_streams(proc)
        return True

    def kill_shard(self, shard_id: str) -> bool:
        """测试/M4 注入：只精确 kill 本实例记录的 PID（不按名、不按端口）。"""
        with self._lock:
            handle = self._shards.get(shard_id)
            if handle is None or handle.proc is None:
                return False
            proc = handle.proc
        self._kill_proc(proc)
        with self._lock:
            handle.dead = True
            handle.suspect = False
            handle.proc = None
        return True

    @staticmethod
    def _close_streams(proc: subprocess.Popen) -> None:
        for stream in (proc.stdout, proc.stderr):
            try:
                if stream is not None:
                    stream.close()
            except Exception:  # noqa: BLE001
                pass

    def refresh(self) -> list[str]:
        """刷新子进程存活状态；返回本轮新检测到死亡的分片 id。

        进程 poll 发现死亡时置 ``dead=True`` 并清 ``suspect``；不触碰探活去抖计数。
        """
        newly_dead: list[str] = []
        with self._lock:
            handles = list(self._shards.values())
        for handle in handles:
            if handle.dead or handle.proc is None:
                continue
            try:
                exited = handle.proc.poll() is not None
            except Exception:  # noqa: BLE001
                exited = True
            if exited:
                with self._lock:
                    if not handle.dead:
                        handle.dead = True
                        handle.suspect = False
                        self.mark_dead_total += 1
                        newly_dead.append(handle.shard_id)
        return newly_dead

    def mark_dead(self, shard_id: str) -> None:
        """标记分片不可服务（显式强置 dead；**去粘性**：探活成功可复活）。

        置 ``handle.dead=True``、清 ``suspect``；``mark_dead_total`` 仅在**状态转换**
        （未知分片或此前非 dead）时递增（G8，避免重复调用双计）。
        """
        with self._lock:
            handle = self._shards.get(shard_id)
            if handle is None:
                self.mark_dead_total += 1
                return
            if not handle.dead:
                self.mark_dead_total += 1
            handle.dead = True
            handle.suspect = False
            handle.probe_fail_count = 0
            handle.probe_first_fail_mono = None

    def set_shard_reference_probe(self, probe) -> None:
        """G18：登记外部（router meta）引用探针：``probe(shard_id) -> bool/int``。"""
        with self._lock:
            self._shard_reference_probe = probe if callable(probe) else None

    def shard_reference_count(self, shard_id: str) -> int:
        """G18：外部（router meta）对该分片的引用计数（无探针/异常 → 0，fail-open不误挡）。"""
        probe = getattr(self, "_shard_reference_probe", None)
        if not callable(probe):
            return 0
        try:
            value = probe(shard_id)
        except Exception:  # noqa: BLE001
            return 0
        if isinstance(value, bool):
            return 1 if value else 0
        return int(value) if isinstance(value, int) and value > 0 else 0

    def mark_adopted(self, shard_id: str) -> None:
        """记录 shard 最近被 adopt/bind 到新会话的时间戳（供 shrink 保护）。"""
        with self._lock:
            handle = self._shards.get(shard_id)
            if handle is not None:
                handle.last_adopted_ms = int(self._clock())

    def is_recently_adopted(self, shard_id: str, *, window_ms: int | None = None) -> bool:
        """shard 是否在 adopt 保护窗口内（默认 env ``EUREKA_POOL_ADOPT_PROTECT_MS``=30000）。"""
        if window_ms is None:
            window_ms = _as_int(os.environ.get("EUREKA_POOL_ADOPT_PROTECT_MS"), 30000)
        window_ms = int(window_ms)
        with self._lock:
            handle = self._shards.get(shard_id)
            ts = None if handle is None else handle.last_adopted_ms
            if ts is None or window_ms <= 0:
                return False
            now = int(self._clock())
            return (now - int(ts)) <= window_ms

    def alive_shards(self) -> list[str]:
        with self._lock:
            return sorted([sid for sid, item in self._shards.items() if not item.dead],
                          key=self._sort_key)

    def dead_shards(self) -> list[str]:
        with self._lock:
            return sorted([sid for sid, item in self._shards.items() if item.dead],
                          key=self._sort_key)

    # ---------------------------------------------------------------- shards
    def set_local_port(self, shard_id: str, port: int) -> None:
        with self._lock:
            handle = self._shards.get(shard_id)
            if handle is not None:
                handle.port = int(port)

    def _new_shard(self, shard_id: str | None = None) -> ShardHandle:
        shard_id = shard_id or self._next_shard_id_locked()
        handle = ShardHandle(shard_id=shard_id, pid=self._pid,
                             started_at_ms=self._clock())
        self._shards[shard_id] = handle
        return handle

    def _ensure_shards(self, count: int, *, first: bool = False) -> None:
        while len(self._shards) < count:
            self._new_shard()
        if first and not self._scale_events and self._shards:
            self._record_scale(0, len(self._shards), "init", False, 0)

    def eligible_shards(self, exclude: Iterable[str] = ()) -> list[str]:
        self.refresh()
        excluded = set(exclude)
        with self._lock:
            ids = [sid for sid, item in self._shards.items()
                   if not item.draining and not item.dead and sid not in excluded]
        return sorted(ids, key=self._sort_key)

    def place(self, session_id: str, wait_ms: int | None = None) -> str:
        """session-affine 放置；容量 = 每分片 ``target_sessions_per_shard``。

        无空闲槽 / 无可用分片时按 ``EUREKA_PLACE_WAIT_MS``（默认 5000ms）指数退避
        等待；超时才 409 ``EUREKA_SHARD_DOWN``（fail-closed 保留，不放宽为永真）。
        """
        import hashlib

        budget_ms = self.config.place_wait_ms if wait_ms is None else int(wait_ms)
        deadline = time.monotonic() + max(0, budget_ms) / 1000.0
        backoff = 0.01
        capacity = max(1, int(self.config.target_sessions_per_shard))
        while True:
            self.refresh()
            with self._lock:
                eligible = [item for item in self._shards.values()
                            if not item.draining and not item.dead]
                free = sorted([item.shard_id for item in eligible
                               if item.active_sessions < capacity], key=self._sort_key)
                live = sorted([item.shard_id for item in eligible], key=self._sort_key)
            if free:
                digest = hashlib.blake2b(session_id.encode("utf-8"), digest_size=8).hexdigest()
                return free[int(digest, 16) % len(free)]
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                reason = "无可用执行分片（fail-closed）" if not live else \
                    f"无空闲执行槽（每分片上限 {capacity}，fail-closed）"
                raise ExecutionError("EUREKA_SHARD_DOWN", reason,
                                     details={"wait_ms": int(budget_ms),
                                              "eligible": live,
                                              "capacity_per_shard": capacity})
            time.sleep(min(backoff, remaining))
            backoff = min(0.2, backoff * 2)

    def shard_of(self, session_id: str) -> str | None:
        with self._lock:
            for handle in self._shards.values():
                if session_id in handle.sessions:
                    return handle.shard_id
        return None

    def shard_port(self, shard_id: str) -> int:
        with self._lock:
            handle = self._shards.get(shard_id)
            return 0 if handle is None else int(handle.port)

    def shard_pid(self, shard_id: str) -> int | None:
        with self._lock:
            handle = self._shards.get(shard_id)
            return None if handle is None else int(handle.pid)

    def bind_session(self, session_id: str, shard_id: str, state: str = "idle") -> None:
        with self._lock:
            handle = self._shards.get(shard_id)
            if handle is None:
                raise ExecutionError("EUREKA_SHARD_DOWN", f"分片不存在: {shard_id}")
            for other in self._shards.values():
                other.sessions.pop(session_id, None)
            handle.sessions[session_id] = state
            handle.last_bound_ms = int(self._clock())

    def mark_state(self, session_id: str, state: str) -> None:
        with self._lock:
            for handle in self._shards.values():
                if session_id in handle.sessions:
                    handle.sessions[session_id] = state
                    return

    def migrate_session(self, session_id: str, shard_id: str) -> None:
        with self._lock:
            target = self._shards.get(shard_id)
            if target is None:
                raise ExecutionError("EUREKA_SHARD_DOWN", f"目标分片不存在: {shard_id}")
            state = "idle"
            for handle in self._shards.values():
                if session_id in handle.sessions:
                    state = handle.sessions.pop(session_id)
                    break
            target.sessions[session_id] = state

    def all_sessions(self) -> set[str]:
        with self._lock:
            out: set[str] = set()
            for handle in self._shards.values():
                out.update(handle.sessions)
            return out

    def sessions_on(self, shard_id: str) -> list[str]:
        with self._lock:
            handle = self._shards.get(shard_id)
            return [] if handle is None else sorted(handle.sessions)

    def active_sessions(self, shard_id: str) -> int:
        with self._lock:
            handle = self._shards.get(shard_id)
            return 0 if handle is None else handle.active_sessions

    def drain_shard(self, shard_id: str) -> list[str]:
        with self._lock:
            handle = self._shards.get(shard_id)
            if handle is None:
                raise ExecutionError("EUREKA_SHARD_DOWN", f"分片不存在: {shard_id}")
            handle.draining = True
            return sorted(handle.sessions)

    def remove_shard(self, shard_id: str, *, force: bool = False) -> bool:
        """移除分片；非 force 时任何会话（含 terminal）残留/活跃均拒绝。"""
        with self._lock:
            handle = self._shards.get(shard_id)
            if handle is None:
                return False
            if not force and (handle.total_sessions > 0 or handle.active_sessions > 0):
                return False
            if handle.proc is not None:
                stopped = self.stop_shard(shard_id)
                if force:
                    with self._lock:
                        self._shards.pop(shard_id, None)
                return stopped
            del self._shards[shard_id]
            return True

    def record_migration(self) -> None:
        with self._lock:
            self.migrations_total += 1

    def is_draining(self, shard_id: str) -> bool:
        with self._lock:
            handle = self._shards.get(shard_id)
            return bool(handle is not None and handle.draining)

    def session_state(self, session_id: str) -> str | None:
        with self._lock:
            for handle in self._shards.values():
                if session_id in handle.sessions:
                    return handle.sessions[session_id]
        return None

    def total_active_sessions(self) -> int:
        with self._lock:
            return sum(item.active_sessions for item in self._shards.values()
                       if not item.dead)

    def total_sessions(self) -> int:
        with self._lock:
            return sum(item.total_sessions for item in self._shards.values()
                       if not item.dead)

    def apply_config(self, config: PoolConfig) -> PoolConfig:
        """原子替换池配置（只改配置，不动分片）；返回旧配置供回滚。"""
        new = config.normalize()
        with self._lock:
            old = self.config
            self.config = new
            return old

    def commit_scale(self, previous: int, current: int, reason: str,
                     migration_count: int = 0) -> None:
        """记录一次已完成的扩缩动作（供 autoscaler 的安全缩容路径复用事件口径）。"""
        with self._lock:
            self._n_target = int(current)
            self._record_scale(int(previous), int(current), str(reason), False,
                               int(migration_count))

    # ---------------------------------------------------------------- policy
    def _snapshot_locked(self) -> dict:
        """调用方须持有 ``self._lock``；只构建 pool 快照块（健康面只读内存）。

        #ABBA 修复：此处绝不调用 autoscaler（锁序统一为 autoscaler._lock -> pool._lock，
        禁止持 pool._lock 再取 autoscaler._lock）；autoscaler 字段由调用方在释放
        pool._lock 之后经 ``_merge_autoscaler_status`` 补齐。
        """
        shards = []
        for key in sorted(self._shards, key=self._sort_key):
            handle = self._shards[key]
            item = handle.snapshot()
            item["health"] = self._health_state_locked(handle)
            shards.append(item)
        n_current = len([item for item in self._shards.values() if not item.dead])
        block = {
            "mode": self.config.effective_mode,
            "n_current": int(n_current),
            "n_target": int(self._n_target),
            "min_shards": int(self.config.min_shards),
            "max_shards": int(self.config.max_shards),
            "initial_n": int(self.config.initial_n()),
            "headroom": int(self.config.max_shards - self.config.initial_n()),
            "cooldown_ms": int(self.config.scale_cooldown_ms),
            "high_watermark": float(self.config.high_watermark),
            "low_watermark": float(self.config.low_watermark),
            "thrash_total": int(self._thrash_total),
            "target_sessions_per_shard": int(self.config.target_sessions_per_shard),
            "declared_n": None if self.config.declared_n is None else int(self.config.declared_n),
            "derived_from_n": bool(self.config.derived_from_n),
            "capacity": int(n_current * max(1, self.config.target_sessions_per_shard)),
            "place_wait_ms": int(self.config.place_wait_ms),
            "ready_timeout_ms": int(self.config.ready_timeout_ms),
            "shards": shards,
        }
        return block

    @staticmethod
    def _autoscaler_degraded_fields(block: dict, reason: str) -> dict:
        """诚实降级字段：类型/形状与正常路径一致（int/dict），不伪造 live 状态。"""
        n_target = block.get("n_target")
        if not isinstance(n_target, int) or isinstance(n_target, bool):
            n_target = 0
        n_current = block.get("n_current")
        if not isinstance(n_current, int) or isinstance(n_current, bool):
            n_current = n_target
        return {
            "desired": int(n_target),
            "current": int(n_current),
            "last_action": {
                "action": "none", "reason": str(reason), "ts_ms": 0,
                "from_n": int(n_target), "to_n": int(n_target),
                "migration_count": 0,
            },
            "cooldown_remaining_ms": 0,
        }

    @staticmethod
    def _normalize_last_action(value: Any, defaults_action: dict) -> tuple[dict, bool]:
        """补全 last_action 六子键并保持类型；缺键/非法类型视为不完整。"""
        out = dict(defaults_action)
        if not isinstance(value, dict):
            return out, False
        complete = True
        for key in ("action", "reason"):
            val = value.get(key)
            if isinstance(val, str):
                out[key] = val
            else:
                out[key] = defaults_action[key]
                complete = False
        for key in ("ts_ms", "from_n", "to_n", "migration_count"):
            val = value.get(key)
            if isinstance(val, int) and not isinstance(val, bool):
                out[key] = val
            else:
                out[key] = defaults_action[key]
                complete = False
        for key, val in value.items():
            if key not in out:
                out[key] = val
        return out, complete

    @classmethod
    def _complete_autoscaler_fields(cls, block: dict, status: Any, *,
                                    missing_reason: str) -> dict:
        """保证四字段恒完整且类型与正常路径一致；缺键/异常走诚实降级并标 stale。"""
        defaults = cls._autoscaler_degraded_fields(block, missing_reason)
        if not isinstance(status, dict):
            block.update(defaults)
            block["autoscaler_status_stale"] = True
            return block
        complete = True
        desired = status.get("desired")
        if not isinstance(desired, int) or isinstance(desired, bool):
            desired = defaults["desired"]
            complete = False
        current = status.get("current")
        if not isinstance(current, int) or isinstance(current, bool):
            current = defaults["current"]
            complete = False
        cooldown = status.get("cooldown_remaining_ms")
        if not isinstance(cooldown, int) or isinstance(cooldown, bool):
            cooldown = defaults["cooldown_remaining_ms"]
            complete = False
        last_action, last_action_complete = cls._normalize_last_action(
            status.get("last_action"), defaults["last_action"])
        if not last_action_complete:
            complete = False
        block["desired"] = int(desired)
        block["current"] = int(current)
        block["last_action"] = last_action
        block["cooldown_remaining_ms"] = int(cooldown)
        # fail-closed：仅当显式 `stale is False` 且字段完整才标新鲜；缺 stale /
        # 非 bool / 显式 True / 不完整一律保守标 stale。
        incoming_stale = status.get("stale")
        block["autoscaler_status_stale"] = not (
            incoming_stale is False and complete)
        return block

    @classmethod
    def _ensure_cached_autoscaler_fields(cls, block: dict, *,
                                         missing_reason: str) -> dict:
        """缓存回退路径（不触碰 autoscaler）：补齐/校验四字段与 stale 标记。"""
        defaults = cls._autoscaler_degraded_fields(block, missing_reason)
        for key in ("desired", "current", "cooldown_remaining_ms"):
            value = block.get(key)
            if not isinstance(value, int) or isinstance(value, bool):
                block[key] = defaults[key]
        last_action, _complete = cls._normalize_last_action(
            block.get("last_action"), defaults["last_action"])
        block["last_action"] = last_action
        # 池锁忙返回的缓存快照：autoscaler 字段来自缓存（未经新鲜 status），
        # 保守 fail-closed 一律标 stale，不得把陈旧缓存说成新鲜。
        block["autoscaler_status_stale"] = True
        return block

    def _merge_autoscaler_status(self, block: dict, *, nonblocking: bool = False) -> dict:
        """在 ``pool._lock`` 之外补齐 autoscaler 字段（锁序 autoscaler -> pool，无环）。

        - 同步路径：调用 ``autoscaler.status()``；
        - 非阻塞路径：优先 ``autoscaler.status_snapshot(current=block['n_current'])``
          （不触碰 pool、自锁非阻塞、缓存降级）；
        - 字段集恒完整：autoscaler 缺失 / 调用异常 / 返回非 dict 或缺键时，四字段以
          诚实降级值补齐（类型一致），并置 ``autoscaler_status_stale=True``。
        """
        autoscaler = getattr(self, "autoscaler", None)
        if autoscaler is None:
            return self._complete_autoscaler_fields(
                block, None, missing_reason="autoscaler_unavailable")
        try:
            if nonblocking:
                fn = getattr(autoscaler, "status_snapshot", None)
                status = fn(current=block.get("n_current")) if callable(fn) else None
            else:
                status = autoscaler.status()
        except Exception:  # noqa: BLE001 - 遥测不得反噬健康面
            status = None
        return self._complete_autoscaler_fields(
            block, status, missing_reason="autoscaler_status_unavailable")

    def snapshot(self) -> dict:
        with self._lock:
            block = self._snapshot_locked()
        self._merge_autoscaler_status(block, nonblocking=False)
        try:
            self._snapshot_cache = block
        except Exception:  # noqa: BLE001
            pass
        return block

    def _cached_snapshot_copy(self) -> dict | None:
        cache = getattr(self, "_snapshot_cache", None)
        if not isinstance(cache, dict):
            return None
        out = dict(cache)
        shards = out.get("shards")
        if isinstance(shards, list):
            out["shards"] = [dict(item) if isinstance(item, dict) else item
                             for item in shards]
        return out

    def snapshot_nonblocking(self) -> dict:
        """G7：不阻塞等待 ``self._lock`` 的快照（供 ``/healthz`` 廉价观测）。

        - 锁可立即取得：刷新并返回当前快照（同时更新缓存）；
        - 锁被慢操作（spawn/缩容/清理）持有：返回最近一次缓存快照（无缓存 → 最小静态块），
          绝不阻塞健康面。
        """
        acquired = False
        try:
            acquired = self._lock.acquire(blocking=False)
        except Exception:  # noqa: BLE001
            acquired = False
        if acquired:
            try:
                block = self._snapshot_locked()
            finally:
                try:
                    self._lock.release()
                except Exception:  # noqa: BLE001
                    pass
            # autoscaler 字段只在释放 pool._lock 后补齐（非阻塞、缓存降级）。
            self._merge_autoscaler_status(block, nonblocking=True)
            try:
                self._snapshot_cache = block
            except Exception:  # noqa: BLE001
                pass
            return block
        # 锁不可得（缓存回退 / 最小静态块）：绝不触碰 autoscaler 或取其锁。
        cached = self._cached_snapshot_copy()
        if cached is not None:
            cached["snapshot_stale"] = True
            self._ensure_cached_autoscaler_fields(
                cached, missing_reason="pool_lock_busy")
            return cached
        config = self.config
        try:
            n_target = int(self._n_target)
        except Exception:  # noqa: BLE001
            n_target = 0
        return {
            "mode": config.effective_mode,
            "n_current": int(n_target),
            "n_target": n_target,
            "min_shards": int(config.min_shards),
            "max_shards": int(config.max_shards),
            "initial_n": int(config.initial_n()),
            "headroom": int(config.max_shards - config.initial_n()),
            "cooldown_ms": int(config.scale_cooldown_ms),
            "high_watermark": float(config.high_watermark),
            "low_watermark": float(config.low_watermark),
            "thrash_total": 0,
            "target_sessions_per_shard": int(config.target_sessions_per_shard),
            "declared_n": None if config.declared_n is None else int(config.declared_n),
            "derived_from_n": bool(config.derived_from_n),
            "capacity": int(n_target * max(1, config.target_sessions_per_shard)),
            "place_wait_ms": int(config.place_wait_ms),
            "ready_timeout_ms": int(config.ready_timeout_ms),
            "shards": [],
            # 无缓存的最小块保持 autoscaler 字段结构完整（降级默认值，不触碰 autoscaler）。
            "desired": int(n_target),
            "current": int(n_target),
            "last_action": {
                "action": "none", "reason": "pool_lock_busy", "ts_ms": 0,
                "from_n": int(n_target), "to_n": int(n_target), "migration_count": 0,
            },
            "cooldown_remaining_ms": 0,
            "autoscaler_status_stale": True,
            "snapshot_stale": True,
        }

    @property
    def thrash_total(self) -> int:
        """冷却窗内被抑制的反向扩缩次数（不计入 scale_events）。"""
        with self._lock:
            return int(self._thrash_total)

    def scale_events(self) -> list[dict]:
        with self._lock:
            return [dict(event) for event in self._scale_events]

    @property
    def scale_events_total(self) -> int:
        with self._lock:
            # soak L-BM：改用累计单调计数器，不因保留窗口裁剪而失真。
            return int(self._scale_events_seen)

    @property
    def directional_events_total(self) -> int:
        with self._lock:
            return int(self._directional_events_seen)

    def _record_scale(self, previous: int, current: int, reason: str,
                      cooldown_hit: bool, migration_count: int) -> None:
        ts = self._clock()
        self._last_scale_ms = ts
        direction = (int(current) > int(previous)) - (int(current) < int(previous))
        if direction != 0:
            self._last_direction = direction
        self._scale_events.append({
            "event": "app_scale_event",
            "ts_ms": ts,
            "ts": ts,
            "from_n": int(previous),
            "to_n": int(current),
            "reason": str(reason),
            "cooldown_hit": bool(cooldown_hit),
            "migration_count": int(migration_count),
            "changed": bool(direction != 0),
        })
        # soak L-BM：累计计数 + 保留窗口裁剪（保留最近 _SCALE_EVENTS_MAX 条）。
        self._scale_events_seen += 1
        if direction != 0:
            self._directional_events_seen += 1
        overflow = len(self._scale_events) - int(_SCALE_EVENTS_MAX)
        if overflow > 0:
            del self._scale_events[:overflow]

    def decide(self, stats: PoolStats) -> Decision:
        config = self.config
        with self._lock:
            n_current = len([item for item in self._shards.values() if not item.dead])
            now = self._clock()
            min_n, max_n = config.min_shards, config.max_shards
            cap = max(1, config.target_sessions_per_shard)

            if config.effective_mode == "fixed":
                return Decision(n_target=min_n, reason="fixed", changed=False)

            reason = "steady"
            fallback = False
            desired = n_current
            if stats.avail_mb is not None and stats.avail_mb < config.avail_floor_mb:
                desired, reason, fallback = min_n, "resource_guard:avail", True
            elif stats.total_rss_mb is not None and stats.total_rss_mb > config.mem_watermark_mb:
                desired, reason, fallback = min_n, "resource_guard:mem_watermark", True
            elif config.effective_mode == "manual":
                desired, reason = config.initial_n(), "manual"
            else:
                needed = int(math.ceil(stats.session_active / cap)) if stats.session_active > 0 else 0
                predictive = n_current
                if stats.session_active > config.watermark_pct * n_current * cap:
                    predictive = n_current + 1
                desired = max(needed, predictive)
                if stats.session_active == 0 and n_current > min_n:
                    desired, reason = n_current - 1, "idle_shrink"
                else:
                    reason = "sessions"

            desired = max(min_n, min(max_n, int(desired)))
            if abs(desired - n_current) <= int(round(config.scale_deadband_pct * n_current)):
                desired = n_current
                if reason in ("sessions", "idle_shrink"):
                    reason = "deadband"

            cooldown_hit = False
            if desired != n_current and (now - self._last_scale_ms) < config.scale_cooldown_ms:
                cooldown_hit = True
                desired = n_current

            return Decision(n_target=int(desired), reason=reason, cooldown_hit=cooldown_hit,
                            fallback_fixed=fallback, changed=desired != n_current)

    def apply(self, stats: PoolStats) -> Decision:
        decision = self.decide(stats)
        if decision.changed or decision.n_target != self._n_target:
            result = self.scale(decision.n_target, decision.reason)
            if result.get("suppressed"):
                decision.changed = False
            else:
                decision.changed = bool(result["n_current"] != result["n_previous"]) \
                    or bool(decision.changed)
                decision.n_target = int(result["n_current"])
        return decision

    def _resource_gate(self) -> tuple[bool, str, dict]:
        """扩容资源门：avail ≥ floor、本进程 RSS < 1GB、分片总 RSS ≤ 水位。

        读数不可得（None）时按 [UNMEASURED] **不阻断**（不把未知冒充越阈），
        但 evidence 如实记录 None。
        """
        config = self.config
        avail = self._avail_probe()
        self_rss_bytes = self._rss_probe(self._pid)
        self_rss_mb = (float(self_rss_bytes) / (1024.0 * 1024.0)
                       if isinstance(self_rss_bytes, int) and self_rss_bytes > 0 else None)
        total = 0
        measured = False
        with self._lock:
            handles = [item for item in self._shards.values()
                       if not item.dead and item.proc is not None]
        for handle in handles:
            value = self._rss_probe(handle.pid)
            if isinstance(value, int) and value > 0:
                total += value
                measured = True
        evidence = {
            "avail_mb": avail,
            "avail_floor_mb": int(config.avail_floor_mb),
            "self_rss_mb": None if self_rss_mb is None else round(self_rss_mb, 1),
            "self_rss_ceil_mb": int(SELF_RSS_CEIL_MB),
            "total_shard_rss_mb": round(total / (1024.0 * 1024.0), 1) if measured else None,
        }
        if avail is not None and int(avail) < int(config.avail_floor_mb):
            return False, "avail", evidence
        if self_rss_mb is not None and self_rss_mb >= SELF_RSS_CEIL_MB:
            return False, "rss", evidence
        if measured and (total / (1024.0 * 1024.0)) > float(config.mem_watermark_mb):
            return False, "mem_watermark", evidence
        return True, "", evidence

    def scale(self, n_target: int, reason: str = "manual", *, force: bool = False) -> dict:
        """在 `[min_shards, max_shards]` 内扩/缩（越界 = EUREKA_BAD_REQUEST/400）。

        - 扩容前过**资源门**（§4.16）；越阈 → 立即缩到 min（或保持不变）并落
          `resource_guard:<kind>` 事件，不叠加新负载；
        - 冷却窗内的**反向**扩缩被抑制（不计入 scale-events，`thrash_total` +1）；
        - 缩容只停 `sessions_active == 0` 的分片，有活跃 session 的先标 draining。
        """
        config = self.config
        try:
            target_requested = int(n_target)
        except Exception as exc:  # noqa: BLE001
            raise ExecutionError("EUREKA_BAD_REQUEST", "n_target 必须是整数",
                                 details={"n_target": n_target}) from exc
        if config.effective_mode == "fixed" and target_requested != config.min_shards:
            raise ExecutionError("EUREKA_BAD_REQUEST",
                                 f"fixed 模式（min=max=target={config.min_shards}）不允许扩缩",
                                 details={"n_target": target_requested})
        if target_requested < config.min_shards or target_requested > config.max_shards:
            raise ExecutionError("EUREKA_BAD_REQUEST",
                                 "n_target 越界（min_shards..max_shards）",
                                 details={"n_target": target_requested,
                                          "min_shards": config.min_shards,
                                          "max_shards": config.max_shards})
        with self._lock:
            previous = len([item for item in self._shards.values() if not item.dead])
            target = target_requested
            guard: dict | None = None
            if target > previous:
                ok, guard_kind, guard_evidence = self._resource_gate()
                if not ok:
                    target = int(config.min_shards) if previous > config.min_shards else previous
                    guard = {"kind": guard_kind, **guard_evidence}
                    reason = f"resource_guard:{guard_kind}"

            direction = (int(target) > previous) - (int(target) < previous)
            now = self._clock()
            if (not force and guard is None and direction != 0 and self._last_direction != 0
                    and direction != self._last_direction
                    and (now - self._last_scale_ms) < config.scale_cooldown_ms):
                self._thrash_total += 1
                return {
                    "n_previous": int(previous),
                    "n_target": int(target_requested),
                    "n_current": int(previous),
                    "mode": config.effective_mode,
                    "suppressed": True,
                    "reason": "cooldown_reverse",
                    "thrash_total": int(self._thrash_total),
                }

            if target > previous:
                for _ in range(target - previous):
                    self.spawn_shard()
            elif target < previous:
                removable = [sid for sid, item in self._shards.items()
                             if not item.dead and not item.draining
                             and item.total_sessions == 0 and item.active_sessions == 0]
                for shard_id in sorted(removable, key=self._sort_key)[: previous - target]:
                    self.remove_shard(shard_id)
                current_after = len([item for item in self._shards.values() if not item.dead])
                remaining = current_after - target
                if remaining > 0:
                    for sid in sorted(self._shards, key=self._sort_key):
                        if remaining <= 0:
                            break
                        handle = self._shards[sid]
                        if not handle.dead and not handle.draining:
                            handle.draining = True
                            remaining -= 1
            current = len([item for item in self._shards.values() if not item.dead])
            self._n_target = int(target)
            self._record_scale(previous, current, reason, False, 0)
            result = {
                "n_previous": int(previous),
                "n_target": int(target),
                "n_current": int(current),
                "mode": config.effective_mode,
                "suppressed": False,
                "thrash_total": int(self._thrash_total),
            }
            if guard is not None:
                result["resource_guard"] = guard
            return result

    def set_target(self, n_target: int, reason: str = "manual") -> dict:
        return self.scale(n_target, reason)

    def shutdown(self) -> None:
        with self._lock:
            shard_ids = list(self._shards)
        for shard_id in shard_ids:
            try:
                self.stop_shard(shard_id)
            except Exception:  # noqa: BLE001
                pass
        with self._lock:
            self._shards.clear()
            job = self._job
            self._job = None
        # 安全收尾：全部 shard 已 stop 后再关 job；关闭会触发 kill-on-close
        # 兜底清理任何遗漏的 job 内进程。shutdown 后 Pool 不应复用。
        if job is not None:
            try:
                close_job(job)
            except Exception:  # noqa: BLE001
                pass


def _parse_ready(line: str) -> dict | None:
    if not line:
        return None
    text = line.strip()
    if not text.startswith("{"):
        return None
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        return None
    return payload if isinstance(payload, dict) else None
