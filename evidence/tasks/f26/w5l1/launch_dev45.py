# -*- coding: utf-8 -*-
"""W5-L1 f26 behavior live: launch dev-45 (offset 45) detached no-window.

Resource gate (avail>=6144MB), port-free gate (5218/9378/23378), then
`python start_dev.py --no-kill` with EUREKA_SPECTRUM_OFFSET=45.
Records launcher pid, port owners, pre/post snapshots into launch.json.
Does NOT touch shared kernel 4096 / bridge 8770 / human Cherry 23333.
"""
import json
import os
import pathlib
import socket
import subprocess
import time

import psutil

OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f26\w5l1")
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
    pre = {"avail_mb": avail_mb(), "ports": {str(p): port_open(p) for p in ALLP}, "owners": owners(ALLP)}
    if pre["avail_mb"] < 6144:
        raise SystemExit(f"RESOURCE GATE FAIL: avail={pre['avail_mb']}MB < 6144MB")
    if pre["ports"]["5218"] or pre["ports"]["9378"] or pre["ports"]["23378"]:
        raise SystemExit(f"PORT GATE FAIL: instance ports busy: {pre['ports']}")
    # shared faces must be up (attach-only)
    if not (pre["ports"]["4096"] and pre["ports"]["8770"] and pre["ports"]["23333"]):
        raise SystemExit(f"SHARED FACE MISSING: {pre['ports']}")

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

    deadline = time.time() + 220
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
    (OUT / "launch.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    if not (states.get("5218") and states.get("9378") and states.get("23378")):
        raise SystemExit("dev-45 did not become ready within 220s")


if __name__ == "__main__":
    main()
