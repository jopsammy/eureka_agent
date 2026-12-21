# -*- coding: utf-8 -*-
"""f24 W3+W6+W7 复跑 runner（证据落 close_gap/；无窗；单命令硬限 300s；资源门）。

用法：
    python test_reports/f24/close_gap/_run_w_batch.py --phase red
    python test_reports/f24/close_gap/_run_w_batch.py --phase green
    python test_reports/f24/close_gap/_run_w_batch.py --phase cf_w3   # W3 server=None 反事实
"""
from __future__ import annotations

import ctypes
import datetime as dtime
import json
import os
import re
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
OUTDIR = os.path.join(ROOT, "test_reports", "f24", "close_gap")
PY = sys.executable
NO_WINDOW = 0x08000000
CMD_TIMEOUT = 300
MEM_HARD_MB = 6144

CMDS = {
    "W3": [PY, "-X", "utf8", "-m", "pytest",
           "modules/模块0_核适配层/test_u0_timing.py::TestT17BridgeSseReconnect"
           "::test_stream_reconnects_after_kernel_eof", "-v"],
    "W6": [PY, "-X", "utf8", "-m", "pytest", "tests/integration/test_gn004_chain.py", "-v"],
    "W7": [PY, "-X", "utf8", "-m", "pytest",
           "tests/integration/test_fault_injection.py"
           "::test_bridge_restart_rebuilds_projection_from_ledger", "-v"],
    "CF_W3": [PY, "-X", "utf8",
              os.path.join(OUTDIR, "_w3_counterfactual.py")],
}


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def avail_mb() -> int:
    m = MEMORYSTATUSEX()
    m.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return int(m.ullAvailPhys // 1048576)


def now_iso() -> str:
    return dtime.datetime.now().isoformat(timespec="seconds")


def run(name: str, argv: list, phase: str) -> dict:
    env = dict(os.environ)
    env["PYTHONPATH"] = os.path.join(ROOT, "modules")
    env["PYTHONIOENCODING"] = "utf-8"
    for k in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"):
        env.pop(k, None)
    env["NO_PROXY"] = "*"
    out_path = os.path.join(OUTDIR, f"{name}_{phase}.txt")
    started, t0 = now_iso(), time.time()
    with open(out_path, "wb") as fout:
        p = subprocess.Popen(argv, cwd=ROOT, env=env, stdout=fout,
                             stderr=subprocess.STDOUT, creationflags=NO_WINDOW)
        timed_out = False
        try:
            rc = p.wait(timeout=CMD_TIMEOUT)
        except subprocess.TimeoutExpired:
            timed_out = True
            p.kill()
            rc = None
    elapsed = round(time.time() - t0, 2)
    text = open(out_path, encoding="utf-8", errors="replace").read()
    counts = {
        "passed": (re.findall(r"(\d+) passed", text) or [None])[-1],
        "failed": (re.findall(r"(\d+) failed", text) or [None])[-1],
        "collected": (re.findall(r"collected (\d+) item", text) or
                      re.findall(r"(\d+) tests? collected", text) or [None])[-1],
    }
    return {"name": name, "phase": phase, "cmd": " ".join(argv), "cwd": ROOT,
            "started": started, "elapsed_s": elapsed, "timeout_s": CMD_TIMEOUT,
            "timed_out": timed_out, "exit_rc": rc, "counts": counts,
            "artifact": os.path.relpath(out_path, ROOT).replace("\\", "/")}


def main() -> int:
    phase = "red"
    if "--phase" in sys.argv:
        phase = sys.argv[sys.argv.index("--phase") + 1]
    plan = {"red": ["W3", "W6", "W7"], "green": ["W3", "W6", "W7"],
            "cf_w3": ["CF_W3"]}.get(phase)
    if plan is None:
        print("unknown phase: %s" % phase)
        return 2
    if "--only" in sys.argv:
        only = {x.strip() for x in sys.argv[sys.argv.index("--only") + 1].split(",") if x.strip()}
        plan = [x for x in plan if x in only]
    os.makedirs(OUTDIR, exist_ok=True)
    a0 = avail_mb()
    print(f"[runner] phase={phase} avail={a0}MB hard_gate={MEM_HARD_MB}MB", flush=True)
    if a0 < MEM_HARD_MB:
        print("[runner] ABORT: avail below hard gate", flush=True)
        return 2
    results = {"phase": phase, "started": now_iso(), "avail_start_mb": a0,
               "runs": []}
    for name in plan:
        if avail_mb() < MEM_HARD_MB:
            results["aborted"] = f"avail below {MEM_HARD_MB}MB before {name}"
            print("[runner] ABORT: " + results["aborted"], flush=True)
            break
        print(f"[runner] run {name} …", flush=True)
        r = run(name, CMDS[name], phase)
        results["runs"].append(r)
        print(f"[runner] {name} rc={r['exit_rc']} elapsed={r['elapsed_s']}s "
              f"counts={r['counts']} out={r['artifact']}", flush=True)
    results["ended"] = now_iso()
    results["avail_end_mb"] = avail_mb()
    with open(os.path.join(OUTDIR, f"_run_{phase}.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
