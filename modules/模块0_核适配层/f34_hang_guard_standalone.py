# -*- coding: utf-8 -*-
"""F34-D 看护器独立 launcher（全脱离、无窗、单实例）。

纪律（AGENTS §4.16 / B0 §5.1）
-----------------------------
- spawn 子进程带 `DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW`，
  `stdin=DEVNULL`、stdout/stderr 重定向文件、`close_fds=True`，launcher 自身秒退；
- 单实例由看护器自己的 pidfile 保证；launcher 只做预检与等待；
- `--stop` 只终止 pidfile 中记录的**精确 PID**（不树杀、不按名杀）；
- 不启动核 / dev；不探测 4097+（canonical 单次探测在 detector 内）。

用法
----
    python f34_hang_guard_standalone.py --wait-ready 10
    python f34_hang_guard_standalone.py --status --json
    python f34_hang_guard_standalone.py --stop
    python f34_hang_guard_standalone.py --run-foreground --max-iterations 1 --no-stream
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional, Sequence

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import f34_hang_guard as guard_mod  # noqa: E402

WORKSPACE_ROOT = guard_mod.WORKSPACE_ROOT
GUARD_SCRIPT = os.path.join(HERE, "f34_hang_guard.py")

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


def _forwarded_args(args: argparse.Namespace) -> List[str]:
    out: List[str] = [
        "--lease", args.lease,
        "--events", args.events,
        "--heartbeat", args.heartbeat,
        "--pidfile", args.pidfile,
        "--log", args.log,
        "--window-ms", str(args.window_ms),
        "--tick-ms", str(args.tick_ms),
        "--root-mode", args.root_mode,
        "--max-root-attempts", str(args.max_root_attempts),
        "--scope-directory", args.scope_directory or "",
        "--max-iterations", str(args.max_iterations),
        "--deadline-s", str(args.deadline_s),
        "--rss-limit-mb", str(args.rss_limit_mb),
        "--min-avail-mb", str(args.min_avail_mb),
    ]
    if getattr(args, "subagent_limits", None):
        out += ["--subagent-limits", args.subagent_limits]
    if getattr(args, "grace_ms", None) is not None:
        out += ["--grace-ms", str(args.grace_ms)]
    if getattr(args, "confirm_ms", None) is not None:
        out += ["--confirm-ms", str(args.confirm_ms)]
    if args.scope_project_id:
        out += ["--scope-project-id", args.scope_project_id]
    if args.root_session_id:
        out += ["--root-session-id", args.root_session_id]
    if args.no_stream:
        out += ["--no-stream"]
    if args.allow_missing_stream:
        out += ["--allow-missing-stream"]
    if args.dry_run:
        out += ["--dry-run"]
    return out


def build_guard_command(
    args: argparse.Namespace, *, python: Optional[str] = None
) -> List[str]:
    return [python or sys.executable, "-u", GUARD_SCRIPT] + _forwarded_args(args)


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


def _read_pidfile(path: str) -> Optional[dict]:
    return guard_mod.read_json(path)


def _pid_cmdline(pid: Any) -> Optional[str]:
    try:
        import psutil  # type: ignore
    except Exception:
        return None
    try:
        return " ".join(psutil.Process(int(pid)).cmdline())
    except Exception:
        return None


def _guard_ready(paths: Dict[str, str]) -> bool:
    """Live pidfile PID + fresh heartbeat (stale pidfile must not block respawn)."""
    pidfile = _read_pidfile(paths["pidfile"])
    if not pidfile or not guard_mod.pid_alive(pidfile.get("pid")):
        return False
    freshness = guard_mod.check_freshness(
        paths["heartbeat"], tick_ms=paths["tick_ms"], stale_factor=paths["stale_factor"]
    )
    return freshness.get("state") == "fresh"


def _identity_confirmed(pid: Any, heartbeat_path: Optional[str]) -> bool:
    if pid is None or not guard_mod.pid_alive(pid):
        return False
    # Command-line identity is authoritative (a reused PID is denied even if a
    # stale heartbeat still carries the same PID number).
    cmdline = _pid_cmdline(pid)
    if cmdline is not None:
        return "f34_hang_guard" in cmdline
    # Cannot introspect: fall back to a *fresh* heartbeat owned by this pid.
    if heartbeat_path:
        heartbeat = guard_mod.read_json(heartbeat_path)
        if heartbeat and guard_mod._int_or_none(heartbeat.get("pid")) == guard_mod._int_or_none(pid):
            as_of = guard_mod._int_or_none(heartbeat.get("asOfMs"))
            if as_of is not None and (guard_mod.now_ms() - as_of) <= 60_000:
                return True
    return False


def status(paths: Dict[str, str], *, json_output: bool = False, quiet: bool = False) -> int:
    pidfile = _read_pidfile(paths["pidfile"])
    freshness = guard_mod.check_freshness(
        paths["heartbeat"], tick_ms=paths["tick_ms"], stale_factor=paths["stale_factor"]
    )
    running = bool(pidfile and guard_mod.pid_alive(pidfile.get("pid")))
    result = {
        "running": running,
        "pid": pidfile.get("pid") if pidfile else None,
        "pidfile": paths["pidfile"],
        "freshness": freshness,
        "heartbeatPath": paths["heartbeat"],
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
         heartbeat_path: Optional[str] = None) -> int:
    pidfile = _read_pidfile(pidfile_path)
    if not pidfile:
        result = {"stopped": False, "reason": "pidfile missing", "pidfile": pidfile_path}
        print(json.dumps(result, ensure_ascii=False) if json_output else result["reason"])
        return 2
    pid = pidfile.get("pid")
    if not guard_mod.pid_alive(pid):
        result = {"stopped": False, "reason": "pid not alive", "pid": pid}
        try:
            os.remove(pidfile_path)
        except OSError:
            pass
        print(json.dumps(result, ensure_ascii=False) if json_output else result["reason"])
        return 2
    if not _identity_confirmed(pid, heartbeat_path):
        # PID was reused by an unrelated process: never kill it. Clear the stale
        # pidfile and report non-silently.
        try:
            os.remove(pidfile_path)
        except OSError:
            pass
        result = {
            "stopped": False,
            "pid": pid,
            "identityConfirmed": False,
            "reason": "identity unconfirmed; refused to kill unrelated pid",
        }
        print(json.dumps(result, ensure_ascii=False) if json_output else result["reason"])
        return 1
    ok = guard_mod.terminate_pid(pid)
    if ok:
        try:
            os.remove(pidfile_path)
        except OSError:
            pass
    result = {"stopped": bool(ok), "pid": pid, "reason": "sent terminate to exact pid"}
    print(json.dumps(result, ensure_ascii=False) if json_output else result["reason"])
    return 0 if ok else 1


def watch(
    args: argparse.Namespace,
    *,
    status_fn: Any = None,
    launch_fn: Any = None,
    sleep_fn: Any = None,
    monotonic_fn: Any = None,
) -> int:
    """有界外部守护：freshness 失明/进程死亡 -> 精确重启（最多 N 次）。

    每一轮都是单发检查；`--watch-deadline-s` 到点即停（默认 0 = 常驻，
    由外部 supervisor 控制；测试必须传 deadline 或 max-iterations）。
    """
    status_fn = status_fn or (lambda paths: status(paths, quiet=True))
    launch_fn = launch_fn or launch_detached
    sleep_fn = sleep_fn or time.sleep
    monotonic_fn = monotonic_fn or time.monotonic
    paths = {
        "pidfile": args.pidfile,
        "heartbeat": args.heartbeat,
        "tick_ms": args.tick_ms,
        "stale_factor": args.stale_factor,
    }
    writer = guard_mod.JsonlWriter(args.events + ".watch.jsonl")
    deadline = (
        monotonic_fn() + float(args.watch_deadline_s) if args.watch_deadline_s else None
    )
    misses = 0
    restarts = 0
    iterations = 0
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
            misses = 0 if healthy else misses + 1
            if misses >= max(1, args.watch_miss_threshold):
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
                forced = copy.copy(args)
                forced.force = True
                result = launch_fn(forced, wait_ready_s=5.0, python=args.python)
                restarts += 1
                misses = 0
                writer.append(
                    {
                        "kind": "watch_respawn",
                        "attempt": restarts,
                        "result": result,
                    }
                )
            sleep_fn(max(0.05, float(args.watch_interval_s)))
    except KeyboardInterrupt:
        writer.append({"kind": "watch_stopped", "reason": "keyboard_interrupt"})
        return 0


def launch_detached(
    args: argparse.Namespace,
    *,
    popen_factory: Any = None,
    wait_ready_s: float = 0.0,
    python: Optional[str] = None,
) -> Dict[str, Any]:
    pidfile = _read_pidfile(args.pidfile)
    paths = {
        "pidfile": args.pidfile,
        "heartbeat": args.heartbeat,
        "tick_ms": args.tick_ms,
        "stale_factor": args.stale_factor,
    }
    if pidfile and _guard_ready(paths):
        if not args.force:
            return {
                "launched": False,
                "reason": "already_running",
                "pid": pidfile.get("pid"),
                "pidfile": args.pidfile,
            }
        # Stale-safe force: only kill if the live PID is confirmed to be ours.
        if _identity_confirmed(pidfile.get("pid"), args.heartbeat):
            guard_mod.terminate_pid(pidfile.get("pid"))
        try:
            os.remove(args.pidfile)
        except OSError:
            pass

    command = build_guard_command(args, python=python)
    os.makedirs(os.path.dirname(os.path.abspath(args.log)) or ".", exist_ok=True)
    stdout_path = args.events + ".stdout.log"
    stderr_path = args.events + ".stderr.log"
    started_ms = guard_mod.now_ms()
    out = open(stdout_path, "a", encoding="utf-8")
    err = open(stderr_path, "a", encoding="utf-8")
    try:
        kwargs = build_detached_popen_kwargs(env=build_env(), stdout_handle=out, stderr_handle=err)
        factory = popen_factory or subprocess.Popen
        proc = factory(command, **kwargs)
    finally:
        out.close()
        err.close()

    result: Dict[str, Any] = {
        "launched": True,
        "reason": "spawned_detached",
        "pid": getattr(proc, "pid", None),
        "pidfile": args.pidfile,
        "command": command,
        "stdout": stdout_path,
        "stderr": stderr_path,
    }
    if wait_ready_s > 0:
        deadline = time.monotonic() + float(wait_ready_s)
        ready = False
        while time.monotonic() < deadline:
            heartbeat = guard_mod.read_json(args.heartbeat)
            as_of = guard_mod._int_or_none(heartbeat.get("asOfMs")) if heartbeat else None
            if as_of is not None and as_of >= started_ms and guard_mod.pid_alive(result["pid"]):
                ready = True
                break
            time.sleep(0.2)
        result["ready"] = ready
        result["reason"] = "ready" if ready else "spawned_detached_not_ready"
    return result


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="F34-D hang guard detached launcher")
    parser.add_argument("--lease", default=guard_mod.DEFAULT_LEASE_PATH)
    parser.add_argument("--events", default=guard_mod.DEFAULT_EVENTS_PATH)
    parser.add_argument("--heartbeat", default=guard_mod.DEFAULT_HEARTBEAT_PATH)
    parser.add_argument("--pidfile", default=guard_mod.DEFAULT_PIDFILE_PATH)
    parser.add_argument("--log", default=guard_mod.DEFAULT_LOG_PATH)
    parser.add_argument("--subagent-limits", default=None,
                        help="subagent_limits 契约路径（缺省读 public/config_template）")
    parser.add_argument("--window-ms", type=int, default=guard_mod.DEFAULT_WINDOW_MS)
    parser.add_argument("--tick-ms", type=int, default=guard_mod.DEFAULT_TICK_MS)
    # None = 未显式指定 → 由 subagent_limits.timeouts 提供（f34 G-5）。
    parser.add_argument("--grace-ms", type=int, default=None)
    parser.add_argument("--confirm-ms", type=int, default=None)
    parser.add_argument("--stale-factor", type=int, default=guard_mod.DEFAULT_STALE_FACTOR)
    parser.add_argument("--root-mode", choices=["strict", "never"], default="strict")
    parser.add_argument("--max-root-attempts", type=int, default=guard_mod.DEFAULT_MAX_ROOT_ATTEMPTS)
    parser.add_argument("--scope-directory", default=guard_mod.WORKSPACE_ROOT)
    parser.add_argument("--scope-project-id", default=None)
    parser.add_argument("--root-session-id", default=None)
    parser.add_argument("--max-iterations", type=int, default=0)
    parser.add_argument("--deadline-s", type=float, default=0.0)
    parser.add_argument("--rss-limit-mb", type=int, default=1_024)
    parser.add_argument("--min-avail-mb", type=int, default=guard_mod.DEFAULT_MIN_AVAIL_MB)
    parser.add_argument("--no-stream", action="store_true")
    parser.add_argument("--allow-missing-stream", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--python", default=None, help="python executable (default: sys.executable)")
    parser.add_argument("--force", action="store_true", help="stop the exact recorded pid then relaunch")
    parser.add_argument("--wait-ready", type=float, default=0.0)
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--stop", action="store_true")
    parser.add_argument("--run-foreground", action="store_true")
    parser.add_argument("--watch", action="store_true", help="bounded external freshness watchdog")
    parser.add_argument("--watch-interval-s", type=float, default=15.0)
    parser.add_argument("--watch-miss-threshold", type=int, default=3)
    parser.add_argument("--watch-max-restarts", type=int, default=5)
    parser.add_argument("--watch-deadline-s", type=float, default=0.0)
    parser.add_argument("--watch-max-iterations", type=int, default=0)
    parser.add_argument("--json", action="store_true")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = _build_parser().parse_args(argv)
    paths = {"pidfile": args.pidfile, "heartbeat": args.heartbeat, "tick_ms": args.tick_ms, "stale_factor": args.stale_factor}
    if args.status:
        return status(paths, json_output=args.json)
    if args.stop:
        return stop(args.pidfile, json_output=args.json, heartbeat_path=args.heartbeat)
    if args.watch:
        return watch(args)
    if args.run_foreground:
        config = guard_mod.config_from_args(
            argparse.Namespace(
                lease=args.lease,
                event_path="/api/event",
                events=args.events,
                heartbeat=args.heartbeat,
                pidfile=args.pidfile,
                log=args.log,
                subagent_limits=args.subagent_limits,
                window_ms=args.window_ms,
                tick_ms=args.tick_ms,
                grace_ms=args.grace_ms,
                confirm_ms=args.confirm_ms,
                stale_factor=args.stale_factor,
                request_timeout=2.0,
                sse_read_timeout=15.0,
                canonical_port=guard_mod.CANONICAL_PORT,
                root_mode=args.root_mode,
                root_strict_windows=3,
                max_root_attempts=args.max_root_attempts,
                long_active_alert_ms=1_800_000,
                scope_directory=args.scope_directory or None,
                scope_project_id=args.scope_project_id,
                root_session_id=args.root_session_id,
                max_sessions=args.max_sessions,
                max_iterations=args.max_iterations,
                deadline_s=args.deadline_s,
                max_window_resolves_per_tick=20,
                rss_limit_mb=args.rss_limit_mb,
                min_avail_mb=args.min_avail_mb,
                no_stream=args.no_stream,
                allow_missing_stream=args.allow_missing_stream,
                dry_run=args.dry_run,
            )
        )
        return guard_mod.HangGuard(config).run()

    result = launch_detached(args, wait_ready_s=max(0.0, args.wait_ready), python=args.python)
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else result.get("reason"))
    if not result.get("launched"):
        return 3 if result.get("reason") == "already_running" else 1
    if "ready" in result and not result["ready"]:
        return 4
    return 0


if __name__ == "__main__":
    sys.exit(main())
