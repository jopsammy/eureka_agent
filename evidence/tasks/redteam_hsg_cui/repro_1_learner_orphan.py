# -*- coding: utf-8 -*-
"""Scenario 1 (current snapshot): does the B4 learner grandchild get reaped when the
ward dies and the guardian restarts it?

The current CUI guardian wires ``reap_fn=reap_orphan_children`` and
``terminate_ward_fn=stop_pid(tree=True)``. This test drives the real engine with a
fake ward that spawns a REAL ``multiprocessing`` daemon child (cmdline contains
``multiprocessing`` / ``spawn_main``), so ``reap_orphan_children`` has something
faithful to find. Job Object is disabled here so the only protection is reap.

Also directly proves ``_terminate_ward`` calls ``reap_fn`` even when the ward pid is
already dead (the old bug was an early return before reap).
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from 模块0_核适配层 import u0_cui_standalone as cui  # noqa: E402

DEADLINE = time.time() + 110

WARD = r'''
import multiprocessing as mp
import os, sys, time

def worker(pidfile):
    with open(pidfile, "a", encoding="utf-8") as fh:
        fh.write(str(os.getpid()) + "\n")
    while True:
        time.sleep(0.2)

if __name__ == "__main__":
    mp.set_start_method("spawn")
    pidfile = sys.argv[1]
    p = mp.Process(target=worker, args=(pidfile,), daemon=True)
    p.start()
    time.sleep(0.7)
    sys.exit(0)
'''


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="rt_hsg_cui_s1_")
    pidfile = os.path.join(tmp, "learners.txt")
    ward_script = os.path.join(tmp, "fake_ward.py")
    with open(ward_script, "w", encoding="utf-8") as fh:
        fh.write(WARD)

    paths = C.make_paths(tmp)
    threshold = {
        "miss_threshold": 99, "poll_interval_s": 0.1,
        "restart_backoff_s": (0.05,), "max_restarts_per_window": 20,
        "restart_window_s": 60.0, "stable_reset_s": 0.0,
        "ward_startup_grace_s": 0.0,
    }
    ward_pids = []

    def spawn_ward(parent_pid, suspended=False):
        proc = subprocess.Popen(
            [sys.executable, ward_script, pidfile],
            creationflags=C.NO_WINDOW,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        ward_pids.append(proc.pid)
        return proc

    g = C.aux.AuxGuardian(
        name="cui", paths=paths,
        kernel_base="http://127.0.0.1:1",
        kernel_probe_fn=lambda: True,
        spawn_ward_fn=spawn_ward,
        reap_fn=cui.reap_orphan_children,
        terminate_ward_fn=lambda pid: C.aux.stop_pid(pid, tree=True),
        thresholds=threshold,
        pid_alive_fn=C.pid_alive,
        job_factory=lambda: None,      # isolate reap behaviour (no Job masking)
        avail_mb_fn=lambda: 999999, rss_mb_fn=lambda: 1,
    )
    g._setup_orphan_protection()

    result = {}
    try:
        for _ in range(60):
            if time.time() > DEADLINE:
                break
            g.poll_once()
            time.sleep(0.1)
        time.sleep(0.5)

        learners = C.read_lines(pidfile)
        alive = [int(x) for x in learners if C.pid_alive(x)]
        result["spawns"] = len(ward_pids)
        result["learner_count"] = len(learners)
        result["learners_alive"] = alive
        result["orphan_leak"] = len(alive) > 1

        # Direct proof: reap is invoked before the dead-pid early return.
        dead = subprocess.Popen([sys.executable, "-c", "pass"],
                                creationflags=C.NO_WINDOW)
        dead.wait()
        reaped = []

        def reap_recorder(pid):
            reaped.append(pid)
            return []

        calls = []
        g.reap_fn = reap_recorder
        g.terminate_ward_fn = lambda pid: calls.append(pid) or True
        ret = g._terminate_ward(dead.pid, reason="reap_after_exit")
        result["reap_called_on_dead_pid"] = reaped
        result["reap_before_early_return"] = (reaped == [dead.pid])
        result["terminate_called_on_dead_pid"] = calls

        events = C.read_lines(paths.events)
        result["reap_events"] = [e for e in events if "reap" in e or "ward_gone" in e][-8:]
    finally:
        for x in C.read_lines(pidfile):
            try:
                C.kill_pid(int(x))
            except Exception:
                pass
        for pid in ward_pids:
            C.kill_pid(pid, tree=True)
        time.sleep(0.3)
        result["leftover_learners"] = [
            int(x) for x in C.read_lines(pidfile) if C.pid_alive(x)]
        try:
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)
        except Exception:
            pass

    verdict = "SAFE" if not result.get("orphan_leak") else "VULNERABLE"
    C.emit("S1_cui_learner_orphan_current", verdict, **result)
    C.write_json(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "raw_s1_result.json"), result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
