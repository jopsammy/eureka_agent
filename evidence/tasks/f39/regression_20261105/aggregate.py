# -*- coding: utf-8 -*-
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
files = sorted(f for f in glob.glob(os.path.join(HERE, "results_*.json")) if "FULLSWEEP" not in f)
rows = []
for f in files:
    with open(f, encoding="utf-8") as fh:
        data = json.load(fh)
    for r in data["results"]:
        rows.append(r)

print("| case | rc | wall(s) | counts | avail before->after (MB) |")
print("|---|---|---|---|---|")
for r in rows:
    counts = r.get("counts") or {}
    c = "; ".join(f"{k}: {v}" for k, v in counts.items())
    print(f"| {r['name']} | {r['rc']} | {r['duration_s']} | {c} | {r['avail_before']}->{r['avail_after']} |")

print("\n--- COMMANDS ---")
for r in rows:
    print(f"{r['name']} :: {r['cmd']}")
