# -*- coding: utf-8 -*-
"""W7-3 f39 W1 residual live: launch dev-45 (offset 45) detached no-window.

Resource gate (avail>=6144MB), port-free gate (5218/9378/23378), shared face present.
Records launcher pid + owners into launch.json. Does NOT touch shared kernel 4096 /
bridge 8770 / human Cherry 23333.
"""
import json
import os
import pathlib
import socket
import subprocess
import time

import psutil

OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f39\w7_3")
OUT.mkdir(parents=True, exist_ok=True)
LOG = OUT / "dev45_launcher_stdout.log"
INST = (5218, 9378, 23378)
SHARED = (4096, 8770, 23333)
ALLP = INST + SHARED

DETACHED = 0x00000008
CREATE_NO_WINDOW = 0x08000000


def avail_mb():
    return int(psutil.virtual_memory().available / (1024 * 1024))


def port_open(port):
    s = socket.socket()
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
                proc = psutil.Process(c.pid)
                out.setdefault(str(c.laddr.port), []).append(
                    {"pid": c.pid, "name": proc.name(), "cmd": " ".join(proc.cmdline() or [])[:200]}
                )
            except Exception:
                out.setdefault(str(c.laddr.port), []).append({"pid": c.pid, "name": "?"})
    return out


def main():
    pre = {"avail_mb": avail_mb(), "ports": {str(p): port_open(p) for p in ALLP},
           "owners": owners(ALLP), "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    if pre["avail_mb"] < 6144:
        raise SystemExit("RESOURCE GATE FAIL: avail=%sMB < 6144MB" % pre["avail_mb"])
    if pre["ports"]["5218"] or pre["ports"]["9378"] or pre["ports"]["23378"]:
        raise SystemExit("PORT GATE FAIL: instance ports busy: %s" % pre["ports"])
    if not (pre["ports"]["4096"] and pre["ports"]["8770"] and pre["ports"]["23333"]):
        raise SystemExit("SHARED FACE MISSING: %s" % pre["ports"])

    env = dict(os.environ)
    env["EUREKA_SPECTRUM_OFFSET"] = "45"
    env["PYTHONPATH"] = r"D:\eureka_agent\modules"
    logf = open(LOG, "ab", buffering=0)
    p = subprocess.Popen(
        ["python", r"D:\eureka_agent\start_dev.py", "--no-kill"],
        cwd=r"D:\eureka_agent",
        env=env,
        stdout=logf,
        stderr=subprocess.STDOUT,
        creationflags=DETACHED | CREATE_NO_WINDOW,
    )

    deadline = time.time() + 240
    states = {}
    while time.time() < deadline:
        states = {str(pp): port_open(pp) for pp in ALLP}
        if states["5218"] and states["9378"] and states["23378"]:
            break
        time.sleep(3)

    children = []
    try:
        children = [c.pid for c in psutil.Process(p.pid).children(recursive=True)]
    except Exception:
        pass

    out = {
        "launcher_pid": p.pid,
        "launcher_children": children,
        "pre": pre,
        "post_ports": states,
        "post_owners": owners(ALLP),
        "avail_mb_after_wait": avail_mb(),
        "log": str(LOG),
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    (OUT / "launch.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    try:
        logf.close()
    except Exception:
        pass
    print(json.dumps({"launcher_pid": p.pid, "post_ports": states,
                      "avail_mb_after_wait": out["avail_mb_after_wait"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
