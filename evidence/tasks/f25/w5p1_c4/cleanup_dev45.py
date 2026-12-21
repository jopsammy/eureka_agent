# -*- coding: utf-8 -*-
"""W5-P1 C4 live: precise cleanup of dev-45 (own launcher PID tree only)."""
import json
import os
import pathlib
import subprocess
import time

import psutil

OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f25\w5p1_c4")
INST = (5218, 9378, 23378)
SHARED = (4096, 8770, 23333)
CREATE_NO_WINDOW = 0x08000000


def port_open(port):
    s = __import__("socket").socket()
    s.settimeout(0.5)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


def owners(ports):
    out = {}
    for c in psutil.net_connections(kind="inet"):
        if c.laddr and c.laddr.port in ports and c.status == "LISTEN":
            try:
                p = psutil.Process(c.pid)
                out.setdefault(str(c.laddr.port), []).append({"pid": c.pid, "name": p.name(),
                                                              "cmd": " ".join(p.cmdline() or [])[:160]})
            except Exception:
                out.setdefault(str(c.laddr.port), []).append({"pid": c.pid})
    return out


def taskkill(pid):
    try:
        r = subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True,
                           text=True, creationflags=CREATE_NO_WINDOW, timeout=20)
        return {"pid": pid, "rc": r.returncode, "out": (r.stdout or "")[-300:], "err": (r.stderr or "")[-200:]}
    except Exception as e:
        return {"pid": pid, "error": f"{type(e).__name__}: {str(e)[:160]}"}


def main():
    launch = json.loads((OUT / "launch.json").read_text(encoding="utf-8"))
    launcher = launch["launcher_pid"]
    recorded = set(launch.get("launcher_children") or [])
    before = {"shared": owners(SHARED), "inst_ports": {str(p): port_open(p) for p in INST}}
    res = {"launcher_pid": launcher, "recorded_children": sorted(recorded), "before": before}

    # kill own launcher tree
    res["taskkill_launcher"] = taskkill(launcher)
    time.sleep(3)

    # if any instance port still owned, kill only PIDs that are ours:
    # recorded children, or cmdline contains our instance markers.
    extra = []
    for c in psutil.net_connections(kind="inet"):
        if not (c.laddr and c.laddr.port in INST and c.status == "LISTEN"):
            continue
        pid = c.pid
        if not pid or pid in recorded:
            continue
        try:
            p = psutil.Process(pid)
            cl = " ".join(p.cmdline() or [])
            if ("out-offset-45" in cl) or ("runtime_ports_dev-45" in cl):
                extra.append(pid)
        except Exception:
            pass
    res["taskkill_extra"] = [taskkill(pid) for pid in sorted(set(extra))]
    time.sleep(2)

    res["after"] = {"shared": owners(SHARED), "inst_ports": {str(p): port_open(p) for p in INST}}
    res["ports_free"] = all(not res["after"]["inst_ports"][str(p)] for p in INST)
    res["shared_unchanged"] = before["shared"] == res["after"]["shared"]
    res["verdict"] = "PASS" if (res["ports_free"] and res["shared_unchanged"]) else "FAIL"
    (OUT / "cleanup.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("launcher_pid", "ports_free", "shared_unchanged", "verdict", "after")},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
