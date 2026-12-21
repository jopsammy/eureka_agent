# -*- coding: utf-8 -*-
"""F34-E eureka guard supervisor（wave-6 · 根起搏器常驻）。

定位
----
`kernel_guardian` 是共享核的独立看护者（核起则起、核亡/退则跟随）。
生产冷启动路径 ``App -> u0_kernel_standalone -> kernel_guardian`` **不经过
start_dev._wire_hang_guard**，导致 f34-E 守卫（eureka 无响应仲裁 / 根起搏）
在核运行期无人拉起、无人看护、静默死亡后长期缺席（2026-12-10 42min 事故）。

本模块把 f34-E 守卫纳入 `kernel_guardian` 的生命周期：

- **ensure**：复用「活且心跳新鲜」的守卫；否则经
  ``f34_eureka_guard_standalone.launch_detached``（默认 ``--supervise``）拉起；
- **observe**：暴露 ``present/alive/fresh/state``，供核守护 healthz 与实例状态可见；
- **stop**：核守护退出时按 pidfile 精确 PID 停 supervisor + guard（不按名杀）；
- **非阻塞 + 有界退避**：launch 不等待就绪（``wait_ready_s=0``），就绪在后续 tick 观测，
  绝不阻塞内核健康判定；失败指数退避，连续失败有上限语义（state=degraded/blocked）。

约束
----
- 不修改 f34 守卫本体与 standalone 语义；只消费其公开入口。
- 任何异常在本模块内被折算为 status，不向 kernel_guardian 抛。
- 共享模式默认启用；full 隔离由 start_dev 的 per-instance ensure 负责（避免抢共享锁）。
"""

from __future__ import annotations

import os
import time
from typing import Any, Callable, Dict, Optional

try:  # 包导入（`python -m 模块0_核适配层.kernel_guardian`）
    from . import f34_eureka_guard_standalone as f34e
    from . import f34_hang_guard as base
except ImportError:  # 直接脚本 / 测试把模块目录加入 sys.path
    import f34_eureka_guard_standalone as f34e  # type: ignore
    import f34_hang_guard as base  # type: ignore


STATE_DISABLED = "disabled"
STATE_RUNNING = "running"
STATE_STARTING = "starting"
STATE_DEGRADED = "degraded"
STATE_BLOCKED = "blocked"
STATE_ERROR = "error"

# 就绪观测 / 失败退避的标定（与 F34 默认 tick=5s、staleFactor=3 对齐）：
# - 启动/重启后的下一次观测：retry_base_s（≈1 tick）；
# - 连续失败指数退避到 retry_max_s（外部 supervisor 自身也有有界重启预算）；
# - 守卫「活但心跳陈旧」且自身 supervisor 已不在时，持续 stale_force_after_s 后按
#   pidfile 精确 PID 强制重拉（stale_force_after_s = 6×(tick*staleFactor) 量级）。
DEFAULT_RETRY_BASE_S = 5.0
DEFAULT_RETRY_MAX_S = 120.0
DEFAULT_STALE_FORCE_AFTER_MS = 90_000


