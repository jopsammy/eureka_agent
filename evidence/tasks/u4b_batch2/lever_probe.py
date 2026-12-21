# -*- coding: utf-8 -*-
"""U-4b 乙+ 批2 前置器械：核数据落点「隔离杠杆」实证探针。

目的：在写正式红绿器械前，先确认 opencode serve 究竟读哪个 env 决定其 DB 落点。
候选杠杆（GN-004 源码确证）：XDG_DATA_HOME（global.ts:11）、OPENCODE_DB（database.ts:44-47 / flag.ts:47）。
对照：OPENCODE_DATA_DIR（现状注入值，源码零命中，应无效）。

用法：python lever_probe.py
raw 落 evidence/SB8/L3_e60_e61/U4b_batch2/lever_probe.json
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))  # d:\eureka_agent
EVID = os.path.join(
    ROOT, ".trae", "documents", "f14-session-abstraction", "evidence",
    "SB8", "L3_e60_e61", "U4b_batch2")
os.makedirs(EVID, exist_ok=True)

OPENCODE = os.path.join(
    ROOT, "opencode", "packages", "opencode", "dist",
    "opencode-windows-x64", "bin", "opencode.exe")
TMP = os.path.join(HERE, "_lever_tmp")
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def http(method, url, body=None, timeout=8):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data,
                                 headers={"Content-Type": "application/json"}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return {"status": r.status, "body": r.read().decode("utf-8", "replace")}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "body": e.read(800).decode("utf-8", "replace")}
    except Exception as e:
        return {"status": None, "error": f"{type(e).__name__}: {e}"}


def free_port():
    import socket
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def wait_session_ready(port, within_s=60):
    t0 = time.time()
    while time.time() - t0 < within_s:
        r = http("GET", f"http://127.0.0.1:{port}/api/session")
        if r.get("status") == 200:
            return round(time.time() - t0, 2)
        time.sleep(0.4)
    return None


def find_dbs(root):
    found = []
    if not os.path.isdir(root):
        return found
    for dp, _dn, fn in os.walk(root):
        for f in fn:
            if f.endswith(".db"):
                found.append(os.path.join(dp, f))
    return found


def run_variant(name, env_extra, port):
    d = os.path.join(TMP, name)
    if os.path.isdir(d):
        shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d, exist_ok=True)
    before = set(find_dbs(TMP))
    e = dict(os.environ)
    for k in ("OPENCODE_DATA_DIR", "XDG_DATA_HOME", "OPENCODE_DB"):
        e.pop(k, None)
    e.update(env_extra)
    logf = open(os.path.join(d, "stdout.log"), "w", encoding="utf-8")
    proc = subprocess.Popen([OPENCODE, "serve", "--port", str(port)],
                            cwd=ROOT, env=e, stdout=logf, stderr=subprocess.STDOUT,
                            creationflags=NO_WINDOW)
    ready = wait_session_ready(port)
    created = None
    if ready is not None:
        cr = http("POST", f"http://127.0.0.1:{port}/api/session", body={})
        try:
            created = (json.loads(cr.get("body", "")).get("data") or {}).get("id")
        except Exception:
            created = None
    time.sleep(0.6)
    lst = http("GET", f"http://127.0.0.1:{port}/api/session")
    dbs = sorted(set(find_dbs(TMP)) - before)
    rec = {"variant": name, "env": env_extra, "ready_s": ready,
           "created_sid": created, "session_list_status": lst.get("status"),
           "new_dbs_under_tmp": dbs}
    try:
        proc.terminate()
        proc.wait(timeout=5)
    except Exception:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                       capture_output=True, creationflags=NO_WINDOW)
    return rec


def main():
    if os.path.isdir(TMP):
        shutil.rmtree(TMP, ignore_errors=True)
    os.makedirs(TMP, exist_ok=True)
    # 受控「全局根」stand-in = <TMP>/base/share（替代真实 ~/.local/share，**不触人类全局库**）。
    base = os.path.join(TMP, "base", "share")
    variants = [
        ("base", {"XDG_DATA_HOME": base}),
        ("base_plus_opencodedatadir",
         {"XDG_DATA_HOME": base, "OPENCODE_DATA_DIR": os.path.join(TMP, "ignored", "data")}),
        ("xdg_redir", {"XDG_DATA_HOME": os.path.join(TMP, "xdg", "share")}),
        ("db_redir", {"XDG_DATA_HOME": base, "OPENCODE_DB": os.path.join(TMP, "db", "custom.db")}),
        ("both", {"XDG_DATA_HOME": os.path.join(TMP, "both", "share"),
                  "OPENCODE_DB": os.path.join(TMP, "both", "share", "opencode", "opencode-dev.db")}),
    ]
    out = {"probe": "核数据落点隔离杠杆", "started": time.strftime("%Y-%m-%d %H:%M:%S"),
           "variants": []}
    for name, extra in variants:
        port = free_port()
        out["variants"].append(run_variant(name, extra, port))
        time.sleep(1)
    with open(os.path.join(EVID, "lever_probe.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    shutil.rmtree(TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
