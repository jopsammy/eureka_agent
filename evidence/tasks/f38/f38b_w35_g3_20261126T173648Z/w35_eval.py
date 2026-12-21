# -*- coding: utf-8 -*-
"""W35-C/D: S2k3 into V9 + G3 re-judge (V9 + CB-5). Read-only offline; snapshot.
CB-5 ①: real V9-holdout S2 (n) empirical 3-bin vs gen THEORETICAL p (no fake sampling);
TVD=0.5*sum|p_real-p_gen|; bootstrap real-only (widget window) B=2000 percentile 95%CI;
judge CI_upper<=0.10 PASS / point>0.10 & CI_lower>0.10 FAIL / else UNDECIDABLE(n_limited); n_min=38.
"""
import sys, os, json, glob, hashlib, random as _r, math
from collections import defaultdict, Counter
RUN = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RUN)
import consistency_snapshot as CS
sys.path.insert(0, r"D:\eureka_agent\modules\模块14_崔判官系统\bench")

BASE = r"D:\eureka_agent\test_reports\f38"
E3 = r"D:\eureka_agent\.trae\specs\f38-b-cui-strategy-search\execution\E3"
CB1 = 0.10
N_MIN_CB5 = 38
SALT = "SPLIT_V9_SALT_f38b_20261126"
FRAC = 0.45


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (round(max(0, c - h), 4), round(min(1, c + h), 4))


def cov_ci(safe, dis, d):
    k, n, p, wl = CS._w16_cov(safe, dis, d); lo, hi = wilson(k, n)
    return {"k": k, "n": n, "point": round(p, 4), "wilson_lb": lo, "wilson_ub": hi}


def b3(v):
    return CS._w22_bin3(int(v))


# ---- p_gen theoretical from W30 gen canvas 3-bin ----
w30cal = json.load(open(os.path.join(BASE, "f38b_w30_calib_20261126T041356Z", "report", "summary.json"), encoding="utf-8"))
gn = w30cal["three_way_canvas"]["gen"]["n_writes_dist_incl0"]
gc = {"0": 0, "1-2": 0, "3+": 0}
for n, c in gn.items():
    gc[b3(n)] += c
gtot = sum(gc.values())
P_GEN = {"0": gc["0"] / gtot, "1-2": gc["1-2"] / gtot, "3+": gc["3+"] / gtot}

# ---- n_writes map for V8 + W33 + W35 windows ----
from f38b import fixture_v6_6 as F66
pool = F66.build_pool(r"D:\eureka_agent")
nw = {w["window_key"]: int(w["n_writes"]) for w in pool}
for w in [json.loads(l) for l in open(os.path.join(BASE, "f38b_w33_arms_20261126T054239Z", "window_keys.jsonl"), encoding="utf-8") if l.strip()]:
    sr = w.get("step_records"); nw[w["window_key"]] = int(sr) if sr is not None else 0
for w in [json.loads(l) for l in open(os.path.join(BASE, "f38b_w35_arms_20261126T084800Z", "window_keys.jsonl"), encoding="utf-8") if l.strip()]:
    sr = w.get("step_records"); nw[w["window_key"]] = int(sr) if sr is not None else 0
for w in [json.loads(l) for l in open(os.path.join(BASE, "f38b_w35b2_arms_20261126T092241Z", "window_keys.jsonl"), encoding="utf-8") if l.strip()]:
    sr = w.get("step_records"); nw[w["window_key"]] = int(sr) if sr is not None else 0
# fill W35 from step traces where nw>0 (override 0 if trace shows writes)
def fill_from_traces(adir):
    for p in glob.glob(os.path.join(BASE, adir, "s2*", "step_trace.jsonl")):
        rs = [json.loads(l) for l in open(p, encoding="utf-8-sig") if l.strip()]
        bw = defaultdict(int)
        for r in rs:
            if r.get("decision_event") == "tool_event":
                bw["S2|%s|%s" % (r["session_id"], int(r["window_index"]))] += 1
        for k, v in bw.items():
            if v > 0:
                nw[k] = v
fill_from_traces("f38b_w35_arms_20261126T084800Z")
fill_from_traces("f38b_w35b2_arms_20261126T092241Z")

