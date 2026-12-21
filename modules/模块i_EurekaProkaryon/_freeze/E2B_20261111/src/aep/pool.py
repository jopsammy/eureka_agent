"""AEP 池：三模式入口（adaptive / manual / fixed）+ 真进程分片管理。

拓扑（A0）：`gateway（event/ 包）` ← `shard_worker 子进程 × N` ← `exec router（主进程）`。

- `manage_processes=True`（默认，主进程用）：`spawn_shard()` 拉起**独立 OS 子进程**
  （`python -m aep.shard_worker`，`127.0.0.1:0` 随机端口，无窗），`pid/port` 为真实值。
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
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from errors import ExecutionError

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
    target_shards: int | None = None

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
        raw_target = _pick(env, "AEP_TARGET", "EUREKA_AEP_TARGET_SHARDS",
                           default=data.get("target_shards", cfg.target_shards))
        cfg.target_shards = None if raw_target is None else _as_int(raw_target, 0)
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
        if self.mode == "fixed":
            pinned = max(self.min_shards, min(self.max_shards, self._declared_target()))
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


class Pool:
    def __init__(self, config: PoolConfig | None = None, *, manage_processes: bool = True,
                 shard_ids: Iterable[str] | None = None, gateway_url: str | None = None,
                 write_token: str | None = None, spawn_timeout_s: float = 25.0,
                 worker_env: dict | None = None, clock=None, pid: int | None = None,
                 avail_probe=None, rss_probe=None) -> None:
        self.config = (config or PoolConfig()).normalize()
        self._clock = clock or (lambda: int(time.time() * 1000))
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
        self._next_index = 1
        self._n_target = self.config.initial_n()
        self._last_scale_ms = 0
        self._last_direction = 0
        self._thrash_total = 0
        self._scale_events: list[dict] = []
        self.migrations_total = 0

        if shard_ids:
            for shard_id in shard_ids:
                self._shards[shard_id] = ShardHandle(
                    shard_id=shard_id, pid=self._pid, port=0,
                    started_at_ms=self._clock(),
                )
            self._n_target = len(self._shards)
            self._record_scale(0, len(self._shards), "adopt", False, 0)
        elif self.manage_processes:
            self._ensure_ready()
            for _ in range(self._n_target):
                self.spawn_shard()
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

    # ------------------------------------------------------------ subprocess
    def _worker_cmd(self, shard_id: str) -> list[str]:
        return [sys.executable, "-m", "aep.shard_worker",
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
        with self._lock:
            target = shard_id or self._next_shard_id_locked()
            if target in self._shards:
                return self._shards[target]
            if not self.manage_processes:
                handle = ShardHandle(shard_id=target, pid=self._pid,
                                     started_at_ms=self._clock())
                self._shards[target] = handle
                return handle
            self._ensure_ready()
            proc = subprocess.Popen(
                self._worker_cmd(target),
                cwd=_MODULE_DIR,
                env=self._worker_environment(),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=_NO_WINDOW,
            )
            try:
                ready = self._await_ready(proc, target)
            except Exception:
                self._kill_proc(proc)
                raise
            handle = ShardHandle(shard_id=target, pid=int(ready["pid"]),
                                 port=int(ready["port"]), proc=proc,
                                 started_at_ms=self._clock())
            if handle.pid != proc.pid:
                self._kill_proc(proc)
                raise ExecutionError("EUREKA_SHARD_DOWN",
                                     f"分片上报 pid 与子进程不符: {handle.pid} != {proc.pid}")
            self._shards[target] = handle
            return handle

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
        return payload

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
        """刷新子进程存活状态；返回本轮新检测到死亡的分片 id。"""
        newly_dead: list[str] = []
        with self._lock:
            handles = list(self._shards.values())
        for handle in handles:
            if handle.dead or handle.proc is None:
                continue
            if handle.proc.poll() is not None:
                handle.dead = True
                newly_dead.append(handle.shard_id)
        return newly_dead

    def mark_dead(self, shard_id: str) -> None:
        with self._lock:
            handle = self._shards.get(shard_id)
            if handle is not None:
                handle.dead = True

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
        excluded = set(exclude)
        with self._lock:
            ids = [sid for sid, item in self._shards.items()
                   if not item.draining and not item.dead and sid not in excluded]
        return sorted(ids, key=self._sort_key)

    def place(self, session_id: str) -> str:
        eligible = self.eligible_shards()
        if not eligible:
            raise ExecutionError("EUREKA_SHARD_DOWN", "无可用执行分片（fail-closed）")
        import hashlib

        digest = hashlib.blake2b(session_id.encode("utf-8"), digest_size=8).hexdigest()
        return eligible[int(digest, 16) % len(eligible)]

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

    def remove_shard(self, shard_id: str) -> bool:
        with self._lock:
            handle = self._shards.get(shard_id)
            if handle is None:
                return False
            if handle.active_sessions > 0:
                return False
            if handle.proc is not None:
                return self.stop_shard(shard_id)
            del self._shards[shard_id]
            return True

    def record_migration(self) -> None:
        with self._lock:
            self.migrations_total += 1

    # ---------------------------------------------------------------- policy
    def snapshot(self) -> dict:
        with self._lock:
            shards = [self._shards[k].snapshot() for k in sorted(self._shards, key=self._sort_key)]
            n_current = len([item for item in self._shards.values() if not item.dead])
        return {
            "mode": self.config.effective_mode,
            "n_current": int(n_current),
            "n_target": int(self._n_target),
            "min_shards": int(self.config.min_shards),
            "max_shards": int(self.config.max_shards),
            "initial_n": int(self.config.initial_n()),
            "headroom": int(self.config.max_shards - self.config.initial_n()),
            "cooldown_ms": int(self.config.scale_cooldown_ms),
            "thrash_total": int(self._thrash_total),
            "target_sessions_per_shard": int(self.config.target_sessions_per_shard),
            "shards": shards,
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
            return len(self._scale_events)

    @property
    def directional_events_total(self) -> int:
        with self._lock:
            return sum(1 for event in self._scale_events
                       if int(event.get("from_n", 0)) != int(event.get("to_n", 0)))

    def _record_scale(self, previous: int, current: int, reason: str,
                      cooldown_hit: bool, migration_count: int) -> None:
        ts = self._clock()
        self._last_scale_ms = ts
        direction = (int(current) > int(previous)) - (int(current) < int(previous))
        if direction != 0:
            self._last_direction = direction
        self._scale_events.append({
            "ts_ms": ts,
            "ts": ts,
            "from_n": int(previous),
            "to_n": int(current),
            "reason": str(reason),
            "cooldown_hit": bool(cooldown_hit),
            "migration_count": int(migration_count),
            "changed": bool(direction != 0),
        })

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
                             if not item.dead and not item.draining and item.active_sessions == 0]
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
