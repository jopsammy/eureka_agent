"""Run cherry typecheck:web via bundled JS tsc (fallback for tsgo RSS gate).

Usage:
  python run_tsc.py <out_file> [timeout_s] [project]
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: run_tsc.py <out> [timeout_s] [project]")
        return 2
    out_file = sys.argv[1]
    timeout_s = int(sys.argv[2]) if len(sys.argv) > 2 else 280
    project = sys.argv[3] if len(sys.argv) > 3 else "tsconfig.web.json"
    heap_mb = int(sys.argv[4]) if len(sys.argv) > 4 else 1700
    node = NODE if os.path.exists(NODE) else "node.exe"
    tsc = os.path.join(CHERRY, "node_modules", "typescript", "bin", "tsc")
    if not os.path.exists(tsc):
        print(f"FAIL missing tsc entry: {tsc}")
        return 3
    cmd = [node, tsc, "--noEmit", "-p", project, "--composite", "false", "--pretty", "false", *sys.argv[5:]]
    env = dict(os.environ)
    env["NODE_OPTIONS"] = f"--max-old-space-size={heap_mb}"
    t0 = time.time()
    proc = subprocess.Popen(
        cmd,
        cwd=CHERRY,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=0x08000000,
    )
    stop_hb = threading.Event()

    def heartbeat() -> None:
        while not stop_hb.wait(8.0):
            print(f"HEARTBEAT elapsed={time.time() - t0:.1f}s", flush=True)

    hb = threading.Thread(target=heartbeat, daemon=True)
    hb.start()
    timed_out = False
    try:
        stdout, stderr = proc.communicate(timeout=timeout_s)
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        proc.kill()
        stdout, stderr = proc.communicate()
        stderr = (stderr or "") + f"\nTIMEOUT after {timeout_s}s\n"
        rc = -9
        timed_out = True
    finally:
        stop_hb.set()
    elapsed = time.time() - t0
    os.makedirs(os.path.dirname(out_file), exist_ok=True)
    with open(out_file, "w", encoding="utf-8") as fh:
        fh.write(f"CMD: {cmd}\nCWD: {CHERRY}\nNODE_OPTIONS: {env.get('NODE_OPTIONS')}\nTIMEOUT_S: {timeout_s}\n")
        fh.write(f"ELAPSED_S: {elapsed:.2f}\nTIMED_OUT: {timed_out}\nRC: {rc}\n")
        fh.write("\n===== STDOUT =====\n")
        fh.write(stdout or "")
        fh.write("\n===== STDERR =====\n")
        fh.write(stderr or "")
    print(json.dumps({"rc": rc, "timed_out": timed_out, "elapsed_s": round(elapsed, 2), "out": out_file}))
    return rc


if __name__ == "__main__":
    sys.exit(main())
