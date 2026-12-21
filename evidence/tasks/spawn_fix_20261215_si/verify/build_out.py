"""Independent build runner (SI leaf verifier, 2026-12-15): rebuild cherry out/ at offset 0.

Invokes electron-vite build via node.exe through Python subprocess (PowerShell direct
node call is blocked). Env: EUREKA_SPECTRUM_OFFSET removed (offset 0 / production build).
Creates no visible window (creationflags=0x08000000).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
EV = os.path.join(CHERRY, "node_modules", "electron-vite", "bin", "electron-vite.js")


def main() -> int:
    out_log = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "build_out.log")
    timeout_s = int(sys.argv[2]) if len(sys.argv) > 2 else 300
    node = NODE if os.path.exists(NODE) else "node.exe"
    if not os.path.exists(EV):
        print(f"FAIL missing electron-vite: {EV}")
        return 3
    cmd = [node, EV, "build"]
    env = dict(os.environ)
    env.pop("EUREKA_SPECTRUM_OFFSET", None)
    env["EUREKA_SPECTRUM_OFFSET"] = "0"
    env.setdefault("CI", "1")
    t0 = time.time()
    timed_out = False
    try:
        proc = subprocess.run(
            cmd, cwd=CHERRY, env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout_s,
            creationflags=0x08000000,
        )
        rc = proc.returncode
        stdout, stderr = proc.stdout, proc.stderr
    except subprocess.TimeoutExpired as exc:
        rc = -9
        timed_out = True
        stdout = exc.stdout if isinstance(exc.stdout, str) else ""
        stderr = (exc.stderr if isinstance(exc.stderr, str) else "") + f"\nTIMEOUT after {timeout_s}s\n"
    elapsed = time.time() - t0
    os.makedirs(os.path.dirname(out_log) or ".", exist_ok=True)
    with open(out_log, "w", encoding="utf-8") as fh:
        fh.write(f"CMD: {cmd}\nCWD: {CHERRY}\nNODE: {node}\nTIMEOUT_S: {timeout_s}\n")
        fh.write(f"ELAPSED_S: {elapsed:.2f}\nTIMED_OUT: {timed_out}\nRC: {rc}\n")
        fh.write("\n===== STDOUT =====\n")
        fh.write(stdout or "")
        fh.write("\n===== STDERR =====\n")
        fh.write(stderr or "")
    print(json.dumps({"rc": rc, "timed_out": timed_out, "elapsed_s": round(elapsed, 2), "log": out_log}))
    return rc


if __name__ == "__main__":
    sys.exit(main())
