# -*- coding: utf-8 -*-
"""W41-C: offline fake S2k3 emit + same-canvas |Δ|.
Read-only: imports fixture_v6_10.s2_k3_checkpoints + fixture_v6_4.coverage_for (bench, unchanged).
Canvas = REAL V9-holdout S2k3 windows (33 win, per-window write-step seqs); faults = same write steps;
fake_cps = s2_k3_checkpoints(real_canvas, k=3) [every 3rd tool event]; real_cps = actual counted∧verified;
coverage_for(., faults, 1) both => same-canvas |Δ| vs CB-1.
Also: fixture_v6_11 emergent S2@k3 d1 (gen canvas) for reference.
"""
import sys, os, json, glob
from collections import defaultdict
sys.path.insert(0, r"D:\eureka_agent\modules\模块14_崔判官系统\bench")
from f38b import fixture_v6_10 as F610
from f38b import fixture_v6_4 as F64
from f38b import fixture_v6_11 as F611
from f38b import fixture_v6_9 as F69
from f38b import fixture_v6_6 as F66

B = r"D:\eureka_agent\test_reports\f38"
OUT = os.path.dirname(os.path.abspath(__file__))
CB1 = 0.10
reb = json.load(open(os.path.join(B, "f38b_w41_arms_20261126T154422Z", "s2k3_rebuild_v9.json"), encoding="utf-8"))
cases = set(reb["corpus_cases"])
casepath = {}
for c in cases:
    hits = [h for h in glob.glob(os.path.join(B, "**", c, "step_trace.jsonl"), recursive=True) if "/adapter/" not in h.replace(os.sep, "/")]
    if hits:
        casepath[c] = hits[0]
recs = defaultdict(list)
for c in casepath.values():
    for l in open(c, encoding="utf-8-sig"):
        if l.strip():
            r = json.loads(l); recs[(r["session_id"], int(r["window_index"]))].append(r)
hold = [w for w in reb["windows"] if w["split"] == "holdout"]

# build REAL canvas (window seqs = write-step tool_event seqs) + real checkpoints
real_canvas = []
real_cps = []
faults = []
for w in hold:
    wr = recs.get((w["sid"], w["wi"]), [])
    write_seqs = sorted({int(r["step.seq"]) for r in wr if r.get("decision_event") == "tool_event"})
    real_canvas.append({"sid": w["sid"], "wi": w["wi"], "seqs": write_seqs, "n_writes": len(write_seqs)})
    for s in write_seqs:
        faults.append((w["sid"], w["wi"], s))
    for r in wr:
        if r.get("counted") and r.get("verified"):
            real_cps.append({"sid": w["sid"], "wi": w["wi"], "seq": int(r["step.seq"])})

# fake S2k3 emit on SAME real canvas (every 3rd tool event)
fake_cps = F610.s2_k3_checkpoints(real_canvas, k=F610.S2K3_K)

real_cov1 = F64.coverage_for(real_cps, faults, 1)
fake_cov1 = F64.coverage_for(fake_cps, faults, 1)
abs_delta = round(abs(real_cov1 - fake_cov1), 6) if (real_cov1 is not None and fake_cov1 is not None) else None
s2k3_verdict = "PASS" if (abs_delta is not None and abs_delta <= CB1) else ("FAIL" if abs_delta is not None else "UNDECIDABLE")

# reference: fixture v6.11 emergent S2@k3 on its gen canvas (offline)
root = F69._project_root()
pool = F66.build_pool(root)
cur, calib, holdv8 = F69.split_v8(pool)
canvas_gen, turns, params, s2_dist = F611.build_canvas_v611(calib)
faults_gen = F69.faults_per_step(canvas_gen)
s2k3_gen = F610.s2_k3_checkpoints(canvas_gen, k=F610.S2K3_K)
gen_cov = {str(d): F64.coverage_for(s2k3_gen, faults_gen, d) for d in F611.D_GRID}

res = {
    "canvas": "REAL V9-holdout S2k3 windows (same-canvas |Δ|)",
    "holdout_windows": len(hold), "faults_total": len(faults),
    "real_cps": len(real_cps), "fake_cps_s2k3_every3": len(fake_cps),
    "real_cov_d1": round(real_cov1, 6) if real_cov1 is not None else None,
    "fake_cov_d1_same_canvas": round(fake_cov1, 6) if fake_cov1 is not None else None,
    "abs_delta_d1_same_canvas": abs_delta, "CB1_band": CB1, "s2k3_verdict": s2k3_verdict,
    "fixture_v611_emergent_gen_canvas_d1": round(gen_cov["1"], 6) if gen_cov.get("1") is not None else None,
    "emit_rule": "F610.s2_k3_checkpoints(canvas,k=3): per-window every 3rd tool event (deterministic); fault=per-write-step; coverage_for d=1 (window-distance) [fixture_v6_4:179-198]",
}
json.dump(res, open(os.path.join(OUT, "fake_s2k3_emit.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("S2k3 same-canvas: real_d1=%.4f fake_d1=%.4f |Δ|=%.4f -> %s (n_faults=%d)" % (
    real_cov1, fake_cov1, abs_delta, s2k3_verdict, len(faults)))
print("fixture v6.11 emergent S2@k3 (gen canvas) d1 =", res["fixture_v611_emergent_gen_canvas_d1"])
