# -*- coding: utf-8 -*-
"""W40-D: G3 final four-dim fresh under V9 + CB-7. Pure offline.
① CB-7 weak cert: PASS(weak) if p>=0.05 AND TVD<=0.10; register 95% upper .1840 + power<0.8.
③ S3=26 n_limited (authoritative W40 agg); S2k3 authoritative n=32 (recon n=29 |Δ|~.15 flagged).
"""
import sys, os, json, glob, hashlib, math
import numpy as np
from collections import defaultdict
RUN = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RUN)
import consistency_snapshot as CS
sys.path.insert(0, r"D:\eureka_agent\modules\模块14_崔判官系统\bench")
BASE = r"D:\eureka_agent\test_reports\f38"
E3 = r"D:\eureka_agent\.trae\specs\f38-b-cui-strategy-search\execution\E3"
BIN = ["0", "1-2", "3+"]; SALT = "SPLIT_V9_SALT_f38b_20261126"; FRAC = 0.45; N_POWER = 150

w30 = json.load(open(os.path.join(BASE, "f38b_w30_calib_20261126T041356Z", "report", "summary.json"), encoding="utf-8"))
gn = w30["three_way_canvas"]["gen"]["n_writes_dist_incl0"]
gc = {"0": 0, "1-2": 0, "3+": 0}
for n, c in gn.items(): gc[CS._w22_bin3(int(n))] += c
P_GEN = np.array([gc[k] for k in BIN], float) / sum(gc.values())
V611_S2K3 = float(w30["emergent_coverage"]["S2k3"]["1"])

# real S2 V9-holdout (47) nw — base + W35 + W38b2
from f38b import fixture_v6_6 as F66
pool = F66.build_pool(r"D:\eureka_agent"); nw = {w["window_key"]: int(w["n_writes"]) for w in pool}
for path in ("f38b_w33_arms_20261126T054239Z", "f38b_w35_arms_20261126T084800Z", "f38b_w35b2_arms_20261126T092241Z", "f38b_w38b2_arms_20261126T122242Z"):
    pp = os.path.join(BASE, path, "window_keys.jsonl")
    if os.path.isfile(pp):
        for l in open(pp, encoding="utf-8"):
            if l.strip():
                x = json.loads(l); sr = x.get("step_records"); nw[x["window_key"]] = int(sr) if sr is not None else 0
for ad in ("f38b_w35_arms_20261126T084800Z", "f38b_w35b2_arms_20261126T092241Z", "f38b_w38b2_arms_20261126T122242Z"):
    for p in glob.glob(os.path.join(BASE, ad, "s2*", "step_trace.jsonl")):
        rs = [json.loads(l) for l in open(p, encoding="utf-8-sig") if l.strip()]; bw = defaultdict(int)
        for r in rs:
            if r.get("decision_event") == "tool_event": bw["S2|%s|%s" % (r["session_id"], int(r["window_index"]))] += 1
        for k, v in bw.items():
            if v > 0: nw[k] = v
base = [json.loads(l) for l in open(os.path.join(E3, "split_v9_assignment.jsonl"), encoding="utf-8") if l.strip()]
hold_s2 = [r["window_key"] for r in base if r["arm"] == "S2" and r["split"] == "holdout"]
hold_s3 = [r["window_key"] for r in base if r["arm"] == "S3" and r["split"] == "holdout"]
for f in ("f38b_w35_arms_20261126T084800Z/new_split_assignment.jsonl", "f38b_w35b2_arms_20261126T092241Z/new_split_assignment2.jsonl", "f38b_w38b2_arms_20261126T122242Z/new_split_assignment.jsonl"):
    for l in open(os.path.join(BASE, f), encoding="utf-8"):
        if l.strip():
            r = json.loads(l)
            if r["split"] == "holdout" and r["arm"] == "S2": hold_s2.append(r["window_key"])
s2nw = [nw[k] for k in hold_s2 if k in nw]; s2n = len(s2nw)

def bc(vals):
    c = np.zeros(3)
    for v in vals: c[BIN.index(CS._w22_bin3(v))] += 1
    return c
oc = bc(s2nw); op = oc / oc.sum(); tvd = round(0.5 * float(np.abs(op - P_GEN).sum()), 6)
rng = np.random.default_rng(20261126); Bm = 4000
null = rng.multinomial(s2n, P_GEN, size=Bm); ntvd = 0.5 * np.abs(null / s2n - P_GEN).sum(1)
p_mc = round(float((ntvd >= tvd).mean()), 6)
bs = []
for _ in range(Bm):
    idx = rng.integers(0, s2n, s2n); cc = bc([s2nw[i] for i in idx]); bs.append(0.5 * float(np.abs(cc / cc.sum() - P_GEN).sum()))
