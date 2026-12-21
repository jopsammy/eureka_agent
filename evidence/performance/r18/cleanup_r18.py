# -*- coding: utf-8 -*-
"""R18 precise cleanup of the dev-70 own stack only.

Order: start_dev --stop --json -> run_r17 --stop --arm clean -> kernel_launcher --stop.
Never touches shared kernel 4096 / 23336, shared bridge 8770 / 8779, or Cherry 23333.
Records PIDs + six-port FREE state; verifies shared owners unchanged.
"""
import json
import os
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
V4 = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122", "_harness")
if V4 not in sys.path:
    sys.path.insert(0, V4)
import run_r17_root_n21_v4 as R  # noqa: E402

START_DEV = os.path.join(ROOT, "start_dev.py")
RUN_R17 = os.path.join(ROOT, "test_reports", "r17", "_harness", "run_r17.py")
KERNEL_LAUNCHER = os.path.join(ROOT, "test_reports", "r17", "_harness", "kernel_launcher_r17.py")
OWN_PORTS = [5243, 9403, 23403, 23404, 23342, 8781]
SHARED_PORTS = [4096, 23336, 8770, 8779, 23333]
CREATE_NO_WINDOW = 0x08000000
OUT = os.path.join(ROOT, "test_reports", "r18", "cleanup_result.json")


def _owners(ports):
    out = {}
    try:
        lines = subprocess.run(["powershell", "-NoProfile", "-Command",
                                "Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | "
                                "ForEach-Object { \"$($_.LocalPort)|$($_.OwningProcess)\" }"],
                               capture_output=True, text=True, timeout=30,
                               creationflags=CREATE_NO_WINDOW).stdout
        for ln in lines.splitlines():
            if "|" in ln:
                p, pid = ln.strip().split("|", 1)
                try:
                    p = int(p)
                except ValueError:
                    continue
                if p in ports:
                    out.setdefault(p, []).append(int(pid))
    except Exception as exc:  # noqa: BLE001
        out["error"] = repr(exc)
    return out


def _run(cmd, timeout=120):
    t0 = time.monotonic()
    try:
        p = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True,
                           timeout=timeout, creationflags=CREATE_NO_WINDOW)
        return {"cmd": cmd[-2:], "rc": p.returncode,
                "wall_s": round(time.monotonic() - t0, 1),
                "stdout_tail": (p.stdout or "")[-1200:],
                "stderr_tail": (p.stderr or "")[-600:]}
    except subprocess.TimeoutExpired:
        return {"cmd": cmd[-2:], "rc": None, "timed_out": True,
                "wall_s": round(time.monotonic() - t0, 1)}


env = R._restart_env()
env.pop("EUREKA_INTERRUPT_JOIN_SYNC", None)
rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
       "own_pids_before": _owners(OWN_PORTS),
       "shared_owners_before": _owners(SHARED_PORTS),
       "steps": {}}

rec["steps"]["start_dev_stop"] = _run([sys.executable, START_DEV, "--stop", "--json"], 120)
rec["steps"]["run_r17_stop"] = _run([sys.executable, RUN_R17, "--stop", "--arm", "clean"], 120)
rec["steps"]["kernel_launcher_stop"] = _run([sys.executable, KERNEL_LAUNCHER, "--stop"], 120)

# bounded wait for own ports to clear (~20s)
deadline = time.monotonic() + 25
own_after = {}
while time.monotonic() < deadline:
    own_after = _owners(OWN_PORTS)
    if not own_after:
        break
    time.sleep(1.0)

rec["own_pids_after"] = own_after
rec["six_ports_free"] = (not own_after)
rec["shared_owners_after"] = _owners(SHARED_PORTS)
rec["shared_untouched"] = (rec["shared_owners_after"] == rec["shared_owners_before"])
rec["avail_mb"] = R._avail_mb()
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(rec, fh, ensure_ascii=False, indent=1)
print(json.dumps({
    "own_pids_before": rec["own_pids_before"],
    "own_pids_after": rec["own_pids_after"],
    "six_ports_free": rec["six_ports_free"],
    "shared_untouched": rec["shared_untouched"],
    "shared_after": rec["shared_owners_after"],
    "avail_mb": rec["avail_mb"],
    "step_rc": {k: v.get("rc") for k, v in rec["steps"].items()},
    "out": OUT,
}, ensure_ascii=True))
