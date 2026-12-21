# -*- coding: utf-8 -*-
"""E-R5-1 诊断扫描 4：run id 身份映射（首行/末行/event connected/creating instance）。"""
import re
from collections import Counter
from pathlib import Path

LOG = Path.home() / ".local" / "share" / "opencode" / "log" / "opencode.log"
OUT = Path(r"d:\eureka_agent\test_reports\f17_r5\diag")

TARGET_RUNS = {"6b8015ea", "c98a6306", "feabff92", "2e0b6664", "a26d9ed8", "d8aaf646", "667e6325", "7959b687", "6ccdb084"}
first = {}
last = {}
cnt = Counter()
event_conn = []
create_inst = []
tail_runs = Counter()

lines_buf = []
total = 0
with LOG.open("r", encoding="utf-8", errors="replace") as f:
    for ln in f:
        total += 1
        m = re.search(r"run=([0-9a-f]+)", ln)
        r = m.group(1) if m else None
        if r and r in TARGET_RUNS:
            cnt[r] += 1
            if r not in first:
                first[r] = ln.rstrip()[:260]
            last[r] = ln.rstrip()[:260]
        if "event connected" in ln or "event disconnected" in ln:
            if len(event_conn) < 400:
                ts = re.search(r"timestamp=([0-9T:.\-]+Z)", ln)
                event_conn.append((ts.group(1) if ts else "?", r or "?", ln.rstrip()[:180]))
        if "creating instance" in ln and len(create_inst) < 200:
            ts = re.search(r"timestamp=([0-9T:.\-]+Z)", ln)
            create_inst.append((ts.group(1) if ts else "?", r or "?", ln.rstrip()[:220]))

with LOG.open("r", encoding="utf-8", errors="replace") as f:
    for i, ln in enumerate(f):
        if i < total - 4000:
            continue
        m = re.search(r"run=([0-9a-f]+)", ln)
        if m:
            tail_runs[m.group(1)] += 1

out = [f"# total_lines={total}"]
out.append("\n== target run counts / first / last ==")
for r in sorted(TARGET_RUNS):
    out.append(f"\n--- run={r} count={cnt[r]}")
    out.append("FIRST: " + first.get(r, "-"))
    out.append("LAST : " + last.get(r, "-"))

out.append("\n== recent tail runs (last 4000 lines) ==")
for r, c in tail_runs.most_common(20):
    out.append(f"run={r} {c}")

out.append("\n== event connected/disconnected (chrono, up to 400) ==")
# 只保留 10:20Z - 11:10Z 窗口的
for ts, r, ln in event_conn:
    if "2026-10-06T1" in ts and ("T10:2" in ts or "T10:3" in ts or "T10:4" in ts or "T10:5" in ts or "T11:0" in ts or "T11:1" in ts):
        out.append(f"{ts} run={r} | {ln[:160]}")

out.append("\n== creating instance (chrono) ==")
for ts, r, ln in create_inst:
    out.append(f"{ts} run={r} | {ln[:200]}")

(OUT / "scan4_runs.txt").write_text("\n".join(out), encoding="utf-8")
print("[scan4] done", len(out), "total", total)
