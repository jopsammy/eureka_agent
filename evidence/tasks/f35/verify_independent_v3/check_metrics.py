# -*- coding: utf-8 -*-
"""F: compare per-card HTML data-v{1,2,3}-{dur,peak,rms} against respective manifests."""
import json, os, re, sys

MOD = r"D:\eureka_agent\modules\模块15_音景资产"
t = open(os.path.join(MOD, "REVIEW_V3.html"), encoding="utf-8").read()
s = t.index('<section id="sounds"'); e = t.index('<section id="matrix"')
sh = t[s:e]
blocks = [b for b in re.split(r'(?=<article class="card )', sh) if b.lstrip().startswith('<article class="card ')]

m1 = {r["id"]: r for r in json.load(open(os.path.join(MOD,"assets","audio","manifest.json"),encoding="utf-8"))["sounds"]}
m2 = {r["id"]: r for r in json.load(open(os.path.join(MOD,"assets","audio","v2","manifest_v2.json"),encoding="utf-8"))["sounds"]}
m3 = {r["id"]: r for r in json.load(open(os.path.join(MOD,"assets","audio","v3","manifest_v3.json"),encoding="utf-8"))["sounds"]}
man = {"v1": (m1,"manifest.json"), "v2": (m2,"manifest_v2.json"), "v3": (m3,"manifest_v3.json")}

def attr(b, n):
    m = re.search(n + r'="([^"]*)"', b)
    return m.group(1) if m else None

fail = 0
checked = 0
maxdiff = {"v1":0.0,"v2":0.0,"v3":0.0}
print("=== F: HTML metrics vs manifest (all cards, all present versions) ===")
for b in blocks:
    sid = attr(b, "data-sound-id")
    for v in ("v1","v2","v3"):
        hdur = attr(b, "data-%s-dur"%v)
        if hdur is None:
            continue  # version absent on this card (new cards have no v1)
        row = man[v][0].get(sid)
        if row is None:
            print("  MISSING MANIFEST ROW", v, sid); fail += 1; continue
        vals = [("dur", float(hdur), float(row["durationMs"])),
                ("peak", float(attr(b,"data-%s-peak"%v)), float(row["peakDbfs"])),
                ("rms", float(attr(b,"data-%s-rms"%v)), float(row["rmsDbfs"]))]
        for name, hv, mv in vals:
            checked += 1
            d = abs(hv-mv)
            maxdiff[v] = max(maxdiff[v], d)
            if d > 0.011:
                print("  MISMATCH %-6s %-24s %s html=%s manifest=%s diff=%.4f" % (v, sid, name, hv, mv, d))
                fail += 1
print("checked_metric_values=%d" % checked)
print("max_abs_diff: v1=%.4f v2=%.4f v3=%.4f" % (maxdiff["v1"],maxdiff["v2"],maxdiff["v3"]))
print("F_RESULT:", "PASS" if fail==0 else "FAIL(%d)"%fail)
sys.exit(0 if fail==0 else 1)
