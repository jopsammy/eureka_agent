"""C-f36-2: real cross-process guard lock (two independent Python processes)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
MOD = ROOT / "modules" / "模块0_核适配层"
OUT = ROOT / "test_reports" / "f36" / "c2_dual"
OUT.mkdir(parents=True, exist_ok=True)
LOCK = OUT / "guard.lock"
EVID = OUT / "c2_dual.json"

HOLDER = r'''
import json, os, sys, time
sys.path.insert(0, r"D:\eureka_agent\modules\模块0_核适配层")
import kernel_guardian as kg
paths = kg.GuardPaths(lease=r"%s", guard_record=r"%s", lock=r"%s", events=r"%s")
g = kg.KernelGuardian(paths=paths, health_fn=lambda p: {}, port_scan_fn=lambda: [])
ok = g.acquire_runtime_lock()
open(r"%s", "w", encoding="utf-8").write(json.dumps({"pid": os.getpid(), "acquired": ok}))
time.sleep(6)
g.release_runtime_lock()
''' % (OUT / "holder_lease.json", OUT / "holder_guard.json", LOCK, OUT / "holder_events.jsonl", OUT / "holder_ready.json")

PROBE = r'''
import json, os, sys
sys.path.insert(0, r"D:\eureka_agent\modules\模块0_核适配层")
import kernel_guardian as kg
paths = kg.GuardPaths(lease=r"%s", guard_record=r"%s", lock=r"%s", events=r"%s")
g = kg.KernelGuardian(paths=paths, health_fn=lambda p: {}, port_scan_fn=lambda: [])
ok = g.acquire_runtime_lock()
print(json.dumps({"pid": os.getpid(), "acquired": ok}))
if ok:
    g.release_runtime_lock()
''' % (OUT / "probe_lease.json", OUT / "probe_guard.json", LOCK, OUT / "probe_events.jsonl")

AFTER = PROBE.replace("probe_lease", "after_lease").replace("probe_guard", "after_guard").replace("probe_events", "after_events")


def run(code: str, timeout=20):
    p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout,
                       creationflags=0x08000000)
    return {"rc": p.returncode, "stdout": p.stdout.strip(), "stderr": p.stderr.strip()}


def now():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def main():
    result = {"case": "C-f36-2 cross-process lock", "startedAt": now()}
    try:
        try:
            LOCK.unlink()
        except FileNotFoundError:
            pass
        holder = subprocess.Popen([sys.executable, "-c", HOLDER], stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, text=True, encoding="utf-8",
                                  errors="replace", creationflags=0x08000000)
        deadline = time.time() + 10
        ready = None
        while time.time() < deadline:
            try:
                ready = json.loads((OUT / "holder_ready.json").read_text(encoding="utf-8"))
                break
            except Exception:
                time.sleep(0.1)
        if not ready or not ready.get("acquired"):
            raise RuntimeError(f"holder failed to acquire: {ready}")
        probe = run(PROBE)
        result["holder"] = ready
        result["probeWhileHeld"] = probe
        result["probeAcquiredWhileHeld"] = json.loads(probe["stdout"]).get("acquired") if probe["stdout"] else None
        holder.wait(timeout=15)
        result["holderExit"] = holder.returncode
        time.sleep(0.3)
        after = run(AFTER)
        result["afterRelease"] = after
        result["afterAcquired"] = json.loads(after["stdout"]).get("acquired") if after["stdout"] else None
        result["ok"] = (
            result["probeAcquiredWhileHeld"] is False
            and result["afterAcquired"] is True
            and holder.returncode == 0
        )
        # RED counterfactual: if probe acquired while held, the assertion must fail.
        if result["probeAcquiredWhileHeld"] is True:
            raise AssertionError("RED: second process acquired the lock while held")
        if result["afterAcquired"] is not True:
            raise AssertionError("RED: lock not released after holder exit")
        return 0 if result["ok"] else 1
    except Exception as exc:
        result["error"] = repr(exc)
        return 1
    finally:
        result["finishedAt"] = now()
        EVID.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2)[:3000])


if __name__ == "__main__":
    sys.exit(main())
