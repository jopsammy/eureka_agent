# -*- coding: utf-8 -*-
"""诊断2：r6 逐 5s 桶 SSE vs GES；tags；tool-call 内容；run json sub_seen；tree/state。"""
import json
import os
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(r"d:\eureka_agent\test_reports\f17_u1")
to = 1791224201754.9
lo, hi = 438919.2, 618919.0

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

buckets = defaultdict(lambda: Counter())
for x in arr:
    b = int((x[0] - lo) // 5000)
    buckets[b][x[1]] += 1
print("SSE per-5s bucket (page):")
for b in sorted(buckets):
    print(f"  t={lo + b*5000:.0f}..{lo + (b+1)*5000:.0f}: {dict(buckets[b])}")

print()
print("tags:", Counter(x[3] for x in arr))
print()
print("tool-call/raw frames (full payload not stored; type only):",
      [(x[0], x[1], x[2], x[3]) for x in arr if x[1] in ("sse:tool-call", "sse:raw", "sse:finish", "sse:text-end")][:20])

run = json.loads((HERE / "run_U1.json").read_text(encoding="utf-8"))
for r in run["rounds"]:
    if r.get("i") == 6:
        print()
        print("run json r6: sub_seen=", r.get("sub_seen"), " end_snap=", r.get("end_snap"),
              " reply_len=", r.get("reply_len"), " t_done=", r.get("t_done_s"))
print("n_before/sub baseline:", run.get("n_before"), run.get("sub_blocks_baseline"))

base = HERE / "pack_U1_final"
inner = [x for x in os.listdir(base) if x.startswith("blackbox_")][0]
st = json.loads((base / inner / "state-timeline.json").read_text(encoding="utf-8"))
print()
print("state-timeline kind:", type(st), str(st)[:200])
tree = json.loads((base / inner / "tree.json").read_text(encoding="utf-8"))
print()
print("tree.json keys:", list(tree.keys()) if isinstance(tree, dict) else type(tree))
print(json.dumps(tree, ensure_ascii=False)[:1500])
