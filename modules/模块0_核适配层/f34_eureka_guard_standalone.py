# -*- coding: utf-8 -*-
"""F34-E eureka 看护器独立 launcher（全脱离、无窗、跨进程单例）。

定位
----
仿 `f34_hang_guard_standalone.py`，但包装 `f34_eureka_guard.py`（历史缺失的 f34_e
launcher）。职责边界与 F34-D launcher 对齐：

- spawn 子进程带 `DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW`，
  `stdin=DEVNULL`、stdout/stderr 重定向文件、`close_fds=True`，launcher 自身秒退；
- 默认以 `--supervise`（有界 `--watch` 自愈 supervisor）拉起；`--no-watch` 诊断时裸 guard；
- `--status` / `--stop` / `--watch`（有界重启）；
- `--stop` **先停 supervisor 再停 guard**，只按 pidfile 记录的精确 PID（不树杀、不按名杀）；
- 不启动核 / dev；不探测 4097+。

跨进程单例（WP-A3）
-------------------
- 守卫进程本体（`--hold-run`）在**整个生命周期**持有 `f34_shared.lock` 的非阻塞文件锁；
- pidfile **只作展示**，不再作为唯一互斥依据（消除 pidfile TOCTOU）；
- 双启：第二个进程拿不到锁 → 显式返回 `3`（`already_running`）。

用法
----
    python f34_eureka_guard_standalone.py --status --json
    python f34_eureka_guard_standalone.py --stop --json
    python f34_eureka_guard_standalone.py --run-foreground --once
    python f34_eureka_guard_standalone.py --watch --watch-max-restarts 5
"""

from __future__ import annotations

import argparse
import copy
import importlib
import json
import os
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional, Sequence

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import f34_eureka_guard as guard_mod  # noqa: E402
import f34_hang_guard as base  # noqa: E402

WORKSPACE_ROOT = guard_mod.WORKSPACE_ROOT
THIS_SCRIPT = os.path.abspath(__file__)
GUARD_SCRIPT = os.path.join(HERE, "f34_eureka_guard.py")

DEFAULT_EVIDENCE_DIR = guard_mod.DEFAULT_EVIDENCE_DIR
DEFAULT_EVENTS_PATH = guard_mod.DEFAULT_EVENTS_PATH
DEFAULT_HEARTBEAT_PATH = guard_mod.DEFAULT_HEARTBEAT_PATH
DEFAULT_PIDFILE_PATH = guard_mod.DEFAULT_PIDFILE_PATH
DEFAULT_LOG_PATH = guard_mod.DEFAULT_LOG_PATH
DEFAULT_SHARED_LOCK_PATH = os.path.join(DEFAULT_EVIDENCE_DIR, "f34_shared.lock")

DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200
CREATE_NO_WINDOW = 0x08000000
# POSIX 下 subprocess.Popen(creationflags=非 0) 会抛 ValueError
# （creationflags is only supported on Windows platforms），故非 Windows 置 0；
# Windows 行为逐字不变（常量定义保留，便于读到取值来源）。
DETACHED_FLAGS = (
    (DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW)
    if os.name == "nt" else 0
)

ALREADY_RUNNING_EXIT = 3
SUPERVISOR_PIDFILE_SUFFIX = ".supervisor.pid"
DEFAULT_WAIT_READY_S = 30.0
SUPERVISOR_INITIAL_WAIT_S = 8.0
WATCH_RESPAWN_WAIT_S = 3.0
DEFAULT_WATCH_INTERVAL_S = 1.0
DEFAULT_WATCH_MISS_THRESHOLD = 2
# Resource-gate stop (guard fail-closed on avail<min) must NOT count as a crash.
# Backoff start / hard cap are env-overridable (supervisor-only, not forwarded).
DEFAULT_RESOURCE_BACKOFF_S = float(
    os.environ.get("F34E_RESOURCE_BACKOFF_S", "30") or 30
)
DEFAULT_RESOURCE_BACKOFF_MAX_S = float(
    os.environ.get("F34E_RESOURCE_BACKOFF_MAX_S", "600") or 600
)
# 普通崩溃退避（2026-12-15）：避免 guard 快速崩溃被 20s 级联重启。
DEFAULT_WATCH_CRASH_BACKOFF_S = float(
    os.environ.get("F34E_WATCH_CRASH_BACKOFF_S", "5") or 5
)
DEFAULT_WATCH_CRASH_BACKOFF_MAX_S = float(
    os.environ.get("F34E_WATCH_CRASH_BACKOFF_MAX_S", "120") or 120
)
# 连续健康多久才清空 crash 退避（G4/R-F04：短暂恢复只重置 misses，不清退避）
DEFAULT_WATCH_HEALTHY_RESET_S = float(
    os.environ.get("F34E_WATCH_HEALTHY_RESET_S", "30") or 30
)

LOCK_HELD_NO_PIDFILE = "lock_held_no_pidfile"
SPAWNED_NOT_READY = "spawned_detached_not_ready"


# ---------------------------------------------------------------------------
# 跨进程单例锁（Windows msvcrt / POSIX fcntl）
# ---------------------------------------------------------------------------


