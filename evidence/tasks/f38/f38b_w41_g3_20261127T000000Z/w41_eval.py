# -*- coding: utf-8 -*-
"""W41-C: G3 final four-dim under V9+CB-7; offline fake S2k3 same-canvas |Δ| (from fake_s2k3_emit.json).
"""
import sys, os, json, glob, hashlib, math
import numpy as np
from collections import defaultdict
RUN = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RUN)
import consistency_snapshot as CS
sys.path.insert(0, r"D:\eureka_agent\modules\模块14_崔判官系统\bench")
BASE = r"D:\eureka_agent\test_reports\f38"; E3 = r"D:\eureka_agent\.trae\specs\f38-b-cui-strategy-search\execution\E3"
BIN = ["0", "1-2", "3+"]; N_POWER = 150

w30 = json.load(open(os.path.join(BASE, "f38b_w30_calib_20261126T041356Z", "report", "summary.json"), encoding="utf-8"))
gn = w30["three_way_canvas"]["gen"]["n_writes_dist_incl0"]; gc = {"0": 0, "1-2": 0, "3+": 0}
for n, c in gn.items(): gc[CS._w22_bin3(int(n))] += c
P_GEN = np.array([gc[k] for k in BIN], float) / sum(gc.values())

# S2 V9-holdout 47 nw
from f38b import fixture_v6_6 as F66
nw = {w["window_key"]: int(w["n_writes"]) for w in F66.build_pool(r"D:\eureka_agent")}
for pth in ("f38b_w33_arms_20261126T054239Z", "f38b_w35_arms_20261126T084800Z", "f38b_w35b2_arms_20261126T092241Z", "f38b_w38b2_arms_20261126T122242Z"):
    pp = os.path.join(BASE, pth, "window_keys.jsonl")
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
null = rng.multinomial(s2n, P_GEN, size=Bm); nt = 0.5 * np.abs(null / s2n - P_GEN).sum(1)
p_mc = round(float((nt >= tvd).mean()), 6)
bs = []
for _ in range(Bm):
    idx = rng.integers(0, s2n, s2n); cc = bc([s2nw[i] for i in idx]); bs.append(0.5 * float(np.abs(cc / cc.sum() - P_GEN).sum()))
bs.sort(); ci95one = round(bs[int(0.95 * Bm) - 1], 6); ci_hi = round(bs[int(0.975 * Bm) - 1], 6)
P_H1 = P_GEN.copy(); P_H1[1] += 0.10; P_H1[2] -= 0.10
g = np.random.default_rng(47); nc = g.multinomial(s2n, P_GEN, 2000); nt2 = 0.5 * np.abs(nc / s2n - P_GEN).sum(1)
hc = g.multinomial(s2n, P_H1, 800); ht = 0.5 * np.abs(hc / s2n - P_GEN).sum(1)
power47 = round(float(((nt2[None, :] >= ht[:, None]).mean(1) < 0.05).mean()), 3)
cb7 = "PASS(weak)" if (p_mc >= 0.05 and tvd <= 0.10) else "FAIL"

# S2k3 from fake emit (same-canvas)
fk = json.load(open(os.path.join(RUN, "fake_s2k3_emit.json"), encoding="utf-8"))
s2k3_same_delta = fk["abs_delta_d1_same_canvas"]; s2k3_verdict = fk["s2k3_verdict"]
s2k3_cross_delta = round(abs(fk["real_cov_d1"] - fk["fixture_v611_emergent_gen_canvas_d1"]), 4)

# S3 authoritative 28 (ext2 exhausted)
s3_n = 28; s3_verdict = "UNDECIDABLE(n_limited 28/30, 差-2, ext2 用尽)"

# ② ranking, ④, validity
idx = defaultdict(list)
for p in glob.glob(os.path.join(BASE, "**", "step_trace.jsonl"), recursive=True):
    if "/adapter/" in p.replace(os.sep, "/"): continue
    b_ = os.path.basename(os.path.dirname(p)); arm = "S3" if b_.startswith("s3") else ("S0" if b_.startswith("s0") else "S2")
    for l in open(p, encoding="utf-8-sig"):
        if l.strip():
            r = json.loads(l); idx["%s|%s|%s" % (arm, r["session_id"], int(r["window_index"]))].append(r)
