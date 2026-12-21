# -*- coding: utf-8 -*-
"""R16.6 shared-face READ-ONLY attach checker (kernel 23336 / bridge 8770).

Human authorization for R16.6 (guidance §8): the shared kernel/bridge are EXISTING
infrastructure owned by another campaign. They are **read-only attach only and are
NEVER started, stopped or restarted** by this campaign.

This file therefore intentionally has NO `start()` / `stop()` code path: it can only
observe and record owners. Any attempt to start/stop is refused with BLOCKED so that a
copy-modify slip can never restart the shared face (R16.5 had an authorized START path;
R16.6 does not).

Usage:
  python shared_infra_r166.py --status     # health + IPv4/IPv6 de-duplicated owners
  python shared_infra_r166.py --verify     # status + owner-drift verdict vs owners.json
  python shared_infra_r166.py --start      # BLOCKED(shared_restart_forbidden)
  python shared_infra_r166.py --stop       # BLOCKED(shared_restart_forbidden)
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
import urllib.request

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "r16_6", "shared")
KERNEL_PORT = 23336
BRIDGE_PORT = 8770
NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def _log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def _health(url, timeout=3.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return 200 <= int(r.status) < 300
    except Exception:  # noqa: BLE001
        return False


def _owners(port):
    """IPv4/IPv6 dual-stack de-duplicated LISTEN owners (never Select -First 1)."""
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             f"(Get-NetTCPConnection -LocalPort {port} -State Listen -ErrorAction SilentlyContinue | "
             f"Select-Object -ExpandProperty OwningProcess -Unique) -join ','"],
            capture_output=True, text=True, creationflags=NO_WINDOW, timeout=20)
        s = (out.stdout or "").strip()
        return sorted({int(x) for x in s.split(",") if x.strip().isdigit()})
    except Exception:  # noqa: BLE001
        return []


def snapshot():
    return {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "kernel": {"port": KERNEL_PORT, "health": _health(f"http://127.0.0.1:{KERNEL_PORT}/healthz"),
                   "owners": _owners(KERNEL_PORT)},
        "bridge": {"port": BRIDGE_PORT, "health": _health(f"http://127.0.0.1:{BRIDGE_PORT}/healthz"),
                   "owners": _owners(BRIDGE_PORT)},
        "human_cherry_23333": {"owners": _owners(23333)},
        "legacy_4096": {"owners": _owners(4096)},
    }


def recorded():
    p = os.path.join(OUT, "owners.json")
    try:
        with open(p, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return None


def status(write=False):
    snap = snapshot()
    if write:
        os.makedirs(OUT, exist_ok=True)
        with open(os.path.join(OUT, "owners.json"), "w", encoding="utf-8") as fh:
            json.dump(snap, fh, ensure_ascii=False, indent=2)
    print(json.dumps(snap, ensure_ascii=False, indent=2))
    return snap


def verify():
    """Owner-drift gate: current owners must equal the recorded ones (never restart)."""
    base = recorded()
    now = snapshot()
    if not isinstance(base, dict):
        out = {"verdict": "BLOCKED(no_recorded_owners)", "now": now,
               "note": "run --status --record first"}
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return out
    checks = {}
    for key, port in (("kernel", KERNEL_PORT), ("bridge", BRIDGE_PORT)):
        b = (base.get(key) or {}).get("owners")
        n = (now.get(key) or {}).get("owners")
        checks[key] = {"recorded": b, "now": n, "same": b == n}
    checks["kernel_healthy"] = bool((now.get("kernel") or {}).get("health"))
    checks["bridge_healthy"] = bool((now.get("bridge") or {}).get("health"))
    ok = all((v.get("same") if isinstance(v, dict) else v) for v in checks.values())
    out = {"verdict": "PASS" if ok else "BLOCKED(shared_owner_drift)",
           "checks": checks, "now": now}
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "owners_verify.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return out


def refused(action):
    out = {"value": "BLOCKED", "reason": "shared_restart_forbidden",
           "action": action, "ports": [KERNEL_PORT, BRIDGE_PORT],
           "note": "R16.6 may only READ-ONLY attach; shared face is never restarted"}
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "shared_restart_refused.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--start", action="store_true")
    ap.add_argument("--stop", action="store_true")
    a = ap.parse_args()
    if a.start:
        refused("start")
        raise SystemExit(2)
    if a.stop:
        refused("stop")
        raise SystemExit(2)
    if a.verify:
        r = verify()
        raise SystemExit(0 if r.get("verdict") == "PASS" else 2)
    status(write=bool(a.record or a.status))
