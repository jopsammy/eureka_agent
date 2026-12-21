# -*- coding: utf-8 -*-
"""E-R5-1：默认实例解析探针 + 共享 dev app log B1 窗口扫描。"""
import re
import sys
from pathlib import Path

import requests

# --- 1) /session 默认实例 vs 显式 directory ---
for port in (4096, 4097):
    for label, params in (("DEFAULT", None), ("EXPLICIT", {"directory": r"D:\eureka_agent"})):
        try:
            r = requests.get(f"http://127.0.0.1:{port}/session", params=params, timeout=10)
            try:
                data = r.json()
                n = len(data) if isinstance(data, list) else "?"
                first = [s.get("id") for s in data][:5] if isinstance(data, list) else None
            except Exception:
                n, first = "non-json", None
            hit = "ses_eef332891" in r.text
            tailup = [s.get("id") for s in data][-5:] if isinstance(data, list) else None
            print(f"{port} {label}: status={r.status_code} count={n} b1_hit={hit}")
            print(f"    first={first}")
            print(f"    last={tailup}")
        except Exception as e:
            print(f"{port} {label}: ERR {type(e).__name__}: {str(e)[:120]}")

# --- 2) 共享 dev app log B1 窗口 GES/EAS 活动 ---
APP = Path(r"C:\Users\jopsa\AppData\Roaming\cherrystudioDev\logs")
for fname in ("app.2026-10-06.261.log", "app.2026-10-06.260.log"):
    p = APP / fname
    if not p.exists():
        print(f"[app] {fname} missing")
        continue
    t = p.read_text(encoding="utf-8", errors="replace")
    lines = t.splitlines()
    hits = []
    for ln in lines:
        if re.search(r"18:3[89]:|18:4[0-5]:", ln) and re.search(
                r"GlobalEventStream|Eureka kernel event|Eureka stream|Kernel mirror|OpenCodeKernelManager", ln):
            hits.append(ln.strip()[:230])
    print(f"[app] {fname}: total_lines={len(lines)} window_hits={len(hits)}")
    for l in hits[:60]:
        sys.stdout.buffer.write((l + "\n").encode("utf-8", "replace"))
