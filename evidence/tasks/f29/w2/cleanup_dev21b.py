# -*- coding: utf-8 -*-
"""f29 WP1 channel B: cleanup dev-21 (own launcher PID tree only)."""
import json
import os
import subprocess
import time

PID = int(open(r"D:\eureka_agent\test_reports\f29\w2\dev21b_launcher.pid", encoding="utf-8").read().strip())
PORTS = [5194, 9354, 23354, 4096, 8770]
OUT = r"D:\eureka_agent\test_reports\f29\w2\dev21b_cleanup.json"


def listeners(port):
    try:
        out = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True,
                             encoding="utf-8", errors="replace", timeout=20).stdout
    except Exception:
        return []
    owners = set()
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[0] == "TCP" and parts[3] == "LISTENING":
            if parts[1].rsplit(":", 1)[-1] == str(port):
                owners.add(int(parts[4]))
    return sorted(owners)


def alive(pid):
    try:
        out = subprocess.run(["tasklist", "/FI", "PID eq %d" % pid, "/NH"], capture_output=True,
                             text=True, encoding="utf-8", errors="replace", timeout=20).stdout
        return str(pid) in out
    except Exception:
        return False


def main():
    before = {str(p): listeners(p) for p in PORTS}
    launcher_before = alive(PID)
    kill = subprocess.run(["taskkill", "/PID", str(PID), "/T", "/F"], capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=60)
    time.sleep(3)
    after = {str(p): listeners(p) for p in PORTS}
    launcher_after = alive(PID)
    shared_unchanged = (
        before["4096"] == after["4096"] and before["4096"] != []
        and before["8770"] == after["8770"] and before["8770"] != []
    )
    instance_closed = all(after[str(p)] == [] for p in (5194, 9354, 23354))
    data = {
        "instance": "dev-21",
        "launcher_pid": PID,
        "method": "taskkill /PID %d /T /F (own launcher tree only; no name-based / no tree-kill of others)" % PID,
        "taskkill_rc": kill.returncode,
        "taskkill_stdout": (kill.stdout or "").strip(),
        "taskkill_stderr": (kill.stderr or "").strip(),
        "instance_ports_before": {str(p): before[str(p)] for p in (5194, 9354, 23354)},
        "instance_ports_after": {str(p): after[str(p)] for p in (5194, 9354, 23354)},
        "instance_ports_closed": instance_closed,
        "launcher_alive_before": launcher_before,
        "launcher_alive_after": launcher_after,
        "shared_surfaces": {
            "kernel_4096": {"before": before["4096"], "after": after["4096"], "unchanged": before["4096"] == after["4096"]},
            "bridge_8770": {"before": before["8770"], "after": after["8770"], "unchanged": before["8770"] == after["8770"]},
        },
        "shared_unchanged": shared_unchanged,
        "released_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "note": "shared kernel/bridge only read (netstat) before and after; never restarted or replaced",
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0 if (instance_closed and shared_unchanged and not launcher_after) else 1


if __name__ == "__main__":
    raise SystemExit(main())
