"""Bounded electron-vite build runner (E): node via python subprocess, no window,
wall-limited, samples process-tree RSS + system avail; aborts on protective gates."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

import psutil

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
EV = os.path.join(CHERRY, "node_modules", "electron-vite", "bin", "electron-vite.js")
OUT = r"D:\eureka_agent\test_reports\session_double_projection_20261212\log_build.txt"

TIMEOUT_S = 300
AVAIL_FLOOR = 2048         # protective: abort if system free drops below this
RSS_CEILING_MB = 4096      # protective soft ceiling for the build tree


def tree_rss_mb(proc: psutil.Process) -> float:
    total = 0.0
    try:
        procs = [proc] + proc.children(recursive=True)
    except Exception:
        procs = [proc]
    for p in procs:
        try:
            total += p.memory_info().rss / (1024 * 1024)
        except Exception:
            pass
    return total


def main() -> int:
    cmd = [NODE, EV, "build"]
    env = dict(os.environ)
    t0 = time.time()
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(f"CMD: {cmd}\nCWD: {CHERRY}\nTIMEOUT_S: {TIMEOUT_S}\n")
        fh.flush()
        proc = subprocess.Popen(
            cmd, cwd=CHERRY, env=env, stdout=fh, stderr=subprocess.STDOUT,
            creationflags=0x08000000,
        )
        ps = psutil.Process(proc.pid)
        peak_rss = 0.0
        min_avail = psutil.virtual_memory().available / (1024 * 1024)
        aborted = None
        while proc.poll() is None:
            elapsed = time.time() - t0
            rss = tree_rss_mb(ps)
            avail = psutil.virtual_memory().available / (1024 * 1024)
            peak_rss = max(peak_rss, rss)
            min_avail = min(min_avail, avail)
            if elapsed > TIMEOUT_S:
                aborted = f"TIMEOUT {TIMEOUT_S}s"
                break
            if avail < AVAIL_FLOOR:
                aborted = f"AVAIL below {AVAIL_FLOOR}MB ({avail:.0f})"
                break
            if rss > RSS_CEILING_MB:
                aborted = f"RSS above {RSS_CEILING_MB}MB ({rss:.0f})"
                break
            time.sleep(0.5)
        if aborted:
            try:
                for c in ps.children(recursive=True):
                    c.kill()
            except Exception:
                pass
            proc.kill()
            try:
                proc.wait(timeout=10)
            except Exception:
                pass
        elapsed = time.time() - t0
        rc = proc.returncode
        summary = {
            "rc": rc,
            "elapsed_s": round(elapsed, 2),
            "peak_rss_mb": round(peak_rss, 1),
            "min_avail_mb": round(min_avail, 1),
            "aborted": aborted,
            "out": OUT,
        }
        fh.write(
            "\n===== SUMMARY =====\n" + json.dumps(summary, ensure_ascii=False, indent=2) + "\n"
        )
    print(json.dumps(summary, ensure_ascii=False))
    return rc if (rc is not None and aborted is None) else 1


if __name__ == "__main__":
    sys.exit(main())