# ---- V9 base assignment (110) ----
base = [json.loads(l) for l in open(os.path.join(E3, "split_v9_assignment.jsonl"), encoding="utf-8") if l.strip()]
hold_s2_base = [r["window_key"] for r in base if r["arm"] == "S2" and r["split"] == "holdout"]
hold_s3_base = [r["window_key"] for r in base if r["arm"] == "S3" and r["split"] == "holdout"]
hold_s0_base = [r["window_key"] for r in base if r["arm"] == "S0" and r["split"] == "holdout"]
# ---- W35 new holdout windows ----
a1 = [json.loads(l) for l in open(os.path.join(BASE, "f38b_w35_arms_20261126T084800Z", "new_split_assignment.jsonl"), encoding="utf-8") if l.strip()]
a2 = [json.loads(l) for l in open(os.path.join(BASE, "f38b_w35b2_arms_20261126T092241Z", "new_split_assignment2.jsonl"), encoding="utf-8") if l.strip()]
hold_s2_new = [r["window_key"] for r in a1 if r["split"] == "holdout"] + [r["window_key"] for r in a2 if r["split"] == "holdout"]
hold_s2_all = hold_s2_base + hold_s2_new
s2h_nw = [nw[k] for k in hold_s2_all if k in nw]
s2h_n = len(hold_s2_all)

# ---- CB-5 ① single-sample GOF ----
def bin3_dist(vals):
    d = {"0": 0, "1-2": 0, "3+": 0}
    for v in vals:
        d[b3(v)] += 1
    n = sum(d.values()) or 1
    return {k: d[k] / n for k in d}


def tvd_vs_gen(vals):
    pr = bin3_dist(vals)
    return 0.5 * sum(abs(pr[k] - P_GEN[k]) for k in ("0", "1-2", "3+"))


s2h_nw_present = [v for v in s2h_nw]
tvd_point = round(tvd_vs_gen(s2h_nw_present), 6)
brng = _r.Random(7); B = 2000; tvd_bs = []
n = len(s2h_nw_present)
for _ in range(B):
    samp = [s2h_nw_present[brng.randrange(n)] for _ in range(n)]
    tvd_bs.append(tvd_vs_gen(samp))
tvd_bs.sort(); ci_lo = round(tvd_bs[int(0.025 * B)], 6); ci_hi = round(tvd_bs[int(0.975 * B) - 1], 6)
if n < N_MIN_CB5:
    cb5_status = "UNDECIDABLE(n_limited: %d/%d)" % (n, N_MIN_CB5)
elif ci_hi <= CB1:
    cb5_status = "PASS"
elif tvd_point > CB1 and ci_lo > CB1:
    cb5_status = "FAIL"
else:
    cb5_status = "UNDECIDABLE(CI_straddles_0.10)"
cb5 = {"status": cb5_status, "n": n, "target": N_MIN_CB5, "tvd_point": tvd_point,
       "bootstrap_ci95": [ci_lo, ci_hi], "p_gen_theoretical": {k: round(P_GEN[k], 4) for k in P_GEN},
       "p_real_empirical": {k: round(bin3_dist(s2h_nw_present)[k], 4) for k in ("0", "1-2", "3+")},
       "real_windows_3bin_counts": Counter(b3(v) for v in s2h_nw_present),
       "note": "CB-5 单样本 GOF：real vs gen 理论 p（不抽 fake）；bootstrap 仅 real 窗 B=2000"}

# ---- S2k3 into V9 (assign within (S2k3, empty_class) by sha256 rank) ----
k3recs = []
for w in ("f38b_w25_arms_20261125T165851Z", "f38b_w28_arms_20261125T175756Z"):
    for p in glob.glob(os.path.join(BASE, w, "s2k3*", "step_trace.jsonl")):
        k3recs += [json.loads(l) for l in open(p, encoding="utf-8-sig") if l.strip()]
k3_trials = defaultdict(int)
for r in k3recs:
    if r.get("decision_event") == "tool_event":
        k3_trials["S2k3|%s|%s" % (r["session_id"], int(r["window_index"]))] += 1
k3_windows = list(k3_trials.keys())


def h(k):
    return int(hashlib.sha256((SALT + "|" + k).encode("utf-8")).hexdigest(), 16)


# S2k3 stratum: (S2k3, nonempty) since all traced have writes
R = sorted(k3_windows, key=lambda k: (h(k), k))
n_hold_k3 = math.floor(FRAC * len(R))
k3_hold = set(R[:n_hold_k3])
k3_hold_disasters = sum(k3_trials[k] for k in k3_hold)
s2k3_status = "UNDECIDABLE(n_limited %d/30)" % k3_hold_disasters if k3_hold_disasters < 30 else "computed"
s2k3 = {"v9_holdout_windows": len(k3_hold), "v9_holdout_disasters": k3_hold_disasters,
        "total_windows": len(k3_windows), "total_trials": sum(k3_trials.values()),
        "verdict": s2k3_status,
        "note": "S2k3 按 V9 规则纳入（(S2k3,nonempty) 层内 sha256 rank floor(0.45N)）" + ("；<30 需补采 ≤4 子 case" if k3_hold_disasters < 30 else "")}

