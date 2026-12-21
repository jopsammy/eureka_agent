# -*- coding: utf-8 -*-
"""R2 查证：B5 时间线覆盖 / B5 r7 r8 事件序 / A5-r3 trace。只读。"""
import json, datetime, os

R1 = r"D:\eureka_agent\test_reports\f17_r1"

def load_run(tag):
    return json.load(open(os.path.join(R1, f"run_{tag}.json"), encoding="utf-8"))

def t0_epoch(d):
    return datetime.datetime.fromisoformat(d["finished_at"]).timestamp() - d["wall_total_s"]

d = load_run("B5")
t0 = t0_epoch(d)
fires = {r["i"]: (t0 + r["t_submit"]) * 1000 for r in d["rounds"]}
print("B5 fire epochs:", {k: int(v) for k, v in fires.items()})
evs = [json.loads(l) for l in open(os.path.join(d["packs"]["final"]["exportPath"], "timeline.jsonl"), encoding="utf-8")]
typed = [e for e in evs if e.get("type") and isinstance(e.get("atMs"), int)]
typed.sort(key=lambda e: e["atMs"])
print("B5 timeline span: %d .. %d (n=%d)" % (typed[0]["atMs"], typed[-1]["atMs"], len(typed)))
print("first 3:", [(e["atMs"], e["type"]) for e in typed[:3]])
print("last 3:", [(e["atMs"], e["type"]) for e in typed[-3:]])

print()
print("-- B5 r6 尾~r8 窗口事件（fire6 之后全部非 stream/suppressed）--")
f6 = fires[6]
for e in typed:
    if e["atMs"] < f6 or e.get("type") in ("stream", "suppressed", "状态_标注"):
        continue
    off = (e["atMs"] - fires[8]) / 1000
    print("  seq%-4d at=%d (r8+%7.2fs) %-30s %s" % (e.get("seq", -1), e["atMs"], off, e["type"], (e.get("summary") or "")[:52]))

print()
print("-- A5 r3 present/trace_meta --")
d5 = load_run("A5")
r3 = d5["rounds"][2]
print("r3 present keys nonempty?", {k: (len(v) if isinstance(v, list) else v) for k, v in (r3.get("present") or {}).items() if k not in ("sequence_ts_ms", "gap_ms")})
print("r3 trace_meta:", r3.get("trace_meta"))
print("r3 wall:", r3["wall_s"], "t_done:", r3["t_done_s"], "timeout:", r3["timeout"])
print()
print("-- B5 r7 present/trace --")
r7 = d["rounds"][6]
print("r7:", {k: (len(v) if isinstance(v, list) else v) for k, v in (r7.get("present") or {}).items() if k not in ("sequence_ts_ms", "gap_ms")})
print("r7 trace_meta:", {k: v for k, v in (r7.get("trace_meta") or {}).items() if k != "counters_top12"})
print("r7 wall:", r7["wall_s"], "t_done:", r7["t_done_s"])
