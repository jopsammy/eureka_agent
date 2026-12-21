# -*- coding: utf-8 -*-
"""W36-C: G3 re-judge under V9 + CB-6 (pure offline). Snapshot; original untouched.
CB-6 ①: single-sample GOF p-value: TVD(real_emp, gen THEORETICAL p=(.569,.062,.369));
Monte-Carlo H0 real~gen >=2000 resamples one-sided p; judge p>=0.05 PASS / p<0.05 FAIL;
n_power = minimal n (real simulation, H1 TVD=0.10, power>=0.8); n<n_power => UNDECIDABLE(n_limited).
"""
import sys, os, json, glob, hashlib, math
import numpy as np
from collections import defaultdict, Counter
RUN = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RUN)
import consistency_snapshot as CS
sys.path.insert(0, r"D:\eureka_agent\modules\模块14_崔判官系统\bench")

BASE = r"D:\eureka_agent\test_reports\f38"
E3 = r"D:\eureka_agent\.trae\specs\f38-b-cui-strategy-search\execution\E3"
CB1 = 0.10; N_MIN_CB5 = 38
SALT = "SPLIT_V9_SALT_f38b_20261126"; FRAC = 0.45
BIN_KEYS = ["0", "1-2", "3+"]

# p_gen theoretical exact
w30cal = json.load(open(os.path.join(BASE, "f38b_w30_calib_20261126T041356Z", "report", "summary.json"), encoding="utf-8"))
gn = w30cal["three_way_canvas"]["gen"]["n_writes_dist_incl0"]
gc = {"0": 0, "1-2": 0, "3+": 0}
for n, c in gn.items():
    gc[CS._w22_bin3(int(n))] += c
gtot = sum(gc.values())
P_GEN = np.array([gc[k] for k in BIN_KEYS], dtype=float) / gtot

# ---- n_writes for V8 + W33 + W35 windows ----
from f38b import fixture_v6_6 as F66
pool = F66.build_pool(r"D:\eureka_agent")
nw = {w["window_key"]: int(w["n_writes"]) for w in pool}
for path in [os.path.join(BASE, "f38b_w33_arms_20261126T054239Z", "window_keys.jsonl"),
             os.path.join(BASE, "f38b_w35_arms_20261126T084800Z", "window_keys.jsonl"),
             os.path.join(BASE, "f38b_w35b2_arms_20261126T092241Z", "window_keys.jsonl")]:
    for l in open(path, encoding="utf-8"):
        if l.strip():
            w = json.loads(l); sr = w.get("step_records")
            nw[w["window_key"]] = int(sr) if sr is not None else 0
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
fill_from_traces("f38b_w35_arms_20261126T084800Z"); fill_from_traces("f38b_w35b2_arms_20261126T092241Z")

# ---- S2 V9-holdout (base + W35 new) ----
base = [json.loads(l) for l in open(os.path.join(E3, "split_v9_assignment.jsonl"), encoding="utf-8") if l.strip()]
hold_s2 = [r["window_key"] for r in base if r["arm"] == "S2" and r["split"] == "holdout"]
hold_s3 = [r["window_key"] for r in base if r["arm"] == "S3" and r["split"] == "holdout"]
for f, sp in [("f38b_w35_arms_20261126T084800Z/new_split_assignment.jsonl", "holdout"),
              ("f38b_w35b2_arms_20261126T092241Z/new_split_assignment2.jsonl", "holdout")]:
    for l in open(os.path.join(BASE, f), encoding="utf-8"):
        if l.strip():
            r = json.loads(l)
            if r["split"] == sp and r["arm"] == "S2":
                hold_s2.append(r["window_key"])
s2_nw = [nw[k] for k in hold_s2 if k in nw]
s2n = len(s2_nw)

# ===== CB-6 ① single-sample GOF =====
def bin_counts(vals):
    c = np.zeros(3)
    for v in vals:
        idx = BIN_KEYS.index(CS._w22_bin3(v))
        c[idx] += 1
    return c

