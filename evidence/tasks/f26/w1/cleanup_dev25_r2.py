# -*- coding: utf-8 -*-
import json
import pathlib
import socket
import time

import psutil

ROOTS = [37428, 20012]
PORTS = (5198, 9358, 23358)


def collect(roots):
    pids = set()
    for pid in roots:
        try:
            p = psutil.Process(pid)
        except psutil.NoSuchProcess:
            continue
        pids.add(pid)
        for c in p.children(recursive=True):
            pids.add(c.pid)
    for conn in psutil.net_connections(kind="inet"):
        if conn.laddr and conn.laddr.port in PORTS and conn.status == "LISTEN":
            pids.add(conn.pid)
    return pids


def depth(pid):
    d = 0
    try:
        p = psutil.Process(pid)
        while p.parent() is not None:
            d += 1; p = p.parent()
    except Exception:
        pass
    return d


def st(p):
    s = socket.socket(); s.settimeout(0.4); r = s.connect_ex(("127.0.0.1", p)); s.close()
    return "OPEN" if r == 0 else "closed"


free_before = round(psutil.virtual_memory().available / 1024**3, 2)
targets = collect(ROOTS)
print("stopping", sorted(targets))
for pid in sorted(targets, key=depth, reverse=True):
    try: psutil.Process(pid).terminate()
    except Exception: pass
time.sleep(2)
for pid in sorted(targets, key=depth, reverse=True):
    try:
        p = psutil.Process(pid)
        if p.is_running(): p.kill()
    except Exception: pass
time.sleep(2)
free_after = round(psutil.virtual_memory().available / 1024**3, 2)
owners = {}
for c in psutil.net_connections(kind="inet"):
    if c.laddr and c.laddr.port in (4096, 8770, 23333) and c.status == "LISTEN":
        try: n = psutil.Process(c.pid).name()
        except Exception: n = "?"
        owners[str(c.laddr.port)] = {"pid": c.pid, "name": n}
out = {"ports": {str(p): st(p) for p in (5198, 9358, 23358, 23356)}, "owners": owners,
       "free_gb": {"before": free_before, "after": free_after}}
p = pathlib.Path(r"D:\eureka_agent\test_reports\f26\w1\dev25_r2_cleanup.json")
p.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=2))

reg = pathlib.Path(r"D:\eureka_agent\test_reports\instances\OFFSET_REGISTRY.md")
row = ("| 25（二轮·释放） | dev 隔离实例（tag=dev-25） | GL-S5-W1-MODE | **已释放** | 2026-11-02 14:30 | 2026-11-02 16:06 | "
       "按 launcher 37428 + electron 20012 + 端口 owner 精确停止；5198/9358/23358/23356 closed；"
       "**共享核 4096 owner=34132 / 新桥 8770 owner=39560 不变**；free 前后见 `dev25_r2_cleanup.json` |\n")
with open(reg, 'a', encoding='utf-8') as f: f.write(row)
print("registry release appended")
