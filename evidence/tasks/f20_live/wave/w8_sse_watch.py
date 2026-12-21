# -*- coding: utf-8 -*-
"""w8 — 桥 /api/event 被动观测器（G4 收口轮归因器械）。

纯观测：作为桥 SSE 的独立客户端，记录所有到达客户端面的事件（type/sessionID/接收时刻）。
用于判定 run4 的核事件是否到达「桥→客户端」面（与 cherry 主进程 GES 消费面对照）。
不创建会话、不发消息、零副作用；自带重连；到时自退。
用法：python -X utf8 w8_sse_watch.py <minutes> <outfile>
"""
from __future__ import annotations

import json
import socket
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

HOST, PORT = "127.0.0.1", 8770
MAX_MIN = float(sys.argv[1]) if len(sys.argv) > 1 else 16.0
OUT = sys.argv[2] if len(sys.argv) > 2 else "w8_sse_watch.jsonl"

out = open(OUT, "a", encoding="utf-8", buffering=1)
t_end = time.monotonic() + MAX_MIN * 60


def log(obj):
    out.write(json.dumps(obj, ensure_ascii=False) + "\n")


def sid_of(ev):
    for path in (("sessionID",), ("properties", "sessionID"), ("data", "sessionID"),
                 ("properties", "session_id"), ("session_id",)):
        cur = ev
        ok = True
        for p in path:
            if isinstance(cur, dict) and p in cur:
                cur = cur[p]
            else:
                ok = False
                break
        if ok and isinstance(cur, str) and cur:
            return cur
    return None


def run_once():
    s = socket.create_connection((HOST, PORT), timeout=10)
    s.sendall((f"GET /api/event HTTP/1.1\r\nHost: {HOST}:{PORT}\r\n"
               "Accept: text/event-stream\r\nCache-Control: no-cache\r\n\r\n").encode())
    s.settimeout(20)
    log({"t": time.strftime("%H:%M:%S"), "ev": "_connected"})
    buf = b""
    n = 0
    while time.monotonic() < t_end:
        try:
            chunk = s.recv(65536)
        except socket.timeout:
            continue
        except Exception as e:
            log({"t": time.strftime("%H:%M:%S"), "ev": "_recv_error", "err": str(e)[:120]})
            break
        if not chunk:
            log({"t": time.strftime("%H:%M:%S"), "ev": "_closed"})
            break
        buf += chunk
        while b"\n\n" in buf:
            frame, buf = buf.split(b"\n\n", 1)
            for line in frame.split(b"\n"):
                if line.startswith(b"data:"):
                    payload = line[5:].strip()
                    try:
                        ev = json.loads(payload)
                    except Exception:
                        log({"t": time.strftime("%H:%M:%S"), "ev": "_unparsed",
                             "raw": payload[:200].decode("utf-8", errors="replace")})
                        continue
                    n += 1
                    log({"t": time.strftime("%H:%M:%S"), "ev": "event",
                         "type": ev.get("type"), "sid": sid_of(ev),
                         "top_keys": sorted(ev.keys())[:12],
                         "raw_head": payload[:220].decode("utf-8", errors="replace")})
    try:
        s.close()
    except Exception:
        pass
    return n


total = 0
while time.monotonic() < t_end:
    try:
        total += run_once()
    except Exception as e:
        log({"t": time.strftime("%H:%M:%S"), "ev": "_connect_error", "err": str(e)[:120]})
    if time.monotonic() < t_end:
        time.sleep(1.5)
log({"t": time.strftime("%H:%M:%S"), "ev": "_exit", "total_events": total})
out.close()
