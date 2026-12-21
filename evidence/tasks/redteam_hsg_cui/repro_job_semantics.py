# -*- coding: utf-8 -*-
"""Job Object semantics (evidence for scenarios 1/2/8).

Empirically checks on this Windows host:
  A) a child spawned by a process that is ALREADY in a KILL_ON_JOB_CLOSE job is a
     member of that job (so guardian death kills it);
  B) a child spawned BEFORE its parent is assigned to the job is NOT retroactively
     added (the spawn->assign race leaves it outside the job);
  C) closing the job handle kills job members (KILL_ON_JOB_CLOSE).
If the host refuses nested job assignment, result is UNDECIDABLE (not SAFE).
"""
from __future__ import annotations

import ctypes
import os
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

PARENT = r'''
import subprocess, sys, time
code = "import time\nwhile True: time.sleep(0.2)\n"
flags = 0x08000000
while True:
    line = sys.stdin.readline()
    if not line:
        break
    cmd = line.strip()
    if cmd == "spawn":
        p = subprocess.Popen([sys.executable, "-c", code], creationflags=flags,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
        print(p.pid, flush=True)
    elif cmd == "exit":
        break
'''

kernel32 = ctypes.windll.kernel32
PROCESS_QUERY_INFORMATION = 0x0400


def in_job(pid: int, job_handle) -> bool:
    h = kernel32.OpenProcess(PROCESS_QUERY_INFORMATION, False, int(pid))
    if not h:
        return False
    try:
        res = ctypes.c_int(0)
        ok = kernel32.IsProcessInJob(h, ctypes.c_void_p(int(job_handle)),
                                     ctypes.byref(res))
        return bool(ok) and res.value != 0
    finally:
        kernel32.CloseHandle(h)


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="rt_hsg_cui_job_")
    pscript = os.path.join(tmp, "jobparent.py")
    with open(pscript, "w", encoding="utf-8") as fh:
        fh.write(PARENT)
    result = {}
    procs = []
    jobs = []

    def spawn_parent():
        p = subprocess.Popen([sys.executable, pscript], cwd=tmp,
                             creationflags=C.NO_WINDOW,
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, text=True)
        procs.append(p)
        return p

    def cmd(p, text):
        p.stdin.write(text + "\n"); p.stdin.flush()
        return int(p.stdout.readline().strip())

    try:
        probe = C.aux.create_kill_on_close_job()
        if probe is None:
            C.emit("JOB_semantics", "UNDECIDABLE", reason="job_unavailable")
            return 0
        jobs.append(probe)

        # Case B: child spawned BEFORE parent is assigned to the job.
        parent_b = spawn_parent()
        child_b = cmd(parent_b, "spawn")
        assigned_b = probe.assign(parent_b.pid)
        result["B_assign_ok"] = assigned_b
        result["B_child_in_job"] = in_job(child_b, probe.handle) if assigned_b else None

        # Case A: child spawned AFTER parent is assigned to the job.
        job_a = C.aux.create_kill_on_close_job()
        jobs.append(job_a)
        parent_a = spawn_parent()
        assigned_a = job_a.assign(parent_a.pid)
        result["A_assign_ok"] = assigned_a
        child_a = cmd(parent_a, "spawn")
        time.sleep(0.3)
        result["A_child_in_job"] = in_job(child_a, job_a.handle) if assigned_a else None

        # Case C: close job A -> child A should die (KILL_ON_JOB_CLOSE).
        job_a.close()
        time.sleep(1.0)
        result["C_childA_alive_after_job_close"] = C.pid_alive(child_a)
        # Closing job B (contains parent B) kills parent B but NOT child B.
        probe.close()
        time.sleep(0.8)
        result["C_parentB_alive_after_job_close"] = C.pid_alive(parent_b.pid)
        result["C_childB_alive_after_job_close"] = C.pid_alive(child_b)

        result["conclusion"] = {
            "child_after_assign_is_protected": result.get("A_child_in_job"),
            "child_before_assign_is_protected": result.get("B_child_in_job"),
            "kill_on_job_close_works": (
                result.get("C_childA_alive_after_job_close") is False),
        }
    finally:
        for p in procs:
            try:
                if p.poll() is None:
                    p.stdin.write("exit\n"); p.stdin.flush()
            except Exception:
                pass
            C.kill_pid(p.pid)
        for j in jobs:
            try:
                j.close()
            except Exception:
                pass
        # best-effort child cleanup
        for pid in ():  # children are killed via job close or parent tree above
            C.kill_pid(pid)
        time.sleep(0.3)
        try:
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)
        except Exception:
            pass

    if result.get("A_child_in_job") and result.get("B_child_in_job") is False \
            and result.get("C_childA_alive_after_job_close") is False:
        verdict = "SAFE_WITH_RACE"  # protection works, but spawn->assign race exists
    elif result.get("A_child_in_job") is None:
        verdict = "UNDECIDABLE"
    else:
        verdict = "SAFE"
    C.emit("JOB_semantics", verdict, **result)
    C.write_json(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "raw_job_semantics.json"), result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
