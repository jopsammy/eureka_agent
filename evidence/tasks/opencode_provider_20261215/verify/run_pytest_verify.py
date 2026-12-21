"""Independent pytest runner for verification."""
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

ROOT = r"D:\eureka_agent"


def main() -> int:
    # usage: run_pytest_verify.py <out_file> <timeout_s> <target> [target...]
    if len(sys.argv) < 4:
        print("usage: run_pytest_verify.py <out_file> <timeout_s> <target> [...]")
        return 2
    out_file, timeout_s = sys.argv[1], int(sys.argv[2])
    targets = sys.argv[3:]
    cmd = [sys.executable, "-m", "pytest", *targets, "-q", "-p", "no:cacheprovider"]
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    t0 = time.time()
    try:
        proc = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True,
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
        fh.write(f"CMD: {cmd}\nCWD: {ROOT}\nTIMEOUT_S: {timeout_s}\n")
        fh.write(f"ELAPSED_S: {elapsed:.2f}\nTIMED_OUT: {timed_out}\nRC: {rc}\n")
        fh.write("\n===== STDOUT =====\n" + (stdout or ""))
        fh.write("\n===== STDERR =====\n" + (stderr or ""))
    tail = "\n".join((stdout or "").strip().splitlines()[-12:])
    print(tail)
    print(json.dumps({"rc": rc, "timed_out": timed_out, "elapsed_s": round(elapsed, 2),
                      "out": out_file}, ensure_ascii=False))
    return rc


if __name__ == "__main__":
    sys.exit(main())
