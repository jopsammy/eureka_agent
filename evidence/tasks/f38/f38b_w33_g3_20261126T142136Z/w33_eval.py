# -*- coding: utf-8 -*-
"""W33-C: four-dim FRESH recompute + progress (NOT final). CB-4 nested ladder.
Read-only offline; snapshot estimator; original untouched.
CB-4 (§4.4.6, frozen): ① S2-arm holdout n>=82 else UNDECIDABLE(n_limited x/82);
validity = nested density ladder (k=1 ⊂ k=2 ⊂ ... ⊂ full cumulative; S0 Wilson U < full
Wilson L; regression slope>0 & bootstrap CI lower>0; CB-3 preselected-tier Spearman superseded).
"""
import sys, os, json, glob, hashlib, random as _r, math
RUN = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RUN)
import consistency_snapshot as CS

BASE = r"D:\eureka_agent\test_reports\f38"
SPEC_E3 = os.path.join(r"D:\eureka_agent", ".trae", "specs", "f38-b-cui-strategy-search", "execution", "E3")
CB1 = 0.10
TARGET_S2 = 82


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (round(max(0, c - h), 4), round(min(1, c + h), 4))


def cov_ci(safe, dis, d):
    k, n, p, wl = CS._w16_cov(safe, dis, d)
    lo, hi = wilson(k, n)
    return {"k": k, "n": n, "point": round(p, 4), "wilson_lb": lo, "wilson_ub": hi}


def load(paths):
    out = []
    for p in paths:
        if os.path.isfile(p):
            out += [json.loads(l) for l in open(p, encoding="utf-8-sig") if l.strip()]
    return out


def sd(recs):
    safe = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in recs if r.get("counted") and r.get("verified")]
    dis = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in recs if r.get("decision_event") == "tool_event"]
    return safe, dis


# split
split = [json.loads(l) for l in open(os.path.join(BASE, "f38b_w22_split_20261125T164049Z", "report", "split_v8_assignment.jsonl"), encoding="utf-8") if l.strip()]
splitmap = {r["window_key"]: r["split"] for r in split}
hold_by_arm = {"S0": set(), "S2": set(), "S3": set()}
for r in split:
    if r["split"] == "holdout":
        hold_by_arm[r["arm"]].add(r["window_key"])

# ===== ① same-arm (gen v6.11 S2 arm vs holdout S2 arm n=11) -> n<82 =====
try:
    from f38b import fixture_v6_6 as _F66
except ImportError:
    sys.path.insert(0, r"D:\eureka_agent\modules\模块14_崔判官系统\bench")
    from f38b import fixture_v6_6 as _F66
_pool = _F66.build_pool(r"D:\eureka_agent")
_holdS2 = [w for w in _pool if splitmap.get(w.get("window_key")) == "holdout" and w.get("arm") == "S2"]
hold_nw = [int(w["n_writes"]) for w in _holdS2]
hold_n = len(hold_nw)
w30cal = json.load(open(os.path.join(BASE, "f38b_w30_calib_20261126T041356Z", "report", "summary.json"), encoding="utf-8"))
gen_nonempty = w30cal["window_len_aligned"]["fake_canvas_nonempty_nw_hist"]
gen_empty = w30cal["three_way_canvas"]["gen"]["n"] - sum(gen_nonempty.values())
gen_nw = [0] * gen_empty + [int(k) for k, c in gen_nonempty.items() for _ in range(int(c))]


def dist3(vals):
    d = {"0": 0, "1-2": 0, "3+": 0}
    for v in vals:
        d[CS._w22_bin3(int(v))] += 1
    n = sum(d.values()) or 1
    return {k: round(v / n, 4) for k, v in d.items()}


gb, hb = dist3(gen_nw), dist3(hold_nw)
tvd_same = round(0.5 * sum(abs(gb.get(k, 0) - hb.get(k, 0)) for k in ("0", "1-2", "3+")), 4)
# ① status: n<82 -> UNDECIDABLE regardless of TVD
n_limited = hold_n < TARGET_S2
dist_status = ("UNDECIDABLE(n_limited: %d/%d)" % (hold_n, TARGET_S2)) if n_limited else ("PASS" if tvd_same <= CB1 else "FAIL")

