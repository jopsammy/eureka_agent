# -*- coding: utf-8 -*-
"""K1 诊断探针：定位 `/session/status` 剩余 ~5.5s 的来源（隔离端口 + 副本）。

测量的组件：
  R-list-page       router `/session?limit=200` 单页（含 readmodel catch_up + discover）
  SH-list-*         shard `GET /session?limit=200`（cursor=None 触发 reclaim sweep）
  SH-list-cursor    shard `GET /session?limit=200&cursor=<某页尾>`（无 reclaim）
  SH-busy           shard `GET /session?state=busy&limit=200`（cursor=None，触发 reclaim）
  RT-status         router `/session/status`（当前实现）

隔离 + 代码级 deadline + 按 PID 精确清理。
"""
from __future__ import annotations

import json
import os
import socket
import sqlite3
import subprocess
import sys
import threading
import time
import traceback
import urllib.request
import urllib.error

REPO = r"D:\eureka_agent"
PYTHON_EXE = r"D:\miniconda3\python.exe"
SERVER = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "session", "server.py")
SRC_DB = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "data", "truth_eureka.db")
BASE = os.path.join(REPO, "test_reports", "instances", "incident_eureka_death", "k1")
DBDIR = os.path.join(BASE, "db")
COPY_DB = os.path.join(DBDIR, "truth_copy.db")
NO_WINDOW = 0x08000000 if os.name == "nt" else 0
DEADLINE_S = 200.0
START = time.monotonic()
DEADLINE = START + DEADLINE_S
LOG = []


def log(m):
    line = "[%6.1fs] %s" % (time.monotonic() - START, m)
    LOG.append(line)
    print(line, flush=True)


def remaining():
    return DEADLINE - time.monotonic()


def http_get(port, path, timeout_s=20.0):
    url = "http://127.0.0.1:%d%s" % (port, path)
    t0 = time.monotonic()
    try:
        req = urllib.request.Request(url, headers={"Connection": "close"})
        with urllib.request.urlopen(req, timeout=max(0.5, timeout_s)) as resp:
            data = resp.read()
            return {"ms": round((time.monotonic() - t0) * 1000, 1),
                    "status": int(resp.status), "body": data}
    except Exception as exc:  # noqa: BLE001
        return {"ms": round((time.monotonic() - t0) * 1000, 1), "error": repr(exc)}


def port_listening(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.5)
    try:
        return s.connect_ex(("127.0.0.1", int(port))) == 0
    finally:
        s.close()


def ps_children(pid):
    cmd = ('Get-CimInstance Win32_Process -Filter "ParentProcessId=%d" '
           "| Select-Object -ExpandProperty ProcessId" % int(pid))
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd],
                             capture_output=True, text=True, timeout=20, creationflags=NO_WINDOW)
        return [int(t) for t in (out.stdout or "").split() if t.strip().isdigit()]
    except Exception:
        return []


def descendants(root, depth=4):
    parent = {}
    frontier = [int(root)]
    seen = {int(root)}
    for _ in range(depth):
        nxt = []
        for p in frontier:
            for c in ps_children(p):
                if c in seen:
                    continue
                seen.add(c)
                parent[c] = p
                nxt.append(c)
        if not nxt:
            break
        frontier = nxt
    return parent


def ps_alive(pid):
    try:
        import psutil
        return psutil.pid_exists(int(pid))
    except Exception:
        return False


def stop_pid(pid):
    if not ps_alive(pid):
        return {"pid": int(pid), "stopped": True, "method": "already-gone"}
    try:
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                        "Stop-Process -Id %d -Force -ErrorAction SilentlyContinue" % int(pid)],
                       capture_output=True, text=True, timeout=15, creationflags=NO_WINDOW)
    except Exception:
        pass
    for _ in range(40):
        if not ps_alive(pid):
            break
        time.sleep(0.1)
    return {"pid": int(pid), "stopped": not ps_alive(pid), "method": "Stop-Process -Force"}


def snapshot():
    os.makedirs(DBDIR, exist_ok=True)
    for s in ("", "-wal", "-shm"):
        p = COPY_DB + s
        if os.path.exists(p):
            os.remove(p)
    uri = "file:" + SRC_DB.replace("\\", "/") + "?mode=ro"
    src = sqlite3.connect(uri, uri=True, timeout=30)
    dst = sqlite3.connect(COPY_DB)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()
    conn = sqlite3.connect(COPY_DB)
    try:
        n = conn.execute("select count(*) from rm_session").fetchone()[0]
    finally:
        conn.close()
    return n


