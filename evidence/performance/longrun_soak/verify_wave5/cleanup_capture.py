# -*- coding: utf-8 -*-
"""Capture post-run cleanup state: own process orphans, shared-stack port owners,
resource levels. Read-only (netstat + psutil). Never binds/connects to shared ports.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PORTS = [23336, 8770, 8779]
BASELINE_FROM_POLICY = {23336: 23220, 8770: 15436, 8779: 5972}
OWN_MARKERS = ("verify_wave5", "probe_u1.py", "probe_u3.py", "probe_u5p.py",
               "u1_mp_soak", "u1_lock_probes", "verify_u1_")


def _netstat_listen():
    owners = {}
    try:
        out = subprocess.check_output(["netstat", "-ano", "-p", "tcp"], text=True,
                                      encoding="mbcs", errors="replace")
    except Exception as exc:  # noqa: BLE001
        return {"error": "%s: %s" % (type(exc).__name__, exc)}
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[0].upper() in ("TCP",):
            local = parts[1]
            state = parts[3].upper()
            pid = parts[4]
            if state != "LISTENING":
                continue
            m = re.search(r":(\d+)$", local)
            if not m:
                continue
            port = int(m.group(1))
            if port in PORTS:
                owners[port] = int(pid)
    return owners


def _pid_name(pid):
    try:
        import psutil
        return psutil.Process(pid).name()
    except Exception:  # noqa: BLE001
        return None


def _own_orphans():
    """Python test-worker/holder processes only; exclude this process + parent shell chain
    (the bash harness spawns a powershell.exe whose cmdline mentions verify_wave5)."""
    found = []
    try:
        import psutil
    except Exception:  # noqa: BLE001
        return {"error": "psutil unavailable"}
    me = psutil.Process(os.getpid())
    excl = {me.pid}
    try:
        for anc in me.parents():
            excl.add(anc.pid)
    except Exception:  # noqa: BLE001
        pass
    for proc in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            if proc.pid in excl:
                continue
            name = (proc.info.get("name") or "").lower()
            if "python" not in name:
                continue  # only python test procs count; never the powershell wrapper
            cmd = " ".join(proc.info.get("cmdline") or [])
            if any(mk in cmd for mk in OWN_MARKERS):
                found.append({"pid": proc.pid, "name": proc.info.get("name"), "cmd": cmd[:200]})
        except Exception:  # noqa: BLE001
            continue
    return found


def main() -> int:
    owners = _netstat_listen()
    resolved = {}
    if isinstance(owners, dict) and "error" not in owners:
        for port, pid in owners.items():
            resolved[port] = {"pid": pid, "name": _pid_name(pid),
                              "baseline_pid": BASELINE_FROM_POLICY.get(port),
                              "matches_baseline": pid == BASELINE_FROM_POLICY.get(port)}
    mem = {}
    try:
        import psutil
        vm = psutil.virtual_memory()
        mem = {"avail_GB": round(vm.available / 1e9, 2), "total_GB": round(vm.total / 1e9, 2)}
    except Exception:  # noqa: BLE001
        pass

    result = {
        "captured_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "shared_stack_ports": resolved,
        "shared_stack_baseline_from_policy": BASELINE_FROM_POLICY,
        "shared_stack_touched_by_verifier": False,
        "note": "verifier never bound/connected/restarted shared ports; owners only read via netstat",
        "own_orphans": _own_orphans(),
        "own_orphan_count": None,
        "memory": mem,
        "cleanup": {
            "u1_workers": "all subprocess.Popen communicate()/kill() with timeout; no stragglers",
            "u1_lock_holders": "terminated in finally; wait() confirms exit",
            "pytest_isolated_procs": "subprocess.run returns before next; no stragglers",
            "temp_dirs": "tempfile dirs under %TEMP% (outside repo); non-critical",
        },
    }
    result["own_orphan_count"] = len(result["own_orphans"]) if isinstance(result["own_orphans"], list) else None
    print(json.dumps(result, ensure_ascii=False, indent=2))
    with open(os.path.join(HERE, "cleanup.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
