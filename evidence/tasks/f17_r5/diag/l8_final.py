# -*- coding: utf-8 -*-
"""E-R5-1 L8 终验：L7 帧归属核对 + 共享桥 8770 httpx 观测 + status 延迟复测。"""
import json
import sys
import time
from pathlib import Path

import httpx
import requests

HERE = Path(r"d:\eureka_agent\test_reports\f17_r5\diag")

# 1) L7 帧归属（bridge 归一后 sessionID 在 data.*）
l7 = json.loads((HERE / "l7_ab_frames.json").read_text(encoding="utf-8"))
print("=== L7 B_httpx frames (data.sessionID extraction) ===")
seen = {}
for f in l7.get("B_httpx", []):
    sid = f.get("sid") or f.get("data_sessionID") or "?"
    seen.setdefault(sid, []).append(f.get("type"))
print("keys of one frame:", list(l7.get("B_httpx", [{}])[0].keys()))
# l7 保存的 frames 只有 t/type/sid（致命：sid 用了 properties）；重新打印 type 序列即可
types = [f["type"] for f in l7.get("B_httpx", [])]
print("B_httpx type sequence:", types)

# 2) 共享桥 8770 httpx 观测（只读，15s）
print("\n=== shared 8770 httpx watch (15s) ===")
frames = []
try:
    with httpx.stream("GET", "http://127.0.0.1:8770/api/event",
                      timeout=httpx.Timeout(connect=6, read=18, write=6, pool=6)) as r:
        print("status", r.status_code)
        buf = b""
        t0 = time.time()
        for chunk in r.iter_bytes():
            if time.time() - t0 > 15:
                break
            buf += chunk
            while b"\n\n" in buf:
                raw, buf = buf.split(b"\n\n", 1)
                text = raw.decode("utf-8", "replace")
                data = "".join(l[5:].strip() for l in text.splitlines() if l.startswith("data:"))
                if not data:
                    continue
                try:
                    obj = json.loads(data)
                    frames.append((round(time.time() - t0, 2), obj.get("type")))
                except Exception:
                    pass
except Exception as e:
    print("err", type(e).__name__, str(e)[:120])
print(f"shared 8770 frames={len(frames)} first={frames[:5]}")

# 3) status 延迟复测
print("\n=== 8770 /api/session/status latency x5 ===")
for i in range(5):
    t0 = time.time()
    try:
        r = requests.get("http://127.0.0.1:8770/api/session/status", timeout=8)
        print(f"#{i} {r.status_code} {time.time()-t0:.2f}s")
    except Exception as e:
        print(f"#{i} ERR {type(e).__name__} {time.time()-t0:.2f}s")