obs_counts = bin_counts(s2_nw)
obs_prop = obs_counts / obs_counts.sum()
tvd_obs = round(0.5 * float(np.abs(obs_prop - P_GEN).sum()), 6)

rng = np.random.default_rng(20261126)
B = 4000
# H0: real ~ gen theory -> multinomial(P_GEN, n)
null_counts = rng.multinomial(s2n, P_GEN, size=B)          # (B,3)
null_tvd = 0.5 * np.abs(null_counts / s2n - P_GEN).sum(axis=1)
p_value = round(float((null_tvd >= tvd_obs).mean()), 6)     # one-sided

# n_power: H1 TVD = 0.10 from p_gen (shift 0.10 mass from 3+ to 1-2)
P_H1 = P_GEN.copy(); P_H1[1] += 0.10; P_H1[2] -= 0.10
assert abs(0.5 * np.abs(P_H1 - P_GEN).sum() - 0.10) < 1e-9

def power_at(n, Bn=2000, Bh=800, seed=1):
    g = np.random.default_rng(seed * 100003 + n)
    nc = g.multinomial(n, P_GEN, size=Bn)
    ntvd = 0.5 * np.abs(nc / n - P_GEN).sum(axis=1)
    hc = g.multinomial(n, P_H1, size=Bh)
    htvd = 0.5 * np.abs(hc / n - P_GEN).sum(axis=1)
    # per-H1 one-sided p vs null
    pmat = (ntvd[None, :] >= htvd[:, None]).mean(axis=1)   # (Bh,)
    return float((pmat < 0.05).mean())

cands = [40, 50, 60, 70, 80, 100, 120, 150, 180, 220, 260, 300, 350, 400]
power_curve = {n: round(power_at(n), 3) for n in cands}
n_power = next((n for n in cands if power_curve[n] >= 0.8), None)

if s2n < (n_power if n_power else 10**9):
    cb6_status = "UNDECIDABLE(n_limited: %d/%s)" % (s2n, n_power)
elif p_value >= 0.05:
    cb6_status = "PASS"
else:
    cb6_status = "FAIL"
cb6 = {"status": cb6_status, "n": s2n, "tvd_point": tvd_obs, "p_value_mc": p_value,
       "n_power": n_power, "power_curve": power_curve,
       "p_gen_theoretical": {k: round(float(P_GEN[i]), 4) for i, k in enumerate(BIN_KEYS)},
       "p_real_empirical": {k: round(float(obs_prop[i]), 4) for i, k in enumerate(BIN_KEYS)},
       "real_3bin_counts": {k: int(obs_counts[i]) for i, k in enumerate(BIN_KEYS)},
       "mc": {"B_H0": B, "one_sided": True, "seed": 20261126},
       "note": "CB-6 单样本 GOF：real vs gen 理论 p（不抽 fake）；MC H0 p 值；n_power 真功效模拟 H1 TVD=0.10 power≥0.8；CB-5 CI-form SUPERSEDED"}

# ===== ③ S3 / S2k3 (B BLOCKED; unchanged 14/22) =====
idx = defaultdict(list)
for p in glob.glob(os.path.join(BASE, "**", "step_trace.jsonl"), recursive=True):
    if "/adapter/" in p.replace(os.sep, "/"):
        continue
    b_ = os.path.basename(os.path.dirname(p)); arm = "S3" if b_.startswith("s3") else ("S0" if b_.startswith("s0") else "S2")
    for l in open(p, encoding="utf-8-sig"):
        if l.strip():
            r = json.loads(l); idx["%s|%s|%s" % (arm, r["session_id"], int(r["window_index"]))].append(r)
def k_n(keys):
    dis = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for k in keys if k in idx for r in idx[k] if r.get("decision_event") == "tool_event"]
    return len(dis)
s3_n = k_n(hold_s3)
# S2k3 V9-holdout (recompute as W35)
k3 = defaultdict(int)
for w in ("f38b_w25_arms_20261125T165851Z", "f38b_w28_arms_20261125T175756Z"):
    for p in glob.glob(os.path.join(BASE, w, "s2k3*", "step_trace.jsonl")):
        for l in open(p, encoding="utf-8-sig"):
            if l.strip():
                r = json.loads(l)
                if r.get("decision_event") == "tool_event":
                    k3["S2k3|%s|%s" % (r["session_id"], int(r["window_index"]))] += 1
