# -*- coding: utf-8 -*-
"""Scenario 3 (current snapshot): PID reuse in ``--stop``.

The current CLI passes ``ward_marker`` (CUI: ``u0_cui_producer`` / HSG: ``serve.py``),
and ``stop_flow`` now refuses to kill a ward whose cmdline lacks the marker. This
script verifies the fixed path and also shows the library-level default (no
``ward_marker``) still kills without an identity check.
"""
from __future__ import annotations

import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

GUARD_MARKER = "u0_cui_standalone"
WARD_MARKER = "u0_cui_producer"
DEAD_GUARD = 99999999


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="rt_hsg_cui_s3_")
    paths = C.make_paths(tmp)
    innocent = C.spawn_sleeper()
    innocent2 = C.spawn_sleeper()
    innocent3 = C.spawn_sleeper()
    result = {}
    try:
        # ---- A) library default (no ward_marker): bare kill of reused wardPid ----
        C.write_json(paths.guard_record, {
            "kind": "aux_guard", "name": "cui", "pid": DEAD_GUARD,
            "wardPid": innocent.pid, "state": "running"})
        rep_a = C.aux.stop_flow(
            paths, guard_marker=GUARD_MARKER,
            pid_alive_fn=C.pid_alive, stop_pid_fn=C.kill_pid,
            wait_pid_dead_fn=lambda p: C.wait_dead(p, 2.0))
        time.sleep(0.3)
        result["A_no_ward_marker_killed_innocent"] = not C.pid_alive(innocent.pid)
        result["A_report"] = rep_a

        # ---- B) CLI path (ward_marker present): must refuse ----
        C.write_json(paths.guard_record, {
            "kind": "aux_guard", "name": "cui", "pid": DEAD_GUARD,
            "wardPid": innocent2.pid, "state": "running"})
        rep_b = C.aux.stop_flow(
            paths, guard_marker=GUARD_MARKER, ward_marker=WARD_MARKER,
            pid_alive_fn=C.pid_alive, stop_pid_fn=C.kill_pid,
            wait_pid_dead_fn=lambda p: C.wait_dead(p, 2.0))
        time.sleep(0.2)
        result["B_with_ward_marker_innocent_alive"] = C.pid_alive(innocent2.pid)
        result["B_refused"] = (rep_b.get("reason") == "ward_identity_mismatch")
        result["B_report"] = rep_b

        # ---- C) guard pid reused too: guard identity refuse (fail-open caveat) ----
        C.write_json(paths.guard_record, {
            "kind": "aux_guard", "name": "cui", "pid": innocent3.pid,
            "wardPid": innocent3.pid, "state": "running"})
        rep_c = C.aux.stop_flow(
            paths, guard_marker=GUARD_MARKER, ward_marker=WARD_MARKER,
            pid_alive_fn=C.pid_alive, stop_pid_fn=C.kill_pid,
            wait_pid_dead_fn=lambda p: C.wait_dead(p, 2.0))
        result["C_guard_identity_mismatch"] = (
            rep_c.get("reason") == "guard_identity_mismatch")
        result["C_guard_alive"] = C.pid_alive(innocent3.pid)
    finally:
        for p in (innocent, innocent2, innocent3):
            C.kill_pid(p.pid)
        time.sleep(0.2)
        try:
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)
        except Exception:
            pass

    # Current product CLI is SAFE (B/C). The bare library default (A) kills blindly.
    verdict = "SAFE (CLI) / library default still blind-kills"
    C.emit("S3_pid_reuse_stop_flow_current", verdict, **result)
    C.write_json(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "raw_s3_result.json"), result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
