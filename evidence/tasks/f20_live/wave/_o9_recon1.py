# -*- coding: utf-8 -*-
"""O9 recon: dump kernel-log lines for a round's sessions within a UTC window."""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
P = r"C:\Users\jopsa\.local\share\opencode\log\opencode.log"
SIDS = ["ses_edf90ec11ffeFCp3IWRz52LHWY", "ses_edf90f49dffeqpUBwjmurOOleA",
        "ses_edf90e6ccffedTxzH81EZAiUgw", "ses_edf91133bffe9MzgcIhUIys6XM"]
LO = "2026-10-09T11:32:15"
HI = "2026-10-09T11:32:26"
n = 0
with io.open(P, "r", encoding="utf-8", errors="replace") as f:
    for line in f:
        if "run=5d67fb05" not in line:
            continue
        m = re.match(r"timestamp=(\S+)", line)
        if not m:
            continue
        ts = m.group(1)
        if not (LO <= ts <= HI):
            continue
        if any(s in line for s in SIDS):
            n += 1
            mm = re.search(r"message=([\w.\-]+)", line)
            print(ts, "|", (mm.group(1) if mm else "?"), "|", line.rstrip()[:200])
print("matches:", n)
