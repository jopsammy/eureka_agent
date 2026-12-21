# -*- coding: utf-8 -*-
"""Scenario 1 support: does a multiprocessing daemon child survive a hard-killed
parent? The B4 learner is exactly an ``mp.Process(daemon=True)`` child of the
producer. ``daemon=True`` only triggers reaping at the parent's *normal* exit
(multiprocessing atexit); a hard ``taskkill /F`` bypasses atexit.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

PARENT = r'''
import multiprocessing as mp
import os, sys, time

def worker():
    while True:
        time.sleep(0.2)

if __name__ == "__main__":
    mp.set_start_method("spawn")
    p = mp.Process(target=worker, daemon=True)
    p.start()
    print(p.pid, flush=True)
    while True:
        time.sleep(0.2)
'''


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="rt_hsg_cui_s1b_")
    parent_script = os.path.join(tmp, "mpparent.py")
    with open(parent_script, "w", encoding="utf-8") as fh:
        fh.write(PARENT)

    proc = None
    child_pid = None
    result = {}
    try:
        proc = subprocess.Popen(
            [sys.executable, parent_script],
            cwd=tmp,
            creationflags=C.NO_WINDOW,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True)
        line = proc.stdout.readline().strip()
        child_pid = int(line)
        result["parent_pid"] = proc.pid
        result["mp_child_pid"] = child_pid
        result["child_alive_before"] = C.pid_alive(child_pid)

        # Hard-kill ONLY the parent (no /T): mimics guardian death not reaping.
        C.kill_pid(proc.pid)
        proc.wait(timeout=5)
        time.sleep(1.2)
        result["parent_alive_after"] = C.pid_alive(proc.pid)
        result["mp_child_alive_after_parent_kill"] = C.pid_alive(child_pid)
    finally:
        if child_pid:
            C.kill_pid(child_pid)
        if proc is not None:
            C.kill_pid(proc.pid)
        time.sleep(0.2)
        if child_pid:
            result["mp_child_alive_after_cleanup"] = C.pid_alive(child_pid)
        try:
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)
        except Exception:
            pass

    verdict = "VULNERABLE" if result.get("mp_child_alive_after_parent_kill") else "SAFE"
    C.emit("S1b_mp_daemon_child_survives_hard_kill", verdict, **result)
    C.write_json(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "raw_s1b_result.json"), result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