def cov1(keys):
    recs = [r for k in keys if k in idx for r in idx[k]]
    sa = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in recs if r.get("counted") and r.get("verified")]
    di = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in recs if r.get("decision_event") == "tool_event"]
    a, b, c_, _ = CS._w16_cov(sa, di, 1); return {"point": round(c_, 4), "n": b}
s2c = cov1([k for k in hold_s2 if k in idx]); rank_status = "UNDECIDABLE"
fm = w30.get("failure_modes", {}); fail_ok = all(v.get("aligned") for v in fm.values()) if fm else False
import random as _r
def wil(k, n, z=1.96):
    if n == 0: return (0.0, 0.0)
    p = k / n; den = 1 + z * z / n; c = (p + z * z / (2 * n)) / den; hh = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (round(max(0, c - hh), 4), round(min(1, c + hh), 4))
def cci(sa, di, d):
    k, n, p, wl = CS._w16_cov(sa, di, d); lo, hi = wil(k, n); return {"k": k, "n": n, "point": round(p, 4), "wilson_lb": lo, "wilson_ub": hi}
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
    c = cci(nsf(k), canvas, 1); ladder.append({"k": k, "coverage_d1": c["point"], "wilson_lb": c["wilson_lb"], "wilson_ub": c["wilson_ub"]})
s0 = cci({(w[0], w[1], max(sl)) for w, sl in byw.items() if sl}, canvas, 1); full = cci(set(canvas), canvas, 1)
s0_sep = s0["wilson_ub"] < full["wilson_lb"]
ks = [r["k"] for r in ladder]; cs = [r["coverage_d1"] for r in ladder]; npt = len(ks); mk = sum(ks) / npt
slope = sum((ks[i] - mk) * (cs[i] - sum(cs) / npt) for i in range(npt)) / sum((ks[i] - mk) ** 2 for i in range(npt))
brng = _r.Random(7); bsl = []
for _ in range(2000):
    smp = [canvas[brng.randrange(len(canvas))] for _ in range(len(canvas))]
    c2 = [CS._w16_cov(nsf(k), smp, 1)[2] for k in ks]; mks = sum(ks) / npt; mcs = sum(c2) / npt
    bsl.append(sum((ks[i] - mks) * (c2[i] - mcs) for i in range(npt)) / sum((ks[i] - mks) ** 2 for i in range(npt)))
bsl.sort(); vlo = round(bsl[50], 6); vhi = round(bsl[1949], 6); sp = bool(slope > 0 and vlo > 0)
val_status = "PASS" if (s0_sep and sp and len(canvas) >= 30) else "UNDECIDABLE"

