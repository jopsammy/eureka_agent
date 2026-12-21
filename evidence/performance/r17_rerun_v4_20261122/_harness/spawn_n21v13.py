# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf N21-V13: detached spawn of the n21 V13 sampling runner.

Records the exact runner PID + log paths in runs/_SPAWN_N21V13.json. The runner owns its
own output dir (runs/R17_ROOT_N21V13); the log lives OUTSIDE it so run_batch's
"refuse non-empty output dir" guard is preserved.
"""
import json
import os
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
V4 = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122")
HARNESS = os.path.join(V4, "_harness")
RUNNER = os.path.join(HARNESS, "run_r17_root_n21_v4.py")
CFG70 = os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                     "kernel-data-70", "kernel_config_70.json")
RUNS = os.path.join(V4, "runs")
LOG = os.path.join(RUNS, "_RUNNER_N21V13_console.log")
ERR = os.path.join(RUNS, "_RUNNER_N21V13_stderr.log")
SPAWN = os.path.join(RUNS, "_SPAWN_N21V13.json")
NO_WINDOW = 0x08000000

ENV = {
    "EUREKA_LEASE_TTL_MS": "180000",
    "EUREKA_EXEC_CONFIG": CFG70,
    "EUREKA_KERNEL_CONFIG_PATH": CFG70,
    "EUREKA_KERNEL_WRITE_LAG_MS_MAX": "120000",
    "TASK_MAX_DEPTH": "3",
    "MAX_TOOL_ROUNDS": "12",
    "MAX_MODEL_CALLS": "16",
    "R17_FLIP_WATCH_S": "55",
    "R17_OFFSET": "70",
    "R17_INSTANCE_TAG": "dev-70",
    "R17_ROOT_KEEPALIVE_STYLE": "segmented",
}


def main():
    os.makedirs(RUNS, exist_ok=True)
    env = dict(os.environ)
    env.update(ENV)
    env["PYTHONIOENCODING"] = "utf-8"
    cmd = [sys.executable, RUNNER,
           "--batch-name", "R17_ROOT_N21V13",
           "--max-attempts", "60",
           "--max-segments", "8"]
    of = open(LOG, "wb")
    ef = open(ERR, "wb")
    try:
        p = subprocess.Popen(cmd, cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                             stdout=of, stderr=ef,
                             creationflags=(subprocess.DETACHED_PROCESS
                                            | subprocess.CREATE_NEW_PROCESS_GROUP
                                            | NO_WINDOW))
    finally:
        of.close()
        ef.close()
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "pid": p.pid, "cmd": cmd,
           "env_keys": sorted(ENV.keys()), "log": LOG, "stderr": ERR,
           "batch": "R17_ROOT_N21V13", "wall_budget_s": 3600,
           "max_attempts": 60, "max_segments": 8}
    with open(SPAWN, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
    print(json.dumps(rec, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
