# -*- coding: utf-8 -*-
"""Detached, windowless launcher for L-R soak.py. Prints pid, returns immediately."""
import os
import subprocess
import sys
import time

REPO = r"D:\eureka_agent"
PY = r"D:\miniconda3\python.exe"
LR = os.path.join(REPO, "test_reports", "longrun_soak", "wave2", "L-R")
SOAK = os.path.join(LR, "soak.py")
DETACHED = 0x00000008
NO_WINDOW = 0x08000000
NEW_GROUP = 0x00000200
BREAKAWAY = 0x01000000


def main():
    run_id = sys.argv[1] if len(sys.argv) > 1 else time.strftime("%Y%m%d_%H%M%S")
    extra = sys.argv[2:]
    args = [PY, SOAK, "--run-id", run_id] + extra
    out = open(os.path.join(LR, "soak.stdout.log"), "w", encoding="utf-8", errors="replace")
    err = open(os.path.join(LR, "soak.stderr.log"), "w", encoding="utf-8", errors="replace")
    p = subprocess.Popen(args, cwd=REPO, stdout=out, stderr=err, stdin=subprocess.DEVNULL,
                         creationflags=DETACHED | NO_WINDOW | NEW_GROUP | BREAKAWAY)
    with open(os.path.join(LR, "soak.pid"), "w", encoding="ascii") as fh:
        fh.write(str(p.pid))
    print("SOAK_PID", p.pid, "RUN_ID", run_id, "ARGS", extra)


if __name__ == "__main__":
    main()
