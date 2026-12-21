"""Independent vitest runner for verification (node.exe via Python subprocess)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"


def main() -> int:
    # usage: run_vitest_verify.py <out_file> <timeout_s> <project> <test_rel> [test_rel...]
    if len(sys.argv) < 5:
        print("usage: run_vitest_verify.py <out_file> <timeout_s> <project> <test_rel> [...]")
        return 2
    out_file, timeout_s, project = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    tests = sys.argv[4:]
    node = NODE if os.path.exists(NODE) else "node.exe"
    vitest = os.path.join(CHERRY, "node_modules", "vitest", "vitest.mjs")
    if not os.path.exists(vitest):
        print(json.dumps({"rc": 3, "error": f"missing vitest: {vitest}"}))
        return 3
    cmd = [
        node, vitest, "run", *tests, "--project", project,
        "--pool=forks", "--poolOptions.forks.singleFork=true",
        "--no-file-parallelism", "--reporter=verbose",
    ]
    env = dict(os.environ)
    env.setdefault("CI", "1")
    t0 = time.time()
    try:
        proc = subprocess.run(cmd, cwd=CHERRY, env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=timeout_s,
                              creationflags=0x08000000)
        rc, stdout, stderr, timed_out = proc.returncode, proc.stdout, proc.stderr, False
    except subprocess.TimeoutExpired as exc:
        rc = -9
        stdout = exc.stdout if isinstance(exc.stdout, str) else ""
        stderr = (exc.stderr if isinstance(exc.stderr, str) else "") + f"\nTIMEOUT {timeout_s}s\n"
        timed_out = True
    elapsed = time.time() - t0
    os.makedirs(os.path.dirname(out_file), exist_ok=True)
    with open(out_file, "w", encoding="utf-8") as fh:
        fh.write(f"CMD: {cmd}\nCWD: {CHERRY}\nPROJECT: {project}\nTIMEOUT_S: {timeout_s}\n")
        fh.write(f"ELAPSED_S: {elapsed:.2f}\nTIMED_OUT: {timed_out}\nRC: {rc}\n")
        fh.write("\n===== STDOUT =====\n" + (stdout or ""))
        fh.write("\n===== STDERR =====\n" + (stderr or ""))
    tail = "\n".join((stdout or "").strip().splitlines()[-15:])
    print(tail)
    print(json.dumps({"rc": rc, "timed_out": timed_out, "elapsed_s": round(elapsed, 2),
                      "out": out_file}, ensure_ascii=False))
    return rc


if __name__ == "__main__":
    sys.exit(main())
