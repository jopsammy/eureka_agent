# -*- coding: utf-8 -*-
"""smoke 用 CUI 风格守护：真实 AuxGuardian + 真实 CUI reap + tree terminate + Job Object。"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_MODULES = os.path.join(_ROOT, "modules")
if _MODULES not in sys.path:
    sys.path.insert(0, _MODULES)

from 模块0_核适配层 import u0_aux_guardian as aux  # noqa: E402
from 模块0_核适配层 import u0_cui_standalone as cui_guard  # noqa: E402

_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
_CREATE_SUSPENDED = 0x00000004 if os.name == "nt" else 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--kernel-url", required=True)
    parser.add_argument("--workdir", required=True)
    parser.add_argument("--no-job", action="store_true",
                        help="模拟 Job Object 不可用（走 parent-pid 兜底）")
    args = parser.parse_args()
    workdir = args.workdir
    os.makedirs(workdir, exist_ok=True)

    paths = aux.AuxGuardPaths(
        guard_record=os.path.join(workdir, "guard.json"),
        lock=os.path.join(workdir, "guard.lock"),
        launch_lock=os.path.join(workdir, "launch.lock"),
        events=os.path.join(workdir, "events.log"),
        ward_stdout=os.path.join(workdir, "ward.out"),
        ward_stderr=os.path.join(workdir, "ward.err"),
        guard_stdout=os.path.join(workdir, "guard.out"),
        guard_stderr=os.path.join(workdir, "guard.err"),
    )
    ward_script = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "fake_ward_grandchild.py")
    gc_file = os.path.join(workdir, "grandchild.pid")

    def _spawn(parent_pid, suspended=False):
        argv = [sys.executable, ward_script, "--grandchild-file", gc_file]
        if parent_pid:
            argv += ["--parent-pid", str(parent_pid)]
        return subprocess.Popen(
            argv, cwd=_ROOT, stdin=subprocess.DEVNULL,
            stdout=open(paths.ward_stdout, "a", encoding="utf-8"),
            stderr=open(paths.ward_stderr, "a", encoding="utf-8"),
            creationflags=_NO_WINDOW | (_CREATE_SUSPENDED if suspended else 0))

    guardian = aux.AuxGuardian(
        name="smoke-cui",
        paths=paths,
        kernel_base=args.kernel_url,
        kernel_probe_fn=lambda: aux.probe_kernel_base(args.kernel_url, 0.5),
        spawn_ward_fn=_spawn,
        reap_fn=cui_guard.reap_orphan_children,
        terminate_ward_fn=lambda pid: aux.stop_pid(pid, tree=True),
        thresholds={
            "miss_threshold": 2, "poll_interval_s": 0.5,
            "restart_backoff_s": (0.5, 1.0), "max_restarts_per_window": 5,
            "restart_window_s": 3600.0, "stable_reset_s": 30.0,
            "ward_startup_grace_s": 1.0, "status_stale_s": 60.0,
        },
        parent_pid_flag="--parent-pid",
        job_factory=(lambda: None) if args.no_job else None,
        backend="smoke-cui",
    )
    return guardian.run()


if __name__ == "__main__":
    raise SystemExit(main())
