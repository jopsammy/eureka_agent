# -*- coding: utf-8 -*-
"""O9 recon: per-child dev-stdout anchor sequence per round."""
import datetime
import glob
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
D = os.path.dirname(os.path.abspath(__file__))
DEV = os.path.join(D, "..", "env", "start_dev_f20.log")
TS = re.compile(r"(\d{2}):(\d{2}):(\d{2})\.(\d{3})")
ANCH = ("P2 stopGovernanceChild invoked", "F20 C1-3 stop short-circuit",
        "F20 terminal frame emitted", "F20-E1 cascade stop")

wins = []
for f in sorted(glob.glob(os.path.join(D, "f20_o9_r[0-9]*.json"))):
    R = json.load(open(f, encoding="utf-8"))
    wins.append((os.path.basename(f), R["click_wall"], R.get("stop_ids", []), R.get("kernel_sid")))

lines = io.open(DEV, encoding="utf-8", errors="replace").read().splitlines()
blocks = []
i, n = 0, len(lines)
while i < n:
    L = lines[i]
    if any(a in L for a in ANCH) and L.rstrip().endswith("{"):
        m = TS.search(L)
        blob = [L]
        j, dep = i + 1, L.count("{") - L.count("}")
        while j < n and dep > 0 and j < i + 40:
            blob.append(lines[j])
            dep += lines[j].count("{") - lines[j].count("}")
            j += 1
        b = "\n".join(blob)
        ks = re.search(r"(?:childKernelSessionId|kernelSessionId)['\"]?\s*[:=]\s*['\"]([^'\"]+)", b)
        tag = [a for a in ANCH if a in L][0]
        if m:
            t = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3)) + int(m.group(4)) / 1000
            blocks.append((t, tag, ks.group(1) if ks else None))
        i = j
        continue
    i += 1

for name, cw, stop, ksid in wins:
    base = (lambda d: d.hour * 3600 + d.minute * 60 + d.second + d.microsecond / 1e6)(datetime.datetime.fromtimestamp(cw))
    print("==", name)
    for t, tag, sid in blocks:
        if base - 0.5 <= t <= base + 4.5:
            mark = " <<CRIT" if sid in stop else ""
            print("  +%.3f" % (t - base), tag[:28], (sid or "")[:20], mark)