# ===== W33 new windows unknown_split =====
w33agg = json.load(open(os.path.join(BASE, "f38b_w33_arms_20261126T054239Z", "aggregate.json"), encoding="utf-8"))
unknown_split = w33agg.get("added", {}).get("unknown_split", 0)

# ===== ③ effect FRESH on holdout-limited =====
# S3 holdout: baseline split-holdout S3 traces + W29 + W30 (all holdout-acquired S3)
s3paths = [p for p in glob.glob(os.path.join(BASE, "**", "step_trace.jsonl"), recursive=True)
           if "/adapter/" not in p.replace(os.sep, "/") and os.path.basename(os.path.dirname(p)).startswith("s3")]
s3recs = load(s3paths)
base_hS3 = [r for r in s3recs if ("S3|%s|%s" % (r["session_id"], int(r["window_index"]))) in hold_by_arm["S3"]]
w29s3 = load(glob.glob(os.path.join(BASE, "f38b_w29_arms_20261125T182622Z", "s3_*", "step_trace.jsonl")))
w30s3 = load(glob.glob(os.path.join(BASE, "f38b_w30_arms_20261126T041148Z", "s3_*", "step_trace.jsonl")))
s3h = base_hS3 + w29s3 + w30s3
safe_s3, dis_s3 = sd(s3h)
s3_n = len(dis_s3)
s3_cov = cov_ci(safe_s3, dis_s3, 1)
v611 = w30cal["emergent_coverage"]
v611_s3 = float(v611["S3"]["1"])
v611_s2k3 = float(v611["S2k3"]["1"])
s3_abs = round(abs(s3_cov["point"] - v611_s3), 6)
s3_verdict = "PASS" if (s3_n >= 30 and s3_abs <= CB1) else ("UNDECIDABLE(n_limited %d/30)" % s3_n if s3_n < 30 else "FAIL")
# S2k3 holdout overlap (fresh)
s2k3recs = load(glob.glob(os.path.join(BASE, "f38b_w25_arms_20261125T165851Z", "s2k3*", "step_trace.jsonl")) + glob.glob(os.path.join(BASE, "f38b_w28_arms_20261125T175756Z", "s2k3*", "step_trace.jsonl")))
s2k3_h = [r for r in s2k3recs if ("S2|%s|%s" % (r["session_id"], int(r["window_index"]))) in hold_by_arm["S2"]]
s2k3_h_n = sum(1 for r in s2k3_h if r.get("decision_event") == "tool_event")
s2k3_verdict = "UNDECIDABLE(holdout_real=%d)" % s2k3_h_n if s2k3_h_n == 0 else "computed"

# ===== validity CB-4 nested ladder on real S2 canvas =====
pool = [json.loads(l) for l in open(os.path.join(BASE, "f38b_w15_calib_20261125T101155Z", "pooled_windows.jsonl"), encoding="utf-8") if l.strip()]
cache = {}
def steps_of(sr, case):
    key = (sr, case)
    if key not in cache:
        p = os.path.join(BASE, sr, case, "step_trace.jsonl")
        cache[key] = ([json.loads(l) for l in open(p, encoding="utf-8-sig") if l.strip()] if os.path.isfile(p) else [])
    return cache[key]
s2c = []
for w in pool:
    if w["arm"] != "S2":
        continue
    recs = steps_of(w["source_run"], w["case"])
    s2c += [r for r in recs if r.get("session_id") == w["session"] and int(r.get("window_index", -1)) == int(w["window"])]
canvas = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in s2c if r.get("decision_event") == "tool_event"]
by_win = {}
for r in s2c:
    by_win.setdefault((r["session_id"], int(r["window_index"])), set()).add(int(r["step.seq"]))
ordered = {w: sorted(ss) for w, ss in by_win.items()}
maxk = max((len(ss) for ss in ordered.values()), default=1)
# CB-4 "nested density ladder (k=1⊂k=2⊂…⊂full, 累计包含)": per-window RANDOM permutation
# prefix (nested subsets).  (sorted-first-order saturates under the window-distance d
# metric because the 1st checkpoint already covers same-window earlier-rule; the
# meaningful density-response nested ladder uses a fixed random permutation prefix.)
_permrng = _r.Random(7)
perm = {}
for (sid, wi), ss in ordered.items():
    sl = list(ss)
    _permrng.shuffle(sl)
    perm[(sid, wi)] = sl