def main():
    os.makedirs(BASE, exist_ok=True)
    proc = None
    port = None
    shard_port = None
    out = {}
    try:
        n = snapshot()
        log("snapshot rm_session=%d" % n)
        for cand in range(24150, 24230):
            if not port_listening(cand):
                port = cand
                break
        log("port=%d" % port)
        env = dict(os.environ)
        for k in ("EUREKA_GATEWAY_WRITE_URL", "EUREKA_WRITE_TOKEN",
                  "EUREKA_PROKARYON_WRITE_TOKEN", "EUREKA_SESSION_STATUS_FAST",
                  "EUREKA_EXEC_PORT", "EUREKA_EXEC_HOST", "EUREKA_KERNEL_PORT",
                  "EUREKA_SPECTRUM_OFFSET", "EUREKA_INSTANCE_OFFSET"):
            env.pop(k, None)
        env.update({"EUREKA_TRUTH_DB": COPY_DB, "EUREKA_READMODEL_DB": COPY_DB,
                    "EUREKA_AEP_MODE": "fixed", "EUREKA_AEP_MIN_SHARDS": "1",
                    "EUREKA_AEP_MAX_SHARDS": "1", "EUREKA_AEP_TARGET_SHARDS": "1",
                    "PYTHONIOENCODING": "utf-8"})
        o = open(os.path.join(BASE, "probe.stdout.log"), "w", encoding="utf-8", errors="replace")
        e = open(os.path.join(BASE, "probe.stderr.log"), "w", encoding="utf-8", errors="replace")
        proc = subprocess.Popen([PYTHON_EXE, SERVER, "--host", "127.0.0.1",
                                 "--port", str(port), "--db", COPY_DB],
                                cwd=REPO, env=env, stdout=o, stderr=e, creationflags=NO_WINDOW)
        log("server pid=%d" % proc.pid)
        # health
        hb = None
        for _ in range(200):
            if remaining() < 20:
                break
            r = http_get(port, "/healthz", 3.0)
            if r.get("status") == 200:
                hb = json.loads(r["body"].decode("utf-8"))
                if hb.get("ready"):
                    break
            if proc.poll() is not None:
                break
            time.sleep(0.2)
        shards = (hb or {}).get("pool", {}).get("shards", []) if hb else []
        if shards:
            shard_port = int(shards[0]["port"])
        log("health ready=%s shard_port=%s" % (bool(hb), shard_port))

        # R-list-page (3x)
        out["router_list_page"] = [http_get(port, "/session?limit=200", 20.0)["ms"] for _ in range(3)]
        log("router list page: %s" % out["router_list_page"])

        # shard queries (no reclaim for cursor variant via page1 tail)
        if shard_port:
            out["shard_list_first"] = []
            out["shard_list_cursor"] = []
            out["shard_busy"] = []
            cursor = None
            for i in range(3):
                r = http_get(shard_port, "/session?limit=200", 20.0)
                out["shard_list_first"].append(r.get("ms"))
                if i == 0 and r.get("status") == 200:
                    body = json.loads(r["body"].decode("utf-8"))
                    # craft cursor from last row
                    rows = body.get("sessions") or []
                    if rows:
                        from urllib.parse import quote
                        cursor = quote("%d:%s" % (int(rows[-1]["created_at_ms"]),
                                                   rows[-1]["session_id"]), safe="")
            log("shard list first: %s" % out["shard_list_first"])
            if cursor:
                for i in range(3):
                    out["shard_list_cursor"].append(http_get(
                        shard_port, "/session?limit=200&cursor=" + cursor, 20.0).get("ms"))
                log("shard list cursor(no reclaim): %s" % out["shard_list_cursor"])
            for i in range(3):
                out["shard_busy"].append(http_get(
                    shard_port, "/session?state=busy&limit=200", 20.0).get("ms"))
            log("shard busy(None cursor): %s" % out["shard_busy"])

        # router status (3x)
        out["router_status"] = [http_get(port, "/session/status", 30.0)["ms"] for _ in range(3)]
        log("router status: %s" % out["router_status"])

        with open(os.path.join(BASE, "probe.json"), "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=2)
    except Exception as exc:  # noqa: BLE001
        log("FATAL %r" % exc)
        log(traceback.format_exc())
    finally:
        if proc is not None:
            desc = descendants(proc.pid)
            for pid in reversed(sorted(desc.keys())):
                stop_pid(pid)
            stop_pid(proc.pid)
            try:
                proc.wait(timeout=8)
            except Exception:
                pass
        log("done")
        with open(os.path.join(BASE, "probe.log"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(LOG) + "\n")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    main()
