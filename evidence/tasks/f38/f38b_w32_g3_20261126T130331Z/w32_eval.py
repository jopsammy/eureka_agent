# -*- coding: utf-8 -*-
"""W32-B/C: CB-3 same-arm ① + density-response validity + G3 final.
Read-only offline; snapshot estimator; original untouched.
CB-3 (frozen pre-run): ① same-arm (gen v6.11 S2-arm canvas vs holdout S2-arm windows);
validity = density-response (S0 Wilson U < dense Wilson L; random tiers {1,2,3,4,full}
monotone non-decreasing + Spearman rho>=0.8 + lowest/highest Wilson non-overlap);
does NOT require oracle>random strict.
"""
import sys, os, json, glob, hashlib, random as _r, math
RUN = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RUN)
import consistency_snapshot as CS

BASE = r"D:\eureka_agent\test_reports\f38"
SPEC_E3 = os.path.join(r"D:\eureka_agent", ".trae", "specs", "f38-b-cui-strategy-search", "execution", "E3")
TARGET = 30
CB1 = 0.10


def wilson_ci(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt((p * (1 - p) / n + z * z / (4 * n * n))) / den
    return (round(max(0, c - h), 4), round(min(1, c + h), 4))


def cov_ci(safe, dis, d):
    k, n, p, wl = CS._w16_cov(safe, dis, d)
    lo, hi = wilson_ci(k, n)
    return {"k": k, "n": n, "point": round(p, 4), "wilson_lb": lo, "wilson_ub": hi}


def spearman(xs, ys):
    def rank(v):
        s = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(v):
            j = i
            while j + 1 < len(v) and v[s[j + 1]] == v[s[i]]:
                j += 1
            avg = (i + j) / 2 + 1
            for k in range(i, j + 1):
                r[s[k]] = avg
            i = j + 1
        return r
    rx, ry = rank(xs), rank(ys)
    n = len(xs)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((rx[i] - mx) * (ry[i] - my) for i in range(n))
    dx = math.sqrt(sum((rx[i] - mx) ** 2 for i in range(n)))
    dy = math.sqrt(sum((ry[i] - my) ** 2 for i in range(n)))
    return round(num / (dx * dy), 4) if dx * dy else 0.0


# ===== ① same-arm: gen v6.11 S2-arm canvas vs holdout S2-arm windows =====
split = [json.loads(l) for l in open(os.path.join(BASE, "f38b_w22_split_20261125T164049Z", "report", "split_v8_assignment.jsonl"), encoding="utf-8") if l.strip()]
holdS2 = {r["window_key"] for r in split if r["split"] == "holdout" and r["arm"] == "S2"}
splitmap = {r["window_key"]: r["split"] for r in split}
# AUTHORITATIVE: fixture_v6_6.build_pool is the split_v8 source (per-window n_writes/tools/per_write)
try:
    from f38b import fixture_v6_6 as _F66
except ImportError:
    sys.path.insert(0, r"D:\eureka_agent\modules\模块14_崔判官系统\bench")
    from f38b import fixture_v6_6 as _F66
_pool = _F66.build_pool(r"D:\eureka_agent")
_holdS2 = [w for w in _pool if splitmap.get(w.get("window_key")) == "holdout" and w.get("arm") == "S2"]
hold_nw = {w["window_key"]: int(w["n_writes"]) for w in _holdS2}
hold_nw_vals = list(hold_nw.values())
hold_n = len(hold_nw_vals)
hold_tools = [int(w.get("tools", 0)) for w in _holdS2]
hold_cost = [round(float(w.get("per_write", 0)) * int(w.get("n_writes", 0)), 1) for w in _holdS2]
# gen S2-arm canvas nw (incl empty)
w30cal = json.load(open(os.path.join(BASE, "f38b_w30_calib_20261126T041356Z", "report", "summary.json"), encoding="utf-8"))
gen_nonempty = w30cal["window_len_aligned"]["fake_canvas_nonempty_nw_hist"]
gen_pool_n = w30cal["three_way_canvas"]["gen"]["n"]
gen_empty = gen_pool_n - sum(gen_nonempty.values())
gen_nw_vals = [0] * gen_empty + [int(k) for k, c in gen_nonempty.items() for _ in range(int(c))]


def dist3(vals):
    d = {"0": 0, "1-2": 0, "3+": 0}
    for v in vals:
        d[CS._w22_bin3(int(v))] += 1
    return d


def to_p(d):
    n = sum(d.values()) or 1
    return {k: v / n for k, v in d.items()}


g3b, h3b = to_p(dist3(gen_nw_vals)), to_p(dist3(hold_nw_vals))
tvd_same = round(0.5 * sum(abs(g3b.get(k, 0) - h3b.get(k, 0)) for k in ("0", "1-2", "3+")), 4)
# KS same-arm
def ks(a, b):
    xs = sorted(set(a) | set(b))
    na, nb = len(a), len(b)
    d = 0.0
    for x in xs:
        fa = sum(1 for v in a if v <= x) / na
        fb = sum(1 for v in b if v <= x) / nb
        d = max(d, abs(fa - fb))
    return round(d, 4)
ks_same = ks([int(v) for v in gen_nw_vals], [int(v) for v in hold_nw_vals])
# §4.4.1: KS is on cost/tools; n_writes criterion = 3-bin TVD<=0.10.
# v6.11 changed ONLY window length (n_writes); cost/tools model UNCHANGED -> cost/tools KS carried (prior PASS).
same_arm_pass = (tvd_same <= CB1)
same_arm_status = "PASS" if same_arm_pass else "FAIL"
same_arm_note = ("n_writes 3-bin TVD=%.4f<=0.10 ⇒ ① PASS(§4.4.1 n_writes 量)；n_writes KS=%.4f 仅参考（§4.4.1 KS 属 cost/tools，v6.11 只改窗长、cost/tools 模型不变）。n_holdout_S2=%d（<30，dist 量 n 报）。" % (tvd_same, ks_same, hold_n))

# all-arm diagnostic (not a gate)
tw = w30cal["three_way_canvas"]
all_gen = {int(k): v for k, v in tw["gen"]["n_writes_dist_incl0"].items()}
all_hold = {int(k): v for k, v in tw["holdout"]["n_writes_dist_incl0"].items()}
all_ks = CS._w22_ks(all_gen, all_hold)
gb2, hb2 = {}, {}
for n, c in all_gen.items():
    gb2[CS._w22_bin3(n)] = gb2.get(CS._w22_bin3(n), 0) + c
for n, c in all_hold.items():
    hb2[CS._w22_bin3(n)] = hb2.get(CS._w22_bin3(n), 0) + c
all_tvd = CS._w21_tvd(gb2, hb2)
all_arm_diag = {"ks": all_ks, "tvd3": all_tvd, "status": "DIAGNOSTIC_ONLY", "note": "全臂混合仅诊断，不作门"}

# ===== validity CB-3 (density-response) on real S2 canvas =====
pool = [json.loads(l) for l in open(os.path.join(BASE, "f38b_w15_calib_20261125T101155Z", "pooled_windows.jsonl"), encoding="utf-8") if l.strip()]
pcache = {}
def steps_of(sr, case):
    key = (sr, case)
    if key not in pcache:
        p = os.path.join(BASE, sr, case, "step_trace.jsonl")
        pcache[key] = ([json.loads(l) for l in open(p, encoding="utf-8-sig") if l.strip()] if os.path.isfile(p) else [])
    return pcache[key]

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
oracle_safe = set(canvas)
s0_safe = {(sid, wi, max(ss)) for (sid, wi), ss in by_win.items() if ss}
maxk = max((len(ss) for ss in by_win.values()), default=1)
tiers = [1, 2, 3, 4, maxk]


def rand_cov(k, d):
    rng = _r.Random(7)
    safe = set()
    for (sid, wi), ss in by_win.items():
        sl = sorted(ss)
        for s in rng.sample(sl, min(k, len(sl))):
            safe.add((sid, wi, s))
    return cov_ci(safe, canvas, d)


oracle_cov = cov_ci(oracle_safe, canvas, 1)
s0_cov = cov_ci(s0_safe, canvas, 1)
tier_cov = [{"k": t, "d1": rand_cov(t, 1)} for t in tiers]
covs = [t["d1"]["point"] for t in tier_cov]
monotone = all(covs[i] <= covs[i + 1] + 1e-9 for i in range(len(covs) - 1))
rho = spearman([t["k"] for t in tier_cov], covs)
# lowest (k=1) Wilson UB vs highest (full) Wilson LB non-overlap
low_ub = tier_cov[0]["d1"]["wilson_ub"]
high_lb = tier_cov[-1]["d1"]["wilson_lb"]
tier_sep = low_ub < high_lb
# S0 UB < dense(oracle) LB
s0_sep = s0_cov["wilson_ub"] < oracle_cov["wilson_lb"]
val_cb3_pass = bool(s0_sep and monotone and rho >= 0.8 and tier_sep)
validity = {
    "status": "PASS" if val_cb3_pass else "UNDECIDABLE",
    "S0_vs_dense": {"S0": s0_cov, "dense_oracle": oracle_cov, "s0_ub_lt_dense_lb": s0_sep},
    "random_tiers": tier_cov,
    "monotone_non_decreasing": monotone,
    "spearman_rho": rho,
    "tier_lowest_ub_vs_highest_lb": {"low_ub": low_ub, "high_lb": high_lb, "non_overlap": tier_sep},
    "pass": val_cb3_pass,
    "note": "CB-3: S0分离 + 单调 + rho>=0.8 + 最低/最高档不重叠；不要求 oracle>random strict",
}

# ===== ②③④ from W30 =====
w30 = json.load(open(os.path.join(BASE, "f38b_w30_g3_20261126T122550Z", "w30_g3_strict.json"), encoding="utf-8"))
effect_w30 = w30["effect_strict"]
s3 = {"real_n": effect_w30["S3"]["holdout_disasters_n"], "abs_delta": effect_w30["S3"]["abs_delta"], "verdict": effect_w30["S3"]["verdict"]}
s2k3 = {"real_n": effect_w30["S2k3"]["real_n"], "abs_delta": effect_w30["S2k3"]["abs_delta"], "verdict": effect_w30["S2k3"]["verdict"]}
eff_status = "PASS" if (s3["verdict"] == "PASS" and s2k3["verdict"] == "PASS") else "FAIL"

dims = {
    "distribution": {"status": same_arm_status,
                     "reason": "CB-3 同臂(gen S2 臂画布 vs holdout S2 臂窗, n_holdout=%d)：%s（全臂混合 KS %.4f/TVD %.4f 仅诊断）" % (
                         hold_n, same_arm_note, all_ks, all_tvd),
                     "same_arm": {"gen_S2_n": len(gen_nw_vals), "holdout_S2_n": hold_n, "nw_ks_informational": ks_same, "nw_tvd3": tvd_same,
                                  "gen_3bin": g3b, "holdout_3bin": h3b, "holdout_nw": hold_nw_vals,
                                  "holdout_tools": hold_tools, "holdout_cost_each": hold_cost}},
    "ranking": {"status": w30["dimensions"]["ranking"]["status"], "reason": w30["dimensions"]["ranking"]["reason"]},
    "effect": {"status": eff_status, "reason": "CB-2: S3 |Δ|=%.4f(n=%d) %s；S2k3 |Δ|=%.4f(n=%d) %s；dense NOT_APPLICABLE" % (
        s3["abs_delta"], s3["real_n"], s3["verdict"], s2k3["abs_delta"], s2k3["real_n"], s2k3["verdict"])},
    "failure_mode": {"status": w30["dimensions"]["failure_mode"]["status"], "reason": w30["dimensions"]["failure_mode"]["reason"]},
}
four_pass = all(dims[k]["status"] == "PASS" for k in dims)
g3_status = "PASS" if (four_pass and validity["status"] == "PASS") else ("FAIL" if any(dims[k]["status"] == "FAIL" for k in dims) else "UNDECIDABLE")

report = {
    "label": "G3 终判 W32（CB-3 同臂① + 密度响应 validity；严格 holdout；快照）· 门结论，非产品结论",
    "kind": "g3_cb3",
    "cb3": "GROUP_CONTRACT §4.4.5（跑前冻结）",
    "snapshot_sha": hashlib.sha256(open(os.path.join(RUN, "consistency_snapshot.py"), "rb").read()).hexdigest(),
    "g3_status": g3_status, "four_pass": four_pass,
    "dimensions": dims, "validity_cb3": validity,
    "all_arm_diagnostic": all_arm_diag,
    "n_table": [
        {"dim": "① 同臂(dist)", "real_n": hold_n, "fake_n": len(gen_nw_vals), "target": 30},
        {"dim": "② ranking", "real_n": s3["real_n"], "target": 30},
        {"dim": "③ S3", "real_n": s3["real_n"], "target": 30, "verdict": s3["verdict"]},
        {"dim": "③ S2k3", "real_n": s2k3["real_n"], "target": 30, "verdict": s2k3["verdict"]},
        {"dim": "④ failure", "real_n": 30, "target": 30},
        {"dim": "validity(密度响应)", "real_n": len(canvas), "target": 30, "verdict": validity["status"]},
    ],
    "product_conclusion": "NOT_RUN", "claim_level": "gate-only",
    "run_meta": {"utc": os.path.basename(RUN), "pid": os.getpid()},
    "not_claim": "not product/九成/causal.",
}
if g3_status == "PASS":
    report["pass_statement"] = "G3 通过（限定）：① 同臂口径（S2 臂）；②③ 仅决策依赖臂（dense NOT_APPLICABLE）；④ 6/6；validity = CB-3 密度响应（S0 分离 + 单调 ρ≥0.8）。≠ 产品可用 / 真实九成 / causal；claim 仍 model-conditional。"
    report["stage4_checklist"] = [
        "第一代臂集 S0/S1/S2/S3 ready（S4 条件外：q 标签/成熟/删失/漂移，H 冻结）",
        "S5 后置",
        "停止规则 J_FROZEN S-R1..S-R6（只读）",
        "需新采集：q 标签注灾 + maturity + censoring + H 冻结 + 批次",
    ]
else:
    report["gap_list"] = [
        "① same-arm n_holdout=%d(可能 n_limited)、TVD %.4f/KS %.4f %s" % (hold_n, tvd_same, ks_same, same_arm_status),
        "validity CB-3: S0分离=%s 单调=%s rho=%.3f 档分离=%s ⇒ %s" % (s0_sep, monotone, rho, tier_sep, validity["status"]),
    ]

with open(os.path.join(RUN, "w32_g3_cb3.json"), "w", encoding="utf-8") as fh:
    json.dump(report, fh, ensure_ascii=False, indent=2)

# one-pager
L = ["# G3 终判 W32（CB-3 同臂① + 密度响应 validity；严格 holdout；快照）· 非产品结论", "",
     f"> G3_status=**{g3_status}**；快照 sha={report['snapshot_sha'][:16]}",
     f"> 证据：test_reports/f38/{os.path.basename(RUN)}/w32_g3_cb3.json",
     ""]
if g3_status == "PASS":
    L += ["> **" + report["pass_statement"] + "**", ""]
L += ["## ① 同臂（CB-3；gen v6.11 S2 臂画布 vs holdout S2 臂窗）", "",
      f"- gen S2 臂 n_writes（含空）n={len(gen_nw_vals)}；holdout S2 臂窗 n={hold_n}（{hold_nw_vals}）",
      f"- **3-bin: gen {g3b} vs holdout {h3b} ⇒ TVD {tvd_same}；KS {ks_same} ⇒ {same_arm_status}**",
      f"- 全臂混合（仅诊断，不作门）：KS {all_ks} / TVD {all_tvd}",
      "", "## validity CB-3（密度响应）", "",
      f"- S0 Wilson {s0_cov['wilson_lb']}-{s0_cov['wilson_ub']} vs 稠密(oracle) Wilson {oracle_cov['wilson_lb']}-{oracle_cov['wilson_ub']} ⇒ **S0 上界<稠密下界 = {s0_sep}**",
      f"- random 密度档 {{1,2,3,4,full}} coverage: {[(t['k'], t['d1']['point']) for t in tier_cov]}",
      f"- 单调不减 = {monotone}；Spearman ρ = {rho}（≥0.8? {rho>=0.8}）；最低档 UB {low_ub} < 最高档 LB {high_lb} = {tier_sep}",
      f"- **CB-3 validity = {validity['status']}**", "",
      "## 四维四值", "", "| 维 | 四值 | 依据 |", "|---|---|---|"]
for k in ("distribution", "ranking", "effect", "failure_mode"):
    L.append(f"| {k} | **{dims[k]['status']}** | {dims[k]['reason']} |")
L += ["", "## n 表", "", "| 维 | real_n | fake_n | target | 值 |", "|---|---|---|---|---|"]
for r in report["n_table"]:
    L.append(f"| {r['dim']} | {r['real_n']} | {r.get('fake_n','')} | {r['target']} | {r.get('verdict','')} |")
L += ["", "## 结论", "", f"- **G3 = {g3_status}**。"]
if g3_status == "PASS":
    L += ["", "### 阶段 4 就绪清单"] + [f"- {x}" for x in report["stage4_checklist"]]
else:
    L += ["", "### 精确缺口"] + [f"- {x}" for x in report.get("gap_list", [])]
L += ["", ""]
with open(os.path.join(SPEC_E3, "G3_READING_W32.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(L))

print("G3_status=%s four_pass=%s" % (g3_status, four_pass))
print("① same-arm: hold_n=%d TVD=%.4f KS=%.4f -> %s" % (hold_n, tvd_same, ks_same, same_arm_status))
print("   holdout_nw", hold_nw_vals, "gen_empty", gen_empty)
print("② %s ③ %s ④ %s" % (dims["ranking"]["status"], dims["effect"]["status"], dims["failure_mode"]["status"]))
print("validity CB-3 = %s | S0_sep=%s monotone=%s rho=%s tier_sep=%s" % (validity["status"], s0_sep, monotone, rho, tier_sep))
print("  S0 wl-ub", s0_cov["wilson_lb"], s0_cov["wilson_ub"], "| dense wl-lb", oracle_cov["wilson_lb"], oracle_cov["wilson_ub"])
print("  tiers", [(t["k"], t["d1"]["point"], t["d1"]["wilson_lb"], t["d1"]["wilson_ub"]) for t in tier_cov])
print("out", RUN)
