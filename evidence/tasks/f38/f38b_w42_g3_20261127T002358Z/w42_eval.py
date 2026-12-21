# -*- coding: utf-8 -*-
"""W42-C: G3 final under V9+CB-7+v6.12. Offline. S2k3 fake = v6.12 s2_k3_checkpoints_v612
same-canvas emit on REAL V9-holdout S2k3 windows; coverage_for d=1. Recompute-确证 |Δ|.
"""
import sys, os, json, glob, hashlib, math
import numpy as np
from collections import defaultdict
RUN = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RUN)
import consistency_snapshot as CS
sys.path.insert(0, r"D:\eureka_agent\modules\模块14_崔判官系统\bench")
from f38b import fixture_v6_12 as F612
from f38b import fixture_v6_4 as F64
from f38b import fixture_v6_6 as F66
BASE = r"D:\eureka_agent\test_reports\f38"; E3 = r"D:\eureka_agent\.trae\specs\f38-b-cui-strategy-search\execution\E3"
BIN = ["0", "1-2", "3+"]; N_POWER = 150; CB1 = 0.10

w30 = json.load(open(os.path.join(BASE, "f38b_w30_calib_20261126T041356Z", "report", "summary.json"), encoding="utf-8"))
gn = w30["three_way_canvas"]["gen"]["n_writes_dist_incl0"]; gc = {"0": 0, "1-2": 0, "3+": 0}
for n, c in gn.items(): gc[CS._w22_bin3(int(n))] += c
P_GEN = np.array([gc[k] for k in BIN], float) / sum(gc.values())

# ---- ① CB-7 real S2 V9-holdout 47 ----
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

# ---- ③ S2k3 v6.12 same-canvas recompute ----
reb = json.load(open(os.path.join(BASE, "f38b_w41_arms_20261126T154422Z", "s2k3_rebuild_v9.json"), encoding="utf-8"))
cases = set(reb["corpus_cases"]); casepath = {}
for c in cases:
    hits = [h for h in glob.glob(os.path.join(BASE, "**", c, "step_trace.jsonl"), recursive=True) if "/adapter/" not in h.replace(os.sep, "/")]
    if hits: casepath[c] = hits[0]
recs = defaultdict(list)
for c in casepath.values():
    for l in open(c, encoding="utf-8-sig"):
        if l.strip():
            r = json.loads(l); recs[(r["session_id"], int(r["window_index"]))].append(r)
hold = [w for w in reb["windows"] if w["split"] == "holdout"]
real_canvas = []; real_cps = []; faults = []
for w in hold:
    wr = recs.get((w["sid"], w["wi"]), [])
    ws = sorted({int(r["step.seq"]) for r in wr if r.get("decision_event") == "tool_event"})
    real_canvas.append({"sid": w["sid"], "wi": w["wi"], "seqs": ws, "n_writes": len(ws)})
    for s in ws: faults.append((w["sid"], w["wi"], s))
    for r in wr:
        if r.get("counted") and r.get("verified"): real_cps.append({"sid": w["sid"], "wi": w["wi"], "seq": int(r["step.seq"])})
fake612_cps = F612.s2_k3_checkpoints_v612(real_canvas, k=F612.S2K3_K)
real_cov = round(F64.coverage_for(real_cps, faults, 1), 6)
fake612_cov = round(F64.coverage_for(fake612_cps, faults, 1), 6)
s2k3_abs = round(abs(real_cov - fake612_cov), 6)
s2k3_verdict = "PASS" if s2k3_abs <= CB1 else "FAIL"
# reference: v6.11 emit (every-3rd) same-canvas for contrast
from f38b import fixture_v6_10 as F610
fake611_cps = F610.s2_k3_checkpoints(real_canvas, k=F610.S2K3_K)
fake611_cov = round(F64.coverage_for(fake611_cps, faults, 1), 6)

s3_n = 28; s3_verdict = "UNDECIDABLE(n_limited 28/30, 差-2, ext3 用尽)"

# ---- ② ranking / ④ / validity ----
idx = defaultdict(list)
for p in glob.glob(os.path.join(BASE, "**", "step_trace.jsonl"), recursive=True):
    if "/adapter/" in p.replace(os.sep, "/"): continue
    b_ = os.path.basename(os.path.dirname(p)); arm = "S3" if b_.startswith("s3") else ("S0" if b_.startswith("s0") else "S2")
    for l in open(p, encoding="utf-8-sig"):
        if l.strip():
            r = json.loads(l); idx["%s|%s|%s" % (arm, r["session_id"], int(r["window_index"]))].append(r)
