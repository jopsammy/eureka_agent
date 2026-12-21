# -*- coding: utf-8 -*-
"""CLN exact-cleanup probe (read-only).

Collects: port owners, PID attribution (ppid/cmdline/create_time), memory,
runtime_ports projection, data-dir existence, protected/cross-branch baselines.
Never kills, never writes outside the evidence dir.
"""
from __future__ import annotations

import json
import os
import socket
import sys
import time
from pathlib import Path

import psutil

ROOT = Path(r"D:\eureka_agent")
ENV = ROOT / "test_reports" / "r17_rerun_v4_20261122" / "env"
RUNTIME_PORTS = ROOT / "test_reports" / "runtime_ports_dev-70.json"

OWN_PORTS = [5243, 9403, 23403, 23404, 8781, 23342, 8779]
CHERRY_PORT = 23333
SHARED_PORTS = [23336, 8770]
DEV77_PORTS = [5250, 9410, 23410, 23411, 8788, 23349]
DEV59_PORTS = [5232, 9392, 23392]
ALL_PORTS = OWN_PORTS + [CHERRY_PORT] + SHARED_PORTS + DEV77_PORTS + DEV59_PORTS

TRACK_KEYS = ("dev-70", "userData-70", "kernel-data-70", "r17\\arms\\clean",
              "r17/arms/clean", "r17\\arms\\clean", "kernel_launcher_r17",
              "run_r17", "launch_dev70_r17", "u0_bridge_standalone",
              "start_dev.py", "hsg", "HOME_STAR_GATE", "23342", "8781")


def port_owners(port):
    out = []
    try:
        for c in psutil.net_connections(kind="tcp"):
            if c.laddr and c.laddr.port == port and c.status == psutil.CONN_LISTEN:
                if c.pid:
                    out.append(c.pid)
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc)[:120]}
    return sorted(set(out))


def port_bindable(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("127.0.0.1", int(port)))
        return True
    except OSError as exc:
        return "no:%s" % exc.winerror if getattr(exc, "winerror", None) else "no:%s" % exc
    finally:
        s.close()


def proc_info(pid):
    try:
        p = psutil.Process(pid)
        cl = p.cmdline()
        return {
            "pid": pid,
            "ppid": p.ppid(),
            "name": p.name(),
            "create_time": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(p.create_time())),
            "cmdline": " ".join(cl)[:400],
        }
    except Exception as exc:  # noqa: BLE001
        return {"pid": pid, "error": str(exc)[:100]}


def walk_tree(pid, depth=0, seen=None):
    seen = seen or set()
    if pid in seen or depth > 6:
        return []
    seen.add(pid)
    rows = [proc_info(pid)]
    try:
        kids = psutil.Process(pid).children(recursive=False)
    except Exception:  # noqa: BLE001
        kids = []
    for k in kids:
        rows.extend(walk_tree(k.pid, depth + 1, seen))
    return rows


def all_related():
    """Processes whose cmdline points at this leaf's stack (attribution by path/tag)."""
    hits = {}
    for proc in psutil.process_iter(["pid"]):
        try:
            pid = proc.info["pid"]
            cl = " ".join(proc.cmdline())
        except Exception:  # noqa: BLE001
            continue
        low = cl.lower()
        if any(k.lower() in low for k in TRACK_KEYS):
            hits[pid] = proc_info(pid)
    return hits


def main():
    label = sys.argv[1] if len(sys.argv) > 1 else "snapshot"
    out_path = ENV / (label + ".json")
    owners = {str(p): port_owners(p) for p in ALL_PORTS}
    bindable = {str(p): port_bindable(p) for p in OWN_PORTS}
    root_pids = set()
    for v in owners.values():
        if isinstance(v, list):
            root_pids.update(v)
    related = all_related()
    root_pids.update(related.keys())
    trees = {}
    for pid in sorted(root_pids):
        try:
            if psutil.pid_exists(pid):
                trees[str(pid)] = walk_tree(pid)
        except Exception:  # noqa: BLE001
            pass
    vm = psutil.virtual_memory()
    rt = None
    if RUNTIME_PORTS.exists():
        try:
            rt = json.loads(RUNTIME_PORTS.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            rt = {"read_error": str(exc)[:120]}
    data_dirs = {
        "kernel_data_70": str(ROOT / "test_reports" / "r17" / "arms" / "clean" / "kernel-data-70"),
        "kernel_data_exists": (ROOT / "test_reports" / "r17" / "arms" / "clean" / "kernel-data-70").exists(),
        "truth_db_exists": (ROOT / "test_reports" / "r17" / "arms" / "clean" / "kernel-data-70" / "truth_eureka.db").exists(),
        "bridge_sidecar": str(ROOT / "test_reports" / "instances" / "dev-70" / "logs" / "bridge_instance.json"),
        "bridge_sidecar_exists": (ROOT / "test_reports" / "instances" / "dev-70" / "logs" / "bridge_instance.json").exists(),
        "userdata_70_exists": (ROOT / "test_reports" / "r17" / "arms" / "clean" / "userData-70").exists(),
    }
    payload = {
        "label": label,
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "avail_mb": round(vm.available / 1048576, 1),
        "port_owners": owners,
        "own_ports_bindable": bindable,
        "related_procs": related,
        "trees": trees,
        "runtime_ports_dev70": rt,
        "data_dirs": data_dirs,
        "groups": {
            "own_ports": OWN_PORTS,
            "cherry_23333": CHERRY_PORT,
            "shared_23336_8770": SHARED_PORTS,
            "dev77": DEV77_PORTS,
            "dev59": DEV59_PORTS,
        },
    }
    ENV.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({
        "out": str(out_path),
        "avail_mb": payload["avail_mb"],
        "owners_own": {str(p): owners[str(p)] for p in OWN_PORTS},
        "owners_cherry": owners[str(CHERRY_PORT)],
        "owners_shared": {str(p): owners[str(p)] for p in SHARED_PORTS},
        "related_pids": sorted(related.keys()),
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
