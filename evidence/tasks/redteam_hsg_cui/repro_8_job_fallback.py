# -*- coding: utf-8 -*-
"""Scenario 8: Job Object unavailable -> parent-pid fallback.

With ``create_kill_on_close_job -> None`` the guardian falls back to injecting
``--parent-pid <guardian>``. The ward (here: real ``u0_parent_watchdog`` + a learner
grandchild) exits when the guardian dies, but its grandchild (the B4 learner) is NOT
a member of any Job Object, so it is left behind.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

WARD = r'''
import argparse, multiprocessing as mp, os, sys, time
try:
    from 模块0_核适配层.u0_parent_watchdog import start_parent_watchdog
except Exception:
    sys.path.insert(0, os.environ.get("PYTHONPATH", ""))
    from 模块0_核适配层.u0_parent_watchdog import start_parent_watchdog

def worker(pidfile):
    with open(pidfile, "a", encoding="utf-8") as fh:
        fh.write(str(os.getpid()) + "\n")
    while True:
        time.sleep(0.2)

if __name__ == "__main__":
    mp.set_start_method("spawn")
    ap = argparse.ArgumentParser()
    ap.add_argument("--parent-pid", type=int, default=0)
    a, _ = ap.parse_known_args()
    learner_pidfile = os.environ["RT_LEARNER_PIDFILE"]
    ward_pidfile = os.environ["RT_WARD_PIDFILE"]
    mp.Process(target=worker, args=(learner_pidfile,), daemon=True).start()
    open(ward_pidfile, "a", encoding="utf-8").write(str(os.getpid()) + "\n")
    start_parent_watchdog(a.parent_pid, interval_s=0.2,
                          logger=lambda m: print(m, flush=True),
                          exit_fn=lambda c: os._exit(c))
    while True:
        time.sleep(0.2)
'''


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="rt_hsg_cui_s8_")
    ward_script = os.path.join(tmp, "ward.py")
    with open(ward_script, "w", encoding="utf-8") as fh:
        fh.write(WARD)
    learner_pidfile = os.path.join(tmp, "learners.txt")
    ward_pidfile = os.path.join(tmp, "wards.txt")
    g_out = os.path.join(tmp, "guardian.out")
    g_err = os.path.join(tmp, "guardian.err")
    result = {}
    gp = None
    try:
        env = dict(os.environ)
        env["PYTHONPATH"] = C.MODULES
        out = open(g_out, "w", encoding="utf-8")
        err = open(g_err, "w", encoding="utf-8")
        try:
            gp = subprocess.Popen(
                [sys.executable,
                 os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "guardian_runner.py"),
                 "--tmp", tmp, "--ward-script", ward_script,
                 "--learner-pidfile", learner_pidfile,
                 "--ward-pidfile", ward_pidfile],
                env=env, creationflags=C.NO_WINDOW,
                stdin=subprocess.DEVNULL, stdout=out, stderr=err)
        finally:
            out.close()
            err.close()

        # Wait for guardian to spawn ward + learner.
        deadline = time.time() + 25
        ward_pid = learner_pid = None
        while time.time() < deadline:
            w = C.read_lines(ward_pidfile)
            l = C.read_lines(learner_pidfile)
            if w and l:
                ward_pid = int(w[-1]); learner_pid = int(l[-1])
                break
            time.sleep(0.2)
        result["guardian_pid"] = gp.pid
        result["ward_pid"] = ward_pid
        result["learner_pid"] = learner_pid
        result["ward_alive_before"] = bool(ward_pid) and C.pid_alive(ward_pid)
        result["learner_alive_before"] = bool(learner_pid) and C.pid_alive(learner_pid)
        # Read the guard record: proves orphanProtection == parent_pid.
        C.write_json  # noqa: B018
        rec = None
        try:
            import json
            with open(os.path.join(tmp, "guard.json"), "r", encoding="utf-8") as fh:
                rec = json.load(fh)
        except Exception:
            rec = None
        result["guard_record_orphanProtection"] = (
            rec or {}).get("orphanProtection")
        result["guard_record_jobBound"] = (rec or {}).get("jobBound")

        # Hard-kill ONLY the guardian (no /T): fallback must reap the ward.
        C.kill_pid(gp.pid)
        gp.wait(timeout=5)
        # Wait for parent watchdog to fire.
        time.sleep(3.0)
        result["ward_alive_after_guardian_kill"] = bool(ward_pid) and C.pid_alive(ward_pid)
        result["learner_alive_after_guardian_kill"] = (
            bool(learner_pid) and C.pid_alive(learner_pid))
        result["grandchild_orphan_leak"] = (
            result["ward_alive_after_guardian_kill"] is False
            and result["learner_alive_after_guardian_kill"] is True)
    finally:
        for pidfile in (learner_pidfile, ward_pidfile):
            for x in C.read_lines(pidfile):
                try:
                    C.kill_pid(int(x))
                except Exception:
                    pass
        if gp is not None:
            C.kill_pid(gp.pid)
        time.sleep(0.3)
        result["leftover_learners"] = [
            int(x) for x in C.read_lines(learner_pidfile) if C.pid_alive(x)]
        result["guardian_stdout"] = C.read_lines(g_out)[-8:]
        result["guardian_stderr"] = C.read_lines(g_err)[-8:]
        try:
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)
        except Exception:
            pass

    verdict = "VULNERABLE" if result.get("grandchild_orphan_leak") else "SAFE"
    C.emit("S8_job_unavailable_parent_fallback", verdict, **result)
    C.write_json(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "raw_s8_result.json"), result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
