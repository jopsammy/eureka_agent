# -*- coding: utf-8 -*-
"""Cleanup dev-36: stop only this instance's ports owners + out-offset-36 cmdline; no /T, no name match."""
from __future__ import annotations

import json
import pathlib
import time

import psutil

OUT = pathlib.Path(r"D:\eureka_agent\test_reports\mdlt_v2_20261104\f25f26_rerun")
INSTANCE_PORTS = {5209, 9369, 23369}
SHARED_PORTS = {4096, 8770, 23333}


def owners(ports):
    out = {}
    for c in psutil.net_connections(kind="inet"):
        if c.laddr and c.laddr.port in ports and c.status == "LISTEN":
            try:
                p = psutil.Process(c.pid)
                out.setdefault(str(c.laddr.port), []).append({"pid": c.pid, "name": p.name(), "create_time": p.create_time()})
            except Exception:
                out.setdefault(str(c.laddr.port), []).append({"pid": c.pid})
    return out


pre_shared = owners(SHARED_PORTS)
pre_instance = owners(INSTANCE_PORTS)

targets = set()
for info in pre_instance.values():
    for o in info:
        targets.add(o["pid"])
for p in psutil.process_iter(["pid", "cmdline"]):
    try:
        cmd = " ".join(p.info.get("cmdline") or [])
        if "out-offset-36" in cmd:
            targets.add(p.info["pid"])
    except Exception:
        pass

expanded = set()
for pid in list(targets):
    try:
        proc = psutil.Process(pid)
        expanded.add(pid)
        for child in proc.children(recursive=True):
            expanded.add(child.pid)
    except Exception:
        pass

shared_pids = {o["pid"] for info in pre_shared.values() for o in info}
killed = []
for pid in sorted(expanded, reverse=True):
    try:
        if pid in shared_pids:
            continue
        proc = psutil.Process(pid)
        name = proc.name()
        proc.terminate()
        killed.append({"pid": pid, "name": name, "signal": "terminate"})
    except Exception as exc:
        killed.append({"pid": pid, "error": str(exc)[:120]})

time.sleep(3)
for pid in sorted(expanded, reverse=True):
    try:
        proc = psutil.Process(pid)
        if proc.is_running():
            proc.kill()
            killed.append({"pid": pid, "name": proc.name(), "signal": "kill"})
    except Exception:
        pass

time.sleep(2)
post_instance = owners(INSTANCE_PORTS)
post_shared = owners(SHARED_PORTS)

result = {
    "pre_instance": pre_instance,
    "pre_shared": pre_shared,
    "targets": sorted(expanded),
    "killed": killed,
    "post_instance": post_instance,
    "post_shared": post_shared,
    "instance_ports_free": all(not info for info in post_instance.values()) and not post_instance,
    "shared_unchanged": pre_shared == post_shared,
    "avail_gb_after": round(psutil.virtual_memory().available / (1024 ** 3), 2),
    "time": time.strftime("%Y-%m-%d %H:%M:%S"),
}
(OUT / "cleanup.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({k: result[k] for k in ("targets", "post_instance", "shared_unchanged", "instance_ports_free", "avail_gb_after")}, ensure_ascii=True, indent=1))
