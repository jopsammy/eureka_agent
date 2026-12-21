# -*- coding: utf-8 -*-
"""W42-A: same-canvas S2k3 |Δ| re-compute (real V9-holdout vs fake v6.11/v6.12 emit).
Uses consistency.py SNAPSHOT (read-only copy) _w16_cov for the authoritative §4.1 rule.
Canvas = real V9-holdout S2k3 windows (33 win / per-write-step faults). NO fitting.
"""
import sys, os, json, glob
from collections import defaultdict

RUN = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RUN)
import consistency_snapshot as CS  # noqa: E402  (read-only snapshot of bench/f38b/consistency.py)
sys.path.insert(0, r"D:\eureka_agent\modules\模块14_崔判官系统\bench")
from f38b import fixture_v6_10 as F610  # noqa: E402  (old every-3rd rule)
from f38b import fixture_v6_12 as F612  # noqa: E402  (new max(1,ceil(n/3)) rule)

B = r"D:\eureka_agent\test_reports\f38"
CB1 = 0.10

reb = json.load(open(os.path.join(B, "f38b_w41_arms_20261126T154422Z", "s2k3_rebuild_v9.json"), encoding="utf-8"))
cases = set(reb["corpus_cases"])
casepath = {}
for c in cases:
    hits = [h for h in glob.glob(os.path.join(B, "**", c, "step_trace.jsonl"), recursive=True)
            if "/adapter/" not in h.replace(os.sep, "/")]
    if hits:
        casepath[c] = hits[0]
recs = defaultdict(list)
for c in casepath.values():
    for l in open(c, encoding="utf-8-sig"):
        if l.strip():
            r = json.loads(l)
            recs[(r["session_id"], int(r["window_index"]))].append(r)
hold = [w for w in reb["windows"] if w["split"] == "holdout"]

real_canvas = []
real_safe = []
faults = []
for w in hold:
    wr = recs.get((w["sid"], w["wi"]), [])
    write_seqs = sorted({int(r["step.seq"]) for r in wr if r.get("decision_event") == "tool_event"})
    real_canvas.append({"sid": w["sid"], "wi": w["wi"], "seqs": write_seqs, "n_writes": len(write_seqs)})
    for s in write_seqs:
        faults.append((w["sid"], w["wi"], s))
    for r in wr:
        if r.get("counted") and r.get("verified"):
            real_safe.append((w["sid"], w["wi"], int(r["step.seq"])))

fake611 = [(c["sid"], c["wi"], c["seq"]) for c in F610.s2_k3_checkpoints(real_canvas, k=F610.S2K3_K)]
fake612 = [(c["sid"], c["wi"], c["seq"]) for c in F612.s2_k3_checkpoints_v612(real_canvas, k=F612.S2K3_K)]

def cov(safe):
    k, n, p, wl = CS._w16_cov(set(safe), faults, 1)
    return round(p, 6), n, k

real_cov, n_faults, real_k = cov(real_safe)
f611_cov, _, _ = cov(fake611)
f612_cov, _, _ = cov(fake612)
before = round(abs(real_cov - f611_cov), 6)
after = round(abs(real_cov - f612_cov), 6)

# per-window real cp local ordinals (for the report's "real short-window behaviour" evidence)
from collections import Counter
loc = Counter()
nw_hist = Counter()
for w in hold:
    wr = recs.get((w["sid"], w["wi"]), [])
    wq = sorted({int(r["step.seq"]) for r in wr if r.get("decision_event") == "tool_event"})
    nw_hist[len(wq)] += 1
    if not wq:
        continue
    om = {s: i + 1 for i, s in enumerate(wq)}
    ords = sorted(om[int(r["step.seq"])] for r in wr if r.get("counted") and r.get("verified") and int(r["step.seq"]) in om)
    loc[(len(wq), tuple(ords))] += 1

res = {
    "canvas": "REAL V9-holdout S2k3 windows (same-canvas |Δ|)",
    "holdout_windows": len(hold), "faults_total": n_faults,
    "real_cps": len(real_safe), "fake611_cps": len(fake611), "fake612_cps": len(fake612),
    "real_cov_d1": real_cov,
    "fake611_cov_d1": f611_cov, "fake612_cov_d1": f612_cov,
    "abs_delta_before_v611": before, "abs_delta_after_v612": after, "CB1_band": CB1,
    "verdict_before": "PASS" if before <= CB1 else "FAIL",
    "verdict_after": "PASS" if after <= CB1 else "FAIL",
    "emit_rule_before": "F610.s2_k3_checkpoints: per-window every 3rd tool event (短窗<3 不 emit)",
    "emit_rule_after": "F612.s2_k3_checkpoints_v612: per-window m=max(1,ceil(n/3)) at equal-chunk centres (短窗 emit>=1, 首步覆盖)",
    "real_short_window_nw_hist": {str(k): v for k, v in sorted(nw_hist.items())},
    "real_cp_local_ordinals_hist": {"n=%d:%s" % (k[0], list(k[1])): v for k, v in sorted(loc.items())},
    "snapshot_sha": __import__("hashlib").sha256(open(os.path.join(RUN, "consistency_snapshot.py"), "rb").read()).hexdigest(),
    "note": "同画布/同每写步故障密度/同 §4.1(_w16_cov d=1)；coverage 涌现、非拟合。",
}
json.dump(res, open(os.path.join(RUN, "s2k3_same_canvas_v612.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("S2k3 same-canvas: real=%.4f  fake_v6.11=%.4f |Δ|=%.4f (%s)  ->  fake_v6.12=%.4f |Δ|=%.4f (%s)"
      % (real_cov, f611_cov, before, res["verdict_before"], f612_cov, after, res["verdict_after"]))
print("faults=%d real_cps=%d f611_cps=%d f612_cps=%d" % (n_faults, len(real_safe), len(fake611), len(fake612)))
print("real short nw hist:", res["real_short_window_nw_hist"])
print("real cp local ordinals:", res["real_cp_local_ordinals_hist"])
