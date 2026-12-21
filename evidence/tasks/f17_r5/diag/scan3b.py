# -*- coding: utf-8 -*-
"""E-R5-1 诊断扫描 3b：核 log B1 窗口（UTC 10:35-10:45）会话/实例线索。"""
import re
from collections import Counter, defaultdict
from pathlib import Path

LOG = Path.home() / ".local" / "share" / "opencode" / "log" / "opencode.log"
OUT = Path(r"d:\eureka_agent\test_reports\f17_r5\diag")

SES = "ses_eef332891"
OTHERS = ["ses_eef33b9c6", "ses_eef33b41a", "ses_eef33ae67", "ses_eef33cfac"]

hits = defaultdict(list)
caps = {SES: 120, OTHERS[0]: 20, OTHERS[1]: 20, OTHERS[2]: 20, OTHERS[3]: 20}
run_counter = Counter()
run_first = {}
startup = []
window_lines = 0

def in_window(ln):
    m = re.search(r"timestamp=2026-10-06T(10:[34][0-9])", ln)
    return bool(m)

with LOG.open("r", encoding="utf-8", errors="replace") as f:
    for ln in f:
        if "2026-10-06T10:" not in ln and "2026-10-06T11:" not in ln:
            continue
        m = re.search(r"timestamp=2026-10-06T(\d{2}:\d{2})", ln)
        if not m:
            continue
        hm = m.group(1)
        if not ("10:3" in hm or "10:4" in hm):
            continue
        window_lines += 1
        r = re.search(r"run=([0-9a-f]+)", ln)
        if r:
            run_counter[r.group(1)] += 1
            if r.group(1) not in run_first:
                run_first[r.group(1)] = ln.strip()[:220]
        if SES in ln and len(hits[SES]) < caps[SES]:
            hits[SES].append(ln.rstrip()[:300])
        for o in OTHERS:
            if o in ln and len(hits[o]) < caps[o]:
                hits[o].append(ln.rstrip()[:300])
        if re.search(r"creating instance|listening|serve|server|app\.|bootstrapped|exiting loop", ln) and len(startup) < 120:
            startup.append(ln.rstrip()[:260])

out = [f"# window 10:35-10:49Z lines={window_lines}", f"# distinct runs in window: {len(run_counter)}"]
out.append("\n=== run activity (top) ===")
for run, cnt in run_counter.most_common(20):
    out.append(f"run={run} lines={cnt} first: {run_first.get(run,'')[:200]}")

out.append(f"\n=== hits {SES} ({len(hits[SES])}) ===")
out += hits[SES]
for o in OTHERS:
    out.append(f"\n=== hits {o} ({len(hits[o])}) ===")
    out += hits[o]

out.append(f"\n=== startup/loop lines ({len(startup)}) ===")
out += startup

(OUT / "scan3b_kernel.txt").write_text("\n".join(out), encoding="utf-8")
print("[scan3b] done lines=", len(out), "window_lines=", window_lines)
