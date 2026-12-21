# -*- coding: utf-8 -*-
"""Compose env/02_stop_residual.json (read-only status probe; no kills)."""
from __future__ import annotations

import json
import pathlib
import time

import psutil

ROOT = pathlib.Path(r"D:\eureka_agent")
ENV = ROOT / "test_reports" / "r17_rerun_v3_20261122" / "env"
BEFORE = ENV / "00_before.json"
OUT = ENV / "02_stop_residual.json"

RECORDED = [27888, 10712, 38800, 26660, 8564, 7628, 36056, 32648]
TREE_HIT = [23252, 23284, 14008, 30996]
DEV_PORTS = [5243, 9403, 23403, 23404, 8781, 23342]
SHARED = [23336, 8770, 8779, 23333]
PROTECTED = [8788, 23349, 9410, 5250, 5232, 9392, 23392, 23407]


def alive(pid):
    try:
        p = psutil.Process(int(pid))
        return p.is_running() and p.status() != psutil.STATUS_ZOMBIE
    except Exception:  # noqa: BLE001
        return False


def listeners():
    out = {}
    for c in psutil.net_connections(kind="inet"):
        if c.status == psutil.CONN_LISTEN and c.laddr and c.pid:
            out.setdefault(int(c.laddr.port), set()).add(int(c.pid))
    return {k: sorted(v) for k, v in out.items()}


def main():
    lm = listeners()
    before = json.loads(BEFORE.read_text(encoding="utf-8"))
    before_shared = before["port_owners"]["shared"]
    before_prot = before["port_owners"]["protected_others"]
    payload = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "step": "stop residual (bridge then kernel) after start_dev.py --stop --json",
        "recorded_pids_status": [
            {"pid": p, "alive": alive(p),
             "before_alive": before["recorded_pids"].get(str(p), {}).get("alive")}
            for p in RECORDED],
        "tree_pids_killed_by_taskkill": [
            {"pid": p, "alive": alive(p)} for p in TREE_HIT],
        "ports_free": {str(p): len(lm.get(p, [])) == 0 for p in DEV_PORTS},
        "port_owners_now": {str(p): lm.get(p, []) for p in DEV_PORTS},
        "shared_unchanged": {str(p): {"before": before_shared.get(str(p)),
                                      "now": lm.get(p, []),
                                      "same": before_shared.get(str(p)) == lm.get(p, [])}
                             for p in SHARED},
        "protected_others_unchanged": {
            str(p): {"before": before_prot.get(str(p)), "now": lm.get(p, []),
                     "same": before_prot.get(str(p)) == lm.get(p, [])}
            for p in PROTECTED},
        "avail_mb": int(psutil.virtual_memory().available / (1024 * 1024)),
        "kill_commands": [
            "start_dev.py --stop --json (EUREKA_SPECTRUM_OFFSET=70, EUREKA_INSTANCE_TAG=dev-70)",
            "taskkill /PID 26660 /T /F   # bridge 8781 guard (recorded PID); tree -> 38800 -> 23252",
            "taskkill /PID 8564 /T /F    # kernel 23342 server (recorded PID); tree -> 14008, 30996 -> 23284",
        ],
        "not_by_name_or_port": True,
        "untouched": ["shared 23336/8770/8779/human Cherry 23333",
                      "dev-77 8788/23349/9410/5250", "dev-59 5232/9392/23392",
                      "external 23407"],
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"out": str(OUT), "ports_free": payload["ports_free"],
                      "all_shared_same": all(v["same"] for v in payload["shared_unchanged"].values()),
                      "all_protected_same": all(
                          v["same"] for v in payload["protected_others_unchanged"].values()),
                      "recorded_alive": [r["pid"] for r in payload["recorded_pids_status"]
                                         if r["alive"]]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