k3w = list(k3.keys())
h = lambda k: int(hashlib.sha256((SALT + "|" + k).encode()).hexdigest(), 16)
k3s = sorted(k3w, key=lambda k: (h(k), k)); n_hold = math.floor(FRAC * len(k3s))
s2k3_n = sum(k3[k] for k in k3s[:n_hold])
s3_verdict = "UNDECIDABLE(n_limited %d/30)" % s3_n if s3_n < 30 else "computed"
s2k3_verdict = "UNDECIDABLE(n_limited %d/30)" % s2k3_n if s2k3_n < 30 else "computed"
effect_status = "UNDECIDABLE"  # both <30 (B BLOCKED)

# ===== ② ranking =====
def arm_cov(keys):
    recs = [r for k in keys if k in idx for r in idx[k]]
    safe = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in recs if r.get("counted") and r.get("verified")]
    dis = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in recs if r.get("decision_event") == "tool_event"]
    k_, n_, p_, _ = CS._w16_cov(safe, dis, 1)
    return {"point": round(p_, 4), "n": n_}
s2_cov = arm_cov([k for k in hold_s2 if k in idx])
ranking_status = "UNDECIDABLE"

# ===== ④ failure =====
fm = w30cal.get("failure_modes", {}); fail_ok = all(v.get("aligned") for v in fm.values()) if fm else False
failure = {"status": "PASS" if fail_ok else "FAIL", "reason": "6/6 class-aligned (v6.11)；B2 注入按 V8，未逐窗 V9 重注，注明"}

# ===== validity CB-4 =====
def wilson(k, n, z=1.96):
    if n == 0: return (0.0, 0.0)
    p = k / n; den = 1 + z * z / n; c = (p + z * z / (2 * n)) / den
    hh = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (round(max(0, c - hh), 4), round(min(1, c + hh), 4))
def cov_ci(safe, dis, d):
    k, n, p, wl = CS._w16_cov(safe, dis, d); lo, hi = wilson(k, n)
    return {"k": k, "n": n, "point": round(p, 4), "wilson_lb": lo, "wilson_ub": hi}
s2recs = [r for k in hold_s2 if k in idx for r in idx[k]]
canvas = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in s2recs if r.get("decision_event") == "tool_event"]
by_win = defaultdict(set)
for r in s2recs: by_win[(r["session_id"], int(r["window_index"]))].add(int(r["step.seq"]))
maxk = max((len(s) for s in by_win.values()), default=1)
import random as _r
_rng = _r.Random(7); perm = {}
for w, ss in by_win.items():
    sl = list(ss); _rng.shuffle(sl); perm[w] = sl
def nested_safe(k):
    safe = set()
    for w, sl in perm.items():
        for s in sl[:min(k, len(sl))]: safe.add((w[0], w[1], s))
    return safe
ladder = []
for k in range(1, maxk + 1):
    _c = cov_ci(nested_safe(k), canvas, 1)
    ladder.append({"k": k, "coverage_d1": _c["point"], "wilson_lb": _c["wilson_lb"], "wilson_ub": _c["wilson_ub"], "n": _c["n"]})
s0_cov = cov_ci({(w[0], w[1], max(sl)) for w, sl in by_win.items() if sl}, canvas, 1)
full_cov = cov_ci(set(canvas), canvas, 1)
s0_sep = s0_cov["wilson_ub"] < full_cov["wilson_lb"]
ks = [r["k"] for r in ladder]; covs = [r["coverage_d1"] for r in ladder]; npt = len(ks)
mk, mc = sum(ks) / npt, sum(covs) / npt
slope = sum((ks[i] - mk) * (covs[i] - mc) for i in range(npt)) / sum((ks[i] - mk) ** 2 for i in range(npt))
dl = canvas; brng = _r.Random(7); bs = []
for _ in range(2000):
    samp = [dl[brng.randrange(len(dl))] for _ in range(len(dl))]
    cs = [CS._w16_cov(nested_safe(k), samp, 1)[2] for k in ks]
    mks, mcs = sum(ks) / npt, sum(cs) / npt
    bs.append(sum((ks[i] - mks) * (cs[i] - mcs) for i in range(npt)) / sum((ks[i] - mks) ** 2 for i in range(npt)))
