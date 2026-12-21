# -*- coding: utf-8 -*-
"""R2 探查：时钟桥验证（A1 全 8 轮）+ B2 委派轮事件形态。
只读，不写任何产品文件。产物仅打印。"""
import json, datetime, os, glob, sys

R1 = r"D:\eureka_agent\test_reports\f17_r1"

def load_run(tag):
    return json.load(open(os.path.join(R1, f"run_{tag}.json"), encoding="utf-8"))

def final_pack_path(tag):
    d = load_run(tag)
    return d["packs"]["final"]["exportPath"]

def load_timeline(tag):
    p = os.path.join(final_pack_path(tag), "timeline.jsonl")
    return [json.loads(l) for l in open(p, encoding="utf-8")]

def t0_epoch(d):
    fa = datetime.datetime.fromisoformat(d["finished_at"])
    return fa.timestamp() - d["wall_total_s"]

print("=" * 70)
print("PART 1: A1 时钟桥验证")
d = load_run("A1")
t0 = t0_epoch(d)
print("finished_at:", d["finished_at"], "wall_total_s:", d["wall_total_s"])
print("t_reload:", d["t_reload"])
print("t0_epoch =", t0, "->", datetime.datetime.fromtimestamp(t0).isoformat())
evs = load_timeline("A1")
ts = [e["atMs"] for e in evs if e.get("type") == "session.next.text.started"]
firsts = ts[0::2]
print("kernel first-text.started count:", len(firsts), " rounds:", len(d["rounds"]))
for r, k in zip(d["rounds"], firsts):
    fire_ep = (t0 + r["t_submit"]) * 1000
    print("  r%d: fire_epoch=%.0f kernel_ts=%d delta(kernel-fire)=%.0fms fire->mut=%.0fms" % (
        r["i"], fire_ep, k, k - fire_ep, r["present"]["t_fire_to_mut_ms"]))

print()
print("=" * 70)
print("PART 2: B2 final pack 事件类型全景（找 subagent/delegation 帧族）")
evs_b = load_timeline("B2")
types = {}
for e in evs_b:
    t = e.get("type", "(none)")
    types[t] = types.get(t, 0) + 1
print(json.dumps(types, ensure_ascii=False, indent=0))
print()
print("-- 非 stream/suppressed/状态_标注 事件序列 --")
for e in evs_b:
    if e.get("type") in ("stream", "suppressed", "状态_标注", None):
        continue
    print(" ", e.get("seq"), e.get("atMs"), e.get("type"), (e.get("summary") or "")[:70])
