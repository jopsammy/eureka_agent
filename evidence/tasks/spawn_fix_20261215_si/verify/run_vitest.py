"""Independent verification runner (SI leaf verifier, 2026-12-15).

Invoke cherry vitest via node.exe through Python subprocess. Fresh copy owned by the
independent verifier leaf; does NOT read/reuse any implementer output directory.

Usage:
  python run_vitest.py <test_rel_path> <project> <out_file> [timeout_s]
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"


def main() -> int:
    if len(sys.argv) < 4:
        print("usage: run_vitest.py <test> <project> <out> [timeout_s]")
        return 2
    test_rel, project, out_file = sys.argv[1], sys.argv[2], sys.argv[3]
    timeout_s = int(sys.argv[4]) if len(sys.argv) > 4 else 120
    node = NODE if os.path.exists(NODE) else "node.exe"
    vitest = os.path.join(CHERRY, "node_modules", "vitest", "vitest.mjs")
    if not os.path.exists(vitest):
        print(f"FAIL missing vitest entry: {vitest}")
        return 3
    cmd = [
        node,
        vitest,
        "run",
        test_rel,
        "--project",
        project,
        "--pool=forks",
        "--poolOptions.forks.singleFork=true",
        "--no-file-parallelism",
        "--reporter=verbose",
    ]
    env = dict(os.environ)
    env.setdefault("CI", "1")
    t0 = time.time()
    try:
        proc = subprocess.run(
            cmd,
            cwd=CHERRY,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
            creationflags=0x08000000,
        )
        rc = proc.returncode
        stdout, stderr = proc.stdout, proc.stderr
        timed_out = False
    except subprocess.TimeoutExpired as exc:
        rc = -9
        stdout = exc.stdout if isinstance(exc.stdout, str) else ""
        stderr = (exc.stderr if isinstance(exc.stderr, str) else "") + f"\nTIMEOUT after {timeout_s}s\n"
        timed_out = True
    elapsed = time.time() - t0
    os.makedirs(os.path.dirname(out_file), exist_ok=True)
    with open(out_file, "w", encoding="utf-8") as fh:
        fh.write(f"CMD: {cmd}\nCWD: {CHERRY}\nNODE: {node}\nTIMEOUT_S: {timeout_s}\n")
        fh.write(f"ELAPSED_S: {elapsed:.2f}\nTIMED_OUT: {timed_out}\nRC: {rc}\n")
        fh.write("\n===== STDOUT =====\n")
        fh.write(stdout or "")
        fh.write("\n===== STDERR =====\n")
        fh.write(stderr or "")
    print(json.dumps({"rc": rc, "timed_out": timed_out, "elapsed_s": round(elapsed, 2), "out": out_file}))
    return rc


if __name__ == "__main__":
    sys.exit(main())
