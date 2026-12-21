# -*- coding: utf-8 -*-
"""F20: 分离监视器 —— 环境健康 + F21/F17 静默，供 B6-3 终验窗口判定。
日志: test_reports/f20_live/env/env_watch.log（追加）。每 60s 一行。
退出: READY（env_ok 且双流静默）/ TIMEOUT（默认 90min）。
ENV_OK: vite5173 监听 ∧ cdp9333 监听 ∧ 核(4096/4097) /api/health==200 ∧ 桥8770 /api/session/status==200。
QUIET: f21 非 console 文件 ≥300s ∧ f17_r4/d 文件 ≥300s。
"""
import os
import socket
import subprocess
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
ROOT = r"d:\eureka_agent"
LOG = os.path.join(ROOT, "test_reports", "f20_live", "env", "env_watch.log")
DEADLINE_S = float(os.environ.get("F20_WATCH_DEADLINE_S", "5400"))
NO_WINDOW = 0x08000000


def log(msg):
    line = "[%s] %s" % (time.strftime("%H:%M:%S"), msg)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def listening(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.5):
            return True
    except OSError:
        return False


def http(url, t=4):
    try:
        with urllib.request.urlopen(url, timeout=t) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return None


def recent(root, exclude=None, window=300.0):
    now = time.time()
    hits = []
    for r, _d, files in os.walk(root):
        if exclude and r.startswith(exclude):
            continue
        for fn in files:
            p = os.path.join(r, fn)
            try:
                mt = os.path.getmtime(p)
            except OSError:
                continue
            if now - mt < window:
                hits.append((round(now - mt, 1), os.path.relpath(p, ROOT)))
    hits.sort()
    return hits


t0 = time.time()
env_ok_since = None
while time.time() - t0 < DEADLINE_S:
    vite = listening(5173)
    cdp = listening(9333)
    k4096 = http("http://127.0.0.1:4096/api/health", 3)
    k4097 = http("http://127.0.0.1:4097/api/health", 3)
    bridge_up = http("http://127.0.0.1:8770/api/session/status", 6)
    env_ok = vite and cdp and (k4096 == 200 or k4097 == 200) and bridge_up == 200
    h21 = recent(os.path.join(ROOT, "test_reports", "f21"),
                 exclude=os.path.join(ROOT, "test_reports", "f21", "r9", "console"))
    h17 = recent(os.path.join(ROOT, "test_reports", "f17_r4", "d"))
    quiet = (not h21) and (not h17)
    if env_ok and env_ok_since is None:
        env_ok_since = time.time()
        log("ENV_OK first reached (vite=%s cdp=%s k4096=%s k4097=%s bridge=%s)"
            % (vite, cdp, k4096, k4097, bridge_up))
    if not env_ok:
        env_ok_since = None
    log("env_ok=%s quiet=%s | k4096=%s k4097=%s bridge=%s vite=%s cdp=%s | f21_young=%s | f17_young=%s"
        % (env_ok, quiet, k4096, k4097, bridge_up, vite, cdp,
           (h21[:2] if h21 else None), (h17[:2] if h17 else None)))
    if env_ok and quiet:
        log("READY")
        raise SystemExit(0)
    time.sleep(60)

log("TIMEOUT")
raise SystemExit(1)
