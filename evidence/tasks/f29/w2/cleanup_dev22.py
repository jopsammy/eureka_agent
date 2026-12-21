# -*- coding: utf-8 -*-
"""f29 WP2: cleanup dev-22 (own launcher PID tree only). Shared surfaces read-only."""
import json
import os
import subprocess
import time

BASE = os.path.dirname(os.path.abspath(__file__))
PID = int(open(os.path.join(BASE, "dev22_launcher.pid"), encoding="utf-8").read().strip())
PORTS = [5195, 9355, 23355, 4096, 8770, 23333]
OUT = os.path.join(BASE, "dev22_cleanup.json")
NO_WINDOW = 0x08000000


def listeners(port):
    out = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True,
                         encoding="utf-8", errors="replace", timeout=30,
                         creationflags=NO_WINDOW).stdout
    owners = set()
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[0] == "TCP" and parts[3] == "LISTENING":
            if parts[1].rsplit(":", 1)[-1] == str(port):
                try:
                    owners.add(int(parts[4]))
                except ValueError:
                    pass
    return sorted(owners)


def alive(pid):
    out = subprocess.run(["tasklist", "/FI", "PID eq %d" % pid, "/NH"], capture_output=True,
                         text=True, encoding="utf-8", errors="replace", timeout=30,
                         creationflags=NO_WINDOW).stdout
    return str(pid) in out


def avail_mb():
    try:
        import psutil
        return int(psutil.virtual_memory().available / 1048576)
    except Exception:
        return None


def main():
    before = {str(p): listeners(p) for p in PORTS}
    launcher_before = alive(PID)
    free_before = avail_mb()
    kill = subprocess.run(["taskkill", "/PID", str(PID), "/T", "/F"], capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=90,
                          creationflags=NO_WINDOW)
    time.sleep(4)
    after = {str(p): listeners(p) for p in PORTS}
    launcher_after = alive(PID)
    free_after = avail_mb()
    instance_closed = all(after[str(p)] == [] for p in (5195, 9355, 23355))
    data = {
        "instance": "dev-22",
        "launcher_pid": PID,
        "method": "taskkill /PID %d /T /F (own launcher tree only; no name-based kill)" % PID,
        "taskkill_rc": kill.returncode,
        "taskkill_stdout": (kill.stdout or "").strip(),
        "taskkill_stderr": (kill.stderr or "").strip(),
        "instance_ports_before": {str(p): before[str(p)] for p in (5195, 9355, 23355)},
        "instance_ports_after": {str(p): after[str(p)] for p in (5195, 9355, 23355)},
        "instance_ports_closed": instance_closed,
        "launcher_alive_before": launcher_before,
        "launcher_alive_after": launcher_after,
        "shared_surfaces_before": {
            "kernel_4096": before["4096"], "bridge_8770": before["8770"],
            "human_cherry_23333": before["23333"]},
        "shared_surfaces_after": {
            "kernel_4096": after["4096"], "bridge_8770": after["8770"],
            "human_cherry_23333": after["23333"]},
        "kernel_4096_note": "before cleanup already down (outage at ~00:50; owner 34132 gone before this cleanup)",
        "bridge_8770_unchanged": before["8770"] == after["8770"] == [39560],
        "human_cherry_23333_unchanged": before["23333"] == after["23333"] == [38440],
        "avail_MB_before": free_before,
        "avail_MB_after": free_after,
        "released_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "note": "shared kernel/bridge only read (netstat); never restarted or replaced",
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0 if (instance_closed and not launcher_after) else 1


if __name__ == "__main__":
    raise SystemExit(main())