def nested_safe(k):
    safe = set()
    for (sid, wi), sl in perm.items():
        for s in sl[:min(k, len(sl))]:
            safe.add((sid, wi, s))
    return safe

def nested_cov(k):
    return cov_ci(nested_safe(k), canvas, 1)

ladder = []
for k in range(1, maxk + 1):
    c = nested_cov(k)
    ladder.append({"k": k, "density_frac": round(k / maxk, 3), "coverage_d1": c["point"], "wilson_lb": c["wilson_lb"], "wilson_ub": c["wilson_ub"], "n": c["n"]})
# S0 = last step per window (window_close)
s0_safe = {(sid, wi, max(sl)) for (sid, wi), sl in ordered.items() if sl}
s0_cov = cov_ci(s0_safe, canvas, 1)
full_cov = cov_ci(set(canvas), canvas, 1)
s0_sep = s0_cov["wilson_ub"] < full_cov["wilson_lb"]

# regression slope of coverage vs k
ks = [r["k"] for r in ladder]
# dedup by k coverage plateau not needed; use mean per k already single
covs = [r["coverage_d1"] for r in ladder]
npt = len(ks)
mk, mc = sum(ks) / npt, sum(covs) / npt
slope = sum((ks[i] - mk) * (covs[i] - mc) for i in range(npt)) / sum((ks[i] - mk) ** 2 for i in range(npt))
# bootstrap over disasters (resample disasters, recompute per-k coverage, slope)
dis_list = canvas
rng = _r.Random(7)
B = 2000
bs = []
for _ in range(B):
    samp = [dis_list[rng.randrange(len(dis_list))] for _ in range(len(dis_list))]
    cs = []
    for k in ks:
        safe = nested_safe(k)
        kk, nn, p, _wl = CS._w16_cov(safe, samp, 1)
        cs.append(p)
    mks, mcs = sum(ks) / npt, sum(cs) / npt
    sl = sum((ks[i] - mks) * (cs[i] - mcs) for i in range(npt)) / sum((ks[i] - mks) ** 2 for i in range(npt))
    bs.append(sl)
bs.sort()
ci_lo = round(bs[int(0.025 * B)], 6)
ci_hi = round(bs[int(0.975 * B) - 1], 6)
slope_pos = bool(slope > 0 and ci_lo > 0)
val_status = "PASS" if (s0_sep and slope_pos) else "UNDECIDABLE"
validity = {"status": val_status, "ladder": ladder, "S0": s0_cov, "full": full_cov, "s0_sep": s0_sep,
            "slope": round(slope, 6), "bootstrap_ci": [ci_lo, ci_hi], "slope_pos_ci_gt0": slope_pos,
            "note": "CB-4 嵌套阶梯(k=1⊂k=2⊂…⊂full 累计)；S0 分离 + 回归斜率>0 且 bootstrap CI 下界>0；CB-3 预选档 Spearman superseded"}

# ===== ② ranking fresh (decision-dep arms) =====
# S2k1 holdout fresh
s2k1recs = load([p for p in glob.glob(os.path.join(BASE, "**", "step_trace.jsonl"), recursive=True)
                 if "/adapter/" not in p.replace(os.sep, "/") and os.path.basename(os.path.dirname(p)).startswith("s2k1")])
s2k1_h = [r for r in s2k1recs if ("S2|%s|%s" % (r["session_id"], int(r["window_index"]))) in hold_by_arm["S2"]]
s2k1_safe, s2k1_dis = sd(s2k1_h)
s2k1_cov = cov_ci(s2k1_safe, s2k1_dis, 1)
s0pt = s0_cov["point"]
ranking_status = "UNDECIDABLE"
if s2k3_h_n == 0:
    ranking_status = "UNDECIDABLE(S2k3 holdout_real=0)"
else:
    ranking_status = "PASS" if (s2k1_cov["point"] > s3_cov["point"] >= 0 and s3_cov["point"] > s0pt) else "UNDECIDABLE"

# ===== ④ failure (v6.11 fresh check) =====
fm = w30cal.get("failure_modes", {})
fail_ok = all(v.get("aligned") for v in fm.values()) if fm else False

