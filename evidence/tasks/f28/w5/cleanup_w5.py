# -*- coding: utf-8 -*-
"""f28 W5 live leaf: precise cleanup of dev-45 (offset 45) + private bridge (28778).

Only self-started PID tree / self ports are terminated. Shared kernel 4096, shared bridge 8770,
human Cherry 23333 are never touched. Verifies shared owners unchanged + private ports free.
Writes cleanup_w5.json.
"""
import json
import os
import time

import psutil

HERE = os.path.dirname(os.path.abspath(__file__))
DEV_PORTS = [5218, 9378, 23378]
BRIDGE_PORT = 28778
SHARED = {4096: 9892, 8770: 24132, 23333: 16492}

# recorded launcher + private bridge pids
launcher_pid = None
try:
    launcher_pid = json.load(open(os.path.join(HERE, "dev45_launcher_pid.json"), encoding="utf-8")).get("pid")
except Exception:  # noqa: BLE001
    pass
bridge_pid = None
try:
    bridge_pid = json.load(open(os.path.join(HERE, "bridge", "private_bridge.json"), encoding="utf-8")).get("pid")
except Exception:  # noqa: BLE001
    pass


def listen_owners(port):
    s = set()
    try:
        for c in psutil.net_connections(kind="inet"):
            if c.laddr and c.laddr.port == port and c.status == psutil.CONN_LISTEN and c.pid:
                s.add(c.pid)
    except Exception:  # noqa: BLE001
        pass
    return sorted(s)


def descendants(pid):
    try:
        root = psutil.Process(pid)
        return [p.pid for p in root.children(recursive=True)] + [pid]
    except Exception:  # noqa: BLE001
        return []


targets = set()
if launcher_pid and psutil.pid_exists(launcher_pid):
    targets.update(descendants(launcher_pid))
for p in DEV_PORTS:
    targets.update(listen_owners(p))
if bridge_pid and psutil.pid_exists(bridge_pid):
    targets.update(descendants(bridge_pid))
targets.update(listen_owners(BRIDGE_PORT))
targets -= set(SHARED.values())  # never touch shared / human
targets = sorted(t for t in targets if t != os.getpid())

rows = []
for pid in targets:
    try:
        pr = psutil.Process(pid)
        info = {"pid": pid, "name": pr.name(), "cmd": " ".join(pr.cmdline())[:200]}
        pr.terminate()
        info["terminate"] = "ok"
        rows.append(info)
    except Exception as e:  # noqa: BLE001
        rows.append({"pid": pid, "error": str(e)[:120]})

deadline = time.time() + 20
while time.time() < deadline:
    if not [r["pid"] for r in rows if "pid" in r and psutil.pid_exists(r["pid"])]:
        break
    time.sleep(0.5)
killed = []
for r in rows:
    pid = r.get("pid")
    if pid and psutil.pid_exists(pid):
        try:
            psutil.Process(pid).kill()
            killed.append(pid)
        except Exception:  # noqa: BLE001
            pass
time.sleep(1.5)

dev_after = {str(p): {"owners": listen_owners(p), "free": not listen_owners(p)} for p in DEV_PORTS}
bridge_after = {"port": BRIDGE_PORT, "owners": listen_owners(BRIDGE_PORT), "free": not listen_owners(BRIDGE_PORT)}
shared_after = {str(p): {"owners": listen_owners(p), "expected": SHARED[p],
                         "unchanged": listen_owners(p) == [SHARED[p]]} for p in SHARED}
ok = (all(v["free"] for v in dev_after.values()) and bridge_after["free"]
      and all(v["unchanged"] for v in shared_after.values()))
out = {"cleaned_at": time.strftime("%Y-%m-%d %H:%M:%S"), "launcher_pid": launcher_pid,
       "bridge_pid": bridge_pid, "targets": rows, "killed_after_timeout": killed,
       "dev_ports_after": dev_after, "private_bridge_after": bridge_after,
       "shared_after": shared_after, "verdict": "PASS" if ok else "FAIL"}
with open(os.path.join(HERE, "cleanup_w5.json"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=2)
print(json.dumps({"verdict": out["verdict"], "dev_ports": dev_after, "bridge": bridge_after,
                  "shared": {k: v["unchanged"] for k, v in shared_after.items()}},
                 ensure_ascii=False, indent=2))