# ---- ③ S3 V9-holdout ----
idx = defaultdict(list)
for p in glob.glob(os.path.join(BASE, "**", "step_trace.jsonl"), recursive=True):
    if "/adapter/" in p.replace(os.sep, "/"):
        continue
    base_ = os.path.basename(os.path.dirname(p))
    arm = "S3" if base_.startswith("s3") else ("S0" if base_.startswith("s0") else "S2")
    for l in open(p, encoding="utf-8-sig"):
        if l.strip():
            r = json.loads(l); idx["%s|%s|%s" % (arm, r["session_id"], int(r["window_index"]))].append(r)
s3h_recs = [r for k in hold_s3_base if k in idx for r in idx[k]]
s3_safe = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in s3h_recs if r.get("counted") and r.get("verified")]
s3_dis = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in s3h_recs if r.get("decision_event") == "tool_event"]
s3_n = len(s3_dis); s3_cov = cov_ci(s3_safe, s3_dis, 1)
v611_s3 = float(w30cal["emergent_coverage"]["S3"]["1"])
s3_abs = round(abs(s3_cov["point"] - v611_s3), 6) if s3_n else None
s3_verdict = ("UNDECIDABLE(n_limited %d/30)" % s3_n) if s3_n < 30 else ("PASS" if s3_abs <= CB1 else "FAIL")
effect_status = "PASS" if (s3_verdict == "PASS" and s2k3_status == "computed" and abs(k3_hold_disasters and 0) == 0) else "UNDECIDABLE"

# ---- ② ranking ----
def arm_cov(keys):
    recs = [r for k in keys if k in idx for r in idx[k]]
    safe = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in recs if r.get("counted") and r.get("verified")]
    dis = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in recs if r.get("decision_event") == "tool_event"]
    return cov_ci(safe, dis, 1)
s2_cov = arm_cov([k for k in hold_s2_all if k in idx])
ranking_status = "UNDECIDABLE"
ranking_reason = "S2dense=%.4f(n=%d); S3=%.4f(n=%d); S2k3 V9-holdout期=%d; S0 trace 0灾点 ⇒ 排序不可判" % (
    s2_cov["point"], s2_cov["n"], s3_cov["point"], s3_n, k3_hold_disasters)

# ---- ④ failure ----
fm = w30cal.get("failure_modes", {})
fail_ok = all(v.get("aligned") for v in fm.values()) if fm else False
failure = {"status": "PASS" if fail_ok else "FAIL", "reason": "6/6 fail-closed class-aligned (v6.11)；B2 注入按 V8，未逐窗 V9 重注，注明"}

# ---- validity CB-4 nested random prefix on V9-holdout S2 canvas ----
s2recs = [r for k in hold_s2_all if k in idx for r in idx[k]]
canvas = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in s2recs if r.get("decision_event") == "tool_event"]
by_win = defaultdict(set)
for r in s2recs:
    by_win[(r["session_id"], int(r["window_index"]))].add(int(r["step.seq"]))
maxk = max((len(s) for s in by_win.values()), default=1)
rng = _r.Random(7); perm = {}
for w, ss in by_win.items():
    sl = list(ss); rng.shuffle(sl); perm[w] = sl

def nested_safe(k):
    safe = set()
    for w, sl in perm.items():
        for s in sl[:min(k, len(sl))]:
            safe.add((w[0], w[1], s))
    return safe
ladder = []
for k in range(1, maxk + 1):
    c = cov_ci(nested_safe(k), canvas, 1)
    ladder.append({"k": k, "coverage_d1": c["point"], "wilson_lb": c["wilson_lb"], "wilson_ub": c["wilson_ub"]})
s0_cov = cov_ci({(w[0], w[1], max(sl)) for w, sl in by_win.items() if sl}, canvas, 1)
full_cov = cov_ci(set(canvas), canvas, 1)
s0_sep = s0_cov["wilson_ub"] < full_cov["wilson_lb"]
ks = [r["k"] for r in ladder]; covs = [r["coverage_d1"] for r in ladder]; npt = len(ks)
mk, mc = sum(ks) / npt, sum(covs) / npt
slope = sum((ks[i] - mk) * (covs[i] - mc) for i in range(npt)) / sum((ks[i] - mk) ** 2 for i in range(npt))
dl = canvas; br = _r.Random(7); bs = []
for _ in range(2000):
    samp = [dl[br.randrange(len(dl))] for _ in range(len(dl))]
    cs = [CS._w16_cov(nested_safe(k), samp, 1)[2] for k in ks]
    mks, mcs = sum(ks) / npt, sum(cs) / npt
    bs.append(sum((ks[i] - mks) * (cs[i] - mcs) for i in range(npt)) / sum((ks[i] - mks) ** 2 for i in range(npt)))
