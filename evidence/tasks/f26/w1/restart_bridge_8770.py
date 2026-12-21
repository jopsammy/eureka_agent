# -*- coding: utf-8 -*-
"""受控重启共享桥 8770（仅 PID 12320），按仓库既定方式拉起并验收。"""
import json
import os
import pathlib
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

import psutil

ROOT = pathlib.Path(r"D:\eureka_agent")
LOG = ROOT / "test_reports" / "f26" / "w1" / "bridge8770_restart.log"
OUT = ROOT / "test_reports" / "f26" / "w1" / "bridge_restart.json"
OLD_PID = 12320


def st(p):
    s = socket.socket()
    s.settimeout(0.4)
    r = s.connect_ex(("127.0.0.1", p))
    s.close()
    return "OPEN" if r == 0 else "closed"


def get(path, timeout=5):
    try:
        with urllib.request.urlopen("http://127.0.0.1:8770" + path, timeout=timeout) as r:
            return {"status": r.status, "body": r.read().decode("utf-8", "replace")[:400]}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "body": e.read().decode("utf-8", "replace")[:400]}
    except Exception as e:  # noqa: BLE001
        return {"status": None, "error": f"{type(e).__name__}: {e}"}


res = {"old_pid": OLD_PID, "before": {"8770": st(8770), "4096": st(4096), "23333": st(23333)}}
try:
    psutil.Process(OLD_PID).terminate()
except Exception as e:  # noqa: BLE001
    res["stop_error"] = str(e)
for _ in range(30):
    if st(8770) == "closed":
        break
    time.sleep(0.5)
res["after_stop"] = {"8770": st(8770), "4096": st(4096), "23333": st(23333)}

env = dict(os.environ)
env["PYTHONPATH"] = str(ROOT / "modules")
env["PYTHONUTF8"] = "1"
env["PYTHONIOENCODING"] = "utf-8"
log = open(LOG, "a", encoding="utf-8", errors="replace")
proc = subprocess.Popen(
    [sys.executable, "-m", "模块0_核适配层.u0_http_bridge"],
    cwd=str(ROOT),
    env=env,
    stdout=log,
    stderr=subprocess.STDOUT,
    creationflags=0x08000000 | 0x00000008,
)
res["new_pid"] = proc.pid

health = None
for _ in range(60):
    h = get("/healthz", timeout=3)
    if h.get("status") == 200:
        health = h
        break
    time.sleep(1)
res["healthz"] = health
res["mode_get"] = get("/api/governance/mode")
res["after_start"] = {"8770": st(8770), "4096": st(4096), "23333": st(23333)}

owners = {}
for c in psutil.net_connections(kind="inet"):
    if c.laddr and c.laddr.port in (4096, 8770, 23333) and c.status == "LISTEN":
        try:
            owners[str(c.laddr.port)] = {"pid": c.pid, "name": psutil.Process(c.pid).name()}
        except Exception:
            owners[str(c.laddr.port)] = {"pid": c.pid, "name": "?"}
res["owners"] = owners
res["verdict"] = (
    "green"
    if (
        health
        and health.get("status") == 200
        and "up" in (health.get("body") or "")
        and res["mode_get"].get("status") == 200
        and owners.get("4096", {}).get("pid") == 34132
        and owners.get("23333", {}).get("pid") == 38440
    )
    else "undecidable"
)
OUT.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=2)[:2500])
