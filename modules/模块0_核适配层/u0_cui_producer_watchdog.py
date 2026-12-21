# -*- coding: utf-8 -*-
"""W100：CUI checkpoint producer 的有界看护（watchdog）。

缺口（W99 §3-①）
----------------
``start_dev`` 只在栈启动时把 producer 拉起一次；桥 flap / 上游 EOF / 进程被
强杀 / 24h 硬墙到期后 producer 退出，**没有任何重启** ⇒ CUI checkpoint 流
静默失效（CPU 空转、界面照常，但不再产生 step）。

本模块的语义
------------
- **有界指数退避**：1 / 2 / 4 / 8 秒（封顶 8s），间隔按「连续失败」递进；
  一旦 producer 稳定存活 ≥ ``stable_reset_s``，连续失败计数归零。
- **有界重启预算**：滑动 1 小时窗口内最多 ``max_restarts``（默认 5）次；
  超预算 ⇒ 写 ``f1_producer_restart_exhausted`` 告警并**停止重试**（不无限重试）。
- **不留孤儿**：每次判定 producer 已退出，先按「自身 PID 树 + 该 PID 的
  multiprocessing 子进程」精确收割，再重建（新 producer 会自带全新的 B4
  learner 子进程）。
- **可观测**：把 ``restart_count`` / ``last_exit_reason`` /
  ``next_restart_in_s`` / ``exhausted`` 合并写进 ``f1_status.json``
  （与 producer 自身写入的字段互不覆盖）。

设计约束：本模块是**纯策略 + 可注入副作用**（spawn / terminate / reap / status /
alert / clock / sleep 均注入），因此可被确定性单测驱动，不直接绑定 start_dev。
"""

from __future__ import annotations

import json
import os
import threading
import time
from typing import Any, Callable, Optional

#: 指数退避序列（秒）；超过末尾则封顶在最后一个值（8s）。
DEFAULT_BACKOFF_S = (1.0, 2.0, 4.0, 8.0)
#: 滑动窗口内允许的最大重启次数（次 / window_s）。
DEFAULT_MAX_RESTARTS = 5
#: 重启预算的滑动窗口（秒）。
DEFAULT_WINDOW_S = 3600.0
#: producer 连续存活超过该秒数后，视为「已稳定」，连续失败计数归零。
DEFAULT_STABLE_RESET_S = 60.0
#: 看护轮询间隔（秒）。
DEFAULT_POLL_S = 0.5

#: 由看护写进 f1_status.json 的字段（producer 侧写状态时需原样保留）。
STATUS_FIELDS = (
    "restart_count",
    "last_exit_reason",
    "next_restart_in_s",
    "exhausted",
    "watchdog",
)

#: 告警类事件前缀（与 u0_cui_producer._append_alert 的过滤口径一致）。
_ALERT_KINDS = frozenset(
    {
        "f1_producer_restarted",
        "f1_producer_restart_exhausted",
        "f1_producer_watchdog_error",
    }
)