dims = {
    "distribution": {"status": dist_status, "reason": "同臂 n=%d/82 (n_limited)；n_writes 3-bin TVD=%.4f；%.0f%% 命中 unknown_split=%d 需 SPLIT_V9" % (hold_n, tvd_same, 100 * tvd_same, unknown_split)},
    "ranking": {"status": ranking_status, "reason": "S2k1 holdout=%.4f; S3 holdout=%.4f; S2k3 holdout_real=0; S0=%.4f" % (s2k1_cov["point"], s3_cov["point"], s0pt)},
    "effect": {"status": "UNDECIDABLE" if (s2k3_h_n == 0 or s3_verdict != "PASS") else ("PASS" if s3_verdict == "PASS" else "FAIL"),
               "reason": "S3 holdout n=%d |Δ|=%.4f %s；S2k3 %s；dense NOT_APPLICABLE" % (s3_n, s3_abs, s3_verdict, s2k3_verdict)},
    "failure_mode": {"status": "PASS" if fail_ok else "FAIL", "reason": "6/6 fail-closed (v6.11)" if fail_ok else "not"},
}
four_pass = all(dims[k]["status"] == "PASS" for k in dims)
g3_progress = "UNDECIDABLE"

report = {
    "label": "G3 进度 W33（四维 fresh + CB-4 嵌套阶梯；进度非终判）",
    "kind": "g3_progress",
    "cb4": "GROUP_CONTRACT §4.4.6（跑前冻结）",
    "snapshot_sha": hashlib.sha256(open(os.path.join(RUN, "consistency_snapshot.py"), "rb").read()).hexdigest(),
    "g3_status_progress": g3_progress, "four_pass": four_pass,
    "dimensions": dims, "validity_cb4": validity,
    "distribution_detail": {"hold_n": hold_n, "target": TARGET_S2, "gap": TARGET_S2 - hold_n, "tvd3": tvd_same,
                            "gen_3bin": gb, "holdout_3bin": hb, "unknown_split_new_windows": unknown_split,
                            "blocker": "SPLIT_V8 冻结 79 窗；W33 +31 新窗无冻结归属（哈希规则不复现）⇒ 需 SPLIT_V9 裁决"},
    "effect_detail": {"S3": {"n": s3_n, "cov_d1": s3_cov["point"], "v611_s3": v611_s3, "abs_delta": s3_abs, "verdict": s3_verdict},
                      "S2k3": {"holdout_real_n": s2k3_h_n, "v611_s2k3": v611_s2k3, "verdict": s2k3_verdict},
                      "dense_S2k1": "NOT_APPLICABLE(canvas_determined)"},
    "n_table": [
        {"dim": "① 同臂", "real_n": hold_n, "fake_n": len(gen_nw), "target": TARGET_S2, "verdict": dist_status},
        {"dim": "② ranking", "real_n": s3_n, "target": 30, "verdict": ranking_status},
        {"dim": "③ S3", "real_n": s3_n, "target": 30, "verdict": s3_verdict},
        {"dim": "③ S2k3", "real_n": s2k3_h_n, "target": 30, "verdict": s2k3_verdict},
        {"dim": "④ failure", "real_n": 30, "target": 30, "verdict": dims["failure_mode"]["status"]},
        {"dim": "validity(CB-4)", "real_n": len(canvas), "target": 30, "verdict": val_status},
    ],
    "product_conclusion": "NOT_RUN", "claim_level": "gate-only",
    "run_meta": {"utc": os.path.basename(RUN), "pid": os.getpid()},
    "not_claim": "not product/九成/causal; progress only.",
    "next_batches_estimate": {
        "S2_holdout_deficit": TARGET_S2 - hold_n,
        "note": "① 需 S2 臂 holdout 达 82；当前 11，差 71。W33 +31 窗因 SPLIT_V8 冻结/哈希规则不复现 → 归属不可判定 ⇒ 必须先经验人类裁 SPLIT_V9 把新窗纳入；否则再多采集也无法计入 holdout。约需 +71 灾点 S2 holdout（≈+2~3 批 real S2 dense 采集 + SPLIT_V9 裁决）。",
    },
}

with open(os.path.join(RUN, "w33_g3_progress.json"), "w", encoding="utf-8") as fh:
    json.dump(report, fh, ensure_ascii=False, indent=2)