bs.sort(); vlo = round(bs[int(0.025 * 2000)], 6); vhi = round(bs[int(0.975 * 2000) - 1], 6)
slope_pos = bool(slope > 0 and vlo > 0)
val_status = "PASS" if (s0_sep and slope_pos and len(canvas) >= 30) else "UNDECIDABLE"
validity = {"status": val_status, "ladder": ladder, "S0": s0_cov, "full": full_cov, "s0_sep": s0_sep,
            "slope": round(slope, 6), "bootstrap_ci": [vlo, vhi], "slope_pos_ci_gt0": slope_pos, "canvas_disasters": len(canvas), "prefix": "random_permutation(seed7)"}

dims = {
    "distribution": {"status": cb6_status, "reason": "CB-6 GOF: n=%d, TVD点=%.4f, MC p=%.4f, n_power=%s ⇒ %s (p_gen理论, 不抽fake; n 功效)" % (s2n, tvd_obs, p_value, n_power, cb6_status)},
    "ranking": {"status": ranking_status, "reason": "S2dense=%.4f(n=%d); S3 n=%d; S2k3 n=%d; S0 trace 0 ⇒ 排序不可判" % (s2_cov["point"], s2_cov["n"], s3_n, s2k3_n)},
    "effect": {"status": effect_status, "reason": "S3 n=%d %s; S2k3 n=%d %s; dense NOT_APPLICABLE；**W36-B BLOCKED（共享桥崩 SubmissionStoreError gn004-f702-faceE-20261126-02，非本支线）未补**" % (s3_n, s3_verdict, s2k3_n, s2k3_verdict)},
    "failure_mode": failure,
}
four_pass = all(dims[k]["status"] == "PASS" for k in dims)
g3 = "PASS" if (four_pass and val_status == "PASS") else ("FAIL" if any(dims[k]["status"] == "FAIL" for k in dims) else "UNDECIDABLE")

report = {
    "label": "G3 W36（V9 + CB-6 单样本 GOF p 值 + n_power；纯离线）",
    "kind": "g3_v9_cb6",
    "cb6": "§4.4.8（跑前冻结；MC H0 p 值 + 真 n_power 功效模拟；CB-5 CI-form SUPERSEDED）",
    "snapshot_sha": hashlib.sha256(open(os.path.join(RUN, "consistency_snapshot.py"), "rb").read()).hexdigest(),
    "g3_status": g3, "four_pass": four_pass,
    "dimensions": dims, "validity_cb4": validity, "cb6_distribution": cb6,
    "blocked": {"W36-B": "BLOCKED 共享桥崩 SubmissionStoreError gn004-f702-faceE-20261126-02（F702/模块3 共享账本，非本支线）；S3=14/S2k3=22 未变"},
    "n_table": [
        {"dim": "① CB-6 GOF", "real_n": s2n, "fake_n": "gen理论(不抽)", "target": n_power, "verdict": cb6_status},
        {"dim": "② ranking", "real_n": s2_cov["n"], "target": 30, "verdict": ranking_status},
        {"dim": "③ S3", "real_n": s3_n, "target": 30, "verdict": s3_verdict},
        {"dim": "③ S2k3", "real_n": s2k3_n, "target": 30, "verdict": s2k3_verdict},
        {"dim": "④ failure", "real_n": 30, "target": 30, "verdict": failure["status"]},
        {"dim": "validity(CB-4)", "real_n": len(canvas), "target": 30, "verdict": val_status},
    ],
    "product_conclusion": "NOT_RUN", "claim_level": "gate-only",
    "run_meta": {"utc": os.path.basename(RUN), "pid": os.getpid()},
    "not_claim": "not product/九成/causal.",
}
if g3 == "PASS":
    report["pass_statement"] = "G3 通过（V9 可复现划分；① 单样本 GOF p≥0.05；②③ 决策依赖臂，dense NOT_APPLICABLE；④ 6/6；validity=CB-4 嵌套阶梯）。≠ 产品可用/九成/causal；claim model-conditional。"