class CrossProcessLock:
    """最小跨进程文件锁：非阻塞独占一字节。

    - Windows：`msvcrt.locking(LK_NBLCK)`（进程退出 / 句柄关闭自动释放）；
    - POSIX：`fcntl.flock(LOCK_EX | LOCK_NB)`。
    """

    def __init__(self, path: str) -> None:
        self.path = path
        self._handle: Any = None

    def acquire(self, blocking: bool = False) -> bool:
        if self._handle is not None:
            return True
        parent = os.path.dirname(os.path.abspath(self.path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        handle = open(self.path, "a+", encoding="utf-8")
        try:
            handle.seek(0, os.SEEK_END)
            if handle.tell() == 0:
                handle.write(" ")
                handle.flush()
            handle.seek(0)
            if os.name == "nt":
                import msvcrt

                mode = msvcrt.LK_LOCK if blocking else msvcrt.LK_NBLCK
                msvcrt.locking(handle.fileno(), mode, 1)
            else:
                import fcntl

                flags = fcntl.LOCK_EX if blocking else fcntl.LOCK_EX | fcntl.LOCK_NB
                fcntl.flock(handle.fileno(), flags)
        except OSError:
            try:
                handle.close()
            except OSError:
                pass
            return False
        self._handle = handle
        return True

    def release(self) -> None:
        handle = self._handle
        if handle is None:
            return
        self._handle = None
        try:
            if os.name == "nt":
                import msvcrt

                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        finally:
            try:
                handle.close()
            except OSError:
                pass


def lock_is_held(path: Optional[str]) -> bool:
    """探测锁是否被其他进程持有（探测成功即本进程瞬时持有后立刻释放）。"""
    if not path:
        return False
    probe = CrossProcessLock(path)
    if probe.acquire(blocking=False):
        probe.release()
        return False
    return True


def supervisor_pidfile(pidfile_path: str) -> str:
    return str(pidfile_path) + SUPERVISOR_PIDFILE_SUFFIX


def launch_mode(as_supervisor: Optional[bool], args: argparse.Namespace) -> bool:
    """None → 由 `--no-watch` 决定（默认 True = supervisor 自愈）。"""
    if as_supervisor is None:
        return not bool(getattr(args, "no_watch", False))
    return bool(as_supervisor)


def _paths_from_args(args: argparse.Namespace) -> Dict[str, Any]:
    return {
        "pidfile": args.pidfile,
        "heartbeat": args.heartbeat,
        "tick_ms": args.tick_ms,
        "stale_factor": args.stale_factor,
        "bridge_sidecar": getattr(args, "bridge_sidecar", None),
        "supervisor_pidfile": supervisor_pidfile(args.pidfile),
    }


def supervisor_alive(paths: Dict[str, Any]) -> bool:
    sp_path = paths.get("supervisor_pidfile") or supervisor_pidfile(paths["pidfile"])
    record = _read_pidfile(sp_path)
    if not record or not base.pid_alive(record.get("pid")):
        return False
    confirmed = _pid_identity_confirmed(record.get("pid"), needle="f34_eureka_guard")
    if confirmed is None:
        # Cannot introspect the process (no psutil); trust pid_alive to avoid
        # spawning a second supervisor.
        return True
    return bool(confirmed)


def _pid_cmdline(pid: Any) -> Optional[str]:
    """Best-effort command line of a PID; None when introspection is unavailable."""
    try:
        import psutil  # type: ignore
    except Exception:
        return None
    try:
        return " ".join(psutil.Process(int(pid)).cmdline())
    except Exception:
        return None


def _pid_identity_confirmed(
    pid: Any, *, needle: str = "f34_eureka_guard"
) -> Optional[bool]:
    """True/False if the live PID's cmdline confirms/denies it is our guard;
    None when we cannot introspect (callers choose a fail-safe default)."""
    if pid is None or not base.pid_alive(pid):
        return False
    cmdline = _pid_cmdline(pid)
    if cmdline is None:
        return None
    return (needle in cmdline) or ("f34_hang_guard" in cmdline) or (
        "f34_eureka_guard_standalone" in cmdline
    )


def guard_db_ready(paths: Dict[str, Any]) -> bool:
    """单次就绪判定：pidfile pid 活 + heartbeat fresh。"""
    pidfile = _read_pidfile(paths["pidfile"])
    if not pidfile or not base.pid_alive(pidfile.get("pid")):
        return False
    freshness = base.check_freshness(
        paths["heartbeat"],
        tick_ms=paths.get("tick_ms", base.DEFAULT_TICK_MS),
        stale_factor=paths.get("stale_factor", base.DEFAULT_STALE_FACTOR),
    )
    return freshness.get("state") == "fresh"


def wait_guard_ready(
    paths: Dict[str, Any],
    *,
    timeout_s: float = DEFAULT_WAIT_READY_S,
    poll_s: float = 0.2,
    monotonic_fn: Any = None,
    sleep_fn: Any = None,
    require_supervisor: bool = False,
) -> bool:
    """有界轮询 guard 就绪（pidfile pid alive + heartbeat fresh；可按需要求 supervisor 活）。"""
    monotonic_fn = monotonic_fn or time.monotonic
    sleep_fn = sleep_fn or time.sleep
    deadline = monotonic_fn() + max(0.0, float(timeout_s))
    while True:
        if guard_db_ready(paths) and (
                not require_supervisor or supervisor_alive(paths)):
            return True
        if monotonic_fn() >= deadline:
            return False
        sleep_fn(poll_s)


def _terminate_recorded(path: str, *, heartbeat_path: Optional[str] = None) -> Dict[str, Any]:
    """停止一条 pidfile 记录的**精确 PID** 并删除该 pidfile（不树杀/不按名）。

    安全闸门：仅当能确认该 PID 确属本守卫（heartbeat.pid 匹配，或 cmdline 命中）
    时才 terminate；PID 被无关进程复用时**不误杀**，只清 pidfile 并如实报告。
    """
    record = _read_pidfile(path)
    if not record:
        return {"present": False, "pid": None, "wasAlive": False,
                "identityConfirmed": False, "stopped": False, "deadOrAbsent": True}
    pid = record.get("pid")
    alive = bool(pid is not None and base.pid_alive(pid))
    confirmed = False
    if alive:
        # Command-line identity is authoritative: a reused PID (e.g. Weixin) is
        # denied even if a stale heartbeat still carries that same PID number.
        identity = _pid_identity_confirmed(pid)
        if identity is True:
            confirmed = True
        elif identity is False:
            confirmed = False
        elif heartbeat_path:
            # Cannot introspect: fall back to a *fresh* heartbeat owned by this pid.
            heartbeat = base.read_json(heartbeat_path)
            if heartbeat and base._int_or_none(heartbeat.get("pid")) == base._int_or_none(pid):
                as_of = base._int_or_none(heartbeat.get("asOfMs"))
                if as_of is not None and (base.now_ms() - as_of) <= 60_000:
                    confirmed = True
    stopped = bool(confirmed and base.terminate_pid(pid))
    try:
        os.remove(path)
    except OSError:
        pass
    return {
        "present": True,
        "pid": pid,
        "wasAlive": alive,
        "identityConfirmed": bool(confirmed),
        "stopped": stopped,
        "deadOrAbsent": (not base.pid_alive(pid)) if alive else True,
        "reason": (
            "stopped exact recorded pid"
            if confirmed
            else ("pid not alive" if not alive else "identity unconfirmed; refused to kill unrelated pid")
        ),
    }


# ---------------------------------------------------------------------------
# 参数转发
# ---------------------------------------------------------------------------


def _effective_scope(args: argparse.Namespace) -> Optional[str]:
    return getattr(args, "scope", None) or getattr(args, "scope_directory", None) or None


def _forwarded_args(args: argparse.Namespace) -> List[str]:
    """构造转发给 `f34_eureka_guard.py` 的参数（不含 launcher-only 开关）。"""
    out: List[str] = [
        "--lease", str(args.lease),
        "--events", str(args.events),
        "--heartbeat", str(args.heartbeat),
        "--pidfile", str(args.pidfile),
        "--log", str(args.log),
        "--window-ms", str(args.window_ms),
        "--tick-ms", str(args.tick_ms),
        "--stale-factor", str(args.stale_factor),
        "--canonical-port", str(args.canonical_port),
        "--kernel-protocol", str(getattr(args, "kernel_protocol", "auto")),
        "--root-mode", str(args.root_mode),
        "--max-root-attempts", str(args.max_root_attempts),
        "--max-sessions", str(getattr(args, "max_sessions", 4096)),
        "--max-iterations", str(args.max_iterations),
        "--deadline-s", str(args.deadline_s),
        "--rss-limit-mb", str(args.rss_limit_mb),
        "--min-avail-mb", str(args.min_avail_mb),
        "--bridge-sidecar", str(args.bridge_sidecar),
        "--bridge-timeout", str(args.bridge_timeout),
    ]
    scope = _effective_scope(args)
    if scope:
        out += ["--scope-directory", str(scope)]
    if getattr(args, "grace_ms", None) is not None:
        out += ["--grace-ms", str(args.grace_ms)]
    if getattr(args, "confirm_ms", None) is not None:
        out += ["--confirm-ms", str(args.confirm_ms)]
    if getattr(args, "scope_project_id", None):
        out += ["--scope-project-id", str(args.scope_project_id)]
    if getattr(args, "root_session_id", None):
        out += ["--root-session-id", str(args.root_session_id)]
    for value in getattr(args, "agents_db", None) or ():
        out += ["--agents-db", str(value)]
    if getattr(args, "main_action_sidecar", None):
        out += ["--main-action-sidecar", str(args.main_action_sidecar)]
    if getattr(args, "main_action_timeout", None) is not None:
        out += ["--main-action-timeout", str(args.main_action_timeout)]
    if getattr(args, "eureka_agent", None):
        out += ["--eureka-agent", str(args.eureka_agent)]
    if getattr(args, "repacing_retry_ms", None) is not None:
        out += ["--repacing-retry-ms", str(args.repacing_retry_ms)]
    if getattr(args, "no_stream", False):
        out += ["--no-stream"]
    if getattr(args, "allow_missing_stream", False):
        out += ["--allow-missing-stream"]
    if getattr(args, "dry_run", False):
        out += ["--dry-run"]
    if getattr(args, "no_main_action", False):
        out += ["--no-main-action"]
    if getattr(args, "no_repacing", False):
        out += ["--no-repacing"]
    if getattr(args, "no_parent_fallback", False):
        out += ["--no-parent-fallback"]
    if getattr(args, "no_session_mapping", False):
        out += ["--no-session-mapping"]
    if getattr(args, "no_agents_db_auto", False):
        out += ["--no-agents-db-auto"]
    if getattr(args, "agents_db_auto", False):
        out += ["--agents-db-auto"]
    if getattr(args, "state", None):
        out += ["--state", str(args.state)]
    if getattr(args, "inventory_refresh_ms", None) is not None:
        out += ["--inventory-refresh-ms", str(args.inventory_refresh_ms)]
    if getattr(args, "max_response_bytes", None) is not None:
        out += ["--max-response-bytes", str(args.max_response_bytes)]
    if getattr(args, "incomplete_read_retries", None) is not None:
        out += ["--incomplete-read-retries", str(args.incomplete_read_retries)]
    if getattr(args, "once", False):
        out += ["--once"]
        out += ["--warmup-ms", str(getattr(args, "warmup_ms", 2000))]
    return out


def build_guard_command(
    args: argparse.Namespace, *, python: Optional[str] = None,
    launcher_script: Optional[str] = None, as_supervisor: bool = False,
) -> List[str]:
    """detached 子进程命令：supervisor（默认）或 `--hold-run`（诊断/重启子叶）。"""
    mode_flag = "--supervise" if as_supervisor else "--hold-run"
    return [
        python or sys.executable,
        "-u",
        launcher_script or THIS_SCRIPT,
        mode_flag,
    ] + _forwarded_args(args)


def build_detached_popen_kwargs(
    *,
    env: Dict[str, str],
    stdout_handle: Any,
    stderr_handle: Any,
    cwd: Optional[str] = None,
) -> Dict[str, Any]:
    return {
        "cwd": cwd or WORKSPACE_ROOT,
        "env": env,
        "stdin": subprocess.DEVNULL,
        "stdout": stdout_handle,
        "stderr": stderr_handle,
        "creationflags": DETACHED_FLAGS,
        "close_fds": True,
    }


def build_env() -> Dict[str, str]:
    env = dict(os.environ)
    modules_dir = os.path.dirname(HERE)
    existing = env.get("PYTHONPATH", "")
    parts = [modules_dir] + [p for p in existing.split(os.pathsep) if p]
    env["PYTHONPATH"] = os.pathsep.join(parts)
    env.setdefault("PYTHONUNBUFFERED", "1")
    return env


# ---------------------------------------------------------------------------
# status / stop
# ---------------------------------------------------------------------------


def _read_pidfile(path: str) -> Optional[dict]:
    return base.read_json(path)


def status(paths: Dict[str, Any], *, json_output: bool = False, quiet: bool = False) -> int:
    pidfile = _read_pidfile(paths["pidfile"])
    freshness = base.check_freshness(
        paths["heartbeat"],
        tick_ms=paths["tick_ms"],
        stale_factor=paths["stale_factor"],
    )
    heartbeat = base.read_json(paths["heartbeat"]) or {}
    running = bool(pidfile and base.pid_alive(pidfile.get("pid")))
    sp_path = paths.get("supervisor_pidfile") or supervisor_pidfile(paths["pidfile"])
    sp_record = _read_pidfile(sp_path)
    supervisor_pid = sp_record.get("pid") if sp_record else None
    supervisor_alive_flag = bool(sp_record and supervisor_alive(paths))
    bridge_port = None
    sidecar = paths.get("bridge_sidecar")
    if sidecar:
        record = base.read_json(sidecar) or {}
        bridge_port = record.get("bridgePort")
    result = {
        "running": running,
        "pid": pidfile.get("pid") if pidfile else None,
        "pidfile": paths["pidfile"],
        "freshness": freshness,
        "heartbeatPath": paths["heartbeat"],
        "supervisorPid": supervisor_pid,
        "supervisorAlive": supervisor_alive_flag,
        "supervisorPidfile": sp_path,
        "kernelBaseUrl": heartbeat.get("kernelBaseUrl"),
        "bridgePort": bridge_port,
    }
    if json_output and not quiet:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif not quiet:
        print(
            "running=%s pid=%s freshness=%s (%s)"
            % (running, result["pid"], freshness["state"], freshness["reason"])
        )
    return 0 if (running and freshness["state"] == "fresh") else 2


def stop(pidfile_path: str, *, json_output: bool = False,
         supervisor_pidfile_path: Optional[str] = None,
         heartbeat_path: Optional[str] = None) -> int:
    """精确停止：**先 supervisor 再 guard**（只按 pidfile 记录的精确 PID）。"""
    sp_path = supervisor_pidfile_path or supervisor_pidfile(pidfile_path)
    # supervisor has no heartbeat; identity confirmed via cmdline.
    sup = _terminate_recorded(sp_path)
    # guard identity confirmed via its heartbeat (falls back to cmdline).
    guard = _terminate_recorded(pidfile_path, heartbeat_path=heartbeat_path)
    had_any = bool(sup["present"] or guard["present"])
    ok = bool(sup["deadOrAbsent"] and guard["deadOrAbsent"])
    result = {
        "stopped": had_any and ok,
        "stoppedSupervisor": sup["stopped"],
        "stoppedGuard": guard["stopped"],
        "supervisorPid": sup["pid"],
        "guardPid": guard["pid"],
        "order": ["supervisor", "guard"],
        "pidfile": pidfile_path,
        "supervisorPidfile": sp_path,
        "reason": ("stopped supervisor then guard"
                   if had_any and ok else
                   ("pidfile missing" if not had_any else "stop incomplete")),
    }
    print(json.dumps(result, ensure_ascii=False) if json_output else result["reason"])
    if not had_any:
        return 2
    return 0 if ok else 1


# ---------------------------------------------------------------------------
# --hold-run：持锁运行守卫（真正的单例点）
# ---------------------------------------------------------------------------


def _run_guard_inprocess(argv: Sequence[str]) -> int:
    return int(guard_mod.main(list(argv)) or 0)


def hold_run(
    args: argparse.Namespace,
    *,
    lock_factory: Any = None,
    run_fn: Any = None,
    subprocess_run: Any = None,
    python: Optional[str] = None,
) -> int:
    """获取跨进程锁后运行守卫；拿不到锁 → 返回 3（`already_running`）。"""
    lock = (lock_factory or CrossProcessLock)(args.shared_lock)
    if not lock.acquire(blocking=False):
        payload = {
            "state": "already_running",
            "reason": "f34_shared.lock held by another eureka guard",
            "lockPath": args.shared_lock,
        }
        print(json.dumps(payload, ensure_ascii=False) if getattr(args, "json", False)
              else payload["reason"])
        return ALREADY_RUNNING_EXIT
    try:
        argv = _forwarded_args(args)
        guard_script = getattr(args, "guard_script", None)
        if guard_script:
            runner = subprocess_run or subprocess.run
            proc = runner(
                [python or sys.executable, "-u", str(guard_script)] + argv,
                cwd=WORKSPACE_ROOT,
                env=build_env(),
                stdin=subprocess.DEVNULL,
                capture_output=False,
            )
            return int(getattr(proc, "returncode", 0) or 0)
        guard_module = getattr(args, "guard_module", None)
        if guard_module:
            module = importlib.import_module(str(guard_module))
            return int(module.main(argv) or 0)
        return (run_fn or _run_guard_inprocess)(argv)
    finally:
        lock.release()


# ---------------------------------------------------------------------------
# detached launch
# ---------------------------------------------------------------------------


def _write_pidfile(path: str, payload: Dict[str, Any]) -> bool:
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    return bool(base.atomic_write_json(path, payload))


def launch_detached(
    args: argparse.Namespace,
    *,
    popen_factory: Any = None,
    wait_ready_s: float = 0.0,
    python: Optional[str] = None,
    as_supervisor: Optional[bool] = None,
    readiness_fn: Any = None,
) -> Dict[str, Any]:
    """拉起 supervisor（默认）或裸 guard；就绪以 pidfile+heartbeat 为准。"""
    as_supervisor = launch_mode(as_supervisor, args)
    sp_path = supervisor_pidfile(args.pidfile)
    force = bool(getattr(args, "force", False))
    shared_lock = getattr(args, "shared_lock", None)
    paths = _paths_from_args(args)

    if as_supervisor:
        sp_record = _read_pidfile(sp_path)
        if sp_record and supervisor_alive(paths):
            if not force:
                return {
                    "launched": False,
                    "reason": "already_running",
                    "pid": sp_record.get("pid"),
                    "supervisorPid": sp_record.get("pid"),
                    "pidfile": args.pidfile,
                    "supervisorPidfile": sp_path,
                }
            _terminate_recorded(sp_path)
            _terminate_recorded(args.pidfile, heartbeat_path=paths["heartbeat"])

    guard_record = _read_pidfile(args.pidfile)
    if guard_record and guard_db_ready(paths):
        # Live & fresh guard -> honour singleton. A stale pidfile (dead / reused
        # PID / stale heartbeat) falls through so respawn is not blocked.
        if not force:
            return {
                "launched": False,
                "reason": "already_running",
                "pid": guard_record.get("pid"),
                "pidfile": args.pidfile,
                "supervisorPidfile": sp_path,
            }
        _terminate_recorded(args.pidfile, heartbeat_path=paths["heartbeat"])

    if lock_is_held(shared_lock):
        # 活 pidfile 已在上方拦截；此刻锁被占但无活 pidfile = 竞争/残留，
        # 不得盲目 spawn（否则子进程 exit 3 但 ensure 又假 ok）。
        return {
            "launched": False,
            "reason": LOCK_HELD_NO_PIDFILE,
            "pid": None,
            "pidfile": args.pidfile,
            "lockPath": shared_lock,
            "supervisorPidfile": sp_path,
        }

    command = build_guard_command(
        args, python=python, as_supervisor=as_supervisor)
    os.makedirs(os.path.dirname(os.path.abspath(args.log)) or ".", exist_ok=True)
    stdout_path = args.events + ".stdout.log"
    stderr_path = args.events + ".stderr.log"
    out = open(stdout_path, "a", encoding="utf-8")
    err = open(stderr_path, "a", encoding="utf-8")
    try:
        kwargs = build_detached_popen_kwargs(env=build_env(), stdout_handle=out, stderr_handle=err)
        factory = popen_factory or subprocess.Popen
        proc = factory(command, **kwargs)
    finally:
        out.close()
        err.close()

    pid = getattr(proc, "pid", None)
    if as_supervisor and pid is not None:
        _write_pidfile(sp_path, {
            "schemaVersion": base.SCHEMA_VERSION,
            "kind": "f34e_supervisor_pidfile",
            "pid": pid,
            "startedAtMs": base.now_ms(),
            "guardPidfile": args.pidfile,
        })

    result: Dict[str, Any] = {
        "launched": True,
        "reason": "spawned_detached",
        "pid": pid,
        "supervisor": as_supervisor,
        "pidfile": args.pidfile,
        "supervisorPidfile": sp_path,
        "lockPath": shared_lock,
        "command": command,
        "stdout": stdout_path,
        "stderr": stderr_path,
    }
    if wait_ready_s > 0:
        paths = _paths_from_args(args)
        if readiness_fn is not None:
            ready = readiness_fn(paths, timeout_s=float(wait_ready_s))
        else:
            ready = wait_guard_ready(
                paths, timeout_s=float(wait_ready_s),
                require_supervisor=as_supervisor)
        result["ready"] = bool(ready)
        result["reason"] = "ready" if ready else SPAWNED_NOT_READY
    return result


def ensure_guard(
    *,
    args: argparse.Namespace,
    wait_ready_s: float = DEFAULT_WAIT_READY_S,
    python: Optional[str] = None,
    probe_fn: Any = None,
    launch_fn: Any = None,
    readiness_fn: Any = None,
) -> Dict[str, Any]:
    """ensure-only：复用活守卫 / supervisor；否则拉起并**独立复核就绪**。"""
    paths = _paths_from_args(args)
    ready_fn = readiness_fn or wait_guard_ready
    probe = probe_fn(paths) if probe_fn else status(paths, quiet=True)
    if isinstance(probe, dict):
        alive = bool(probe.get("alive"))
        pid = probe.get("pid")
    else:
        alive = probe == 0
        pidfile = _read_pidfile(args.pidfile) or {}
        pid = pidfile.get("pid")
    if alive:
        return {"ok": True, "guardPid": pid, "reason": "already_running"}

    launch = launch_fn or launch_detached
    result = launch(args, wait_ready_s=wait_ready_s, python=python)
    reason = str(result.get("reason") or "")
    guard_pid = result.get("pid") or result.get("guardPid")
    ready = bool(result.get("ready")) or reason == "ready"

    if bool(result.get("launched")) and ready:
        return {"ok": True, "guardPid": guard_pid, "reason": "ready", "launch": result}

    if reason in ("already_running", SPAWNED_NOT_READY) or bool(result.get("launched")):
        # 并发双启：子进程可能 exit 3，但另一 guard/supervisor 已就绪 → 转 probe。
        if ready_fn(paths, timeout_s=float(wait_ready_s)):
            probe2 = probe_fn(paths) if probe_fn else None
            pid2 = (probe2 or {}).get("pid") if isinstance(probe2, dict) else None
            return {"ok": True, "guardPid": pid2 or guard_pid,
                    "reason": "already_running", "launch": result}

    reason_out = reason or ("ok" if ready else SPAWNED_NOT_READY)
    return {"ok": False, "guardPid": guard_pid, "reason": reason_out, "launch": result}


# ---------------------------------------------------------------------------
# watch（有界外部守护）
# ---------------------------------------------------------------------------


def _effective_min_avail_mb(args: argparse.Namespace) -> int:
    """min_avail_mb 统一默认 = base.DEFAULT_MIN_AVAIL_MB（3072）；0 合法表示禁用。"""
    value = getattr(args, "min_avail_mb", None)
    if value is None:
        return int(base.DEFAULT_MIN_AVAIL_MB)
    return int(value)


def watch(
    args: argparse.Namespace,
    *,
    status_fn: Any = None,
    launch_fn: Any = None,
    sleep_fn: Any = None,
    monotonic_fn: Any = None,
    avail_probe: Any = None,
) -> int:
    """freshness 失明/进程死亡 → 精确重启（最多 N 次），有界 deadline/iterations。

    资源门 stop（`resource_guard_stop`）不等同 crash：不计 crash 配额，进入有界退避，
    每轮读 avail；`avail >= min_avail_mb` 才重启。退避超上限 → 显式退出（保留诊断）。
    """
    status_fn = status_fn or (lambda paths: status(paths, quiet=True))
    launch_fn = launch_fn or (
        lambda a, **kw: launch_detached(a, as_supervisor=False, **kw))
    sleep_fn = sleep_fn or time.sleep
    monotonic_fn = monotonic_fn or time.monotonic
    avail_probe = avail_probe or base.system_avail_mb
    paths = _paths_from_args(args)
    writer = base.JsonlWriter(args.events + ".watch.jsonl")
    min_avail_mb = _effective_min_avail_mb(args)
    deadline = (
        monotonic_fn() + float(args.watch_deadline_s) if args.watch_deadline_s else None
    )
    misses = 0
    restarts = 0
    iterations = 0
    crash_backoff_base_s = max(
        0.05,
        float(
            getattr(args, "watch_crash_backoff_s", DEFAULT_WATCH_CRASH_BACKOFF_S)
            or DEFAULT_WATCH_CRASH_BACKOFF_S
        ),
    )
    crash_backoff_max_s = max(
        crash_backoff_base_s,
        float(
            getattr(
                args,
                "watch_crash_backoff_max_s",
                DEFAULT_WATCH_CRASH_BACKOFF_MAX_S,
            )
            or DEFAULT_WATCH_CRASH_BACKOFF_MAX_S
        ),
    )
    crash_backoff_s = crash_backoff_base_s
    healthy_reset_s = max(
        0.05,
        float(
            getattr(
                args,
                "watch_healthy_reset_s",
                DEFAULT_WATCH_HEALTHY_RESET_S,
            )
            or DEFAULT_WATCH_HEALTHY_RESET_S
        ),
    )
    healthy_since: Optional[float] = None
    try:
        while True:
            if deadline is not None and monotonic_fn() >= deadline:
                writer.append({"kind": "watch_stopped", "reason": "deadline"})
                return 0
            if args.watch_max_iterations and iterations >= args.watch_max_iterations:
                writer.append({"kind": "watch_stopped", "reason": "max_iterations"})
                return 0
            iterations += 1
            healthy = status_fn(paths) == 0
            if healthy:
                misses = 0
                if healthy_since is None:
                    healthy_since = monotonic_fn()
                # 连续稳定健康足够久才清 crash 退避；短暂恢复不误清（G4/R-F04）。
                if monotonic_fn() - healthy_since >= healthy_reset_s:
                    crash_backoff_s = crash_backoff_base_s
            else:
                healthy_since = None
                misses += 1
            if misses >= max(1, args.watch_miss_threshold):
                stop_reason = _resource_stop_reason(paths)
                if stop_reason:
                    # Resource-gate stop: NOT a crash. Back off until avail recovers.
                    writer.append(
                        {
                            "kind": "resource_stop_detected",
                            "reason": stop_reason,
                            "availMb": avail_probe(),
                            "minAvailMb": min_avail_mb,
                        }
                    )
                    if not _resource_backoff(
                        args,
                        paths,
                        writer,
                        status_fn=status_fn,
                        avail_probe=avail_probe,
                        sleep_fn=sleep_fn,
                        monotonic_fn=monotonic_fn,
                        cause=stop_reason,
                    ):
                        writer.append(
                            {
                                "kind": "watch_resource_exhausted",
                                "restarts": restarts,
                                "misses": misses,
                                "reason": (
                                    "resource gate not recovered within bound; "
                                    "supervisor keeping diagnostics (no crash budget consumed)"
                                ),
                            }
                        )
                        return 1
                    # Resume: guard already stopped, so relaunch WITHOUT force
                    # (never delete/touch unrelated pidfiles) and WITHOUT crash budget.
                    relaunch = copy.copy(args)
                    relaunch.force = False
                    result = launch_fn(
                        relaunch, wait_ready_s=WATCH_RESPAWN_WAIT_S, python=args.python
                    )
                    misses = 0
                    writer.append(
                        {
                            "kind": "watch_respawn",
                            "attempt": restarts,
                            "crash": False,
                            "resource_backoff": True,
                            "result": result,
                        }
                    )
                else:
                    # Ordinary crash: existing bounded restart semantics.
                    if restarts >= max(0, args.watch_max_restarts):
                        writer.append(
                            {
                                "kind": "watch_exhausted",
                                "restarts": restarts,
                                "misses": misses,
                                "reason": "restart budget exhausted (detector remains blind; human action required)",
                            }
                        )
                        return 1
                    backoff_s = crash_backoff_s
                    writer.append(
                        {
                            "kind": "watch_crash_backoff",
                            "restart": restarts + 1,
                            "backoffS": round(backoff_s, 3),
                            "maxBackoffS": round(crash_backoff_max_s, 3),
                            "reason": "guard_crash_backoff",
                        }
                    )
                    sleep_fn(backoff_s)
                    forced = copy.copy(args)
                    forced.force = True
                    result = launch_fn(forced, wait_ready_s=WATCH_RESPAWN_WAIT_S,
                                       python=args.python)
                    restarts += 1
                    misses = 0
                    crash_backoff_s = min(crash_backoff_max_s, backoff_s * 2.0)
                    writer.append(
                        {"kind": "watch_respawn", "attempt": restarts,
                         "crash": True, "backoffS": round(backoff_s, 3),
                         "result": result}
                    )
            sleep_fn(max(0.05, float(args.watch_interval_s)))
    except KeyboardInterrupt:
        writer.append({"kind": "watch_stopped", "reason": "keyboard_interrupt"})
        return 0


def _resource_stop_reason(paths: Dict[str, Any]) -> Optional[str]:
    """Detect a guard exit caused by the resource gate (fail-closed stop).

    The guard's ``run()`` finally writes heartbeat
    ``{state:"stopped", stopReason:"resource_guard:..."}`` before releasing its
    pidfile. A detached supervisor cannot see the child's exit code, so this
    heartbeat is the durable classification signal.
    """
    heartbeat = base.read_json(paths["heartbeat"]) or {}
    reason = str(heartbeat.get("stopReason") or "")
    if reason.startswith("resource_guard:"):
        return reason
    return None


def _resource_backoff(
    args: argparse.Namespace,
    paths: Dict[str, Any],
    writer: Any,
    *,
    status_fn: Any,
    avail_probe: Any,
    sleep_fn: Any,
    monotonic_fn: Any,
    cause: str,
) -> bool:
    """Bounded wait until ``avail >= min_avail_mb``. Returns True to resume.

    Loop is deadline-bounded (``resource_backoff_max_s``) and re-reads avail each
    round; on give-up it emits ``resource_backoff_timeout`` and returns False.
    """
    min_mb = _effective_min_avail_mb(args)
    step_s = max(
        0.05,
        float(
            getattr(args, "resource_backoff_s", DEFAULT_RESOURCE_BACKOFF_S)
            or DEFAULT_RESOURCE_BACKOFF_S
        ),
    )
    max_s = max(
        step_s,
        float(
            getattr(args, "resource_backoff_max_s", DEFAULT_RESOURCE_BACKOFF_MAX_S)
            or DEFAULT_RESOURCE_BACKOFF_MAX_S
        ),
    )
    start = monotonic_fn()
    attempt = 0
    while True:
        if status_fn(paths) == 0:
            writer.append(
                {
                    "kind": "resource_backoff_resume",
                    "reason": "guard_already_running",
                    "availMb": avail_probe(),
                    "minAvailMb": min_mb,
                    "elapsedS": round(monotonic_fn() - start, 3),
                    "cause": cause,
                }
            )
            return True
        avail = avail_probe()
        elapsed = monotonic_fn() - start
        writer.append(
            {
                "kind": "resource_backoff_wait",
                "attempt": attempt,
                "availMb": avail,
                "minAvailMb": min_mb,
                "elapsedS": round(elapsed, 3),
                "cause": cause,
            }
        )
        if avail is not None and int(avail) >= min_mb:
            writer.append(
                {
                    "kind": "resource_backoff_resume",
                    "attempt": attempt,
                    "availMb": avail,
                    "minAvailMb": min_mb,
                    "elapsedS": round(elapsed, 3),
                    "cause": cause,
                }
            )
            return True
        if elapsed >= max_s:
            writer.append(
                {
                    "kind": "resource_backoff_timeout",
                    "attempt": attempt,
                    "availMb": avail,
                    "minAvailMb": min_mb,
                    "elapsedS": round(elapsed, 3),
                    "cause": cause,
                }
            )
            return False
        sleep_fn(step_s)
        attempt += 1


def _release_pidfile_if_self(path: str) -> None:
    record = _read_pidfile(path)
    if record and base._int_or_none(record.get("pid")) == os.getpid():
        try:
            os.remove(path)
        except OSError:
            pass


def supervise(
    args: argparse.Namespace,
    *,
    watch_fn: Any = None,
    launch_fn: Any = None,
) -> int:
    """产品自愈 supervisor：单例 pidfile + 首启 guard + 有界 watch 循环。

    supervisor 自身**不持有** `f34_shared.lock`（由 guard 子进程持有），
    因此不会阻塞 guard 的单例；只用独立 supervisor pidfile 防重复 supervisor。
    """
    sp_path = supervisor_pidfile(args.pidfile)
    existing = _read_pidfile(sp_path)
    if (existing and supervisor_alive(_paths_from_args(args))
            and base._int_or_none(existing.get("pid")) != os.getpid()):
        payload = {"state": "already_running", "reason": "supervisor already running",
                   "supervisorPid": existing.get("pid"), "supervisorPidfile": sp_path}
        print(json.dumps(payload, ensure_ascii=False) if getattr(args, "json", False)
              else payload["reason"])
        return ALREADY_RUNNING_EXIT
    _write_pidfile(sp_path, {
        "schemaVersion": base.SCHEMA_VERSION,
        "kind": "f34e_supervisor_pidfile",
        "pid": os.getpid(),
        "startedAtMs": base.now_ms(),
        "guardPidfile": args.pidfile,
    })
    guard_launch = launch_fn or (
        lambda a, **kw: launch_detached(a, as_supervisor=False, **kw))
    try:
        if not guard_db_ready(_paths_from_args(args)):
            guard_launch(args, wait_ready_s=SUPERVISOR_INITIAL_WAIT_S,
                         python=getattr(args, "python", None))
        return (watch_fn or watch)(args, launch_fn=guard_launch)
    finally:
        _release_pidfile_if_self(sp_path)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def make_args(**overrides: Any) -> argparse.Namespace:
    """构造带守卫默认值的 Namespace（供 start_dev ensure 组装参数）。"""
    args = _build_parser().parse_args([])
    for key, value in overrides.items():
        setattr(args, key, value)
    return args


def _build_parser() -> argparse.ArgumentParser:
    parser = guard_mod._build_parser()
    parser.description = "F34-E eureka hang guard detached launcher (cross-process singleton)"
    # `--scope` 是 spec 冻结 CLI 名；转发时映射到守卫的 `--scope-directory`。
    parser.add_argument("--scope", default=None, help="workspace scope root (alias of --scope-directory)")
    parser.add_argument("--shared-lock", default=DEFAULT_SHARED_LOCK_PATH,
                        help="cross-process singleton lock (f34_shared.lock)")
    parser.add_argument("--python", default=None, help="python executable (default: sys.executable)")
    parser.add_argument("--force", action="store_true", help="stop exact recorded pid then relaunch")
    parser.add_argument("--wait-ready", type=float, default=0.0)
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--stop", action="store_true")
    parser.add_argument("--run-foreground", action="store_true")
    parser.add_argument("--hold-run", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--supervise", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--no-watch", action="store_true",
                        help="诊断：直接拉起裸 guard（不启用 --watch supervisor 自愈）")
    parser.add_argument("--guard-script", default=None, help=argparse.SUPPRESS)
    parser.add_argument("--guard-module", default=None, help=argparse.SUPPRESS)
    parser.add_argument("--watch", action="store_true", help="bounded external freshness watchdog")
    parser.add_argument("--watch-interval-s", type=float, default=DEFAULT_WATCH_INTERVAL_S)
    parser.add_argument("--watch-miss-threshold", type=int, default=DEFAULT_WATCH_MISS_THRESHOLD)
    parser.add_argument("--watch-max-restarts", type=int, default=5)
    parser.add_argument("--watch-deadline-s", type=float, default=0.0)
    parser.add_argument("--watch-max-iterations", type=int, default=0)
    parser.add_argument("--resource-backoff-s", type=float, default=DEFAULT_RESOURCE_BACKOFF_S)
    parser.add_argument("--resource-backoff-max-s", type=float, default=DEFAULT_RESOURCE_BACKOFF_MAX_S)
    parser.add_argument(
        "--watch-crash-backoff-s",
        type=float,
        default=DEFAULT_WATCH_CRASH_BACKOFF_S,
        help="supervisor crash respawn initial backoff (exponential)",
    )
    parser.add_argument(
        "--watch-crash-backoff-max-s",
        type=float,
        default=DEFAULT_WATCH_CRASH_BACKOFF_MAX_S,
        help="supervisor crash respawn backoff cap",
    )
    parser.add_argument(
        "--watch-healthy-reset-s",
        type=float,
        default=DEFAULT_WATCH_HEALTHY_RESET_S,
        help="continuous-healthy seconds required before clearing crash backoff",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = _build_parser().parse_args(argv)
    paths = {
        "pidfile": args.pidfile,
        "heartbeat": args.heartbeat,
        "tick_ms": args.tick_ms,
        "stale_factor": args.stale_factor,
        "bridge_sidecar": args.bridge_sidecar,
    }
    if args.status:
        return status(paths, json_output=args.json)
    if args.stop:
        return stop(args.pidfile, json_output=args.json, heartbeat_path=args.heartbeat)
    if args.supervise:
        return supervise(args)
    if args.watch:
        return watch(args)
    if args.hold_run or args.run_foreground:
        return hold_run(args)

    result = launch_detached(args, wait_ready_s=max(0.0, args.wait_ready), python=args.python)
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else result.get("reason"))
    if not result.get("launched"):
        return ALREADY_RUNNING_EXIT if result.get("reason") == "already_running" else 1
    if "ready" in result and not result["ready"]:
        return 4
    return 0


if __name__ == "__main__":
    sys.exit(main())