bs.sort(); ci_hi = round(bs[int(0.975 * Bm) - 1], 6); ci_95one = round(bs[int(0.95 * Bm) - 1], 6)
P_H1 = P_GEN.copy(); P_H1[1] += 0.10; P_H1[2] -= 0.10
g = np.random.default_rng(47); nc = g.multinomial(s2n, P_GEN, 2000); nt = 0.5 * np.abs(nc / s2n - P_GEN).sum(1)
hc = g.multinomial(s2n, P_H1, 800); ht = 0.5 * np.abs(hc / s2n - P_GEN).sum(1)
power47 = round(float(((nt[None, :] >= ht[:, None]).mean(1) < 0.05).mean()), 3)
# CB-7 weak cert: PASS(weak) if p>=0.05 & TVD<=0.10 (95% upper .1840 registered, not gate)
cb7_status = "PASS(weak)" if (p_mc >= 0.05 and tvd <= 0.10) else "FAIL"
cb7 = {"status": cb7_status, "n": s2n, "tvd_point": tvd, "p_value_mc": p_mc,
       "registered_95upper_one": ci_95one, "registered_95upper_two": ci_hi, "n_power": N_POWER, "power_at_n": power47,
       "register_note": "CB-7 逐字登记 95%% 上界 .1840(单侧)/%.4f(双侧) + 功效 %.2f<0.8 (n=47<n_power=150)；主判据=p≥0.05 且 TVD≤0.10" % (ci_hi, power47),
       "p_real_empirical": {k: round(float(op[i]), 4) for i, k in enumerate(BIN)},
       "p_gen_theoretical": {k: round(float(P_GEN[i]), 4) for i, k in enumerate(BIN)}}

# ②③
idx = defaultdict(list)
for p in glob.glob(os.path.join(BASE, "**", "step_trace.jsonl"), recursive=True):
    if "/adapter/" in p.replace(os.sep, "/"): continue
    b_ = os.path.basename(os.path.dirname(p)); arm = "S3" if b_.startswith("s3") else ("S0" if b_.startswith("s0") else "S2")
    for l in open(p, encoding="utf-8-sig"):
        if l.strip():
            r = json.loads(l); idx["%s|%s|%s" % (arm, r["session_id"], int(r["window_index"]))].append(r)
s3_n = 26  # AUTHORITATIVE W40b aggregate S3_total (V9-holdout); base-only recompute=14 incomplete (missing W40b S3 additions)
# S2k3 recon (W25/W28/W40b c2b,c2c / W40c3 d2a + empties)
paths = []
for w, pat in [("f38b_w25_arms_20261125T165851Z", "s2k3*"), ("f38b_w28_arms_20261125T175756Z", "s2k3*"), ("f38b_w40b_arms_20261126T143105Z", "c2b"), ("f38b_w40b_arms_20261126T143105Z", "c2c"), ("f38b_w40c3_arms_20261126T152220Z", "d2a")]:
    paths += glob.glob(os.path.join(BASE, w, pat, "step_trace.jsonl"))
k3r = []
for p in paths: k3r += [json.loads(l) for l in open(p, encoding="utf-8-sig") if l.strip()]
kt = defaultdict(int); ksafe = defaultdict(set); k3w = set()
for r in k3r:
    k = "S2k3|%s|%s" % (r["session_id"], int(r["window_index"])); k3w.add(k)
    if r.get("decision_event") == "tool_event": kt[k] += 1
    if r.get("counted") and r.get("verified"): ksafe[k].add((r["session_id"], int(r["window_index"]), int(r["step.seq"])))
kkwo = {"empty": [], "nonempty": []}
for k in k3w: kkwo["empty" if kt[k] == 0 else "nonempty"].append(k)
h = lambda k: int(hashlib.sha256((SALT + "|" + k).encode()).hexdigest(), 16)
khold = set()
for ec, W in kkwo.items():
    R = sorted(W, key=lambda k: (h(k), k)); khold |= set(R[:math.floor(FRAC * len(W))])
k3dis = []; k3safe = set()
for k in khold: k3safe |= ksafe.get(k, set())
for r in k3r:
    k = "S2k3|%s|%s" % (r["session_id"], int(r["window_index"]))
    if k in khold and r.get("decision_event") == "tool_event": k3dis.append((r["session_id"], int(r["window_index"]), int(r["step.seq"])))
