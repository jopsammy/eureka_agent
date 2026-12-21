# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf FLIP55: spawn the bounded supervisor DETACHED (no window) and return.

Prints {ok, pid, label, supervise_cmd, spawn_log}. The supervisor enforces the load guardrail
(avail<6144MB / CPU>85% sustained 30s -> kill runner tree) and a supervision deadline. All
child processes are spawned with CREATE_NO_WINDOW (no desktop popups).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
V4 = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122")
CTL = os.path.join(V4, "runs", "_FLIP55_CTL")
SUPERVISE = os.path.join(V4, "_harness", "flip55_supervise.py")
CREATE_NO_WINDOW = 0x08000000


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch-name", required=True)
    ap.add_argument("--max-attempts", type=int, required=True)
    ap.add_argument("--max-segments", type=int, required=True)
    ap.add_argument("--deadline-s", type=int, required=True)
    ap.add_argument("--label", required=True)
    args = ap.parse_args()

    os.makedirs(CTL, exist_ok=True)
    pid_path = os.path.join(CTL, "%s.supervisor.pid" % args.label)
    spawn_log = os.path.join(CTL, "%s.spawn.log" % args.label)
    if os.path.exists(pid_path):
        try:
            old = int(open(pid_path, "r", encoding="utf-8").read().strip())
            import psutil
            if psutil.pid_exists(old):
                print(json.dumps({"ok": False, "error": "supervisor_already_alive",
                                  "pid": old, "label": args.label}))
                return 2
        except Exception:  # noqa: BLE001
            pass

    cmd = [sys.executable, SUPERVISE,
           "--batch-name", args.batch_name,
           "--max-attempts", str(args.max_attempts),
           "--max-segments", str(args.max_segments),
           "--deadline-s", str(args.deadline_s),
           "--label", args.label]
    logf = open(spawn_log, "wb")
    try:
        proc = subprocess.Popen(cmd, cwd=ROOT, stdin=subprocess.DEVNULL,
                                stdout=logf, stderr=subprocess.STDOUT,
                                creationflags=CREATE_NO_WINDOW)
    finally:
        logf.close()
    with open(pid_path, "w", encoding="utf-8") as fh:
        fh.write(str(proc.pid))
    out = {"ok": True, "pid": proc.pid, "label": args.label,
           "batch_name": args.batch_name, "deadline_s": args.deadline_s,
           "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "supervise_cmd": cmd, "spawn_log": spawn_log}
    print(json.dumps(out, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
