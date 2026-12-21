# -*- coding: utf-8 -*-
"""Detached launcher for R18_FIX_CHILD2 formal child-stop n>=21 run.

Shell timeouts make a single blocking command unsafe; spawn the runner with
CREATE_NO_WINDOW, redirect to a log, exit immediately; poll SUMMARY.json separately.
Operator env (same as stack_boot_v4) is set here explicitly.
"""
import json
import os
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "r18")
RUNNER = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122", "_harness",
                     "run_p5_ss_n21_v4.py")
CFG70 = os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                     "kernel-data-70", "kernel_config_70.json")
BATCH = "R18_FIX_CHILD2"
CREATE_NO_WINDOW = 0x08000000

env = dict(os.environ)
env.update({
    "EUREKA_LEASE_TTL_MS": "180000",
    "EUREKA_EXEC_CONFIG": CFG70,
    "EUREKA_KERNEL_WRITE_LAG_MS_MAX": "120000",
    "TASK_MAX_DEPTH": "3",
    "MAX_TOOL_ROUNDS": "12",
    "MAX_MODEL_CALLS": "16",
    "PYTHONIOENCODING": "utf-8",
})
env.pop("EUREKA_INTERRUPT_JOIN_SYNC", None)

os.makedirs(OUT, exist_ok=True)
log = os.path.join(OUT, "R18_FIX_CHILD2.runner.log")
err = os.path.join(OUT, "R18_FIX_CHILD2.runner.err.log")
cmd = [sys.executable, RUNNER, "--batch-name", BATCH,
       "--max-segments", "8", "--max-attempts", "60"]
fo = open(log, "ab")
fe = open(err, "ab")
p = subprocess.Popen(cmd, cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                     stdout=fo, stderr=fe, creationflags=CREATE_NO_WINDOW)
meta = {"pid": p.pid, "batch": BATCH, "cmd": cmd,
        "started": time.strftime("%Y-%m-%dT%H:%M:%S"), "log": log, "err": err}
with open(os.path.join(OUT, "R18_FIX_CHILD2.launch.json"), "w", encoding="utf-8") as fh:
    json.dump(meta, fh, ensure_ascii=False, indent=1)
print(json.dumps(meta, ensure_ascii=True))