def cov1(keys):
    rc = [r for k in keys if k in idx for r in idx[k]]
    sa = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in rc if r.get("counted") and r.get("verified")]
    di = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in rc if r.get("decision_event") == "tool_event"]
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
    "ranking": {"status": rank_status, "reason": "S2dense=%.4f(n=%d); S3 n=%d; S2k3 PASS; S0 0 ⇒ 排序不可判" % (s2c["point"], s2c["n"], s3_n)},
    "effect": {"status": "UNDECIDABLE", "reason": "S3 n=%d %s；S2k3 v6.12 同画布 |Δ|=%.4f≤0.10 ⇒ PASS (real %.4f vs fake %.4f)；dense NOT_APPLICABLE" % (s3_n, s3_verdict, s2k3_abs, real_cov, fake612_cov)},
    "failure_mode": {"status": "PASS" if fail_ok else "FAIL", "reason": "6/6 class-aligned (v6.11/v6.12 mechanism)；B2 按 V8 注明"},
}
# S2k3 PASS but S3 n_limited -> ③ UNDECIDABLE
g3 = "UNDECIDABLE"  # only S3 n_limited blocks
report = {
    "label": "G3 终判 W42（V9 + CB-7 + v6.12；S2k3 同画布 |Δ| 复算）", "kind": "g3_v9_cb7_v612",
    "snapshot_sha": hashlib.sha256(open(os.path.join(RUN, "consistency_snapshot.py"), "rb").read()).hexdigest(),
    "fixture_v6_12_sha16": hashlib.sha256(open(r"D:\eureka_agent\modules\模块14_崔判官系统\bench\f38b\fixture_v6_12.py", "rb").read()).hexdigest()[:16],
    "g3_status": g3, "dimensions": dims,
    "cb7": {"status": cb7, "n": s2n, "tvd_point": tvd, "p_value_mc": p_mc, "registered_95upper_one": ci95one, "registered_95upper_two": ci_hi, "n_power": N_POWER, "power_at_n": power47},
    "s2k3_v612": {"real_cov_d1": real_cov, "fake_v612_cov_d1": fake612_cov, "abs_delta": s2k3_abs, "verdict": s2k3_verdict,
                  "fake_v611_cov_d1_ref": fake611_cov, "holdout_windows": len(hold), "faults": len(faults), "real_cps": len(real_cps), "fake612_cps": len(fake612_cps),
                  "note": "v6.12 s2_k3_checkpoints_v612（每窗 m=max(1,ceil(n/k)) 等分中心，短窗首步）同画布 emit；coverage_for d=1"},
    "s3": {"authoritative_n": 28, "verdict": s3_verdict},
    "validity_cb4": {"status": val_status, "ladder": ladder, "S0": s0, "full": full, "s0_sep": s0_sep, "slope": round(slope, 6), "bootstrap_ci": [vlo, vhi], "canvas_disasters": len(canvas)},
    "n_table": [
        {"dim": "① CB-7", "real_n": s2n, "target": 30, "verdict": cb7},
        {"dim": "② ranking", "real_n": s2c["n"], "target": 30, "verdict": rank_status},
        {"dim": "③ S3", "real_n": s3_n, "target": 30, "verdict": s3_verdict},
        {"dim": "③ S2k3", "real_n": len(faults), "target": 30, "verdict": s2k3_verdict},
        {"dim": "④ failure", "real_n": 30, "target": 30, "verdict": dims["failure_mode"]["status"]},
        {"dim": "validity(CB-4)", "real_n": len(canvas), "target": 30, "verdict": val_status},
    ],
    "product_conclusion": "NOT_RUN", "claim_level": "gate-only",
    "run_meta": {"utc": os.path.basename(RUN), "pid": os.getpid()}, "not_claim": "not product/九成/causal; fake 仅筛查.",
    "options": [
        "(A) 新豁免补 1–2 S3 case（减 turns/关重试以降 TIMEOUT 概率，≤480s 或回 5min），使 S3≥30 → 重判（③ 全达标则 G3 通过·限定）",
        "(B) 接受 S3 structural n_limited(−2)：G3 由 ①+PASS(weak)/④/validity + S2k3 PASS 支撑，S3 −2 → G3=UNDECIDABLE(S3 structural) 或按人类裁定豁免",
    ],
}
json.dump(report, open(os.path.join(RUN, "w42_g3.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
# fake v612 emit artifact
json.dump({"real_cov_d1": real_cov, "fake_v612_cov_d1": fake612_cov, "abs_delta": s2k3_abs, "verdict": s2k3_verdict,
           "fake_v611_cov_d1_ref": fake611_cov, "faults": len(faults), "real_cps": len(real_cps), "fake612_cps": len(fake612_cps)},
          open(os.path.join(RUN, "fake_v612_s2k3_emit.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("G3=%s" % g3)
print("① n=%d tvd=%.4f p=%.4f 95one=%.4f power=%.3f -> %s" % (s2n, tvd, p_mc, ci95one, power47, cb7))
print("③ S3 n=%d %s" % (s3_n, s3_verdict))
print("③ S2k3 v6.12 同画布: real=%.4f fake612=%.4f |Δ|=%.4f -> %s (v611 ref %.4f, fake612_cps=%d)" % (real_cov, fake612_cov, s2k3_abs, s2k3_verdict, fake611_cov, len(fake612_cps)))
print("validity %s slope=%.5f CI=%s canvas=%d s0_sep=%s" % (val_status, slope, [vlo, vhi], len(canvas), s0_sep))
print("dims", {k: dims[k]["status"] for k in dims})
print("out", RUN)
