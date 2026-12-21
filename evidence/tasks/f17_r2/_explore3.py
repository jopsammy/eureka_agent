# -*- coding: utf-8 -*-
"""R2 探查3：A5-r4 全字段 + envelope-metrics + B2-r3 帧密度粗看。只读。"""
import json, datetime, os

R1 = r"D:\eureka_agent\test_reports\f17_r1"

def load_run(tag):
    return json.load(open(os.path.join(R1, f"run_{tag}.json"), encoding="utf-8"))

d5 = load_run("A5")
r4 = d5["rounds"][3]
print("== A5 r4 全字段 ==")
print(json.dumps({k: v for k, v in r4.items() if k not in ("present",)}, ensure_ascii=False, indent=1)[:1500])
print("present keys:", {k: (v if not isinstance(v, list) else f"list[{len(v)}]") for k, v in r4["present"].items()})

print()
print("== envelope-metrics（A5 final / B2 final）==")
for tag in ("A5", "B2"):
    d = load_run(tag)
    em = json.load(open(os.path.join(d["packs"]["final"]["exportPath"], "envelope-metrics.json"), encoding="utf-8"))
    print(f"-- {tag} --")
    print(json.dumps(em, ensure_ascii=False, indent=1)[:900])

print()
print("== B2-r3 帧密度（250ms 桶，前 40 桶 + 峰值区）==")
d = load_run("B2")
r3 = d["rounds"][2]
seq = r3["present"]["sequence_ts_ms"]
f0 = r3["present"]["fire_mark_ts"]
rel = [t - f0 for t in seq]
print("frames:", len(rel), "span %.1fs..%.1fs since fire" % (rel[0]/1e3, rel[-1]/1e3))
bins = {}
for t in rel:
    b = int(t // 250)
    bins[b] = bins.get(b, 0) + 1
ks = sorted(bins)
line = []
for b in range(ks[0], min(ks[-1], ks[0]+60)+1):
    line.append("%d:%d" % (b, bins.get(b, 0)))
print(" ".join(line))
peak = max(bins.values())
print("peak bin frames:", peak, "total span bins:", len(ks))
