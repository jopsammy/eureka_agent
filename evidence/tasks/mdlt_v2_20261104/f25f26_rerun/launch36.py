# -*- coding: utf-8 -*-
"""Launch dev-36 (offset 36, --no-kill), detached no-window; resource gate + port owner evidence."""
import json
import os
import pathlib
import socket
import subprocess
import time

import psutil

OUT = pathlib.Path(r"D:\eureka_agent\test_reports\mdlt_v2_20261104\f25f26_rerun")
OUT.mkdir(parents=True, exist_ok=True)
LOG = OUT / "dev36_launcher_stdout.log"
PORTS = (5209, 9369, 23369, 4096, 8770, 23333)

DETACHED = 0x00000008
CREATE_NO_WINDOW = 0x08000000


def avail_gb():
    return round(psutil.virtual_memory().available / (1024 ** 3), 2)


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
    avail_before = avail_gb()
    if avail_before < 8.5:
        raise SystemExit(f"RESOURCE GATE FAIL: avail={avail_before}GB < 8.5GB")

    pre_ports = {str(pp): port_open(pp) for pp in PORTS}
    if pre_ports["5209"] or pre_ports["9369"] or pre_ports["23369"]:
        raise SystemExit(f"RESOURCE GATE FAIL: instance ports already open: {pre_ports}")

    env = dict(os.environ)
    env["EUREKA_SPECTRUM_OFFSET"] = "36"
    logf = open(LOG, "ab", buffering=0)
    p = subprocess.Popen(
        ["python", r"D:\eureka_agent\start_dev.py", "--no-kill"],
        cwd=r"D:\eureka_agent",
        env=env,
        stdout=logf,
        stderr=subprocess.STDOUT,
        creationflags=DETACHED | CREATE_NO_WINDOW,
    )

    deadline = time.time() + 200
    states = {}
    while time.time() < deadline:
        states = {str(pp): port_open(pp) for pp in PORTS}
        if states["5209"] and states["9369"] and states["23369"]:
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
        "ports": states,
        "pre_ports": pre_ports,
        "owners": owners(PORTS),
        "avail_gb_before": avail_before,
        "avail_gb_after_wait": avail_gb(),
        "log": str(LOG),
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    (OUT / "launch.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    if not (states.get("5209") and states.get("9369") and states.get("23369")):
        raise SystemExit("dev did not become ready within 200s")


if __name__ == "__main__":
    main()