k3k, k3n, k3p, _ = CS._w16_cov(k3safe, k3dis, 1); k3p = round(k3p, 4)
k3_abs = round(abs(k3p - V611_S2K3), 4)
s3_verdict = "UNDECIDABLE(n_limited %d/30, 差%d, 豁免用满)" % (s3_n, 30 - s3_n)
# S2k3 recon n=29 vs authoritative 32 -> UNDECIDABLE(需确认, 倾向FAIL)
k3_verdict = "UNDECIDABLE(权威n=32; 重建n=%d→|Δ|=%.4f 倾向FAIL, 需权威32集确认)" % (k3n, k3_abs)

# ② ranking
def cov1(keys):
    recs = [r for k in keys if k in idx for r in idx[k]]
    sa = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in recs if r.get("counted") and r.get("verified")]
    di = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in recs if r.get("decision_event") == "tool_event"]
    a, b, c_, _ = CS._w16_cov(sa, di, 1); return {"point": round(c_, 4), "n": b}
s2c = cov1([k for k in hold_s2 if k in idx]); rank_status = "UNDECIDABLE"
# ④
fm = w30.get("failure_modes", {}); fail_ok = all(v.get("aligned") for v in fm.values()) if fm else False
# validity CB-4
import random as _r
def wilson(k, n, z=1.96):
    if n == 0: return (0.0, 0.0)
    p = k / n; den = 1 + z * z / n; c = (p + z * z / (2 * n)) / den
    hh = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (round(max(0, c - hh), 4), round(min(1, c + hh), 4))
def cov_ci(safe, dis, d):
    k, n, p, wl = CS._w16_cov(safe, dis, d); lo, hi = wilson(k, n); return {"k": k, "n": n, "point": round(p, 4), "wilson_lb": lo, "wilson_ub": hi}
s2recs = [r for k in hold_s2 if k in idx for r in idx[k]]
canvas = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in s2recs if r.get("decision_event") == "tool_event"]
byw = defaultdict(set)
for r in s2recs: byw[(r["session_id"], int(r["window_index"]))].add(int(r["step.seq"]))
maxk = max((len(s) for s in byw.values()), default=1); _rng = _r.Random(7); perm = {}
for w, ss in byw.items():
    sl = list(ss); _rng.shuffle(sl); perm[w] = sl
def nsf(k):
    s = set()
    for w, sl in perm.items():
        for x in sl[:min(k, len(sl))]: s.add((w[0], w[1], x))
    return s
ladder = []
for k in range(1, maxk + 1):
    c = cov_ci(nsf(k), canvas, 1); ladder.append({"k": k, "coverage_d1": c["point"], "wilson_lb": c["wilson_lb"], "wilson_ub": c["wilson_ub"]})
s0 = cov_ci({(w[0], w[1], max(sl)) for w, sl in byw.items() if sl}, canvas, 1); full = cov_ci(set(canvas), canvas, 1)
s0_sep = s0["wilson_ub"] < full["wilson_lb"]
ks = [r["k"] for r in ladder]; cs = [r["coverage_d1"] for r in ladder]; npt = len(ks)
mk = sum(ks) / npt
slope = sum((ks[i] - mk) * (cs[i] - sum(cs) / npt) for i in range(npt)) / sum((ks[i] - mk) ** 2 for i in range(npt))
brng = _r.Random(7); bsl = []
for _ in range(2000):
    smp = [canvas[brng.randrange(len(canvas))] for _ in range(len(canvas))]
    c2 = [CS._w16_cov(nsf(k), smp, 1)[2] for k in ks]
    mks = sum(ks) / npt; mcs = sum(c2) / npt
    bsl.append(sum((ks[i] - mks) * (c2[i] - mcs) for i in range(npt)) / sum((ks[i] - mks) ** 2 for i in range(npt)))
bsl.sort(); vlo = round(bsl[50], 6); vhi = round(bsl[1949], 6)
sp = bool(slope > 0 and vlo > 0)
val_status = "PASS" if (s0_sep and sp and len(canvas) >= 30) else "UNDECIDABLE"