else:
    report["gaps"] = [dims[k]["reason"] for k in dims if dims[k]["status"] != "PASS"] + ["③ 阻塞于 W36-B BLOCKED（共享桥崩），S3=14/S2k3=22 需补采至 ≥30 后重判"]
with open(os.path.join(RUN, "w36_g3.json"), "w", encoding="utf-8") as fh:
    json.dump(report, fh, ensure_ascii=False, indent=2)

L = ["# G3 W36（V9 + CB-6 单样本 GOF p 值 + n_power；纯离线）· 非产品结论", "",
     f"> G3_status=**{g3}**；快照 sha={report['snapshot_sha'][:16]}；S2 V9-holdout n={s2n}",
     f"> 证据：test_reports/f38/{os.path.basename(RUN)}/w36_g3.json", ""]
if g3 == "PASS":
    L += ["> **" + report["pass_statement"] + "**", ""]
L += ["## ① CB-6 单样本 GOF（real vs gen 理论 p；MC p 值 + n_power 真模拟）", "",
      f"- real n={s2n}：3-bin 经验 {cb6['p_real_empirical']} vs gen 理论 {cb6['p_gen_theoretical']}",
      f"- **点 TVD={tvd_obs}；蒙特卡洛 H0 单侧 p（B={B}）={p_value}**",
      f"- **n_power（H1 TVD=0.10, power≥0.8 最小 n）= {n_power}**；power 曲线 {power_curve}",
      f"- 判定：n={s2n} vs n_power={n_power} ⇒ **{cb6_status}**",
      "", "## ②③④ + validity", "",
      f"- ② {ranking_status}（{dims['ranking']['reason']}）",
      f"- ③ S3 n={s3_n}⇒**{s3_verdict}**；S2k3 n={s2k3_n}⇒**{s2k3_verdict}**；**W36-B BLOCKED（共享桥崩，gn004-f702-faceE-20261126-02）未补**",
      f"- ④ {failure['status']}（{failure['reason']}）", "",
      "## validity CB-4（V9-holdout S2 canvas；嵌套随机前缀 seed7）", "",
      f"- S0 {s0_cov['point']} UB {s0_cov['wilson_ub']} < full LB {full_cov['wilson_lb']} = {s0_sep}；斜率={round(slope,5)} CI={[vlo,vhi]} >0={slope_pos}；canvas={len(canvas)}",
      f"- **CB-4 validity = {val_status}**", "", "## 四维四值", "", "| 维 | 四值 |", "|---|---|"]
for k in ("distribution", "ranking", "effect", "failure_mode"):
    L.append(f"| {k} | **{dims[k]['status']}** |")
L += ["", ""]
if g3 == "PASS":
    L += ["### 阶段 4 就绪清单", "- 第一代臂集 S0/S1/S2/S3 ready", "- S4 条件外", "- J_FROZEN S-R1..S-R6", "- 新采集 q/成熟/删失/H冻结"]
else:
    L += ["### 精确缺口（含 B BLOCKED）"] + [f"- {x}" for x in report["gaps"]]
L += ["", ""]
with open(os.path.join(E3, "G3_READING_W36.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(L))

print("G3=%s" % g3)
print("① n=%d tvd=%.4f p=%.4f n_power=%s -> %s" % (s2n, tvd_obs, p_value, n_power, cb6_status))
print("   power_curve", power_curve)
print("   3bin real", cb6["p_real_empirical"], "gen", cb6["p_gen_theoretical"])
print("③ S3 n=%d %s ; S2k3 n=%d %s" % (s3_n, s3_verdict, s2k3_n, s2k3_verdict))
print("validity %s slope=%.5f CI=%s canvas=%d" % (val_status, slope, [vlo,vhi], len(canvas)))
print("dims", {k: dims[k]["status"] for k in dims})
print("out", RUN)
