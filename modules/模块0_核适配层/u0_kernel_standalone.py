# -*- coding: utf-8 -*-
"""共享核独立 launcher（f36 B2 · W2，D1=A 显式独立启动）。

定位：把共享核看护（`kernel_guardian.py`）以**完全脱离**任一 dev / Cherry 实例树的
独立进程拉起——不挂 `start_dev`、不挂 Cherry 主进程；launcher 拉起后**立即退出**
（秒退），guard 常驻。

脱离手段（Windows）：
    creationflags = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW
    stdin = DEVNULL；stdout/stderr 重定向到 `runtime/kernel_stdout.log` /
    `kernel_stderr.log`；close_fds=True。
guard 因此不属于任何实例的控制台 / 进程组 / stdio 管道，停实例树不会连带。

    单实例：读 guard pidfile（`runtime/kernel_standalone_guard.json`）+ launcher 短锁
    （`runtime/kernel_launch.lock`）双保险；已有活 guard ⇒ 拒绝启动（exit 3），
不产生第二个 guard / 第二个核。真正运行期的单实例由 guard 自身跨进程锁保证。

运行（工程根；`PYTHONPATH` 必须含 `D:\\eureka_agent\\modules`）：
    python -m 模块0_核适配层.u0_kernel_standalone                # 全脱离拉起 guard
    python -m 模块0_核适配层.u0_kernel_standalone --status       # 只读状态
    python -m 模块0_核适配层.u0_kernel_standalone --stop         # 停 guard + 其核（精确单 PID）
    python -m 模块0_核适配层.u0_kernel_standalone --restart      # 先停再拉起
    python -m 模块0_核适配层.u0_kernel_standalone --foreground   # 前台运行 guard（调试）

测试/运维钩子：`--lease / --guard-path / --events / --stdout / --stderr / --birth-dir /
--poll-interval / --miss-threshold / --healthz-port / --env KEY=VALUE`。

纪律：不改 `bridge_guardian.py`；不写 `runtime_ports`；不按名杀进程。
测试：`test_u0_kernel_guardian.py`（fake popen；不启真实核）。
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from typing import Any, Callable, Dict, List, Optional

try:  # 包内运行（python -m 模块0_核适配层.u0_kernel_standalone）
    from . import kernel_guardian as kg
except ImportError:  # 同目录直接导入（测试 / 脚本）
    import kernel_guardian as kg  # type: ignore

_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_ROOT = os.path.dirname(_MODULES_DIR)

DETACHED_FLAGS = kg._DETACHED_FLAGS


def build_guard_command(extra_args: Optional[List[str]] = None,
                        python: Optional[str] = None) -> List[str]:
    """guard 启动命令：`<python> -m 模块0_核适配层.kernel_guardian <args...>`。"""
    return [python or sys.executable, "-m", "模块0_核适配层.kernel_guardian",
            *(extra_args or [])]


def sanitize_guard_env(base_env: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """launcher → guard 的 env：剔实例偏移族 + PYTHONPATH 指向 modules。

    guard 自身只关心共享路径；带进来的实例上下文没有任何用处，且可能污染
    guard 对核 spawn env 的消毒基线。这里提前剔除，保持两层都干净。
    """
    source = {str(k): str(v) for k, v in dict(
        base_env if base_env is not None else os.environ).items()}
    env = dict(source)
    kg._strip_instance_env(env, source)
    env["PYTHONPATH"] = _MODULES_DIR
    env.setdefault("EUREKA_PROJECT_ROOT", _ROOT)
    # 中文模块名 + 中文路径的稳定 argv/stdio 解码（本机已实证：缺 PYTHONUTF8 时
    # PowerShell 侧 `-m 模块0_...` 会乱码；launcher→guard 用 CreateProcessW 虽不受影响，
    # 仍统一固化，避免 guard 内再 spawn / 日志编码漂移）。
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def build_detached_popen_kwargs(
    *,
    env: Dict[str, str],
    stdout_handle,
    stderr_handle,
    cwd: Optional[str] = None,
) -> Dict[str, Any]:
    """全脱离 Popen 参数（纯构造，供测试逐项断言）。"""
    return {
        "cwd": cwd or _ROOT,
        "env": env,
        "stdin": subprocess.DEVNULL,
        "stdout": stdout_handle,
        "stderr": stderr_handle,
        "creationflags": DETACHED_FLAGS,
        "close_fds": True,
    }


def read_guard_record(path: str) -> Optional[dict]:
    return kg.read_json(path)


def launch_detached(
    *,
    paths: Optional[kg.GuardPaths] = None,
    guard_args: Optional[List[str]] = None,
    force: bool = False,
    wait_ready_s: float = 0.0,
    replace_stale_policy: bool = False,
    popen_factory: Optional[Callable[..., Any]] = None,
    lock_factory: Optional[Callable[[str], Any]] = None,
    pid_alive_fn: Callable[[Any], bool] = kg.pid_alive,
    now_fn: Callable[[], float] = time.time,
    sleep_fn: Callable[[float], None] = time.sleep,
    python: Optional[str] = None,
    stop_flow_fn: Optional[Callable[..., Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """全脱离拉起 guard；**不等待**（wait_ready_s>0 时仅做有界就绪确认）。

    `replace_stale_policy=True`（仅打包态冷启由 CLI `--replace-stale-policy` 开启）：
    发现活 guard 的 `resourcePolicyVersion` 缺失/低于 `kg.RESOURCE_POLICY_VERSION` 时，
    用 `kg.stop_flow` 精确停止旧 guard/核/lease（单 PID，不树杀/不按名），确认退出后
    再正常加锁/拉起新 guard；停止失败/仍活 ⇒ `legacy_guard_stop_failed`（不 spawn
    第二个 guardian）。已是新策略版本的活 guard 仍按 `already_running` 处理。

    Returns:
        {"launched": bool, "reason": str, "guardPid": Optional[int],
         "guardPath": str, "command": list[str]}
    """
    paths = paths or kg.GuardPaths()
    command = build_guard_command(guard_args, python=python)

    record = read_guard_record(paths.guard_record)
    if record:
        old_pid = record.get("pid")
        live_guard = bool(
            old_pid and pid_alive_fn(old_pid) and not force
            and kg._looks_like_guard(int(old_pid)))
        if live_guard:
            raw_policy = record.get("resourcePolicyVersion")
            try:
                current_policy = int(raw_policy) if raw_policy is not None else 0
            except (TypeError, ValueError):
                current_policy = 0
            if (not replace_stale_policy
                    or current_policy >= kg.RESOURCE_POLICY_VERSION):
                return {"launched": False, "reason": "already_running",
                        "guardPid": int(old_pid),
                        "guardPath": paths.guard_record,
                        "command": command}
            stop_fn = stop_flow_fn or kg.stop_flow
            try:
                stop_result = stop_fn(
                    paths,
                    pid_alive_fn=pid_alive_fn,
                    wait_pid_dead_fn=lambda pid: kg.wait_pid_dead(
                        pid, 2.0, alive_fn=pid_alive_fn),
                ) or {}
            except Exception as exc:
                return {"launched": False, "reason": "legacy_guard_stop_failed",
                        "guardPid": int(old_pid),
                        "guardPath": paths.guard_record,
                        "command": command,
                        "stopError": repr(exc)[:300]}
            still_alive = bool(pid_alive_fn(old_pid))
            kernel_pid = stop_result.get("kernelPid")
            if isinstance(kernel_pid, int) and pid_alive_fn(kernel_pid):
                still_alive = True
            if still_alive:
                return {"launched": False, "reason": "legacy_guard_stop_failed",
                        "guardPid": int(old_pid),
                        "guardPath": paths.guard_record,
                        "command": command,
                        "stopResult": stop_result}
        else:
            # 陈旧 pidfile：guard 会在启动时自行清理；这里先移除，缩短窗口
            kg.remove_file(paths.guard_record)

    try:
        lock = (lock_factory or kg._default_lock_factory)(paths.launch_lock)
        acquired = bool(lock.acquire())
    except Exception as exc:
        return {"launched": False, "reason": "lock_error:%r" % (exc,),
                "guardPid": None, "guardPath": paths.guard_record,
                "command": command}
    if not acquired:
        return {"launched": False, "reason": "launch_in_progress",
                "guardPid": None, "guardPath": paths.guard_record,
                "command": command}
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
            proc = factory(command, **kwargs)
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
                rec = read_guard_record(paths.guard_record)
                if rec and rec.get("pid") == guard_pid and pid_alive_fn(guard_pid):
                    ready = True
                    break
                sleep_fn(0.2)
        return {
            "launched": True,
            "reason": "ready" if ready else "spawned_detached",
            "guardPid": guard_pid,
            "guardPath": paths.guard_record,
            "command": command,
            "guardStdout": paths.guard_stdout,
            "guardStderr": paths.guard_stderr,
            "kernelStdout": paths.stdout,
            "kernelStderr": paths.stderr,
            "ready": ready,
        }
    except Exception as exc:  # launcher 必须秒退并显式失败
        return {"launched": False, "reason": "spawn_error:%r" % (exc,),
                "guardPid": None, "guardPath": paths.guard_record,
                "command": command}
    finally:
        try:
            lock.release()
        except Exception:
            pass


# ---- CLI --------------------------------------------------------------------


def _parse_env_pairs(pairs: Optional[List[str]]) -> Dict[str, str]:
    env: Dict[str, str] = {}
    for item in pairs or []:
        if "=" not in item:
            raise SystemExit("--env 须为 KEY=VALUE: %r" % item)
        key, value = item.split("=", 1)
        env[key] = value
    return env


def _paths_from_args(args: argparse.Namespace) -> kg.GuardPaths:
    return kg.GuardPaths(
        lease=args.lease or os.environ.get("EUREKA_KERNEL_LEASE_PATH") or kg.DEFAULT_LEASE_PATH,
        guard_record=(args.guard_path or os.environ.get(
            "EUREKA_KERNEL_STANDALONE_GUARD_PATH") or kg.DEFAULT_GUARD_PATH),
        lock=args.lock or os.environ.get("EUREKA_KERNEL_LOCK_PATH") or kg.DEFAULT_LOCK_PATH,
        launch_lock=args.launch_lock or kg.DEFAULT_LAUNCH_LOCK_PATH,
        reset_flag=args.reset_flag or kg.DEFAULT_RESET_FLAG_PATH,
        events=args.events or kg.DEFAULT_EVENTS_PATH,
        birth_dir=args.birth_dir or kg.DEFAULT_BIRTH_DIR,
        stdout=args.stdout or kg.DEFAULT_STDOUT_PATH,
        stderr=args.stderr or kg.DEFAULT_STDERR_PATH,
        guard_stdout=args.guard_stdout or kg.DEFAULT_GUARD_STDOUT_PATH,
        guard_stderr=args.guard_stderr or kg.DEFAULT_GUARD_STDERR_PATH,
    )


def _forward_args(args: argparse.Namespace) -> List[str]:
    """把 launcher 的隔离钩子原样转发给 guard（缺省不写，保持生产语义）。"""
    out: List[str] = []
    if args.port is not None:
        out += ["--port", str(args.port)]
    if getattr(args, "backend", None):
        out += ["--backend", args.backend]
    if getattr(args, "truth_db", None):
        out += ["--truth-db", args.truth_db]
    if getattr(args, "provider_contract", None):
        out += ["--provider-contract", args.provider_contract]
    if getattr(args, "model_ref", None):
        out += ["--model-ref", args.model_ref]
    if getattr(args, "host", None):
        out += ["--host", args.host]
    if args.lease:
        out += ["--lease", args.lease]
    if args.guard_path:
        out += ["--guard-path", args.guard_path]
    if args.lock:
        out += ["--lock", args.lock]
    if args.launch_lock:
        out += ["--launch-lock", args.launch_lock]
    if args.reset_flag:
        out += ["--reset-flag", args.reset_flag]
    if args.events:
        out += ["--events", args.events]
    if args.birth_dir:
        out += ["--birth-dir", args.birth_dir]
    if args.stdout:
        out += ["--stdout", args.stdout]
    if args.stderr:
        out += ["--stderr", args.stderr]
    if args.guard_stdout:
        out += ["--guard-stdout", args.guard_stdout]
    if args.guard_stderr:
        out += ["--guard-stderr", args.guard_stderr]
    if args.poll_interval is not None:
        out += ["--poll-interval", str(args.poll_interval)]
    if args.miss_threshold is not None:
        out += ["--miss-threshold", str(args.miss_threshold)]
    if args.healthz_port is not None:
        out += ["--healthz-port", str(args.healthz_port)]
    if args.kernel_bin:
        out += ["--kernel-bin", args.kernel_bin]
    if args.config:
        out += ["--config", args.config]
    for item in args.env or []:
        out += ["--env", item]
    return out


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="u0_kernel_standalone",
        description="共享核独立 launcher（f36 W2）：全脱离拉起 guard + 秒退")
    parser.add_argument("--status", action="store_true", help="只读状态（不触发动作）")
    parser.add_argument("--stop", action="store_true", help="停 guard + 其核（精确单 PID）")
    parser.add_argument("--restart", action="store_true", help="先停再全脱离拉起")
    parser.add_argument("--reset", action="store_true",
                        help="清零 D5 42 次预算（写请求文件；不杀 guard/核）")
    parser.add_argument("--foreground", action="store_true", help="前台运行 guard（调试）")
    parser.add_argument("--force", action="store_true", help="忽略活 guard 检查（危险；测试/人工）")
    parser.add_argument("--replace-stale-policy", action="store_true",
                        help="（launcher 消费，不转发）活 guard 资源策略版本落后时先精确停止再拉起")
    parser.add_argument("--wait-ready", type=float, default=0.0,
                        help="有界等待 guard pidfile 就绪秒数（缺省 0=秒退）")
    parser.add_argument("--port", type=int, default=None, help="canonical 端口（缺省 4096）")
    parser.add_argument("--backend", choices=("auto", "opencode", "prokaryon"),
                        default=None,
                        help="核后端（auto = 读 EUREKA_KERNEL_BACKEND，未设 = opencode）")
    parser.add_argument("--truth-db", default=None, help="prokaryon truth DB")
    parser.add_argument("--provider-contract", default=None,
                        help="prokaryon provider 契约路径")
    parser.add_argument("--model-ref", default=None, help="prokaryon model ref")
    parser.add_argument("--host", default=None, help="prokaryon 绑定 host（缺省 127.0.0.1）")
    parser.add_argument("--lease", default=None)
    parser.add_argument("--guard-path", default=None)
    parser.add_argument("--lock", default=None)
    parser.add_argument("--launch-lock", default=None)
    parser.add_argument("--reset-flag", default=None)
    parser.add_argument("--events", default=None)
    parser.add_argument("--birth-dir", default=None)
    parser.add_argument("--stdout", default=None)
    parser.add_argument("--stderr", default=None)
    parser.add_argument("--guard-stdout", default=None)
    parser.add_argument("--guard-stderr", default=None)
    parser.add_argument("--poll-interval", type=float, default=None)
    parser.add_argument("--miss-threshold", type=int, default=None)
    parser.add_argument("--healthz-port", type=int, default=None)
    parser.add_argument("--kernel-bin", default=None)
    parser.add_argument("--config", default=None)
    parser.add_argument("--env", action="append", default=[],
                        help="消毒后注入核子进程的 KEY=VALUE（可重复）")
    args = parser.parse_args(argv)

    paths = _paths_from_args(args)

    if args.status:
        report = kg.status_report(paths, health_fn=kg.default_kernel_health_fn)
        print(json.dumps(report, ensure_ascii=False))
        return 0

    if args.stop or args.restart:
        report = kg.stop_flow(paths, wait_pid_dead_fn=lambda pid: kg.wait_pid_dead(pid, 2.0))
        # wave-6：核退 → f34-E 守卫跟随（与 kernel_guardian 同源；精确 PID）。
        report["f34Guard"] = kg.stop_f34_guard()
        print(json.dumps(report, ensure_ascii=False))
        if not args.restart:
            return 0

    if args.reset:
        record = read_guard_record(paths.guard_record)
        guard_pid = (record or {}).get("pid")
        alive = bool(guard_pid and kg.pid_alive(guard_pid)
                     and kg._looks_like_guard(int(guard_pid)))
        if alive:
            kg.atomic_write_json(paths.reset_flag, {
                "requestedAt": kg._now_iso(), "requestedBy": os.getpid(),
            })
            print(json.dumps({"resetRequested": True, "guardPid": int(guard_pid),
                              "launched": False,
                              "resetFlag": paths.reset_flag}, ensure_ascii=False))
            return 0
        # guard 不在：重启 guard 本身就会清零内存中的预算（D5 的「或重启 guardian」）
        print(json.dumps({"resetRequested": False, "reason": "guard_not_running",
                          "launched": False}, ensure_ascii=False))

    if args.foreground:
        config_path = args.config or os.environ.get(
            "EUREKA_KERNEL_CONFIG_PATH") or kg.DEFAULT_CONFIG_PATH
        guardian = kg.KernelGuardian(
            paths=paths,
            canonical_port=args.port,
            backend=(args.backend or kg.BACKEND_AUTO),
            truth_db=args.truth_db,
            provider_contract=args.provider_contract,
            model_ref=args.model_ref,
            host=(args.host or "127.0.0.1"),
            kernel_bin=args.kernel_bin,
            config_path=config_path,
            env=dict(os.environ),
            poll_interval_s=(args.poll_interval if args.poll_interval is not None
                             else kg.DEFAULT_POLL_INTERVAL_S),
            miss_threshold=(args.miss_threshold if args.miss_threshold is not None
                            else kg.DEFAULT_MISS_THRESHOLD),
            healthz_port=(args.healthz_port or 0),
        )
        if args.env:
            guardian.env.update(_parse_env_pairs(args.env))
        if kg._f34_supervise_enabled("auto", guardian.env):
            supervisor = kg.build_f34_supervisor(
                paths, canonical_port=guardian.canonical_port,
                backend=guardian.backend, env=guardian.env)
            if supervisor is not None:
                guardian.f34_supervisor = supervisor
        return guardian.run()

    result = launch_detached(
        paths=paths,
        guard_args=_forward_args(args),
        force=args.force,
        wait_ready_s=max(0.0, args.wait_ready),
        replace_stale_policy=args.replace_stale_policy,
    )
    print(json.dumps(result, ensure_ascii=False))
    if result.get("launched"):
        return 0
    if result.get("reason") == "already_running":
        return 3
    if result.get("reason") == "launch_in_progress":
        return 4
    return 2


if __name__ == "__main__":
    sys.exit(main())
