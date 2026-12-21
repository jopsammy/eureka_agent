# -*- coding: utf-8 -*-
"""F20 环境监视器 v2 —— 与 b63c 器械口径一致:
f21 活动 = f21 文件（排除 r9/console/* 与 r9/fixf/start_dev_restore_stdout.log 被动捕获）。
READY = env_ok ∧ f21(600s 静默) ∧ f17(300s 静默)。每 60s 一行到 env_watch2.log。
"""
import os
import socket
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
ROOT = r"d:\eureka_agent"
LOG = os.path.join(ROOT, "test_reports", "f20_live", "env", "env_watch2.log")
DEADLINE_S = float(os.environ.get("F20_WATCH_DEADLINE_S", "3600"))
F21 = os.path.join(ROOT, "test_reports", "f21")
F21_PASSIVE_DIRS = (os.path.join(F21, "r9", "console"),)
F21_PASSIVE_FILES = (os.path.join(F21, "r9", "fixf", "start_dev_restore_stdout.log"),)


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


def is_passive(p):
    for d in F21_PASSIVE_DIRS:
        if p == d or p.startswith(d + os.sep):
            return True
    return p in F21_PASSIVE_FILES


def recent(root, exclude_dirs=(), exclude_files=(), window=300.0):
    now = time.time()
    hits = []
    for r, _d, files in os.walk(root):
        if any(r == x or r.startswith(x + os.sep) for x in exclude_dirs):
            continue
        for fn in files:
            p = os.path.join(r, fn)
            if p in exclude_files:
                continue
            try:
                mt = os.path.getmtime(p)
            except OSError:
                continue
            if now - mt < window:
                hits.append((round(now - mt, 1), os.path.relpath(p, ROOT)))
    hits.sort()
    return hits


t0 = time.time()
while time.time() - t0 < DEADLINE_S:
    vite = listening(5173)
    cdp = listening(9333)
    k4096 = http("http://127.0.0.1:4096/api/health", 3)
    k4097 = http("http://127.0.0.1:4097/api/health", 3)
    bridge_up = http("http://127.0.0.1:8770/api/session/status", 6)
    env_ok = vite and cdp and (k4096 == 200 or k4097 == 200) and bridge_up == 200
    h21 = recent(F21, exclude_dirs=F21_PASSIVE_DIRS, exclude_files=F21_PASSIVE_FILES, window=600.0)
    h17 = recent(os.path.join(ROOT, "test_reports", "f17_r4", "d"), window=300.0)
    quiet = (not h21) and (not h17)
    log("env_ok=%s quiet=%s | k4096=%s k4097=%s bridge=%s | f21_act=%s | f17=%s"
        % (env_ok, quiet, k4096, k4097, bridge_up, (h21[:2] if h21 else None),
           (h17[:2] if h17 else None)))
    if env_ok and quiet:
        log("READY")
        raise SystemExit(0)
    time.sleep(60)

log("TIMEOUT")
raise SystemExit(1)