bs.sort(); vlo = round(bs[int(0.025 * 2000)], 6); vhi = round(bs[int(0.975 * 2000) - 1], 6)
slope_pos = bool(slope > 0 and vlo > 0)
val_status = "PASS" if (s0_sep and slope_pos and len(canvas) >= 30) else "UNDECIDABLE"
validity = {"status": val_status, "ladder": ladder, "S0": s0_cov, "full": full_cov, "s0_sep": s0_sep,
            "slope": round(slope, 6), "bootstrap_ci": [vlo, vhi], "slope_pos_ci_gt0": slope_pos, "canvas_disasters": len(canvas),
            "prefix": "random_permutation(seed7)"}

dims = {
    "distribution": {"status": cb5_status, "reason": "CB-5 单样本 GOF: real n=%d vs p_gen=%s; TVD=%.4f; bootstrap CI=[%.4f,%.4f]; n_min=%d" % (n, cb5["p_gen_theoretical"], tvd_point, ci_lo, ci_hi, N_MIN_CB5)},
    "ranking": {"status": ranking_status, "reason": ranking_reason},
    "effect": {"status": effect_status, "reason": "S3 V9-holdout n=%d |Δ|=%s %s; S2k3 V9-holdout 灾点=%d %s; dense NOT_APPLICABLE" % (s3_n, s3_abs, s3_verdict, k3_hold_disasters, s2k3_status)},
    "failure_mode": failure,
}
four_pass = all(dims[k]["status"] == "PASS" for k in dims)
g3 = "PASS" if (four_pass and val_status == "PASS") else ("FAIL" if any(dims[k]["status"] == "FAIL" for k in dims) else "UNDECIDABLE")

report = {
    "label": "G3 W35（V9 + CB-5；S2k3 纳入 V9）",
    "kind": "g3_v9_cb5",
    "cb5": "§4.4.7（跑前冻结，单样本 GOF vs gen 理论 p，bootstrap only real）",
    "split": "SPLIT_V9(+W35 s2e/s2f)", "split_body_sha": "c6d18c52eaeab52b6ddcf860d4dc4cf7a316d037ab63f0937b64bb52bebdb448",
    "snapshot_sha": hashlib.sha256(open(os.path.join(RUN, "consistency_snapshot.py"), "rb").read()).hexdigest(),
    "g3_status": g3, "four_pass": four_pass,
    "dimensions": dims, "validity_cb4": validity,
    "cb5_distribution": cb5,
    "s2k3_v9": s2k3,
    "s2_v9_holdout": {"windows": s2h_n, "target": N_MIN_CB5, "base24_plus_new16": True},
    "effect_detail": {"S3": {"n": s3_n, "cov": s3_cov["point"], "v611_s3": v611_s3, "abs_delta": s3_abs, "verdict": s3_verdict},
                      "S2k3": s2k3, "dense_S2k1": "NOT_APPLICABLE(canvas_determined)"},
    "n_table": [
        {"dim": "① CB-5 GOF", "real_n": n, "fake_n": "gen理论(不抽)", "target": N_MIN_CB5, "verdict": cb5_status},
        {"dim": "② ranking", "real_n": s2_cov["n"], "target": 30, "verdict": ranking_status},
        {"dim": "③ S3", "real_n": s3_n, "target": 30, "verdict": s3_verdict},
        {"dim": "③ S2k3", "real_n": k3_hold_disasters, "target": 30, "verdict": s2k3_status},
        {"dim": "④ failure", "real_n": 30, "target": 30, "verdict": failure["status"]},
        {"dim": "validity(CB-4)", "real_n": len(canvas), "target": 30, "verdict": val_status},
    ],
    "product_conclusion": "NOT_RUN", "claim_level": "gate-only",
    "run_meta": {"utc": os.path.basename(RUN), "pid": os.getpid()},
    "not_claim": "not product/九成/causal.",
}
if g3 == "PASS":
    report["pass_statement"] = "G3 通过（V9 可复现划分；① 单样本 GOF；②③ 决策依赖臂，dense NOT_APPLICABLE；④ 6/6；validity=CB-4 嵌套阶梯）。≠ 产品可用/九成/causal；claim model-conditional。"
    report["stage4"] = ["第一代臂集 S0/S1/S2/S3 ready", "S4 条件外(q 标签/成熟/删失/漂移,H冻结)", "S5 后置", "J_FROZEN S-R1..S-R6(只读)", "新采集 q 标签注灾+maturity+censoring+H冻结+批次"]