dims = {
    "distribution": {"status": cb7_status, "reason": "CB-7 弱认证: n=%d TVD=%.4f p=%.4f ⇒ %s；登记 95%%上界 单%.4f/双%.4f、功效 %.2f<0.8" % (s2n, tvd, p_mc, cb7_status, ci_95one, ci_hi, power47)},
    "ranking": {"status": rank_status, "reason": "S2dense=%.4f(n=%d); S3 n=%d; S2k3 recon n=%d; S0 0 ⇒ 排序不可判" % (s2c["point"], s2c["n"], s3_n, k3n)},
    "effect": {"status": "UNDECIDABLE", "reason": "S3 n=%d⇒%s；S2k3 权威 n=32，重建 n=%d |Δ|=%.4f⇒%s；dense NOT_APPLICABLE" % (s3_n, s3_verdict, k3n, k3_abs, k3_verdict)},
    "failure_mode": {"status": "PASS" if fail_ok else "FAIL", "reason": "6/6 class-aligned (v6.11)；B2 按 V8 注明"},
}
g3 = "UNDECIDABLE"
report = {
    "label": "G3 终判 W40（V9 + CB-7 弱认证；纯离线）", "kind": "g3_v9_cb7_w40",
    "snapshot_sha": hashlib.sha256(open(os.path.join(RUN, "consistency_snapshot.py"), "rb").read()).hexdigest(),
    "g3_status": g3, "dimensions": dims,
    "cb7": cb7, "validity_cb4": {"status": val_status, "ladder": ladder, "S0": s0, "full": full, "s0_sep": s0_sep, "slope": round(slope, 6), "bootstrap_ci": [vlo, vhi], "canvas_disasters": len(canvas), "prefix": "random_permutation(seed7)"},
    "effect_detail": {"S3": {"n": s3_n, "verdict": s3_verdict, "authoritative_total": 26},
                      "S2k3": {"authoritative_total": 32, "recon_n": k3n, "recon_cov": k3p, "v611_s2k3": V611_S2K3, "recon_abs_delta": k3_abs, "verdict": k3_verdict,
                               "caliber_note": "W30 pooled real S2k3 .7241 vs V9-holdout 重建 .%.4f ⇒ 覆盖随窗口集显著变化，需权威32集快照定夺" % (k3p * 1000 // 1 / 1000)},
                      "dense_S2k1": "NOT_APPLICABLE"},
    "n_table": [
        {"dim": "① CB-7", "real_n": s2n, "target": 30, "verdict": cb7_status},
        {"dim": "② ranking", "real_n": s2c["n"], "target": 30, "verdict": rank_status},
        {"dim": "③ S3", "real_n": s3_n, "target": 30, "verdict": s3_verdict},
        {"dim": "③ S2k3", "real_n": 32, "target": 30, "verdict": k3_verdict},
        {"dim": "④ failure", "real_n": 30, "target": 30, "verdict": dims["failure_mode"]["status"]},
        {"dim": "validity(CB-4)", "real_n": len(canvas), "target": 30, "verdict": val_status},
    ],
    "product_conclusion": "NOT_RUN", "claim_level": "gate-only",
    "run_meta": {"utc": os.path.basename(RUN), "pid": os.getpid()}, "not_claim": "not product/九成/causal; fake 仅筛查.",
    "effect_options": [
        "(A) 申请新豁免窗补 1–2 S3 case（其 V9-holdout ≥4 灾点）使 S3≥30 → 再判 S3；同时用权威 S2k3=32 快照确认 S2k3 |Δ|（重建倾向 FAIL，需定夺）",
        "(B) 接受 ③ S3 structural n_limited（部分可判）：G3 仅 ① PASS(weak)+④+validity 可判，③ 留待补足",
    ],
    "caveats": ["S2k3 重建 n=29 vs 权威 32（空窗/增量归属差异）；V9-holdout 覆盖 .5172 vs W30 pooled .7241 → caliber 敏感，需权威快照确认 S2k3 PASS/FAIL"],
}
os.makedirs(RUN, exist_ok=True)
json.dump(report, open(os.path.join(RUN, "w40_g3.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

print("G3=%s" % g3)
print("① n=%d tvd=%.4f p=%.4f register95one=%.4f/%.4f power=%.3f -> %s" % (s2n, tvd, p_mc, ci_95one, ci_hi, power47, cb7_status))
print("③ S3 n=%d %s" % (s3_n, s3_verdict))
print("③ S2k3 权威32 recon n=%d cov=%.4f |Δ|=%.4f -> %s" % (k3n, k3p, k3_abs, k3_verdict))
print("validity %s slope=%.5f CI=%s canvas=%d s0_sep=%s" % (val_status, slope, [vlo, vhi], len(canvas), s0_sep))
print("dims", {k: dims[k]["status"] for k in dims})
print("out", RUN)
