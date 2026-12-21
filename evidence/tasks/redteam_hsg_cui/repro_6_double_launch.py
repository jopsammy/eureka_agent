# -*- coding: utf-8 -*-
"""Scenario 6: double launch.

Layers:
  * ``launch_detached`` only skips when a *live guard record* is already present and
    its cmdline matches the marker. Before the guard writes its record there is a
    TOCTOU window where two launchers both spawn a guard.
  * The real single-instance gate is the cross-process runtime lock taken at the top
    of ``AuxGuardian.run()`` -- the loser exits before spawning any ward.

This script demonstrates the TOCTOU and then verifies the runtime lock is a genuine
cross-process mutex (exactly one acquirer).
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

MARKER = "u0_cui_standalone"
LOCK_WORKER = r'''
import sys, time
sys.path.insert(0, sys.argv[1])
import bridge_guardian
lk = bridge_guardian.CrossProcessLock(sys.argv[2])
ok = bool(lk.acquire())
print("ACQ", int(ok), flush=True)
time.sleep(1.2)
if ok:
    try:
        lk.release()
    except Exception:
        pass
'''


class FakeProc:
    def __init__(self, pid):
        self.pid = pid


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="rt_hsg_cui_s6_")
    paths = C.make_paths(tmp)
    result = {}
    spawned = []

    def fake_popen(cmd, **kwargs):
        spawned.append(cmd)
        return FakeProc(424242)

    try:
        # ---- 6a: two sequential launches before any guard record exists ----
        r1 = C.aux.launch_detached(paths=paths, guard_command=["fake-guard-1"],
                                   guard_marker=MARKER, popen_factory=fake_popen)
        r2 = C.aux.launch_detached(paths=paths, guard_command=["fake-guard-2"],
                                   guard_marker=MARKER, popen_factory=fake_popen)
        result["launch1"] = r1.get("launched")
        result["launch2"] = r2.get("launched")
        result["toctou_double_spawn"] = bool(r1.get("launched") and r2.get("launched"))
        result["spawn_count"] = len(spawned)

        # ---- 6b: record with a live, marker-matching guard => already_running ----
        guard_like = subprocess.Popen(
            [sys.executable, "-c", "import time;time.sleep(60)", MARKER],
            creationflags=C.NO_WINDOW, stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        C.write_json(paths.guard_record, {"pid": guard_like.pid, "kind": "aux_guard"})
        before = len(spawned)
        r3 = C.aux.launch_detached(paths=paths, guard_command=["fake-guard-3"],
                                   guard_marker=MARKER, popen_factory=fake_popen)
        result["marker_match_already_running"] = r3.get("reason") == "already_running"
        result["marker_match_spawned_more"] = len(spawned) > before
        C.kill_pid(guard_like.pid)

        # ---- 6c: cross-process runtime lock = exactly one winner ----
        worker = os.path.join(tmp, "lock_worker.py")
        with open(worker, "w", encoding="utf-8") as fh:
            fh.write(LOCK_WORKER)
        runtime_lock = os.path.join(tmp, "runtime.lock")
        p1 = subprocess.Popen([sys.executable, worker, C.ROOT, runtime_lock],
                              creationflags=C.NO_WINDOW, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              text=True)
        time.sleep(0.25)
        p2 = subprocess.Popen([sys.executable, worker, C.ROOT, runtime_lock],
                              creationflags=C.NO_WINDOW, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              text=True)
        try:
            o1 = p1.stdout.readline().strip()
            o2 = p2.stdout.readline().strip()
        finally:
            p1.wait(timeout=6); p2.wait(timeout=6)
        result["lock_worker_1"] = o1
        result["lock_worker_2"] = o2
        acquired = [o1 == "ACQ 1", o2 == "ACQ 1"]
        result["runtime_lock_exactly_one"] = sum(acquired) == 1
    finally:
        for p in []:
            pass
        time.sleep(0.2)
        try:
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)
        except Exception:
            pass

    # With identical params: runtime lock ensures one guard/ward => not vulnerable
    # to two wards; but the launcher TOCTOU still spawns two transient guard procs.
    if result.get("runtime_lock_exactly_one") and not result.get("toctou_double_spawn"):
        verdict = "SAFE"
    elif result.get("runtime_lock_exactly_one"):
        verdict = "SAFE_WITH_LAUNCHER_TOCTOU"
    else:
        verdict = "VULNERABLE"
    C.emit("S6_double_launch", verdict, **result)
    C.write_json(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "raw_s6_result.json"), result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