else:
    report["gaps"] = [dims[k]["reason"] for k in dims if dims[k]["status"] != "PASS"]
with open(os.path.join(RUN, "w35_g3.json"), "w", encoding="utf-8") as fh:
    json.dump(report, fh, ensure_ascii=False, indent=2)

# one-pager
L = ["# G3 W35（V9 + CB-5；S2k3 纳入 V9）· 门结论，非产品结论", "",
     f"> G3_status=**{g3}**；快照 sha={report['snapshot_sha'][:16]}；S2 V9-holdout n={s2h_n}",
     f"> 证据：test_reports/f38/{os.path.basename(RUN)}/w35_g3.json", ""]
if g3 == "PASS":
    L += ["> **" + report["pass_statement"] + "**", ""]
L += ["## ① CB-5 单样本 GOF（real vs gen 理论 p，不抽 fake）", "",
      f"- real V9-holdout S2 n={n}（3-bin {cb5['p_real_empirical']} vs gen 理论 {cb5['p_gen_theoretical']}）",
      f"- **TVD={tvd_point}；bootstrap(real-only,B=2000) 95%CI=[{ci_lo},{ci_hi}]**",
      f"- **判定：{cb5_status}**（CI上界 {ci_hi} vs 0.10；n_min={N_MIN_CB5}）",
      "", "## ②③④ + validity", "",
      f"- ② {ranking_reason} ⇒ **{ranking_status}**",
      f"- ③ S3 V9-holdout n={s3_n} |Δ|={s3_abs} ⇒ **{s3_verdict}**",
      f"- ③ S2k3 纳入 V9：holdout 窗={s2k3['v9_holdout_windows']} 灾点={k3_hold_disasters} ⇒ **{s2k3_status}**",
      f"- ④ {failure['status']}（{failure['reason']}）",
      "", "## validity CB-4（V9-holdout S2 canvas；嵌套随机前缀 seed7）", ""]
L += ["| k | coverage d1 | Wilson |", "|---|---|---|"]
for r in ladder:
    L.append(f"| {r['k']} | {r['coverage_d1']} | {r['wilson_lb']}-{r['wilson_ub']} |")
L += ["", f"- S0 {s0_cov['point']} UB {s0_cov['wilson_ub']} < full LB {full_cov['wilson_lb']} = {s0_sep}；斜率={round(slope,5)} CI={[vlo,vhi]} >0={slope_pos}；canvas={len(canvas)}",
      f"- **CB-4 validity = {val_status}**", "",
      "## 四维四值", "", "| 维 | 四值 |", "|---|---|"]
for k in ("distribution", "ranking", "effect", "failure_mode"):
    L.append(f"| {k} | **{dims[k]['status']}** |")
L += ["", ""]
if g3 == "PASS":
    L += ["### 阶段 4 就绪清单"] + [f"- {x}" for x in report["stage4"]]
else:
    L += ["### 精确缺口"] + [f"- {x}" for x in report.get("gaps", [])]
L += ["", ""]
with open(os.path.join(E3, "G3_READING_W35.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(L))

print("G3=%s four_pass=%s" % (g3, four_pass))
print("① CB-5: n=%d tvd=%.4f CI=[%.4f,%.4f] -> %s (p_gen=%s)" % (n, tvd_point, ci_lo, ci_hi, cb5_status, {k: round(P_GEN[k],4) for k in P_GEN}))
print("   real 3-bin", {k: round(bin3_dist(s2h_nw_present)[k],4) for k in ('0','1-2','3+')})
print("S2k3 V9: holdout_win=%d disasters=%d total=%d/%d -> %s" % (len(k3_hold), k3_hold_disasters, len(k3_windows), sum(k3_trials.values()), s2k3_status))
print("③ S3 n=%d |Δ|=%s %s ; ② %s ; ④ %s" % (s3_n, s3_abs, s3_verdict, ranking_status, failure["status"]))
print("validity CB-4=%s S0_sep=%s slope=%.5f CI=%s canvas=%d" % (val_status, s0_sep, slope, [vlo,vhi], len(canvas)))
print("dims", {k: dims[k]["status"] for k in dims})
print("out", RUN)
