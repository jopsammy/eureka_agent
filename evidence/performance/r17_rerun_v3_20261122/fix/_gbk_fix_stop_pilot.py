# -*- coding: utf-8 -*-
"""One-shot UTF-8 (not PowerShell here-string) repair of the GBK-mojibake pause
selector literals in stop_pilot_r17.py. Reads/writes the file with encoding='utf-8',
newline='' so LF line endings are preserved and no second corruption can occur.
"""
import sys

P = r"D:\eureka_agent\test_reports\r17\_harness\stop_pilot_r17.py"
BAD = "鏆傚仠"   # GBK mojibake as decoded under utf-8
GOOD = "暂停"

with open(P, "r", encoding="utf-8", newline="") as fh:
    text = fh.read()

n_bad = text.count(BAD)
print("mojibake_before", n_bad)
if n_bad == 0:
    print("NOTHING_TO_DO")
    sys.exit(0)

text = text.replace(BAD, GOOD)
with open(P, "w", encoding="utf-8", newline="") as fh:
    fh.write(text)

raw = open(P, "rb").read()
z = "暂停".encode("utf-8")
m = BAD.encode("utf-8")
print("after_zanting_utf8_bytes", raw.count(z))
print("after_mojibake_utf8_bytes", raw.count(m))
