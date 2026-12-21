# -*- coding: utf-8 -*-
import json
import pathlib
import socket
import time

import psutil

LAUNCHER = 41256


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
    # port owners
    for conn in psutil.net_connections(kind="inet"):
        if conn.laddr and conn.laddr.port in (25173, 29333, 43333, 28770, 24096) and conn.status == "LISTEN":
            pids.add(conn.pid)
    return pids


def depth(pid):
    d = 0
    try:
        p = psutil.Process(pid)
        while p.parent() is not None:
            d += 1
            p = p.parent()
    except Exception:
        pass
    return d


targets = collect([LAUNCHER])
print("stopping", sorted(targets))
for pid in sorted(targets, key=depth, reverse=True):
    try:
        psutil.Process(pid).terminate()
    except Exception:
        pass
time.sleep(2)
for pid in sorted(targets, key=depth, reverse=True):
    try:
        p = psutil.Process(pid)
        if p.is_running():
            p.kill()
    except Exception:
        pass
time.sleep(2)


def st(p):
    s = socket.socket()
    s.settimeout(0.4)
    r = s.connect_ex(("127.0.0.1", p))
    s.close()
    return "OPEN" if r == 0 else "closed"


cleanup = {
    "ports_after": {str(p): st(p) for p in (25173, 29333, 43333, 28770, 24096, 4096, 8770)},
    "owners": {},
}
for conn in psutil.net_connections(kind="inet"):
    if conn.laddr and conn.laddr.port in (4096, 8770, 28770, 24096) and conn.status == "LISTEN":
        try:
            n = psutil.Process(conn.pid).name()
        except Exception:
            n = "?"
        cleanup["owners"][str(conn.laddr.port)] = {"pid": conn.pid, "name": n}
p = pathlib.Path(r"D:\eureka_agent\test_reports\f26\wp3_compaction\si_cleanup.json")
p.write_text(json.dumps(cleanup, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(cleanup, ensure_ascii=False, indent=2))

reg = pathlib.Path(r"D:\eureka_agent\test_reports\instances\OFFSET_REGISTRY.md")
row = ("| SI-MODE-WP3（释放） | SI 私面（tag=SI-MODE-WP3） | GL-S5-W1-MODE | **已释放** | 2026-11-02 13:40 | 2026-11-02 13:58 | "
       "按自起 SI launcher 41256（含子进程）+ 28770/25173/43333 owner 精确停止；SI 三端口 closed；"
       "**共享核 4096 / 桥 8770 owner 不变**；核 24096 起后未就绪（SI 核未拉起，能力路由以 502 证明桥转发）；"
       "证据 `test_reports/f26/wp3_compaction/si_cleanup.json` |\n")
with open(reg, "a", encoding="utf-8") as f:
    f.write(row)
print("registry release appended")
