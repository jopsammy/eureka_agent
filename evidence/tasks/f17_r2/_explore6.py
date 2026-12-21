# -*- coding: utf-8 -*-
"""R2 查证：极端轮（gen frames_per_delta 最低/最高）原始帧 vs 突发窗对齐手验。只读。"""
import json, datetime, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from f17_r2_pair import load_run, t0_epoch, load_final_timeline, pair_run
from f17_r2_jank import parse_bursts

# 找极端轮
data = json.load(open(os.path.join(HERE, "_jank_out.json"), encoding="utf-8"))
bas = [b for b in data["burst_align"] if b["gen"]]
bas.sort(key=lambda b: b["gen"]["frames_per_delta"])
lo = bas[:3]; hi = bas[-3:]
print("最低 gen fpd:", [(b["tag"], b["round"], b["gen"]["frames_per_delta"]) for b in lo])
print("最高 gen fpd:", [(b["tag"], b["round"], b["gen"]["frames_per_delta"]) for b in hi])

def detail(tag, rnd):
    d = load_run(tag)
    evs = load_final_timeline(d)
    pr = pair_run(tag, evs_override=evs, run_override=d)
    rec = [x for x in pr["rounds"] if x["round"] == rnd][0]
    r = [x for x in d["rounds"] if x["i"] == rnd][0]
    fire = rec["fire_epoch_ms"]
    pres = r["present"]; fmark = pres["fire_mark_ts"]
    rel = [t - fmark for t in pres["sequence_ts_ms"]]
    p1_lo = rec["k_first_text"] - fire; p1_hi = rec["k_turn_end"] - fire
    bursts = parse_bursts(evs, fire + p1_lo, fire + p1_hi, fire)
    print("\n== %s r%d == bridge_ms=%.0f P1=[%.2fs, %.2fs]" % (tag, rnd, rec["bridge_ms"], p1_lo/1e3, p1_hi/1e3))
    for bs, be, n, kind in bursts:
        fr = [t for t in rel if bs <= t < be]
        print("  burst %-2s deltas=%-4d win=[%.2fs,%.2fs] frames=%d (%.1f fps, fpd=%.2f)" % (
            kind, n, bs/1e3, be/1e3, len(fr), len(fr)/max((be-bs)/1000,.001), len(fr)/max(n,1)))
    # P1 内突发间隙的帧
    out_fr = [t for t in rel if p1_lo <= t < p1_hi and not any(bs <= t < be for bs, be, _, _ in bursts)]
    print("  P1 突发窗外: frames=%d, span=%.1fs" % (len(out_fr), (p1_hi-p1_lo)/1e3 - sum(be-bs for bs,be,_,_ in bursts)/1e3))

for b in lo[:2] + hi[-2:]:
    detail(b["tag"], b["round"])
