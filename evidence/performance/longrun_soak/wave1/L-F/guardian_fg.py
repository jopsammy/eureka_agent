# -*- coding: utf-8 -*-
"""Isolated instance of the real u0_aux_guardian.AuxGuardian with a benign sleeper ward."""
import os
import subprocess
import sys

REPO = r"D:\eureka_agent"
MODULES = os.path.join(REPO, "modules")
MOD0 = os.path.join(MODULES, "模块0_核适配层")
for _p in (MODULES, MOD0):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import u0_aux_guardian as aux  # noqa: E402

LF_DIR = os.path.join(REPO, "test_reports", "longrun_soak", "wave1", "L-F")
AUX_DIR = os.path.join(LF_DIR, "aux")
os.makedirs(AUX_DIR, exist_ok=True)

MARKER = "lf-faultward"
NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def _p(name):
    return os.path.join(AUX_DIR, name)


paths = aux.AuxGuardPaths(
    guard_record=_p("guard_record.json"),
    lock=_p("guard.lock"),
    launch_lock=_p("guard.launch.lock"),
    events=_p("events.jsonl"),
    ward_stdout=_p("ward.stdout.log"),
    ward_stderr=_p("ward.stderr.log"),
    guard_stdout=_p("guard.stdout.log"),
    guard_stderr=_p("guard.stderr.log"),
)


def spawn_ward(parent_pid, suspended=False):
    return subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(1800)", "--", MARKER],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=NO_WINDOW,
    )


THRESHOLDS = {
    "miss_threshold": 1,
    "poll_interval_s": 0.4,
    "restart_backoff_s": (0.4, 0.8, 1.6, 3.2),
    "max_restarts_per_window": 8,
    "restart_window_s": 60.0,
    "stable_reset_s": 20.0,
    "ward_startup_grace_s": 0.3,
    "status_stale_s": 30.0,
}


def main():
    guardian = aux.AuxGuardian(
        name="lf-fault",
        paths=paths,
        kernel_base=None,
        kernel_probe_fn=lambda: True,
        spawn_ward_fn=spawn_ward,
        ward_marker=MARKER,
        thresholds=THRESHOLDS,
        min_avail_mb=0,
        max_rss_mb=8192,
    )
    return aux.run_foreground(guardian)


if __name__ == "__main__":
    sys.exit(main())
