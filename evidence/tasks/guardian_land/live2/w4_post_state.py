# -*- coding: utf-8 -*-
"""Post-run in-use-stack + residue probe (read-only)."""
import json
import os
import sys

import psutil

PORTS = [23336, 8770, 24336, 24337, 8870, 8871, 8872, 4096]
STACK_PIDS = [21988, 30760, 31192, 20780]
TOKENS = ["guardian_land", "24336", "24337", "8870", "8871", "8872"]


def listening_ports():
    found = {}
    for conn in psutil.net_connections(kind="inet"):
        if conn.status == psutil.CONN_LISTEN and conn.laddr:
            port = int(conn.laddr.port)
            if port in PORTS:
                found.setdefault(port, []).append(conn.pid)
    return found


def main():
    out = {"stackPids": {}, "listening": listening_ports(), "residual": [],
           "queryPid": os.getpid()}
    for pid in STACK_PIDS:
        out["stackPids"][str(pid)] = psutil.pid_exists(pid)
    for proc in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            if proc.info["pid"] == os.getpid():
                continue
            cmd = " ".join(proc.info.get("cmdline") or [])
            if any(token in cmd for token in TOKENS):
                out["residual"].append({"pid": proc.info["pid"],
                                        "name": proc.info.get("name"),
                                        "cmdline": cmd[:400]})
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    dest = os.path.join(os.path.dirname(os.path.abspath(__file__)), "w4_post_state.json")
    with open(dest, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(out, ensure_ascii=False, indent=2))
    print(json.dumps({"stack": out["stackPids"], "listeningPorts": sorted(out["listening"].keys()),
                      "residualCount": len(out["residual"])}, ensure_ascii=False))


if __name__ == "__main__":
    main()
