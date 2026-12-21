# -*- coding: utf-8 -*-
"""Run a cherry npm script through python subprocess (PS direct node/pnpm is blocked).

Usage: python run_typecheck.py <script_name> <evidence_dir>
Writes <evidence_dir>/<script>.stdout.log/.stderr.log and <script>.result.json.
Code-level wall: subprocess.run(timeout=...) + monotonic timing; no shell PIPE read.
"""
import io
import json
import os
import subprocess
import sys
import time

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
CREATE_NO_WINDOW = 0x08000000
WALL_S = 290


def main():
    script = sys.argv[1]
    evdir = sys.argv[2]
    os.makedirs(evdir, exist_ok=True)
    tag = script.replace(":", "_")
    out_path = os.path.join(evdir, tag + ".stdout.log")
    err_path = os.path.join(evdir, tag + ".stderr.log")
    res_path = os.path.join(evdir, tag + ".result.json")
    cmd = ["pnpm.cmd", "run", script]
    t0 = time.monotonic()
    rec = {"script": script, "cmd": cmd, "cwd": CHERRY, "wall_limit_s": WALL_S}
    with io.open(out_path, "w", encoding="utf-8", errors="replace") as fo, \
            io.open(err_path, "w", encoding="utf-8", errors="replace") as fe:
        try:
            proc = subprocess.run(
                cmd, cwd=CHERRY, stdout=fo, stderr=fe, timeout=WALL_S,
                creationflags=CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
            rec["exit_code"] = proc.returncode
            rec["timed_out"] = False
        except subprocess.TimeoutExpired:
            rec["exit_code"] = None
            rec["timed_out"] = True
    rec["wall_actual_s"] = round(time.monotonic() - t0, 3)
    rec["stdout_log"] = out_path
    rec["stderr_log"] = err_path
    with io.open(res_path, "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=2)
    print(json.dumps(rec, ensure_ascii=False))
    return 0 if rec.get("exit_code") == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
