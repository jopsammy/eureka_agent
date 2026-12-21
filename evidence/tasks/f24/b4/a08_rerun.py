# -*- coding: utf-8 -*-
"""A-08 single-case disambiguation reruns (<=300s, no window). Writes to b4/logs."""
from __future__ import annotations

import ctypes
import datetime
import json
import os
import subprocess
import time

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "f24", "b4")
LOGS = os.path.join(OUT, "logs")
PNPM = r"C:\Users\jopsa\AppData\Roaming\npm\node_global\pnpm.cmd"
CHERRY = os.path.join(ROOT, "cherry-studio-v1.9")
M9 = os.path.join(ROOT, "modules", "模块9_IDE监视宿主")
NO_WINDOW = 0x08000000

CASES = [
    dict(id="R-gating-52terminal", cwd=M9, timeout=180,
         cmd=["cmd.exe", "/c", PNPM, "exec", "vitest", "run",
              "src/host/__tests__/stress/gatingBridgeDead.test.ts",
              "-t", "52 终态并发"]),
    dict(id="R-logger-rotation", cwd=CHERRY, timeout=300,
         cmd=["cmd.exe", "/c", PNPM, "vitest", "run", "--project", "main",
              "src/main/services/__tests__/LoggerRotation.test.ts", "--silent"]),
    dict(id="R-shared-rerun", cwd=CHERRY, timeout=120,
         cmd=["cmd.exe", "/c", PNPM, "vitest", "run", "--project", "shared", "--silent"]),
]


def avail_mb() -> int:
    class M(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
    st = M(); st.dwLength = ctypes.sizeof(M)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
    return int(st.ullAvailPhys / (1024 * 1024))


def main():
    results = []
    for c in CASES:
        a0 = avail_mb()
        if a0 < 6144:
            results.append(dict(id=c["id"], status="aborted_resource_gate", avail_mb=a0)); continue
        t0 = time.time()
        try:
            p = subprocess.run(c["cmd"], cwd=c["cwd"], capture_output=True,
                               timeout=c["timeout"], creationflags=NO_WINDOW)
            rc, status, out = p.returncode, ("completed" if p.returncode == 0 else f"rc={p.returncode}"), p.stdout + b"\n[stderr]\n" + p.stderr
        except subprocess.TimeoutExpired as e:
            rc, status, out = None, "timeout", (e.stdout or b"") + b"\n[stderr]\n" + (e.stderr or b"")
        elapsed = round(time.time() - t0, 2)
        path = os.path.join(LOGS, c["id"] + ".txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"### id={c['id']}\n### cmd={' '.join(c['cmd'])}\n### cwd={c['cwd']}\n")
            f.write(f"### elapsed={elapsed}s rc={rc} status={status} avail={a0}->{avail_mb()}\n### ---- output ----\n")
            f.write(out.decode("utf-8", errors="replace"))
        results.append(dict(id=c["id"], rc=rc, status=status, elapsed_s=elapsed,
                            avail_mb_before=a0, log=os.path.relpath(path, ROOT)))
        print(f"[{c['id']}] rc={rc} elapsed={elapsed}s status={status}", flush=True)
    with open(os.path.join(OUT, "a08_rerun_results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