class F34GuardSupervisor:
    """把共享 f34-E 守卫绑定到核守护生命周期的 ensure/probe/stop 小类。"""

    def __init__(
        self,
        *,
        paths: Dict[str, Any],
        env: Optional[Dict[str, str]] = None,
        lease_path: Optional[str] = None,
        bridge_sidecar: Optional[str] = None,
        canonical_port: Optional[int] = None,
        kernel_protocol: Optional[str] = None,
        scope: Optional[str] = None,
        agents_db: Optional[list] = None,
        window_ms: Optional[int] = None,
        tick_ms: Optional[int] = None,
        max_sessions: Optional[int] = None,
        launch_fn: Optional[Callable[..., Dict[str, Any]]] = None,
        probe_fn: Optional[Callable[[Dict[str, Any]], Dict[str, Any]]] = None,
        stop_fn: Optional[Callable[..., Dict[str, Any]]] = None,
        now_fn: Callable[[], float] = time.monotonic,
        wall_ms_fn: Optional[Callable[[], int]] = None,
        retry_base_s: float = DEFAULT_RETRY_BASE_S,
        retry_max_s: float = DEFAULT_RETRY_MAX_S,
        stale_force_after_ms: int = DEFAULT_STALE_FORCE_AFTER_MS,
        crash_stable_s: Optional[float] = None,
        enabled: bool = True,
    ) -> None:
        self.paths = dict(paths)
        self.env = dict(env or {})
        self.lease_path = lease_path or base.DEFAULT_LEASE_PATH
        self.bridge_sidecar = bridge_sidecar
        self.canonical_port = canonical_port
        self.kernel_protocol = kernel_protocol
        self.scope = scope
        self.agents_db = list(agents_db) if agents_db else None
        self.window_ms = window_ms
        self.tick_ms = tick_ms
        self.max_sessions = max_sessions
        self.launch_fn = launch_fn or f34e.launch_detached
        self.probe_fn = probe_fn
        self.stop_fn = stop_fn
        self.now_fn = now_fn
        self.wall_ms_fn = wall_ms_fn or (lambda: int(time.time() * 1000))
        self.retry_base_s = max(0.5, float(retry_base_s))
        self.retry_max_s = max(self.retry_base_s, float(retry_max_s))
        self.stale_force_after_ms = max(0, int(stale_force_after_ms))
        self.crash_stable_s = (
            max(0.0, float(crash_stable_s))
            if crash_stable_s is not None
            else max(self.retry_base_s * 2.0, 10.0)
        )
        self.enabled = bool(enabled)

        self.state = STATE_DISABLED if not self.enabled else STATE_STARTING
        self._next_attempt_at = 0.0
        self._backoff_s = self.retry_base_s
        self._attempts = 0
        self._consecutive_failures = 0
        self._last_reason: Optional[str] = None
        self._last_attempt_at_ms: Optional[int] = None
        self._last_probe: Dict[str, Any] = {}
        self._stale_since_ms: Optional[int] = None
        self._last_launch_at: Optional[float] = None
        self._rapid_crash_counted = False
        self._healthy_since: Optional[float] = None

    # ---- 观测 ---------------------------------------------------------------

    def _tick_ms(self) -> int:
        return int(self.tick_ms or base.DEFAULT_TICK_MS)

    def _probe(self) -> Dict[str, Any]:
        if self.probe_fn is not None:
            raw = self.probe_fn(self.paths) or {}
            return dict(raw)
        pidfile = base.read_json(self.paths.get("pidfile", "")) or {}
        pid = pidfile.get("pid")
        alive = bool(pid and base.pid_alive(pid))
        heartbeat_path = self.paths.get("heartbeat", "")
        freshness = base.check_freshness(
            heartbeat_path,
            tick_ms=self._tick_ms(),
            stale_factor=base.DEFAULT_STALE_FACTOR,
        )
        heartbeat = base.read_json(heartbeat_path) or {}
        supervisor_pidfile = f34e.supervisor_pidfile(self.paths.get("pidfile", ""))
        supervisor = base.read_json(supervisor_pidfile) or {}
        supervisor_pid = supervisor.get("pid")
        supervisor_alive = bool(supervisor_pid and base.pid_alive(supervisor_pid))
        return {
            "present": bool(pidfile),
            "alive": alive,
            "pid": pid,
            "pidfile": self.paths.get("pidfile"),
            "heartbeat": heartbeat,
            "heartbeatPath": heartbeat_path,
            "freshness": freshness,
            "fresh": freshness.get("state") == "fresh",
            "supervisorPid": supervisor_pid,
            "supervisorAlive": supervisor_alive,
            "supervisorPidfile": supervisor_pidfile,
        }

    # ---- 参数组装 -----------------------------------------------------------

    def _build_args(self):
        overrides: Dict[str, Any] = {
            "lease": str(self.lease_path),
            "pidfile": str(self.paths.get("pidfile")),
            "heartbeat": str(self.paths.get("heartbeat")),
            "events": str(self.paths.get("events")),
            "log": str(self.paths.get("log")),
            "shared_lock": str(self.paths.get("shared_lock")),
            "bridge_sidecar": str(
                self.bridge_sidecar or f34e.guard_mod.DEFAULT_BRIDGE_SIDECAR_PATH),
        }
        if self.canonical_port is not None:
            overrides["canonical_port"] = int(self.canonical_port)
        if self.kernel_protocol:
            overrides["kernel_protocol"] = str(self.kernel_protocol)
        if self.scope:
            overrides["scope"] = str(self.scope)
        if self.agents_db:
            overrides["agents_db"] = list(self.agents_db)
            overrides["no_agents_db_auto"] = True
        if self.window_ms is not None:
            overrides["window_ms"] = int(self.window_ms)
        if self.tick_ms is not None:
            overrides["tick_ms"] = int(self.tick_ms)
        if self.max_sessions is not None:
            overrides["max_sessions"] = int(self.max_sessions)
        return f34e.make_args(**overrides)

    # ---- 状态机 -------------------------------------------------------------

    def _schedule(self, delay_s: float) -> None:
        self._next_attempt_at = self.now_fn() + max(0.0, float(delay_s))

    def _reset_backoff(self) -> None:
        self._backoff_s = self.retry_base_s
        self._consecutive_failures = 0
        self._stale_since_ms = None
        self._last_launch_at = None
        self._rapid_crash_counted = False
        self._healthy_since = None

    def _on_failure(self, reason: str) -> None:
        self.state = STATE_ERROR
        self._last_reason = reason
        self._consecutive_failures += 1
        self._schedule(self._backoff_s)
        self._backoff_s = min(self.retry_max_s, self._backoff_s * 2.0)

    def tick(self, *, kernel_ready: bool = True) -> Dict[str, Any]:
        """一次非阻塞 ensure 观测；返回 ``status()``。绝不抛。"""
        if not self.enabled:
            self.state = STATE_DISABLED
            return self.status()
        try:
            return self._tick(kernel_ready=bool(kernel_ready))
        except Exception as exc:  # noqa: BLE001 —— 守卫看护异常绝不外抛
            self._on_failure(f"supervisor_exception:{type(exc).__name__}:{exc}")
            return self.status()

    def _tick(self, *, kernel_ready: bool) -> Dict[str, Any]:
        probe = self._probe()
        self._last_probe = probe
        wall_ms = int(self.wall_ms_fn())

        healthy = bool(probe.get("alive")) and bool(probe.get("fresh"))
        now = self.now_fn()
        if healthy:
            if self.state != STATE_RUNNING:
                self._last_reason = "heartbeat_fresh"
            self.state = STATE_RUNNING
            if self._healthy_since is None:
                self._healthy_since = now
            # G4/R-F04：只有连续稳定健康 >= crash_stable_s 才清退避/失败计数；
            # 单次短暂 fresh 样本不得把快速崩溃循环的退避清零。
            if (now - self._healthy_since) >= self.crash_stable_s:
                self._reset_backoff()
            return self.status()

        # 非健康即打断连续稳定窗口
        self._healthy_since = None

        if not kernel_ready:
            # 核尚未就绪：只观测不拉起（守卫无核可看护）；核起后由下一次 tick ensure。
            self.state = STATE_DEGRADED
            self._last_reason = "kernel_not_ready"
            return self.status()

        if (
            not probe.get("alive")
            and self._last_launch_at is not None
            and not self._rapid_crash_counted
            and now >= self._next_attempt_at
            and (now - self._last_launch_at) <= self.crash_stable_s
        ):
            # 刚拉起即死（快速崩溃）：指数退避，禁止 20s 级联重启循环。
            self._rapid_crash_counted = True
            self._consecutive_failures += 1
            self._backoff_s = min(self.retry_max_s, self._backoff_s * 2.0)
            self._schedule(self._backoff_s)
            self.state = STATE_DEGRADED
            self._last_reason = "guard_rapid_crash_backoff"
            return self.status()

        force = False
        if not probe.get("alive"):
            self._stale_since_ms = None
        if probe.get("alive") and not probe.get("fresh"):
            # 活但心跳陈旧：优先交给 f34 自身 supervisor 重启；若无 supervisor 且持续陈旧，
            # 才按 pidfile 精确 PID 强拉（否则共享锁会挡住新 guard）。
            if self._stale_since_ms is None:
                self._stale_since_ms = wall_ms
            stale_for = wall_ms - self._stale_since_ms
            if (not probe.get("supervisorAlive")
                    and stale_for >= self.stale_force_after_ms):
                # 先精确停掉陈旧 guard（否则共享锁会挡住新 guard），再走强拉。
                self.stop()
                force = True
            else:
                self.state = STATE_DEGRADED
                self._last_reason = "heartbeat_stale"
                self._schedule(self.retry_base_s)
                return self.status()

        if now < self._next_attempt_at:
            self.state = STATE_DEGRADED if probe.get("alive") else STATE_STARTING
            if self._last_reason is None:
                self._last_reason = "backoff_wait"
            return self.status()

        self._attempts += 1
        self._last_attempt_at_ms = wall_ms
        try:
            args = self._build_args()
            if force:
                setattr(args, "force", True)
            result = self.launch_fn(args, wait_ready_s=0.0, python=None) or {}
        except Exception as exc:  # noqa: BLE001
            self._on_failure(f"launch_exception:{type(exc).__name__}:{exc}")
            return self.status()

        reason = str(result.get("reason") or "")
        launched = bool(result.get("launched"))
        if launched:
            self.state = STATE_STARTING
            self._last_reason = reason or "spawned"
            self._stale_since_ms = None
            self._last_launch_at = now
            self._rapid_crash_counted = False
            self._schedule(self.retry_base_s)
            return self.status()
        if reason == "already_running":
            self.state = STATE_DEGRADED
            self._last_reason = "already_running_not_fresh"
            self._schedule(self.retry_base_s)
            return self.status()
        if reason in (getattr(f34e, "LOCK_HELD_NO_PIDFILE", "lock_held_no_pidfile"),):
            self.state = STATE_BLOCKED
            self._last_reason = reason
            self._schedule(self.retry_max_s)
            return self.status()
        self._on_failure(reason or "launch_failed")
        return self.status()

    def stop(self) -> Dict[str, Any]:
        """核守护退出时精确停止 supervisor + guard（只按 pidfile 记录 PID）。"""
        if not self.enabled:
            return {"stopped": False, "reason": "disabled"}
        try:
            if self.stop_fn is not None:
                return dict(self.stop_fn(self.paths) or {})
            pidfile = self.paths.get("pidfile", "")
            supervisor_pidfile = f34e.supervisor_pidfile(pidfile)
            sup = f34e._terminate_recorded(supervisor_pidfile)
            guard = f34e._terminate_recorded(
                pidfile, heartbeat_path=self.paths.get("heartbeat"))
            ok = bool(sup.get("deadOrAbsent") and guard.get("deadOrAbsent"))
            return {
                "stopped": ok,
                "supervisorPid": sup.get("pid"),
                "guardPid": guard.get("pid"),
                "reason": "stopped" if ok else "stop_incomplete",
            }
        except Exception as exc:  # noqa: BLE001
            return {"stopped": False, "reason": f"{type(exc).__name__}: {exc}"}

    def status(self) -> Dict[str, Any]:
        probe = self._last_probe if isinstance(self._last_probe, dict) else {}
        return {
            "enabled": self.enabled,
            "state": self.state,
            "healthy": self.state == STATE_RUNNING,
            "present": bool(probe.get("present")),
            "alive": bool(probe.get("alive")),
            "fresh": bool(probe.get("fresh")),
            "pid": probe.get("pid"),
            "pidfile": self.paths.get("pidfile"),
            "heartbeatPath": self.paths.get("heartbeat"),
            "freshness": probe.get("freshness"),
            "supervisorPid": probe.get("supervisorPid"),
            "supervisorAlive": bool(probe.get("supervisorAlive")),
            "attempts": self._attempts,
            "consecutiveFailures": self._consecutive_failures,
            "backoffS": round(float(self._backoff_s), 3),
            "lastReason": self._last_reason,
            "lastAttemptAtMs": self._last_attempt_at_ms,
            "nextAttemptInMs": max(
                0, int((self._next_attempt_at - self.now_fn()) * 1000)),
        }
