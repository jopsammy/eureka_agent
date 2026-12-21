# -*- coding: utf-8 -*-
"""Write the ORACLE leaf stack hand-off (own PIDs + exact stop commands). Read-only probes."""
import json
import os
import time
import urllib.request

import psutil

ROOT = r"D:\eureka_agent"
OUT_ROOT = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122", "runs", "ORACLE_V4")
RT = os.path.join(ROOT, "test_reports", "runtime_ports_dev-70.json")


def g(u, t=6):
    with urllib.request.urlopen(u, timeout=t) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def main():
    rt = json.load(open(RT, encoding="utf-8-sig"))
    k = g("http://127.0.0.1:23342/healthz")
    b = g("http://127.0.0.1:8781/healthz")
    d = b.get("data") if isinstance(b.get("data"), dict) else b
    ports = rt.get("ports") or {}
    owners = {}
    for name, port in ports.items():
        pids = sorted({c.pid for c in psutil.net_connections(kind="inet")
                       if c.laddr and c.laddr.port == int(port) and c.status == psutil.CONN_LISTEN})
        owners[name] = {"port": port, "pids": pids}
    handoff = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "instance": "dev-70",
        "status": "RUNNING (left up for n21)",
        "runtime_ports_file": os.path.relpath(RT, ROOT).replace("\\", "/"),
        "dev_pid": rt.get("pid"),
        "ports": ports,
        "owners": owners,
        "kernel": {"pid": k.get("pid"), "offset": (k.get("instance") or {}).get("offset"),
                   "ready": k.get("ready"),
                   "pidfile": "test_reports/r17/arms/clean/kernel-data-70/kernel_pid_70.json"},
        "bridge": {"pid": d.get("pid"), "kernelChannel": d.get("kernelChannel"),
                   "kernelBaseUrl": d.get("kernelBaseUrl")},
        "env_used": {
            "EUREKA_LEASE_TTL_MS": "180000",
            "EUREKA_EXEC_CONFIG": "D:/eureka_agent/test_reports/r17/arms/clean/kernel-data-70/kernel_config_70.json",
            "EUREKA_KERNEL_WRITE_LAG_MS_MAX": "120000",
            "TASK_MAX_DEPTH": "3", "MAX_TOOL_ROUNDS": "12", "MAX_MODEL_CALLS": "16",
            "R17_OFFSET": "70", "R17_KERNEL_PORT": "23342", "R17_BRIDGE_PORT": "8781",
            "EUREKA_CDP_PORT": "9403", "EUREKA_VITE_PORT": "5243", "EUREKA_API_PORT": "23403",
        },
        "stop_commands_own_tree_only": [
            "python D:\\eureka_agent\\test_reports\\r17\\_harness\\run_r17.py --arm clean --stop",
            "python D:\\eureka_agent\\test_reports\\r17\\_harness\\kernel_launcher_r17.py --arm clean --stop",
            "python D:\\eureka_agent\\start_dev.py --stop --json  (env EUREKA_SPECTRUM_OFFSET=70 / EUREKA_INSTANCE_TAG=dev-70 / EUREKA_ISOLATION=full)",
        ],
        "do_not_touch": ["shared kernel 4096/23336", "shared bridge 8770", "Cherry 23333",
                         "dev-77 (ports 5250/9410/23410/8788)", "public/", "current-note.md"],
        "avail_mb": round(psutil.virtual_memory().available / 1048576, 0),
    }
    os.makedirs(OUT_ROOT, exist_ok=True)
    out = os.path.join(OUT_ROOT, "STACK_HANDOFF.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(handoff, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"ok": True, "dev_pid": handoff["dev_pid"],
                      "kernel_pid": handoff["kernel"]["pid"],
                      "bridge_pid": handoff["bridge"]["pid"],
                      "owners": owners, "out": out}, ensure_ascii=True))


main()
