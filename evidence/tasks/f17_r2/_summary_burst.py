# -*- coding: utf-8 -*-
"""R2 汇总：全轮 burst 对齐分臂统计 + 关键分布（报告数据源）。只读 _jank_out.json。"""
import json, os, statistics, sys
HERE = os.path.dirname(os.path.abspath(__file__))
data = json.load(open(os.path.join(HERE, "_jank_out.json"), encoding="utf-8"))
ba = data["burst_align"]
rows = []
for b in ba:
    g = b.get("gen") or {}
    rows.append({
        "tag": b["tag"], "round": b["round"], "arm": b["tag"][0],
        "gen_fpd": g.get("frames_per_delta"), "gen_fps": g.get("fps"),
        "gen_deltas": g.get("delta_n"), "gen_frames": g.get("frames"),
        "think_fpd": (b.get("think") or {}).get("frames_per_delta"),
        "fps_out": b["fps_out_burst"],
    })
print("%-3s %-2s | %-8s %-8s %-7s %-6s | %-9s %-8s" % ("run","r","gen_fpd","gen_fps","deltas","frames","think_fpd","fps_out"))
for x in rows:
    print("%-3s %-2d | %-8s %-8s %-7s %-6s | %-9s %-8s" % (
        x["tag"], x["round"], x["gen_fpd"], x["gen_fps"], x["gen_deltas"], x["gen_frames"],
        x["think_fpd"], x["fps_out"]))
print()
for arm in ("A","B"):
    g = [x["gen_fpd"] for x in rows if x["arm"]==arm and x["gen_fpd"] is not None]
    t = [x["think_fpd"] for x in rows if x["arm"]==arm and x["think_fpd"] is not None]
    print("臂 %s: n=%d gen_fpd p50=%.2f min=%.2f max=%.2f | think_fpd p50=%.2f" % (
        arm, len(g), statistics.median(g), min(g), max(g), statistics.median(t) if t else -1))
# 低 fpd 轮清单（gen_fpd < 0.5 = 流式粒度塌缩：>2 deltas/paint）
low = [x for x in rows if (x["gen_fpd"] or 1) < 0.5]
print("\ngen_fpd<0.5 的轮（流式粒度塌缩）n=%d：" % len(low), [(x["tag"],x["round"],x["gen_fpd"],x["gen_deltas"],x["gen_frames"]) for x in low])
