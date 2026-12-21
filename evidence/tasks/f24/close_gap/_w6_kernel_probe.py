# -*- coding: utf-8 -*-
"""W6 挂起现场只读探针 v2：查询指定私有核上最新会话的进度。

用法: python _w6_kernel_probe.py <base_url> [n]
"""
from __future__ import annotations

import sys

import httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:10488"
N = int(sys.argv[2]) if len(sys.argv) > 2 else 4

c = httpx.Client(trust_env=False, timeout=10.0)
try:
    sessions = c.get(f"{BASE}/session").json()
    sessions = [s for s in sessions if isinstance(s, dict)]
    sessions.sort(key=lambda s: (s.get("time", {}) or {}).get("created", 0), reverse=True)
    for s in sessions[:N]:
        sid = s.get("id")
        created = (s.get("time", {}) or {}).get("created")
        r = c.get(f"{BASE}/session/{sid}/message")
        msgs = r.json() if r.status_code == 200 else []
        print("===", sid, "created=", created, "messages=", len(msgs))
        for m in msgs:
            info = m.get("info", {})
            parts = m.get("parts", [])
            kinds = []
            for p in parts:
                t = p.get("type")
                if t == "tool":
                    st = (p.get("state") or {}).get("status")
                    kinds.append(f"tool:{p.get('tool')}:{st}")
                else:
                    kinds.append(t)
            print("   ", info.get("role"), info.get("time", {}).get("created") if isinstance(info.get("time"), dict) else None, kinds[:14])
finally:
    c.close()
