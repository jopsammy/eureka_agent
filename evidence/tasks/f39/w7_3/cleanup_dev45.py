# -*- coding: utf-8 -*-
"""W7-3 precise cleanup of dev-45 (offset 45).

- reads launch.json launcher pid + children
- records pre owners of instance (5218/9378/23378) and shared (4096/8770/23333)
- taskkill /PID <launcher> /T /F (own tree only; not by name)
- additionally kills any recorded instance-tree PID still alive and any owner of 5218/9378/23378
- verifies instance ports free and shared owners unchanged; writes cleanup.json
Never kills shared kernel/bridge/human Cherry or other instances.
"""
import json
import os
import socket
import subprocess
import time

import psutil

OUT = r"D:\eureka_agent\test_reports\f39\w7_3"
LAUNCH = os.path.join(OUT, "launch.json")
INST = (5218, 9378, 23378)
SHARED = (4096, 8770, 23333)
CREATE_NO_WINDOW = 0x08000000


def port_open(port):
    s = socket.socket()
    s.settimeout(0.5)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


def owners(port):
    out = set()
    try:
        for c in psutil.net_connections(kind="inet"):
            if c.laddr and c.laddr.port == port and c.status == psutil.CONN_LISTEN and c.pid:
                out.add(c.pid)
    except Exception:
        pass
    return sorted(out)


def alive(pid):
    try:
        return psutil.Process(int(pid)).is_running()
    except Exception:
        return False


def kill_tree(pid):
    try:
        subprocess.run(["taskkill", "/PID", str(int(pid)), "/T", "/F"],
                       capture_output=True, timeout=30, creationflags=CREATE_NO_WINDOW)
        return True
    except Exception:
        return False


def main():
    launch = {}
    try:
        launch = json.load(open(LAUNCH, "r", encoding="utf-8"))
    except Exception:
        pass
    launcher = launch.get("launcher_pid")
    children = [int(x) for x in (launch.get("launcher_children") or [])]
    pre = {"instance_ports": {str(p): port_open(p) for p in INST},
           "instance_owners": {str(p): owners(p) for p in INST},
           "shared_owners": {str(p): owners(p) for p in SHARED},
           "launcher": launcher, "launcher_alive": alive(launcher) if launcher else None,
           "children_alive": [c for c in children if alive(c)],
           "ts": time.strftime("%Y-%m-%d %H:%M:%S")}

    killed = []
    if launcher and alive(launcher):
        if kill_tree(launcher):
            killed.append({"pid": launcher, "mode": "launcher_tree"})
    # kill remaining recorded children still alive (own tree only)
    for c in children:
        if alive(c):
            try:
                subprocess.run(["taskkill", "/PID", str(c), "/F"], capture_output=True,
                               timeout=20, creationflags=CREATE_NO_WINDOW)
                killed.append({"pid": c, "mode": "child"})
            except Exception:
                pass
    # kill owners of instance ports still alive (own instance ports only)
    for p in INST:
        for pid in owners(p):
            if alive(pid):
                try:
                    subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True,
                                   timeout=20, creationflags=CREATE_NO_WINDOW)
                    killed.append({"pid": pid, "mode": "port_owner", "port": p})
                except Exception:
                    pass
    # wait for release
    deadline = time.time() + 30
    while time.time() < deadline:
        if not any(port_open(p) for p in INST):
            break
        time.sleep(1)
    post = {"instance_ports": {str(p): port_open(p) for p in INST},
            "instance_owners": {str(p): owners(p) for p in INST},
            "shared_owners": {str(p): owners(p) for p in SHARED},
            "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    shared_same = pre["shared_owners"] == post["shared_owners"]
    inst_free = not any(post["instance_ports"].values())
    verdict = "PASS" if (shared_same and inst_free) else "FAIL"
    out = {"pre": pre, "killed": killed, "post": post,
           "shared_owner_unchanged": shared_same, "instance_ports_free": inst_free,
           "verdict": verdict}
    with open(os.path.join(OUT, "cleanup.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"verdict": verdict, "instance_ports_free": inst_free,
                      "shared_owner_unchanged": shared_same,
                      "post_shared": post["shared_owners"],
                      "killed_count": len(killed)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
