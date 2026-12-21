"""Leaf B cherry vitest runner (node.exe via Python subprocess; hidden window).

Usage:
  python run_vitest.py <out_file> <timeout_s> <test_rel> [test_rel...] [-- extra args]
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"


def progress(obj: dict) -> None:
    line = "PROGRESS " + json.dumps(obj, ensure_ascii=False)
    print(line, flush=True)
    pf = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if pf:
        try:
            with open(pf, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except Exception:  # noqa: BLE001
            pass


def main() -> int:
    if len(sys.argv) < 4:
        print("usage: run_vitest.py <out_file> <timeout_s> <test_rel> [test_rel...]")
        return 2
    out_file = sys.argv[1]
    timeout_s = int(sys.argv[2])
    rest = sys.argv[3:]
    extra: list[str] = []
    if "--" in rest:
        idx = rest.index("--")
        extra = rest[idx + 1:]
        rest = rest[:idx]
    tests = rest
    node = NODE if os.path.exists(NODE) else "node.exe"
    vitest = os.path.join(CHERRY, "node_modules", "vitest", "vitest.mjs")
    if not os.path.exists(vitest):
        print(f"FAIL missing vitest entry: {vitest}")
        return 3
    cmd = [
        node,
        vitest,
        "run",
        *tests,
        "--project",
        "main",
        "--pool=forks",
        "--poolOptions.forks.singleFork=true",
        "--no-file-parallelism",
        "--reporter=verbose",
        *extra,
    ]
    env = dict(os.environ)
    env.setdefault("CI", "1")
    progress({"phase": "start", "tests": tests})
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
        stderr = (exc.stderr if isinstance(exc.stderr, str) else "") + \
            f"\nTIMEOUT after {timeout_s}s\n"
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
    tail = "\n".join((stdout or "").strip().splitlines()[-12:])
    if tail:
        print(tail)
    progress({"phase": "done", "exit": rc, "timed_out": timed_out,
              "elapsed_s": round(elapsed, 3)})
    print(json.dumps({"rc": rc, "timed_out": timed_out,
                      "elapsed_s": round(elapsed, 2), "out": out_file},
                     ensure_ascii=False))
    return rc


if __name__ == "__main__":
    sys.exit(main())
