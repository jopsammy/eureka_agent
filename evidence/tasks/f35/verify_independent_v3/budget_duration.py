# -*- coding: utf-8 -*-
"""G: V3 22 WAV total bytes + per-item duration vs V1 spec bands (report only)."""
import json, os

MOD = r"D:\eureka_agent\modules\模块15_音景资产"
AUD = os.path.join(MOD, "assets", "audio")
m3 = json.load(open(os.path.join(AUD, "v3", "manifest_v3.json"), encoding="utf-8"))
rows = m3["sounds"]

def wav_bytes(sub):
    d = os.path.join(AUD, sub) if sub else AUD
    tot = 0
    files = [f for f in os.listdir(d) if f.startswith("f35_") and f.endswith(".wav")]
    for f in files:
        tot += os.path.getsize(os.path.join(d, f))
    return tot, len(files)

b1, n1 = wav_bytes("")
b2, n2 = wav_bytes("v2")
b3, n3 = wav_bytes("v3")
print("=== G: WAV byte budgets ===")
print("V1: %d files, %d bytes" % (n1, b1))
print("V2: %d files, %d bytes" % (n2, b2))
print("V3: %d files, %d bytes  <-- (22 expected)" % (n3, b3))
print("V3 vs V1 delta: %+d bytes ; V3 vs V2 delta: %+d bytes" % (b3-b1, b3-b2))

# duration bands (V1 spec, from task): operation<=180 (excl madoka engage/disengage), 启闭<=320, notification<=600, error<=500
print("\n=== G: per-item duration vs V1 spec bands (REPORT ONLY) ===")
overruns = []
for r in rows:
    sid = r["id"]; dur = r["durationMs"]; cls = r["class"]
    if sid in ("madoka_engage", "madoka_disengage"):
        band, bname = 320, "启闭<=320"
    elif cls == "operation":
        band, bname = 180, "操作<=180"
    elif cls == "notification":
        band, bname = 600, "提示<=600"
    elif cls == "error":
        band, bname = 500, "错误<=500"
    else:
        band, bname = None, "?"
    flag = ""
    if band is not None and dur > band + 1e-9:
        flag = "  <== OVER (%s)" % bname
        overruns.append((sid, cls, dur, bname))
    print("  %-24s class=%-12s dur=%7.2fms  band=%-10s%s" % (sid, cls, dur, bname, flag))
print("\noverruns=%d" % len(overruns))
for o in overruns:
    print("  OVER:", o)
