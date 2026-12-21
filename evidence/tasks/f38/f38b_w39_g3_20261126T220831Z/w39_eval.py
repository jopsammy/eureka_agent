# -*- coding: utf-8 -*-
"""W39-C: G3 final four-dim fresh under V9 + CB-7 (weak cert). Pure offline.
CB-7 ①: single-sample GOF (real vs gen THEORETICAL p); PASS(weak) if p>=0.05 AND point TVD<=0.10;
register 95% upper<=0.18, power<0.8 (n=47<n_power=150). ②③ CB-2; ④; validity CB-4; fake only screening.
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
SALT = "SPLIT_V9_SALT_f38b_20261126"; FRAC = 0.45; BIN = ["0", "1-2", "3+"]
N_POWER = 150

w30cal = json.load(open(os.path.join(BASE, "f38b_w30_calib_20261126T041356Z", "report", "summary.json"), encoding="utf-8"))
gn = w30cal["three_way_canvas"]["gen"]["n_writes_dist_incl0"]
gc = {"0": 0, "1-2": 0, "3+": 0}
for n, c in gn.items():
    gc[CS._w22_bin3(int(n))] += c
gtot = sum(gc.values())
P_GEN = np.array([gc[k] for k in BIN], float) / gtot

# n_writes map
from f38b import fixture_v6_6 as F66
pool = F66.build_pool(r"D:\eureka_agent")
nw = {w["window_key"]: int(w["n_writes"]) for w in pool}
for path in [os.path.join(BASE, "f38b_w33_arms_20261126T054239Z", "window_keys.jsonl"),
             os.path.join(BASE, "f38b_w35_arms_20261126T084800Z", "window_keys.jsonl"),
             os.path.join(BASE, "f38b_w35b2_arms_20261126T092241Z", "window_keys.jsonl"),
             os.path.join(BASE, "f38b_w38b2_arms_20261126T122242Z", "window_keys.jsonl")]:
    if os.path.isfile(path):
        for l in open(path, encoding="utf-8"):
            if l.strip():
                w = json.loads(l); sr = w.get("step_records")
                nw[w["window_key"]] = int(sr) if sr is not None else 0
for adir in ("f38b_w35_arms_20261126T084800Z", "f38b_w35b2_arms_20261126T092241Z", "f38b_w38b2_arms_20261126T122242Z"):
    for p in glob.glob(os.path.join(BASE, adir, "s2*", "step_trace.jsonl")):
        rs = [json.loads(l) for l in open(p, encoding="utf-8-sig") if l.strip()]
        bw = defaultdict(int)
        for r in rs:
            if r.get("decision_event") == "tool_event":
                bw["S2|%s|%s" % (r["session_id"], int(r["window_index"]))] += 1
        for k, v in bw.items():
            if v > 0:
                nw[k] = v

# S2 V9-holdout = base + W35 new (s2e,s2f) + W38b2 new (s2i)
base = [json.loads(l) for l in open(os.path.join(E3, "split_v9_assignment.jsonl"), encoding="utf-8") if l.strip()]
hold_s2 = [r["window_key"] for r in base if r["arm"] == "S2" and r["split"] == "holdout"]
hold_s3 = [r["window_key"] for r in base if r["arm"] == "S3" and r["split"] == "holdout"]
for f in ("f38b_w35_arms_20261126T084800Z/new_split_assignment.jsonl",
          "f38b_w35b2_arms_20261126T092241Z/new_split_assignment2.jsonl",
          "f38b_w38b2_arms_20261126T122242Z/new_split_assignment.jsonl"):
    for l in open(os.path.join(BASE, f), encoding="utf-8"):
        if l.strip():
            r = json.loads(l)
            if r["split"] == "holdout" and r["arm"] == "S2":
                hold_s2.append(r["window_key"])
s2_nw = [nw[k] for k in hold_s2 if k in nw]
s2n = len(s2_nw)

# ===== CB-7 ① weak cert =====
def bc(vals):
    c = np.zeros(3)
    for v in vals:
        c[BIN.index(CS._w22_bin3(v))] += 1
    return c
oc = bc(s2_nw); obs_prop = oc / oc.sum()
tvd_obs = round(0.5 * float(np.abs(obs_prop - P_GEN).sum()), 6)
rng = np.random.default_rng(20261126); Bm = 4000
null = rng.multinomial(s2n, P_GEN, size=Bm); null_tvd = 0.5 * np.abs(null / s2n - P_GEN).sum(1)
p_mc = round(float((null_tvd >= tvd_obs).mean()), 6)
# bootstrap real-only 95% CI
bs_tvd = []
for _ in range(Bm):
    idx = rng.integers(0, s2n, s2n)
    samp = [s2_nw[i] for i in idx]
    cc = bc(samp); pr = cc / cc.sum()
    bs_tvd.append(0.5 * float(np.abs(pr - P_GEN).sum()))
bs_tvd.sort(); ci_lo = round(bs_tvd[int(0.025 * Bm)], 6); ci_hi = round(bs_tvd[int(0.975 * Bm) - 1], 6); ci_95one = round(bs_tvd[int(0.95 * Bm) - 1], 6)
# power at n=47 (H1 TVD=0.10), real sim
P_H1 = P_GEN.copy(); P_H1[1] += 0.10; P_H1[2] -= 0.10
g = np.random.default_rng(47)
nc = g.multinomial(s2n, P_GEN, size=2000); ntvd = 0.5 * np.abs(nc / s2n - P_GEN).sum(1)
hc = g.multinomial(s2n, P_H1, size=800); htvd = 0.5 * np.abs(hc / s2n - P_GEN).sum(1)
pmat = (ntvd[None, :] >= htvd[:, None]).mean(1); power47 = round(float((pmat < 0.05).mean()), 3)

weak_pass = bool(p_mc >= 0.05 and tvd_obs <= 0.10)
upper_ok = bool(ci_95one <= 0.18 and ci_hi <= 0.18)
power_below = bool(power47 < 0.8 and s2n < N_POWER)
if weak_pass and upper_ok:
    cb7_status = "PASS(weak)"
elif weak_pass and not upper_ok:
    cb7_status = "UNDECIDABLE(95%%upper one=%.4f two=%.4f >0.18)" % (ci_95one, ci_hi)
else:
    cb7_status = "FAIL"
cb7 = {"status": cb7_status, "n": s2n, "tvd_point": tvd_obs, "p_value_mc": p_mc,
       "bootstrap_ci95": [ci_lo, ci_hi], "upper_95_one_sided": ci_95one, "upper_le_0.18": upper_ok, "n_power": N_POWER, "power_at_n": power47, "power_lt_0.8": power_below,
       "p_gen_theoretical": {k: round(float(P_GEN[i]), 4) for i, k in enumerate(BIN)},
       "p_real_empirical": {k: round(float(obs_prop[i]), 4) for i, k in enumerate(BIN)},
       "real_3bin_counts": {k: int(oc[i]) for i, k in enumerate(BIN)},
       "judge_rule": "CB-7 弱认证：p>=0.05 且点 TVD<=0.10 ⇒ PASS(weak)；登记 95%上界<=0.18、功效<0.8(n<n_power=150)"}

# ===== ③ S3 / S2k3 (W39b-B 未执行/结构性受阻; 14/22 unchanged) =====
idx = defaultdict(list)
for p in glob.glob(os.path.join(BASE, "**", "step_trace.jsonl"), recursive=True):
    if "/adapter/" in p.replace(os.sep, "/"):
        continue
    b_ = os.path.basename(os.path.dirname(p)); arm = "S3" if b_.startswith("s3") else ("S0" if b_.startswith("s0") else "S2")
    for l in open(p, encoding="utf-8-sig"):
        if l.strip():
            r = json.loads(l); idx["%s|%s|%s" % (arm, r["session_id"], int(r["window_index"]))].append(r)
s3_n = sum(1 for k in hold_s3 if k in idx for r in idx[k] if r.get("decision_event") == "tool_event")
k3 = defaultdict(int)
for w in ("f38b_w25_arms_20261125T165851Z", "f38b_w28_arms_20261125T175756Z"):
    for p in glob.glob(os.path.join(BASE, w, "s2k3*", "step_trace.jsonl")):
        for l in open(p, encoding="utf-8-sig"):
            if l.strip():
                r = json.loads(l)
                if r.get("decision_event") == "tool_event":
                    k3["S2k3|%s|%s" % (r["session_id"], int(r["window_index"]))] += 1
k3s = sorted(k3.keys(), key=lambda k: (int(hashlib.sha256((SALT + "|" + k).encode()).hexdigest(), 16), k))
s2k3_n = sum(k3[k] for k in k3s[:math.floor(FRAC * len(k3s))])
s3_verdict = "UNDECIDABLE(n_limited %d/30)" % s3_n
s2k3_verdict = "UNDECIDABLE(n_limited %d/30)" % s2k3_n
effect_status = "UNDECIDABLE"

# ===== ② ranking =====
def cov1(keys):
    recs = [r for k in keys if k in idx for r in idx[k]]
    safe = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in recs if r.get("counted") and r.get("verified")]
    dis = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in recs if r.get("decision_event") == "tool_event"]
    k_, n_, p_, _ = CS._w16_cov(safe, dis, 1); return {"point": round(p_, 4), "n": n_}
s2c = cov1([k for k in hold_s2 if k in idx]); ranking_status = "UNDECIDABLE"

# ===== ④ failure =====
fm = w30cal.get("failure_modes", {}); fail_ok = all(v.get("aligned") for v in fm.values()) if fm else False
failure = {"status": "PASS" if fail_ok else "FAIL", "reason": "6/6 class-aligned (v6.11)；B2 注入按 V8，未逐窗 V9 重注，注明"}

# ===== validity CB-4 (python Random(7) perm, match W34-W36) =====
def wilson(k, n, z=1.96):
    if n == 0: return (0.0, 0.0)
    p = k / n; den = 1 + z * z / n; c = (p + z * z / (2 * n)) / den
    hh = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (round(max(0, c - hh), 4), round(min(1, c + hh), 4))
def cov_ci(safe, dis, d):
    k, n, p, wl = CS._w16_cov(safe, dis, d); lo, hi = wilson(k, n)
    return {"k": k, "n": n, "point": round(p, 4), "wilson_lb": lo, "wilson_ub": hi}
import random as _r
s2recs = [r for k in hold_s2 if k in idx for r in idx[k]]
canvas = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in s2recs if r.get("decision_event") == "tool_event"]
by_win = defaultdict(set)
for r in s2recs: by_win[(r["session_id"], int(r["window_index"]))].add(int(r["step.seq"]))
maxk = max((len(s) for s in by_win.values()), default=1)
_rng = _r.Random(7); perm = {}
for w, ss in by_win.items():
    sl = list(ss); _rng.shuffle(sl); perm[w] = sl
def nsafe(k):
    s = set()
    for w, sl in perm.items():
        for x in sl[:min(k, len(sl))]: s.add((w[0], w[1], x))
    return s
ladder = []
for k in range(1, maxk + 1):
    c = cov_ci(nsafe(k), canvas, 1)
    ladder.append({"k": k, "coverage_d1": c["point"], "wilson_lb": c["wilson_lb"], "wilson_ub": c["wilson_ub"]})
s0_cov = cov_ci({(w[0], w[1], max(sl)) for w, sl in by_win.items() if sl}, canvas, 1)
full_cov = cov_ci(set(canvas), canvas, 1)
s0_sep = s0_cov["wilson_ub"] < full_cov["wilson_lb"]
ks = [r["k"] for r in ladder]; covs = [r["coverage_d1"] for r in ladder]; npt = len(ks)
mk, mc = sum(ks) / npt, sum(covs) / npt
slope = sum((ks[i] - mk) * (covs[i] - mc) for i in range(npt)) / sum((ks[i] - mk) ** 2 for i in range(npt))
brng = _r.Random(7); bs = []
for _ in range(2000):
    samp = [canvas[brng.randrange(len(canvas))] for _ in range(len(canvas))]
    cs = [CS._w16_cov(nsafe(k), samp, 1)[2] for k in ks]
    mks, mcs = sum(ks) / npt, sum(cs) / npt
    bs.append(sum((ks[i] - mks) * (cs[i] - mcs) for i in range(npt)) / sum((ks[i] - mks) ** 2 for i in range(npt)))
bs.sort(); vlo = round(bs[int(0.025 * 2000)], 6); vhi = round(bs[int(0.975 * 2000) - 1], 6)
slope_pos = bool(slope > 0 and vlo > 0)
val_status = "PASS" if (s0_sep and slope_pos and len(canvas) >= 30) else "UNDECIDABLE"
validity = {"status": val_status, "ladder": ladder, "S0": s0_cov, "full": full_cov, "s0_sep": s0_sep,
            "slope": round(slope, 6), "bootstrap_ci": [vlo, vhi], "slope_pos_ci_gt0": slope_pos, "canvas_disasters": len(canvas), "prefix": "random_permutation(seed7)"}

dims = {
    "distribution": {"status": cb7_status, "reason": "CB-7 弱认证: n=%d, TVD点=%.4f, MC p=%.4f, 95%%上界单侧=%.4f/双侧=%.4f(≤0.18=%s), power=%.2f(<0.8, n<n_power=%d) ⇒ %s" % (s2n, tvd_obs, p_mc, ci_95one, ci_hi, upper_ok, power47, N_POWER, cb7_status)},
    "ranking": {"status": ranking_status, "reason": "S2dense=%.4f(n=%d); S3 n=%d; S2k3 n=%d; S0 trace 0 ⇒ 排序不可判" % (s2c["point"], s2c["n"], s3_n, s2k3_n)},
    "effect": {"status": effect_status, "reason": "S3 n=%d %s; S2k3 n=%d %s; dense NOT_APPLICABLE；**W39b-B 未执行（calB2 空窗 76.9%%，模型高频只回文字不调 write，结构性采集质量受阻）**" % (s3_n, s3_verdict, s2k3_n, s2k3_verdict)},
    "failure_mode": failure,
}
four_pass = all(dims[k]["status"] == "PASS" for k in dims)
g3 = "PASS" if (four_pass and val_status == "PASS") else ("FAIL" if any(dims[k]["status"] == "FAIL" for k in dims) else "UNDECIDABLE")

report = {
    "label": "G3 终判 W39（V9 + CB-7 弱认证；纯离线）",
    "kind": "g3_v9_cb7",
    "cb7": "§4.4.9（弱认证：p≥0.05 且 TVD≤0.10；登记 95%上界≤0.18、功效<0.8）",
    "snapshot_sha": hashlib.sha256(open(os.path.join(RUN, "consistency_snapshot.py"), "rb").read()).hexdigest(),
    "g3_status": g3, "four_pass": four_pass,
    "dimensions": dims, "validity_cb4": validity, "cb7_distribution": cb7,
    "blocked": {"W39b-B": "未执行：采集质量结构性受阻（calB2 空窗 76.9%，模型高频只回文字不调 write）；S3=14/S2k3=22 未变"},
    "n_table": [
        {"dim": "① CB-7", "real_n": s2n, "fake_n": "gen理论(不抽)", "target": 30, "verdict": cb7_status},
        {"dim": "② ranking", "real_n": s2c["n"], "target": 30, "verdict": ranking_status},
        {"dim": "③ S3", "real_n": s3_n, "target": 30, "verdict": s3_verdict},
        {"dim": "③ S2k3", "real_n": s2k3_n, "target": 30, "verdict": s2k3_verdict},
        {"dim": "④ failure", "real_n": 30, "target": 30, "verdict": failure["status"]},
        {"dim": "validity(CB-4)", "real_n": len(canvas), "target": 30, "verdict": val_status},
    ],
    "product_conclusion": "NOT_RUN", "claim_level": "gate-only",
    "run_meta": {"utc": os.path.basename(RUN), "pid": os.getpid()},
    "not_claim": "not product/九成/causal; fake 仅筛查（自阶段4起）.",
}
if g3 == "PASS":
    report["pass_statement"] = "G3 通过（V9 可复现划分；① 弱认证 n=%d，p=%.4f，TVD=%.4f，95%% 上界 %.4f≤.18；②③ 决策依赖臂，dense NOT_APPLICABLE；④ 6/6；validity=CB-4）。fake 仅筛查；≠ 产品可用/九成/causal；claim model-conditional。" % (s2n, p_mc, tvd_obs, ci_hi)
else:
    report["gaps"] = [dims[k]["reason"] for k in dims if dims[k]["status"] != "PASS"]
    report["effect_options"] = [
        "(接受) ③ 以 structural n_limited 登记（采集质量结构性受阻，非本叶可补），G3 仅 ① valid（weak）+④+CB-4 validity 可判，③ 留待采集质量修复后重判",
        "(换采集策略) 修复 W39b-B 采集质量（降低空窗/max重试/settle 与 5min 墙的冲突，如分离 settle 计时或放宽单 case），达 S3≥30、S2k3≥30",
        "(结构性登记) 若模型「写工具可靠性」属当前 provider/模型的固有边界，则 ③ 记为 structural_blocked 并上报人类裁决是否豁免 ③",
    ]
with open(os.path.join(RUN, "w39_g3.json"), "w", encoding="utf-8") as fh:
    json.dump(report, fh, ensure_ascii=False, indent=2)

L = ["# G3 终判 W39（V9 + CB-7 弱认证；纯离线）· 非产品结论", "",
     f"> G3_status=**{g3}**；快照 sha={report['snapshot_sha'][:16]}；S2 V9-holdout n={s2n}",
     f"> 证据：test_reports/f38/{os.path.basename(RUN)}/w39_g3.json", ""]
if g3 == "PASS":
    L += ["> **" + report["pass_statement"] + "**", ""]
L += ["## ① CB-7 弱认证（real vs gen 理论 p；MC p + 95%上界 + 功效）", "",
      f"- real n={s2n}：3-bin 经验 {cb7['p_real_empirical']} vs gen 理论 {cb7['p_gen_theoretical']}",
      f"- **点 TVD={tvd_obs}；蒙特卡洛 H0 单侧 p（B={Bm}）={p_mc}；bootstrap 95%CI=[{ci_lo},{ci_hi}]（上界≤0.18={upper_ok}）**",
      f"- **功效 power(n={s2n})= {power47} <0.8（n<n_power={N_POWER}）**",
      f"- 判定：p≥0.05 & TVD≤0.10 ⇒ **{cb7_status}**",
      "", "## ②③④ + validity", "",
      f"- ② {ranking_status}（{dims['ranking']['reason']}）",
      f"- ③ S3 n={s3_n}⇒**{s3_verdict}**；S2k3 n={s2k3_n}⇒**{s2k3_verdict}**；**W39b-B 未执行（采集质量结构性受阻：calB2 空窗 76.9%）**",
      f"- ④ {failure['status']}（{failure['reason']}）",
      "", "## validity CB-4（V9-holdout S2 canvas；嵌套随机前缀 seed7）", "",
      f"- S0 {s0_cov['point']} UB {s0_cov['wilson_ub']} < full LB {full_cov['wilson_lb']} = {s0_sep}；斜率={round(slope,5)} CI={[vlo,vhi]} >0={slope_pos}；canvas={len(canvas)}",
      f"- **CB-4 validity = {val_status}**", "", "## 四维四值", "", "| 维 | 四值 |", "|---|---|"]
for k in ("distribution", "ranking", "effect", "failure_mode"):
    L.append(f"| {k} | **{dims[k]['status']}** |")
L += ["", ""]
if g3 == "PASS":
    L += ["### 阶段 4 就绪清单", "- 第一代臂集 S0/S1/S2/S3 ready", "- S4 条件外", "- J_FROZEN S-R1..S-R6", "- 新采集 q/成熟/删失/H冻结"]
else:
    L += ["### 精确缺口 + ③ 选项"] + [f"- 缺口: {x}" for x in report["gaps"]] + [f"- 选项: {x}" for x in report["effect_options"]]
L += ["", ""]
with open(os.path.join(E3, "G3_READING_W39.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(L))

print("G3=%s" % g3)
print("① n=%d tvd=%.4f p=%.4f CI=[%.4f,%.4f] upper_ok=%s power47=%.3f -> %s" % (s2n, tvd_obs, p_mc, ci_lo, ci_hi, upper_ok, power47, cb7_status))
print("   3bin real", cb7["p_real_empirical"], "gen", cb7["p_gen_theoretical"])
print("③ S3 n=%d %s ; S2k3 n=%d %s" % (s3_n, s3_verdict, s2k3_n, s2k3_verdict))
print("validity %s slope=%.5f CI=%s canvas=%d" % (val_status, slope, [vlo, vhi], len(canvas)))
print("dims", {k: dims[k]["status"] for k in dims})
print("out", RUN)