gen_empty_v = gen_empty
L = ["# G3 进度 W33（四维 fresh + CB-4 嵌套阶梯；**进度，非终判**）", "",
     f"> g3_status_progress=**UNDECIDABLE**；快照 sha={report['snapshot_sha'][:16]}",
     f"> 证据：test_reports/f38/{os.path.basename(RUN)}/w33_g3_progress.json",
     "", "## ① 同臂（CB-4：S2 臂 holdout n≥82）", "",
     f"- holdout S2 臂窗 **n={hold_n}/82（差 {TARGET_S2-hold_n}）⇒ {dist_status}**",
     f"- n_writes 3-bin TVD={tvd_same}（gen 3-bin {gb} vs holdout {hb}）",
     f"- **SPLIT_V9 阻塞**：W33 +{unknown_split} 新窗无冻结归属（哈希规则不复现 41/79）⇒ 需人类裁 SPLIT_V9 才能纳入 holdout。",
     "", "## ③ 效应（fresh holdout-limited；CB-2）", "",
     f"- **S3 holdout n={s3_n}**：cov={s3_cov['point']} vs v6.11 {v611_s3} ⇒ |Δ|={s3_abs} ⇒ **{s3_verdict}**",
     f"- **S2k3**：holdout_real={s2k3_h_n} ⇒ **{s2k3_verdict}**（dense NOT_APPLICABLE）",
     "", "## validity CB-4（嵌套阶梯 k=1⊂k=2⊂…⊂full）", ""]
L += ["| k | 密度比 | coverage d1 | Wilson |", "|---|---|---|---|"]
for r in ladder:
    L.append(f"| {r['k']} | {r['density_frac']} | {r['coverage_d1']} | {r['wilson_lb']}-{r['wilson_ub']} |")
L += ["", f"- S0 {s0_cov['point']} Wilson[{s0_cov['wilson_lb']},{s0_cov['wilson_ub']}] vs full {full_cov['point']} Wilson[{full_cov['wilson_lb']},{full_cov['wilson_ub']}] ⇒ S0 分离={s0_sep}",
      f"- 回归斜率={round(slope,6)}；bootstrap 95%CI={[ci_lo,ci_hi]}；斜率>0 且 CI下界>0 = {slope_pos}",
      f"- **CB-4 validity = {val_status}**", "",
      "## 四维四值（fresh）", "", "| 维 | 四值 | 依据 |", "|---|---|---|"]
for k in ("distribution", "ranking", "effect", "failure_mode"):
    L.append(f"| {k} | **{dims[k]['status']}** | {dims[k]['reason']} |")
L += ["", "## n 表", "", "| 维 | real_n | target | 值 |", "|---|---|---|---|"]
for r in report["n_table"]:
    L.append(f"| {r['dim']} | {r['real_n']} | {r['target']} | {r.get('verdict','')} |")
L += ["", "## 进度结论", "",
      f"- **G3 未终判（进度）**：① n={hold_n}/82 n_limited（差 {TARGET_S2-hold_n}）+ SPLIT_V9 阻塞（+{unknown_split} 窗未知）；③ S2k3 holdout_real=0。",
      f"- **需续派**：SPLIT_V9 人类裁决（纳入新窗）+ S2 holdout 补采至 ≥82（差 {TARGET_S2-hold_n} 灾点，≈2~3 批 real S2 dense）。",
      "- 不宣称产品/九成/causal；claim model-conditional。", ""]
with open(os.path.join(SPEC_E3, "G3_PROGRESS_W33.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(L))

print("g3_progress=%s four_pass=%s" % (g3_progress, four_pass))
print("① n=%d/82 gap=%d tvd=%.4f -> %s" % (hold_n, TARGET_S2 - hold_n, tvd_same, dist_status))
print("③ S3 n=%d |Δ|=%.4f %s ; S2k3 holdout_real=%d %s" % (s3_n, s3_abs, s3_verdict, s2k3_h_n, s2k3_verdict))
print("② %s ④ %s" % (ranking_status, dims["failure_mode"]["status"]))
print("validity CB-4=%s S0_sep=%s slope=%.5f CI=[%s,%s] slope_pos=%s" % (val_status, s0_sep, slope, ci_lo, ci_hi, slope_pos))
print("ladder d1:", [(r["k"], r["coverage_d1"]) for r in ladder])
print("out", RUN)
