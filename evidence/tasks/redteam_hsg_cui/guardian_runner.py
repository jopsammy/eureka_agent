# -*- coding: utf-8 -*-
"""Helper: run a real AuxGuardian in the foreground with Job Object DISABLED
(simulates 'create_kill_on_close_job -> None'), so the only protection is the
ward-side parent-pid watchdog. The ward is a real child that starts the real
``u0_parent_watchdog`` and spawns a long-lived learner stand-in.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tmp", required=True)
    ap.add_argument("--ward-script", required=True)
    ap.add_argument("--learner-pidfile", required=True)
    ap.add_argument("--ward-pidfile", required=True)
    args = ap.parse_args()

    paths = C.make_paths(args.tmp)
    threshold = {
        "miss_threshold": 99, "poll_interval_s": 0.2,
        "restart_backoff_s": (0.2,), "max_restarts_per_window": 5,
        "restart_window_s": 60.0, "stable_reset_s": 0.0,
        "ward_startup_grace_s": 0.0,
    }

    def spawn_ward(parent_pid):
        env = dict(os.environ)
        env["PYTHONPATH"] = C.MODULES
        env["RT_LEARNER_PIDFILE"] = args.learner_pidfile
        env["RT_WARD_PIDFILE"] = args.ward_pidfile
        return subprocess.Popen(
            [sys.executable, args.ward_script,
             "--parent-pid", str(parent_pid)],
            env=env,
            creationflags=C.NO_WINDOW,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL)

    g = C.aux.AuxGuardian(
        name="cui", paths=paths,
        kernel_base="http://127.0.0.1:1",
        kernel_probe_fn=lambda: True,
        spawn_ward_fn=spawn_ward,
        thresholds=threshold,
        pid_alive_fn=C.pid_alive,
        terminate_ward_fn=C.kill_pid,
        job_factory=lambda: None,        # <- Job Object unavailable
        avail_mb_fn=lambda: 999999, rss_mb_fn=lambda: 1,
    )
    print("ORPHAN_PROTECTION_PREP", flush=True)
    return g.run()


if __name__ == "__main__":
    raise SystemExit(main())