dims = {
    "distribution": {"status": cb7, "reason": "CB-7 弱认证: n=%d TVD=%.4f p=%.4f；登记 95%%上界单%.4f/双%.4f、功效 %.2f<0.8" % (s2n, tvd, p_mc, ci95one, ci_hi, power47)},
    "ranking": {"status": rank_status, "reason": "S2dense=%.4f(n=%d); S3 n=%d; S2k3 同画布 emit; S0 0 ⇒ 排序不可判" % (s2c["point"], s2c["n"], s3_n)},
    "effect": {"status": "FAIL", "reason": "S3 n=%d %s；**S2k3 同画布 |Δ|=%.4f>0.10 ⇒ FAIL**（fake every3 emit .0588 vs real .7059；短窗<3步 emit-none；cross-canvas emergent .6685→|Δ|.%.4f 参考不算同画布）；dense NOT_APPLICABLE" % (s3_n, s3_verdict, s2k3_same_delta, s2k3_cross_delta * 1000 // 1 / 1000)},
    "failure_mode": {"status": "PASS" if fail_ok else "FAIL", "reason": "6/6 class-aligned (v6.11)；B2 按 V8 注明"},
}
g3 = "FAIL"  # ③ S2k3 same-canvas FAIL
report = {
    "label": "G3 终判 W41（V9 + CB-7；fake S2k3 同画布离线 emit）", "kind": "g3_v9_cb7_w41",
    "snapshot_sha": hashlib.sha256(open(os.path.join(RUN, "consistency_snapshot.py"), "rb").read()).hexdigest(),
    "g3_status": g3, "dimensions": dims,
    "cb7": {"status": cb7, "n": s2n, "tvd_point": tvd, "p_value_mc": p_mc, "registered_95upper_one": ci95one, "registered_95upper_two": ci_hi, "n_power": N_POWER, "power_at_n": power47},
    "s2k3": {"same_canvas_delta": s2k3_same_delta, "fake_cov_same": fk["fake_cov_d1_same_canvas"], "real_cov": fk["real_cov_d1"],
             "fake_cps_emitted": fk["fake_cps_s2k3_every3"], "faults": fk["faults_total"],
             "cross_canvas_emergent_delta_ref": s2k3_cross_delta, "verdict_same_canvas": s2k3_verdict,
             "diagnosis": "real V9-holdout S2k3 窗短(~1.1写/窗)；fake s2_k3 '每3写1点, <3步不 emit' 仅 emit %d 点 → cov .0588 vs real .7059；机制/画布不匹配（非调参可解，需 fake 短窗采样对齐或裁定 caliber）" % fk["fake_cps_s2k3_every3"]},
    "s3": {"authoritative_n": 28, "verdict": s3_verdict},
    "validity_cb4": {"status": val_status, "ladder": ladder, "S0": s0, "full": full, "s0_sep": s0_sep, "slope": round(slope, 6), "bootstrap_ci": [vlo, vhi], "canvas_disasters": len(canvas)},
    "n_table": [
        {"dim": "① CB-7", "real_n": s2n, "target": 30, "verdict": cb7},
        {"dim": "② ranking", "real_n": s2c["n"], "target": 30, "verdict": rank_status},
        {"dim": "③ S3", "real_n": s3_n, "target": 30, "verdict": s3_verdict},
        {"dim": "③ S2k3", "real_n": fk["faults_total"], "target": 30, "verdict": "FAIL(同画布 |Δ|%.4f)" % s2k3_same_delta},
        {"dim": "④ failure", "real_n": 30, "target": 30, "verdict": dims["failure_mode"]["status"]},
        {"dim": "validity(CB-4)", "real_n": len(canvas), "target": 30, "verdict": val_status},
    ],
    "product_conclusion": "NOT_RUN", "claim_level": "gate-only",
    "run_meta": {"utc": os.path.basename(RUN), "pid": os.getpid()}, "not_claim": "not product/九成/causal; fake 仅筛查.",
    "options": [
        "(修 fake S2k3 臂) 使 fake s2_k3 对短窗(1-2写)也 emit（如 min(k,n) 采样或 per-window 1 点），重算同画布 |Δ|（1 批；不采集）",
        "(caliber 裁定) 人类裁定 S2k3 以 cross-canvas emergent (.6685, |Δ|.%.4f) 判 → PASS(weak)；须显式接受非同画布" % s2k3_cross_delta,
        "(S3) 新豁免补 1 S3 case（V9-holdout≥2灾点）使 S3≥30；或接受 S3 structural n_limited(-2)",
    ],
}
json.dump(report, open(os.path.join(RUN, "w41_g3.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("G3=%s" % g3)
print("① n=%d tvd=%.4f p=%.4f 95one=%.4f power=%.3f -> %s" % (s2n, tvd, p_mc, ci95one, power47, cb7))
print("③ S3 n=%d %s" % (s3_n, s3_verdict))
print("③ S2k3 同画布 |Δ|=%.4f (fake %.4f vs real %.4f, emitted %d cps) -> %s ; cross-canvas ref |Δ|=%.4f" % (s2k3_same_delta, fk["fake_cov_d1_same_canvas"], fk["real_cov_d1"], fk["fake_cps_s2k3_every3"], s2k3_verdict, s2k3_cross_delta))
print("validity %s slope=%.5f CI=%s canvas=%d" % (val_status, slope, [vlo, vhi], len(canvas)))
print("dims", {k: dims[k]["status"] for k in dims})
print("out", RUN)