def append_alert(path: str, kind: str, fields: Optional[dict] = None) -> None:
    """把一条告警追加到 ``f1_events.jsonl``（best effort，永不抛）。"""

    if not path:
        return
    entry = {"kind": str(kind), "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    if fields:
        entry.update(fields)
    try:
        parent = os.path.dirname(os.path.abspath(path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")
    except OSError:
        pass


def merge_status(path: str, fields: dict) -> None:
    """把 ``fields`` 合并进 JSON 状态文件（原子替换，保留既有键）。"""

    if not path:
        return
    existing: dict = {}
    try:
        with open(path, "r", encoding="utf-8") as handle:
            loaded = json.load(handle)
        if isinstance(loaded, dict):
            existing = loaded
    except (OSError, ValueError):
        existing = {}
    existing.update(fields)
    tmp = path + ".wd.tmp"
    try:
        parent = os.path.dirname(os.path.abspath(path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(existing, handle, ensure_ascii=False, indent=2, default=str)
        os.replace(tmp, path)
    except OSError:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass


class ProducerWatchdog:
    """有界重启看护（纯策略；副作用全部注入）。"""

    def __init__(
        self,
        *,
        spawn_fn: Callable[[], Any],
        terminate_fn: Optional[Callable[[Optional[int]], Any]] = None,
        reap_fn: Optional[Callable[[Optional[int]], Any]] = None,
        status_path: str = "",
        alert_fn: Optional[Callable[[str, dict], Any]] = None,
        backoff_s: tuple = DEFAULT_BACKOFF_S,
        max_restarts: int = DEFAULT_MAX_RESTARTS,
        window_s: float = DEFAULT_WINDOW_S,
        stable_reset_s: float = DEFAULT_STABLE_RESET_S,
        poll_s: float = DEFAULT_POLL_S,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], Any] = time.sleep,
    ) -> None:
        self._spawn = spawn_fn
        self._terminate = terminate_fn
        self._reap = reap_fn
        self._status_path = status_path
        self._alert = alert_fn or (lambda _kind, _fields: None)
        backoff = tuple(float(x) for x in (backoff_s or DEFAULT_BACKOFF_S) if float(x) > 0)
        self._backoff = backoff or DEFAULT_BACKOFF_S
        self._max_restarts = max(0, int(max_restarts))
        self._window_s = max(1.0, float(window_s))
        self._stable_reset_s = max(0.0, float(stable_reset_s))
        self._poll_s = max(0.05, float(poll_s))
        self._clock = clock
        self._sleep = sleep

        self._proc: Any = None
        self._proc_pid: Optional[int] = None
        self._started_at: Optional[float] = None
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()

        self._window_restarts: list[float] = []
        self._total_restarts = 0
        self._consecutive = 0
        self._last_exit_reason: Optional[str] = None
        self._next_restart_at: Optional[float] = None
        self._exhausted = False
        self._reaped_pid: Optional[int] = None

    # ---------------------------------------------------------------- public
    def start(self, proc: Any) -> None:
        """接管一个已被拉起的 producer 进程。"""

        with self._lock:
            self._proc = proc
            self._proc_pid = _pid_of(proc)
            self._started_at = self._clock()
            self._next_restart_at = None
        self._publish(self._clock())

    def start_thread(self, proc: Any, *, name: str = "cui-producer-watchdog") -> threading.Thread:
        self.start(proc)
        thread = threading.Thread(target=self.run, name=name, daemon=True)
        self._thread = thread
        thread.start()
        return thread

    def stop(self, *, join_timeout: float = 2.0) -> None:
        self._stop.set()
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            try:
                thread.join(timeout=max(0.0, float(join_timeout)))
            except Exception:  # noqa: BLE001
                pass

    def current_proc(self) -> Any:
        with self._lock:
            return self._proc

    @property
    def exhausted(self) -> bool:
        return self._exhausted

    @property
    def restart_count(self) -> int:
        return self._total_restarts

    def run(self) -> None:
        """看护主循环；``stop()`` 置位后退出。"""

        while not self._stop.is_set():
            try:
                self.tick()
            except Exception as exc:  # noqa: BLE001 — 看护自身不得静默死掉
                self._safe_alert(
                    "f1_producer_watchdog_error",
                    {"detail": "%s: %s" % (type(exc).__name__, exc)},
                )
            self._sleep(self._poll_s)

    def tick(self) -> dict:
        """推进一个看护周期；返回本周期动作（供测试断言 / 审计）。"""

        with self._lock:
            if self._stop.is_set():
                return {"action": "stopped"}
            now = self._clock()
            proc = self._proc

            if proc is not None:
                returncode = _poll(proc)
                if returncode is None:
                    self._on_alive(now)
                    return {"action": "alive", "pid": self._proc_pid}
                return self._on_death(now, proc, returncode)

            return self._on_absent(now)

    # --------------------------------------------------------------- internal
    def _on_alive(self, now: float) -> None:
        if self._started_at is not None and (now - self._started_at) >= self._stable_reset_s:
            self._consecutive = 0
        self._next_restart_at = None
        self._publish(now)

    def _on_death(self, now: float, proc: Any, returncode: Any) -> dict:
        pid = _pid_of(proc)
        self._last_exit_reason = self._describe_exit(pid, returncode)
        self._reap_proc(pid)
        self._proc = None
        self._proc_pid = None
        self._started_at = None
        self._next_restart_at = None
        self._publish(now)
        return {
            "action": "death",
            "pid": pid,
            "returncode": returncode,
            "reason": self._last_exit_reason,
        }

    def _on_absent(self, now: float) -> dict:
        self._prune_window(now)
        if self._exhausted:
            self._publish(now)
            return {"action": "exhausted"}

        if self._next_restart_at is None:
            if len(self._window_restarts) >= self._max_restarts:
                return self._exhaust(now)
            delay = self._delay()
            self._next_restart_at = now + delay
            self._publish(now)
            return {"action": "scheduled", "delay_s": delay}

        remaining = self._next_restart_at - now
        if remaining > 0:
            self._publish(now)
            return {"action": "backoff", "remaining_s": round(remaining, 3)}

        if len(self._window_restarts) >= self._max_restarts:
            return self._exhaust(now)

        try:
            new_proc = self._spawn()
        except Exception as exc:  # noqa: BLE001 — 重启失败按一次失败计，继续有界重试
            self._consecutive += 1
            self._last_exit_reason = "spawn_failed:%s" % type(exc).__name__
            delay = self._delay()
            self._next_restart_at = now + delay
            self._publish(now)
            self._safe_alert(
                "f1_producer_watchdog_error",
                {"detail": "spawn_failed", "error": "%s: %s" % (type(exc).__name__, exc)},
            )
            return {"action": "spawn_failed", "detail": str(exc)}

        pid = _pid_of(new_proc)
        self._proc = new_proc
        self._proc_pid = pid
        self._started_at = now
        self._next_restart_at = None
        self._reaped_pid = None
        self._window_restarts.append(now)
        self._total_restarts += 1
        self._consecutive += 1
        self._publish(now)
        self._safe_alert(
            "f1_producer_restarted",
            {
                "pid": pid,
                "restart_count": self._total_restarts,
                "window_restarts": len(self._window_restarts),
                "last_exit_reason": self._last_exit_reason,
            },
        )
        return {
            "action": "restarted",
            "pid": pid,
            "restart_count": self._total_restarts,
        }

    def _exhaust(self, now: float) -> dict:
        self._exhausted = True
        self._next_restart_at = None
        self._publish(now)
        self._safe_alert(
            "f1_producer_restart_exhausted",
            {
                "max_restarts": self._max_restarts,
                "window_s": self._window_s,
                "restart_count": self._total_restarts,
                "last_exit_reason": self._last_exit_reason,
            },
        )
        return {"action": "exhausted"}

    def _delay(self) -> float:
        index = min(self._consecutive, len(self._backoff) - 1)
        return float(self._backoff[index])

    def _prune_window(self, now: float) -> None:
        if self._window_s <= 0:
            return
        self._window_restarts = [
            ts for ts in self._window_restarts if (now - ts) < self._window_s
        ]

    def _reap_proc(self, pid: Optional[int]) -> None:
        """精确收割已退出的 producer：先清孤儿 multiprocessing 子进程，再清 PID 树。"""

        if pid is None or pid == self._reaped_pid:
            return
        if self._reap is not None:
            try:
                self._reap(pid)
            except Exception:  # noqa: BLE001 — 收割失败不阻断重启
                pass
        if self._terminate is not None:
            try:
                self._terminate(pid)
            except Exception:  # noqa: BLE001
                pass
        self._reaped_pid = pid

    def _describe_exit(self, pid: Optional[int], returncode: Any) -> str:
        try:
            rc = int(returncode)
        except (TypeError, ValueError):
            return "exit_unknown"
        return "exit_code=%d" % rc

    def _publish(self, now: float) -> None:
        next_in = None
        if self._next_restart_at is not None:
            next_in = round(max(0.0, self._next_restart_at - now), 2)
        fields = {
            "restart_count": self._total_restarts,
            "last_exit_reason": self._last_exit_reason,
            "next_restart_in_s": next_in,
            "exhausted": bool(self._exhausted),
            "watchdog": {
                "enabled": True,
                "pid": self._proc_pid,
                "alive": self._proc is not None,
                "window_restarts": len(self._window_restarts),
                "max_restarts": self._max_restarts,
                "window_s": self._window_s,
                "backoff_s": list(self._backoff),
            },
        }
        try:
            merge_status(self._status_path, fields)
        except Exception:  # noqa: BLE001 — 状态写失败不得影响看护
            pass

    def _safe_alert(self, kind: str, fields: dict) -> None:
        try:
            self._alert(kind, fields)
        except Exception:  # noqa: BLE001
            pass


def _pid_of(proc: Any) -> Optional[int]:
    try:
        pid = getattr(proc, "pid", None)
        return int(pid) if pid is not None else None
    except (TypeError, ValueError):
        return None


def _poll(proc: Any) -> Any:
    poll = getattr(proc, "poll", None)
    if not callable(poll):
        return None
    return poll()


__all__ = [
    "DEFAULT_BACKOFF_S",
    "DEFAULT_MAX_RESTARTS",
    "DEFAULT_POLL_S",
    "DEFAULT_STABLE_RESET_S",
    "DEFAULT_WINDOW_S",
    "ProducerWatchdog",
    "STATUS_FIELDS",
    "append_alert",
    "merge_status",
]
