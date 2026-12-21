# -*- coding: utf-8 -*-
"""R2 探查4：B 臂 r3 lt + envelope 其余节 + 全 run error 事件扫描 + A5-r4 轮内帧时间线。只读。"""
import json, datetime, os

R1 = r"D:\eureka_agent\test_reports\f17_r1"
TAGS = ["A1","A2","A3","A4","A5","B1","B2","B3","B4","B5"]

def load_run(tag):
    return json.load(open(os.path.join(R1, f"run_{tag}.json"), encoding="utf-8"))

def t0_epoch(d):
    return datetime.datetime.fromisoformat(d["finished_at"]).timestamp() - d["wall_total_s"]

print("== B 臂 r3 lt（委派轮长任务）==")
for tag in ["B1","B2","B3","B4","B5"]:
    d = load_run(tag)
    r3 = d["rounds"][2]
    print(tag, "r3 lt:", r3["lt"], "| frames:", r3["present"]["frames_n"], "| wall:", r3["wall_s"])

print()
print("== envelope-metrics 顶层键（B2）+ 非byteMetric 节摘要 ==")
d = load_run("B2")
em = json.load(open(os.path.join(d["packs"]["final"]["exportPath"], "envelope-metrics.json"), encoding="utf-8"))
print("keys:", list(em.keys()))
for k in em:
    if k == "byteMetric":
        continue
    s = json.dumps(em[k], ensure_ascii=False)
    print(f"-- {k} -- {s[:400]}")

print()
print("== 全 10 run final pack：error 类事件扫描 ==")
for tag in TAGS:
    d = load_run(tag)
    evs = [json.loads(l) for l in open(os.path.join(d["packs"]["final"]["exportPath"], "timeline.jsonl"), encoding="utf-8")]
    errs = [e for e in evs if "error" in (e.get("type") or "").lower() or "fail" in (e.get("type") or "").lower()]
    reconnects = [e for e in evs if e.get("type") == "server.connected"]
    print(tag, "error-ish:", len(errs), "| server.connected:", len(reconnects), [e["atMs"] for e in reconnects])

print()
print("== A5-r4 轮内帧节奏（gap 分布 + 大gap位置，ms since fire）==")
d5 = load_run("A5")
r4 = d5["rounds"][3]
seq = r4["present"]["sequence_ts_ms"]
f0 = r4["present"]["fire_mark_ts"]
rel = [t - f0 for t in seq]
gaps = [(rel[i+1]-rel[i], rel[i]) for i in range(len(rel)-1)]
big = sorted(gaps, reverse=True)[:15]
print("frames:", len(rel), "span %.1fs..%.1fs" % (rel[0]/1e3, rel[-1]/1e3))
print("top gaps (gap_ms, at_s):", [(round(g/1e3,1), round(at/1e3,1)) for g, at in big])
# 每分钟帧数
import collections
permin = collections.Counter(int(t//60000) for t in rel)
print("frames per minute:", dict(sorted(permin.items())))
