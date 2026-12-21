# -*- coding: utf-8 -*-
"""诊断：U1 r5/r6 的 GES burst vs SSE 到达逐段对照（解释 think 计数缺口归属）。"""
import json
import os
from pathlib import Path

HERE = Path(r"d:\eureka_agent\test_reports\f17_u1")

# timeOrigin / fire
to = 1791224201754.9
fires = {5: 381687.0, 6: 438919.2}
win = {5: (fires[5], fires[6]), 6: (fires[6], fires[6] + 180000)}

# GES bursts
base = HERE / "pack_U1_final"
inner = [x for x in os.listdir(base) if x.startswith("blackbox_")][0]
tl = base / inner / "timeline.jsonl"
ges = []
for line in tl.read_text(encoding="utf-8", errors="replace").splitlines():
    try:
        e = json.loads(line)
    except ValueError:
        continue
    if e.get("type") != "stream":
        continue
    summ = e.get("summary") or ""
    try:
        body = summ.split("▪")[-1]
        kind = body.split("×")[0].strip()
        n = int(body.split("×")[1].split("·")[0].strip())
        dur = float(body.split("·")[1].strip().rstrip("s"))
    except (ValueError, IndexError):
        continue
    end_page = e["atMs"] - to
    ges.append((kind, n, dur, end_page - dur * 1000, end_page))

for rnd, (lo, hi) in win.items():
    print(f"=== round {rnd} window [{lo:.0f},{hi:.0f}] (page ms) ===")
    for g in ges:
        if lo <= g[4] < hi:
            print(f"  GES {g[0]} n={g[1]} dur={g[2]}s start={g[3]:.0f} end={g[4]:.0f}")
    # SSE arrivals in window
    arr = []
    for line in (HERE / "monitor_U1.jsonl").read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        d = rec.get("dump") or {}
        if d.get("missing"):
            continue
        for x in (d.get("arr") or []):
            if isinstance(x[1], str) and x[1].startswith("sse:") and lo <= x[0] < hi:
                arr.append(x)
    texts = [x for x in arr if x[1] == "sse:text-delta"]
    thinks = [x for x in arr if x[1] == "sse:reasoning-delta"]
    print(f"  SSE text n={len(texts)} len_sum={sum(x[2] or 0 for x in texts)} "
          f"first={texts[0][0] if texts else None} last={texts[-1][0] if texts else None}")
    print(f"  SSE think n={len(thinks)} len_sum={sum(x[2] or 0 for x in thinks)} "
          f"first={thinks[0][0] if thinks else None} last={thinks[-1][0] if thinks else None}")
    # other sse types
    from collections import Counter
    c = Counter(x[1] for x in arr)
    print("  SSE all types:", dict(c))
