# -*- coding: utf-8 -*-
"""CUI 共享 detached 守护 launcher（模块14 崔判官生产端）。

定位
----
把 CUI producer（``模块0_核适配层.u0_cui_producer``，长驻 SSE 消费）从「实例内线程
看护」升级为「共享 detached 守护 + ward」。通用守护策略由
``u0_aux_guardian.AuxGuardian`` 承载；本文件只注入 CUI 语义：

- **ward = producer 子进程**（``python -m 模块0_核适配层.u0_cui_producer ...``）；
- **ward 健康 = 进程活 + ``<data-dir>/f1_status.json`` 新鲜度**（producer 每 ~10s 写
  心跳；阈值 ``guardian_config.aux_thresholds("cui")["status_stale_s"]``，可配）；
- **data dir 共享**（shared 模式单份；full 隔离按实例，见
  ``guardian_config.cui_data_dir``）。

运行（工程根；``PYTHONPATH`` 含 ``modules``）：
    python -m 模块0_核适配层.u0_cui_standalone --bridge-url http://127.0.0.1:8770
    python -m 模块0_核适配层.u0_cui_standalone --status
    python -m 模块0_核适配层.u0_cui_standalone --stop
    python -m 模块0_核适配层.u0_cui_standalone --restart --bridge-url ...
    python -m 模块0_核适配层.u0_cui_standalone --foreground --bridge-url ...

纪律：不改 ``u0_aux_guardian``；不写 ``runtime_ports``；不按名杀进程（只精确 PID）；
本入口不触碰共享核 / 桥本体，只经 bridge URL 消费事件流。
测试：``test_u0_cui_standalone.py``（fake popen / 临时目录；不连真实端口）。
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

try:  # 包内运行（python -m 模块0_核适配层.u0_cui_standalone）
    from . import guardian_config as _gc
    from . import u0_aux_guardian as _aux
except ImportError:  # 直接脚本 / 测试把模块目录加入 sys.path
    import guardian_config as _gc  # type: ignore
    import u0_aux_guardian as _aux  # type: ignore

_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_ROOT = os.path.dirname(_MODULES_DIR)

CUI_GUARD_MARKER = "u0_cui_standalone"
CUI_PRODUCER_MODULE = "模块0_核适配层.u0_cui_producer"
F1_STATUS_FILE = "f1_status.json"
DEFAULT_STALE_S = 60.0
DEFAULT_BASELINE_PREFIXES: Tuple[str, ...] = ("sandbox",)

_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
_CREATE_SUSPENDED = 0x00000004 if os.name == "nt" else 0


# ============================================================================
# 纯函数（便于确定性单测）
# ============================================================================


def build_ward_argv(
    *,
    bridge_url: str,
    workspace: str,
    data_dir: str,
    parent_pid: Optional[int],
    arm: str = "F1-v2",
    f1_arch: str = "b4",
    f1_snapshot: str = "",
    stop_file: str = "",
    baseline_prefixes: Sequence[str] = DEFAULT_BASELINE_PREFIXES,
    seed: int = 0,
    report: str = "",
    python: Optional[str] = None,
) -> List[str]:
    """构造 producer（ward）命令行（与旧 `start_dev._spawn_cui_producer` 全参对齐）。

    ``parent_pid`` 真值才追加 ``--parent-pid``（0 / None = 不注入看门狗）；
    ``baseline_prefixes`` 逐项追加；``f1_snapshot`` / ``stop_file`` / ``report`` /
    ``seed`` 真值才追加。
    """
    argv: List[str] = [
        python or sys.executable,
        "-m",
        CUI_PRODUCER_MODULE,
        "--bridge-url", str(bridge_url),
        "--workspace", str(workspace),
        "--data-dir", str(data_dir),
        "--arm", str(arm),
        "--f1-arch", str(f1_arch),
        "--timeout", "86400",
        "--idle-timeout", "86400",
    ]
    if report:
        argv += ["--report", str(report)]
    for prefix in baseline_prefixes or ():
        argv += ["--baseline-prefix", str(prefix)]
    if f1_snapshot:
        argv += ["--f1-snapshot", str(f1_snapshot)]
    if seed:
        argv += ["--seed", str(int(seed))]
    if stop_file:
        argv += ["--stop-file", str(stop_file)]
    if parent_pid:
        argv += ["--parent-pid", str(parent_pid)]
    return argv


def f1_status_fresh(
    status_path: str,
    stale_s: float,
    *,
    now_fn: Callable[[], float] = time.time,
    mtime_fn: Optional[Callable[[str], float]] = None,
) -> bool:
    """``<data-dir>/f1_status.json`` 是否新鲜（心跳健康）。

    时间源优先体内 ``ts``（epoch 秒；producer 每次写心跳都会更新它，而 watchdog
    续写会保留它），缺失/非法时回退文件 mtime。文件缺失 / JSON 损坏 → ``False``。
    ``now - last <= stale_s`` → ``True``。
    """
    getter = mtime_fn or os.path.getmtime
    try:
        mtime = float(getter(status_path))
    except (OSError, TypeError, ValueError):
        return False

    try:
        with open(status_path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except (OSError, ValueError, UnicodeDecodeError):
        return False

    last = mtime
    if isinstance(payload, dict):
        body_ts = payload.get("ts")
        if isinstance(body_ts, (int, float)) and not isinstance(body_ts, bool):
            last = float(body_ts)

    try:
        now = float(now_fn())
    except (TypeError, ValueError):
        return False
    return (now - last) <= float(stale_s)


def classify_cui_health(*, process_alive: bool, status_fresh: bool) -> str:
    """CUI 健康三态：``alive`` / ``stale`` / ``dead``。"""
    if not process_alive:
        return "dead"
    if status_fresh:
        return "alive"
    return "stale"


def cui_stop_file(data_dir: str) -> str:
    """producer ``--stop-file`` 约定落点。"""
    return os.path.join(str(data_dir), "cui_ward.stop")


def reap_orphan_children(pid: Optional[int]) -> list:
    """精确收割本 ward 的 descendant / 孤儿 multiprocessing 子进程（B4 learner）。

    - ward 仍活：`psutil.Process(pid).children(recursive=True)` 逐个 kill；
    - ward 已死：枚举 `ppid == pid` 且 cmdline 带 multiprocessing/spawn_main 的孤儿；
    不按进程名全局杀；任何异常 best-effort，不抛。
    """
    killed: list = []
    if not pid:
        return killed
    try:
        import psutil  # type: ignore
    except Exception:  # noqa: BLE001
        return killed
    # 1) live ward → recursive descendants
    try:
        parent = psutil.Process(int(pid))
        for child in parent.children(recursive=True):
            try:
                killed.append(int(child.pid))
                child.kill()
            except Exception:  # noqa: BLE001
                pass
    except Exception:  # noqa: BLE001
        pass
    # 2) dead ward → orphan multiprocessing children（ppid 仍指向已死 ward）
    try:
        for proc in psutil.process_iter(["pid", "ppid", "cmdline"]):
            info = proc.info
            try:
                if int(info.get("ppid")) != int(pid):
                    continue
            except (TypeError, ValueError):
                continue
            joined = " ".join(info.get("cmdline") or []).lower()
            if "multiprocessing" not in joined and "spawn_main" not in joined:
                continue
            try:
                killed.append(int(info["pid"]))
                psutil.Process(int(info["pid"])).kill()
            except Exception:  # noqa: BLE001
                pass
    except Exception:  # noqa: BLE001
        pass
    return killed


# ============================================================================
# 内部辅助
# ============================================================================


def _as_paths(paths: Any = None) -> "_aux.AuxGuardPaths":
    """归一化 paths：None → 缺省 CUI 落点；dict → AuxGuardPaths；原样透传。"""
    if paths is None:
        return _aux.AuxGuardPaths.from_name("cui")
    if isinstance(paths, _aux.AuxGuardPaths):
        return paths
    if isinstance(paths, Mapping):
        keys = (
            "guard_record", "lock", "launch_lock", "events",
            "ward_stdout", "ward_stderr", "guard_stdout", "guard_stderr",
        )
        return _aux.AuxGuardPaths(**{key: str(paths[key]) for key in keys})
    raise TypeError("unsupported paths type: %r" % (type(paths),))


def _ensure_parent_dirs(*paths: str) -> None:
    for path in paths:
        parent = os.path.dirname(os.path.abspath(path))
        if parent:
            os.makedirs(parent, exist_ok=True)


def _ward_env(data_dir: str) -> Dict[str, str]:
    """ward 子进程 env：共享 data dir + 工程根 + modules 路径；剔模型密钥。"""
    env = {str(key): str(value) for key, value in dict(os.environ).items()}
    env["EUREKA_CUI_DATA_DIR"] = str(data_dir)
    env.setdefault("EUREKA_PROJECT_ROOT", _gc.PROJECT_ROOT)
    env["PYTHONPATH"] = _gc.MODULES_DIR
    env["PYTHONUTF8"] = "1"
    env.pop("DEEPSEEK_API_KEY", None)
    return env


# ============================================================================
# 守护构造
# ============================================================================


def build_guardian(
    *,
    bridge_url: str,
    data_dir: str,
    workspace: str,
    kernel_url: Optional[str] = None,
    arm: str = "F1-v2",
    f1_arch: str = "b4",
    f1_snapshot: str = "",
    stop_file: str = "",
    baseline_prefixes: Sequence[str] = DEFAULT_BASELINE_PREFIXES,
    seed: int = 0,
    report: str = "",
    paths: Any = None,
    log_fn: Optional[Callable[[str, str], None]] = None,
    job_factory: Optional[Callable[[], Any]] = None,
    now_fn: Callable[[], float] = time.time,
) -> "_aux.AuxGuardian":
    """构造 CUI 专用 ``AuxGuardian``（未启动；``run()`` 才进入主循环）。"""
    paths = _as_paths(paths)
    thresholds = _gc.aux_thresholds("cui")
    stale_s = float(thresholds.get("status_stale_s", DEFAULT_STALE_S))
    status_path = os.path.join(str(data_dir), F1_STATUS_FILE)
    ward_env = _ward_env(data_dir)
    kernel_base = _aux.resolve_kernel_base(os.environ, kernel_url)

    def _spawn_ward(parent_pid: Optional[int], suspended: bool = False) -> Any:
        argv = build_ward_argv(
            bridge_url=bridge_url,
            workspace=workspace,
            data_dir=data_dir,
            parent_pid=parent_pid,
            arm=arm,
            f1_arch=f1_arch,
            f1_snapshot=f1_snapshot,
            stop_file=stop_file,
            baseline_prefixes=baseline_prefixes,
            seed=seed,
            report=report,
        )
        _ensure_parent_dirs(paths.ward_stdout, paths.ward_stderr)
        out = open(paths.ward_stdout, "a", encoding="utf-8")
        err = open(paths.ward_stderr, "a", encoding="utf-8")
        try:
            return subprocess.Popen(
                argv,
                cwd=_gc.PROJECT_ROOT,
                env=ward_env,
                stdin=subprocess.DEVNULL,
                stdout=out,
                stderr=err,
                creationflags=_NO_WINDOW | (_CREATE_SUSPENDED if suspended else 0),
                close_fds=True,
            )
        finally:
            out.close()
            err.close()

    def _health() -> bool:
        return f1_status_fresh(status_path, stale_s, now_fn=now_fn)

    def _adopt_pid() -> Optional[int]:
        record = _aux.read_json(paths.guard_record)
        if not isinstance(record, dict):
            return None
        try:
            pid = int(record.get("wardPid"))
        except (TypeError, ValueError):
            return None
        return pid if _aux.pid_alive(pid) else None

    def _adopt_ok() -> bool:
        # 收养必须同时有「活 pid」+「新鲜心跳」，避免把已死 producer 的陈旧状态当活体。
        return bool(_adopt_pid()) and _health()

    return _aux.AuxGuardian(
        name="cui",
        paths=paths,
        kernel_base=kernel_base,
        spawn_ward_fn=_spawn_ward,
        ward_health_fn=_adopt_ok,
        ward_alive_extra_fn=_health,
        adopt_pid_fn=_adopt_pid,
        terminate_ward_fn=lambda pid: _aux.stop_pid(pid, tree=True),
        reap_fn=reap_orphan_children,
        thresholds=thresholds,
        parent_pid_flag="--parent-pid",
        job_factory=job_factory,
        log_fn=log_fn,
        backend="cui",
        ward_port=None,
        ward_marker="u0_cui_producer",
        enforce_kernel_identity=True,
        kernel_backend=os.environ.get("EUREKA_KERNEL_BACKEND", ""),
        lease_port_fn=lambda: (_aux.read_lease_actual_port()
                               if os.environ.get("EUREKA_KERNEL_BACKEND", "").lower() == "opencode"
                               else None),
    )


# ============================================================================
# detached launcher（start_dev 会 import）
# ============================================================================


def launch_guardian(
    *,
    bridge_url: str,
    data_dir: Optional[str] = None,
    workspace: Optional[str] = None,
    kernel_url: Optional[str] = None,
    arm: str = "F1-v2",
    f1_arch: str = "b4",
    f1_snapshot: str = "",
    stop_file: str = "",
    baseline_prefixes: Optional[Sequence[str]] = None,
    seed: int = 0,
    report: str = "",
    force: bool = False,
    wait_ready_s: float = 0.0,
    paths: Any = None,
    popen_factory: Optional[Callable[..., Any]] = None,
) -> Dict[str, Any]:
    """全脱离拉起 CUI 守护；**不阻塞**（``wait_ready_s>0`` 仅有界就绪确认）。"""
    if not bridge_url:
        raise ValueError("bridge_url is required")
    data_dir = data_dir or _gc.cui_data_dir(os.environ)
    workspace = workspace or _gc.PROJECT_ROOT
    paths = _as_paths(paths)
    if baseline_prefixes is None:
        baseline_prefixes = DEFAULT_BASELINE_PREFIXES

    command: List[str] = [
        sys.executable,
        "-m",
        "模块0_核适配层.u0_cui_standalone",
        "--foreground",
        "--bridge-url", str(bridge_url),
        "--data-dir", str(data_dir),
        "--workspace", str(workspace),
        "--arm", str(arm),
        "--f1-arch", str(f1_arch),
    ]
    if kernel_url:
        command += ["--kernel-url", str(kernel_url)]
    if f1_snapshot:
        command += ["--f1-snapshot", str(f1_snapshot)]
    if stop_file:
        command += ["--stop-file", str(stop_file)]
    if report:
        command += ["--report", str(report)]
    for prefix in baseline_prefixes or ():
        command += ["--baseline-prefix", str(prefix)]
    if seed:
        command += ["--seed", str(int(seed))]

    return _aux.launch_detached(
        paths=paths,
        guard_command=command,
        guard_marker=CUI_GUARD_MARKER,
        force=force,
        wait_ready_s=wait_ready_s,
        popen_factory=popen_factory,
    )


# ============================================================================
# CLI
# ============================================================================


def _resolve_data_dir(raw: Optional[str]) -> str:
    return str(raw) if raw else _gc.cui_data_dir(os.environ)


def _resolve_workspace(raw: Optional[str]) -> str:
    return str(raw) if raw else _gc.PROJECT_ROOT


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="u0_cui_standalone",
        description="CUI 共享 detached 守护 launcher（模块14 producer ward）")
    parser.add_argument("--status", action="store_true", help="只读状态（不触发动作）")
    parser.add_argument("--stop", action="store_true", help="停守护 + 其 ward（精确单 PID）")
    parser.add_argument("--restart", action="store_true", help="先停再全脱离拉起")
    parser.add_argument("--foreground", action="store_true", help="前台运行守护（调试）")
    parser.add_argument("--bridge-url", default="", help="桥 base URL（必填，foreground/拉起时）")
    parser.add_argument("--data-dir", default=None, help="CUI 数据目录（缺省共享目录）")
    parser.add_argument("--workspace", default=None, help="producer 工作区（缺省工程根）")
    parser.add_argument("--kernel-url", default=None, help="核 base URL（缺省派生）")
    parser.add_argument("--arm", default="F1-v2", help="producer 策略臂（缺省 F1-v2）")
    parser.add_argument("--f1-arch", default="b4", choices=("b4", "b3", "inline"),
                        help="live learner 架构（缺省 b4）")
    parser.add_argument("--f1-snapshot", default="", help="F1 policy 冻结快照路径")
    parser.add_argument("--stop-file", default="", help="producer 停止文件")
    parser.add_argument("--baseline-prefix", action="append", default=[],
                        help="producer 启动基线前缀（可重复；缺省 sandbox）")
    parser.add_argument("--seed", type=int, default=0,
                        help="f38-b 配对/随机 seed（0=不传）")
    parser.add_argument("--report", default="", help="producer 退出报告路径（取证）")
    parser.add_argument("--force", action="store_true", help="忽略活守护检查（危险；测试/人工）")
    parser.add_argument("--wait-ready", type=float, default=0.0,
                        help="有界等待守护 pidfile 就绪秒数（缺省 0=秒退）")
    parser.add_argument("--poll-interval", type=float, default=None,
                        help="守护轮询间隔秒（覆盖缺省阈值）")
    parser.add_argument("--miss-threshold", type=int, default=None,
                        help="核连续探测失败阈值（覆盖缺省阈值）")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = _build_parser().parse_args(argv)
    paths = _aux.AuxGuardPaths.from_name("cui")

    if args.status:
        report = _aux.status_report(paths)
        print(json.dumps(report, ensure_ascii=False))
        return 0

    if args.stop or args.restart:
        report = _aux.stop_flow(
            paths,
            guard_marker=CUI_GUARD_MARKER,
            ward_marker="u0_cui_producer",
            wait_pid_dead_fn=lambda pid: _aux.wait_pid_dead(pid, 2.0),
        )
        print(json.dumps(report, ensure_ascii=False))
        if not args.restart:
            return 0

    if not args.bridge_url:
        print(json.dumps({"launched": False, "reason": "missing_bridge_url"},
                         ensure_ascii=False))
        return 2

    data_dir = _resolve_data_dir(args.data_dir)
    workspace = _resolve_workspace(args.workspace)
    baseline_prefixes = list(args.baseline_prefix or []) or list(DEFAULT_BASELINE_PREFIXES)

    if args.foreground:
        guardian = build_guardian(
            bridge_url=args.bridge_url,
            data_dir=data_dir,
            workspace=workspace,
            kernel_url=args.kernel_url,
            arm=args.arm,
            f1_arch=args.f1_arch,
            f1_snapshot=args.f1_snapshot,
            stop_file=args.stop_file,
            baseline_prefixes=baseline_prefixes,
            seed=args.seed,
            report=args.report,
            paths=paths,
        )
        if args.poll_interval is not None:
            guardian.poll_interval_s = max(0.05, float(args.poll_interval))
        if args.miss_threshold is not None:
            guardian.miss_threshold = max(1, int(args.miss_threshold))
        return guardian.run()

    result = launch_guardian(
        bridge_url=args.bridge_url,
        data_dir=data_dir,
        workspace=workspace,
        kernel_url=args.kernel_url,
        arm=args.arm,
        f1_arch=args.f1_arch,
        f1_snapshot=args.f1_snapshot,
        stop_file=args.stop_file,
        baseline_prefixes=baseline_prefixes,
        seed=args.seed,
        report=args.report,
        force=args.force,
        wait_ready_s=max(0.0, args.wait_ready),
        paths=paths,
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


__all__ = [
    "CUI_GUARD_MARKER",
    "CUI_PRODUCER_MODULE",
    "F1_STATUS_FILE",
    "DEFAULT_STALE_S",
    "DEFAULT_BASELINE_PREFIXES",
    "build_ward_argv",
    "f1_status_fresh",
    "classify_cui_health",
    "cui_stop_file",
    "build_guardian",
    "launch_guardian",
    "main",
]
