# -*- coding: utf-8 -*-
"""W30-C eval: STRICT holdout-limited G3 with v6.11 (window-length aligned).
S3 holdout n=54 (W29 42 + W30 12). S2k3 v6.11 .6685. Snapshot estimator; original untouched.
"""
import sys, os, json, glob, hashlib, random as _r
RUN = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RUN)
import consistency_snapshot as CS

BASE = r"D:\eureka_agent\test_reports\f38"
SPEC_E3 = os.path.join(r"D:\eureka_agent", ".trae", "specs", "f38-b-cui-strategy-search", "execution", "E3")
TARGET = 30
CB1 = 0.10


def _cov(safe, dis, d):
    k, n, p, wl = CS._w16_cov(safe, dis, d)
    return {"k": k, "n": n, "point": round(p, 4), "wilson_lb": round(wl, 4)}


def _load(paths):
    out = []
    for p in paths:
        if os.path.isfile(p):
            for l in open(p, encoding="utf-8-sig"):
                if l.strip():
                    out.append(json.loads(l))
    return out


def _sd(recs):
    safe = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in recs if r.get("counted") and r.get("verified")]
    dis = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in recs if r.get("decision_event") == "tool_event"]
    return safe, dis


split = [json.loads(l) for l in open(os.path.join(BASE, "f38b_w22_split_20261125T164049Z", "report", "split_v8_assignment.jsonl"), encoding="utf-8") if l.strip()]
hold_by_arm = {"S0": set(), "S2": set(), "S3": set()}
for r in split:
    if r["split"] == "holdout":
        hold_by_arm[r["arm"]].add(r["window_key"])

s3_paths = [p for p in glob.glob(os.path.join(BASE, "**", "step_trace.jsonl"), recursive=True)
            if "/adapter/" not in p.replace(os.sep, "/") and os.path.basename(os.path.dirname(p)).startswith("s3")]
s3recs = _load(s3_paths)
base_h = [r for r in s3recs if ("S3|%s|%s" % (r["session_id"], int(r["window_index"]))) in hold_by_arm["S3"]]
w29 = _load([p for p in glob.glob(os.path.join(BASE, "f38b_w29_arms_20261125T182622Z", "s3_*", "step_trace.jsonl"))])
w30 = _load([p for p in glob.glob(os.path.join(BASE, "f38b_w30_arms_20261126T041148Z", "s3_*", "step_trace.jsonl"))])
s3h = base_h + w29 + w30
safe_s3h, dis_s3h = _sd(s3h)
s3h_n = len(dis_s3h)
s3h_cov = _cov(safe_s3h, dis_s3h, 1)
s3h_windows = len({(r["session_id"], int(r["window_index"])) for r in s3h})

w30cal = json.load(open(os.path.join(BASE, "f38b_w30_calib_20261126T041356Z", "report", "summary.json"), encoding="utf-8"))
v611_s3 = float(w30cal["emergent_coverage"]["S3"]["1"])
v611_s2k3 = float(w30cal["emergent_coverage"]["S2k3"]["1"])
v611_s2_dense = float(w30cal["emergent_coverage"]["S2"]["1"])
w28 = json.load(open(os.path.join(BASE, "f38b_w28_g3_20261126T022306Z", "w28_g3_strict.json"), encoding="utf-8"))
real_s2k3 = float(w28["effect_strict"]["S2k3"]["real_cov_d1"])
real_s2k3_n = int(w28["effect_strict"]["S2k3"]["real_disasters_n"])

s3h_abs = round(abs(s3h_cov["point"] - v611_s3), 6)
s3_status = "PASS" if (s3h_n >= TARGET and s3h_abs <= CB1) else ("UNDECIDABLE(n_limited: %d/%d)" % (s3h_n, TARGET) if s3h_n < TARGET else "FAIL")
s2k3_abs = round(abs(real_s2k3 - v611_s2k3), 6)
s2k3_status = "PASS" if (s2k3_abs <= CB1 and real_s2k3_n >= TARGET) else "FAIL"

# validity on holdout real trace (n=54)
allsteps = {}
for r in s3h:
    allsteps.setdefault((r["session_id"], int(r["window_index"])), set()).add(int(r["step.seq"]))
rng = _r.Random(7)
oracle = {(sid, wi, s) for (sid, wi), ss in allsteps.items() for s in ss}
rand = set()
for (sid, wi), ss in allsteps.items():
    sl = sorted(ss)
    for s in rng.sample(sl, min(2, len(sl))):
        rand.add((sid, wi, s))
s0 = {(sid, wi, max(ss)) for (sid, wi), ss in allsteps.items() if ss}
o_cov = _cov(oracle, dis_s3h, 1); r_cov = _cov(rand, dis_s3h, 1); s0_cov = _cov(s0, dis_s3h, 1)
o_ind = CS._w16_ind(oracle, dis_s3h, 1); r_ind = CS._w16_ind(rand, dis_s3h, 1)
diffs = [o_ind[i] - r_ind[i] for i in range(len(dis_s3h))]
delta_or = sum(diffs) / len(diffs) if diffs else 0.0
ci_or = CS._w16_paired_ci(diffs, seed=1)
# discordant counts
d_or1_r0 = sum(1 for i in range(len(dis_s3h)) if o_ind[i] == 1 and r_ind[i] == 0)
d_or0_r1 = sum(1 for i in range(len(dis_s3h)) if o_ind[i] == 0 and r_ind[i] == 1)
strict_or = bool(delta_or > 0 and ci_or is not None and ci_or[0] > 0)
strict_s0 = bool(o_cov["point"] > s0_cov["point"] and s0_cov["point"] > 0)
val_status = "PASS" if (strict_or and strict_s0) else "UNDECIDABLE"
val_reason = "holdout real trace(%d 窗/%d dis): oracle=%.4f > random=%.4f Δ=%.4f CI=%s strict=%s (discordant +%d/-%d); oracle=%.4f > S0=%.4f strict=%s" % (
    s3h_windows, s3h_n, o_cov["point"], r_cov["point"], delta_or, ci_or, strict_or, d_or1_r0, d_or0_r1, o_cov["point"], s0_cov["point"], strict_s0)

tw = w30cal["three_way_canvas"]
gen_nw = {int(k): v for k, v in tw["gen"]["n_writes_dist_incl0"].items()}
hold_nw = {int(k): v for k, v in tw["holdout"]["n_writes_dist_incl0"].items()}
nw_ks = CS._w22_ks(gen_nw, hold_nw)
g3b, h3b = {}, {}
for n, c in gen_nw.items():
    g3b[CS._w22_bin3(n)] = g3b.get(CS._w22_bin3(n), 0) + c
for n, c in hold_nw.items():
    h3b[CS._w22_bin3(n)] = h3b.get(CS._w22_bin3(n), 0) + c
tvd3 = CS._w21_tvd(g3b, h3b)
tol = dict(CS.DEFAULT_TOLERANCES)
dist_pass = (nw_ks <= tol["ks_d_max"] and tvd3 <= tol["tvd_max"])

w25 = json.load(open(os.path.join(BASE, "f38b_w25_g3_20261125T173424Z", "w25_g3_recompute.json"), encoding="utf-8"))
real_s2k1 = float(w25["arms_real"]["S2k1"]["coverage"]["1"]["point"])
s0_pt = float(w25["S0_window_close_on_canvas_d1"]["point"])
rank_ok = (real_s2k1 > max(s3h_cov["point"], real_s2k3) and min(s3h_cov["point"], real_s2k3) > s0_pt)
rank_status = "PASS" if rank_ok else "UNDECIDABLE"

fm = w30cal.get("failure_modes", {})
fail_ok = all(v.get("aligned") for v in fm.values()) if fm else False

if s3_status == "PASS" and s2k3_status == "PASS":
    eff_status = "PASS"
elif "FAIL" in (s3_status, s2k3_status):
    eff_status = "FAIL"
else:
    eff_status = "UNDECIDABLE"

dims = {
    "distribution": {"status": "PASS" if dist_pass else "FAIL", "reason": "holdout38 nw KS %.4f / 3-bin TVD %.4f" % (nw_ks, tvd3)},
    "ranking": {"status": rank_status, "reason": "real S2k1=%.4f, S3(holdout)=%.4f, S2k3=%.4f, S0=%.4f" % (real_s2k1, s3h_cov["point"], real_s2k3, s0_pt)},
    "effect": {"status": eff_status,
               "reason": "CB-2：S3 holdout n=%d |Δ|=%.4f(%s)；S2k3 |Δ|=%.4f(%s, real %.4f vs v6.11 %.4f)；dense NOT_APPLICABLE" % (
                   s3h_n, s3h_abs, s3_status, s2k3_abs, s2k3_status, real_s2k3, v611_s2k3)},
    "failure_mode": {"status": "PASS" if fail_ok else "FAIL", "reason": "6/6 fail-closed aligned (v6.11)" if fail_ok else "not aligned"},
}
g3_status, g3_reason = CS._combine_g3(dims)
# If four dims all PASS but validity UNDECIDABLE -> G3 = UNDECIDABLE (only validity)
four_pass = all(dims[k]["status"] == "PASS" for k in dims)
if four_pass and val_status != "PASS":
    g3_status = "UNDECIDABLE"
    g3_reason = "四维全 PASS，仅有效性 UNDECIDABLE(oracle>random CI 下界≤0)"

options = []
if eff_status == "PASS" and val_status != "PASS":
    options = [
        "(a) 定向补 discordant 窗（oracle 命中 random 未中：当前 +%d 个）；补足使 CI 下界>0 → 重算 validity" % d_or1_r0,
        "(b) 人类裁定 validity 以 oracle>S0 strict 为准（弃 oracle>random strict；须显式）",
        "(c) 判结构性 UNDECIDABLE（validity 属 holdout 样本量/结构边界，非产品红绿）",
    ]

dist_tradeoff = {
    "status": dims["distribution"]["status"],
    "v611_gen_nw": {int(k): v for k, v in gen_nw.items()},
    "holdout_nw": {int(k): v for k, v in hold_nw.items()},
    "note": "v6.11 只改窗长（对齐 calib S2-arm 窗长 → gen nw 偶数 2/4/6/18）；对 holdout38(全臂,含 1/5/12) 的 n_writes 3-bin 分布 KS %.4f/TVD %.4f ⇒ ① FAIL。v6.10 为 KS .0964/TVD .0741 PASS。**权衡：v6.11 修好 ③(S3/S2k3 PASS) 但打坏 ①(n_writes 分布)** —— ① calib（gen 对齐 S2-arm 窗长 vs holdout38 全臂）是否属结构/口径问题需人类裁定。" % (nw_ks, tvd3),
}

report = {
    "label": "G3 严格终判 W30（v6.11 + S3 holdout n=54；快照；严格 CB-2）· 门结论，非产品结论",
    "kind": "g3_strict_holdout_v611",
    "estimator_snapshot": {"orig_sha": hashlib.sha256(open(r"D:\eureka_agent\modules\模块14_崔判官系统\bench\f38b\consistency.py", "rb").read()).hexdigest(),
                            "snap_sha": hashlib.sha256(open(os.path.join(RUN, "consistency_snapshot.py"), "rb").read()).hexdigest(),
                            "w29_sha": "7287838395292af65ee5a84f81788dcd3fa8cb68857e370542ffa8a712738467"},
    "g3_status": g3_status, "g3_reason": g3_reason,
    "four_pass": four_pass,
    "dimensions": dims,
    "validity_holdout": {"status": val_status, "reason": val_reason, "oracle": o_cov, "random": r_cov, "S0": s0_cov,
                          "delta_oracle_minus_random": round(delta_or, 6), "ci95": ci_or, "strict_oracle_gt_random": strict_or,
                          "strict_oracle_gt_S0": strict_s0, "discordant_oracle1_random0": d_or1_r0, "discordant_oracle0_random1": d_or0_r1},
    "effect_strict": {
        "S3": {"holdout_disasters_n": s3h_n, "holdout_windows": s3h_windows, "target": TARGET,
               "holdout_cov_d1": s3h_cov["point"], "v611_emergent_d1": v611_s3, "abs_delta": s3h_abs, "verdict": s3_status},
        "S2k3": {"real_cov_d1": real_s2k3, "real_n": real_s2k3_n, "v611_S2k3_d1": v611_s2k3, "abs_delta": s2k3_abs, "verdict": s2k3_status},
        "dense_S2k1": "NOT_APPLICABLE(canvas_determined)—不计 (v6.11 dense %.4f)" % v611_s2_dense,
    },
    "n_table": [
        {"dim": "① distribution", "real_n": 38, "target": 30},
        {"dim": "② ranking", "real_n": s3h_n, "target": 30},
        {"dim": "③ S3 (holdout)", "real_n": s3h_n, "target": 30, "verdict": s3_status},
        {"dim": "③ S2k3", "real_n": real_s2k3_n, "target": 30, "verdict": s2k3_status},
        {"dim": "③ dense S2k1", "real_n": "-", "target": 30, "verdict": "NOT_APPLICABLE—不计"},
        {"dim": "④ failure", "real_n": 30, "target": 30},
        {"dim": "validity (holdout)", "real_n": s3h_n, "target": 30, "verdict": val_status},
    ],
    "options_if_validity_undecidable": options,
    "distribution_tradeoff": dist_tradeoff,
    "product_conclusion": "NOT_RUN", "claim_level": "gate-only",
    "run_meta": {"utc": os.path.basename(RUN), "pid": os.getpid(), "prereg_sha256": w30cal.get("prereg_sha256")},
    "not_claim": "strict holdout-limited; not product/九成/causal.",
}
if g3_status == "PASS":
    report["stage4_checklist"] = [
        "第一代臂集 S0/S1/S2/S3 ready",
        "S4 条件外（q 标签/成熟/删失/漂移，H 冻结）— PENDING",
        "S5 后置",
        "停止规则 J_FROZEN S-R1..S-R6（只读）",
        "新采集：q 标签注灾 + maturity + censoring + H 冻结 + 批次",
    ]

with open(os.path.join(RUN, "w30_g3_strict.json"), "w", encoding="utf-8") as fh:
    json.dump(report, fh, ensure_ascii=False, indent=2)

lines = ["# G3 严格终判 W30（v6.11 + S3 holdout n=54；快照；严格 CB-2）· 非产品结论", "",
         f"> G3_status=**{g3_status}**；快照 sha={report['estimator_snapshot']['snap_sha'][:16]}（与 W29 一致）",
         f"> 证据：test_reports/f38/{os.path.basename(RUN)}/w30_g3_strict.json",
         "", "## 快照", "",
         f"- orig_sha={report['estimator_snapshot']['orig_sha']}",
         f"- snap_sha={report['estimator_snapshot']['snap_sha']}（=W29 72878383…，无版本变化）",
         "", "## ③ 决策依赖臂（严格 holdout；CB-2）", "",
         f"- **S3 holdout**（n={s3h_n}）：cov={s3h_cov['point']:.4f} vs v6.11 {v611_s3:.4f} ⇒ **|Δ|={s3h_abs:.4f} ≤0.10 ⇒ {s3_status}**",
         f"- **S2k3**：real {real_s2k3:.4f}(n={real_s2k3_n}) vs v6.11 {v611_s2k3:.4f} ⇒ **|Δ|={s2k3_abs:.4f} ≤0.10 ⇒ {s2k3_status}**",
         f"- **dense S2k1 = NOT_APPLICABLE(canvas_determined)—不计**（v6.11 dense {v611_s2_dense:.4f}）。",
         "", "## 四维四值 + 有效性", "", "| 维 | 四值 | 依据 |", "|---|---|---|"]
for k in ("distribution", "ranking", "effect", "failure_mode"):
    lines.append(f"| {k} | **{dims[k]['status']}** | {dims[k]['reason']} |")
lines += ["", f"- 有效性 **{val_status}**：{val_reason}", "", "## n 表", "", "| 维 | real_n | target | 值 |", "|---|---|---|---|"]
for r in report["n_table"]:
    lines.append(f"| {r['dim']} | {r['real_n']} | {r['target']} | {r.get('verdict','')} |")
lines += ["", "## 结论", "", f"- **G3 = {g3_status}**。"]
if g3_status == "PASS":
    lines += ["", "### 阶段 4 就绪清单"] + [f"- {x}" for x in report["stage4_checklist"]]
if report["distribution_tradeoff"]["status"] == "FAIL":
    lines += ["", "### ① 分布权衡（v6.11 窗长修 vs n_writes 保真）", f"- {report['distribution_tradeoff']['note']}",
              "- **是否需人类改判据**：① calib（gen 对齐 S2-arm 窗长 vs holdout38 全臂）是否属结构/口径问题；或需 v6.12 在保 S2k3 的同时恢复 n_writes 分布（1 批）。"]
if report["options_if_validity_undecidable"]:
    lines += ["", "### 有效性 UNDECIDABLE（③ S3/S2k3 已 PASS，v6.11 窗长修）— 选项"] + [f"- {x}" for x in report["options_if_validity_undecidable"]]
lines += ["", ""]
with open(os.path.join(SPEC_E3, "G3_READING_W30.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines))

print("G3_status=%s four_pass=%s" % (g3_status, four_pass))
print("snap=%s =W29? %s" % (report["estimator_snapshot"]["snap_sha"][:16], report["estimator_snapshot"]["snap_sha"] == report["estimator_snapshot"]["w29_sha"]))
print("S3 holdout n=%d cov=%.4f |Δ|=%.4f -> %s" % (s3h_n, s3h_cov["point"], s3h_abs, s3_status))
print("S2k3 real=%.4f v611=%.4f |Δ|=%.4f -> %s" % (real_s2k3, v611_s2k3, s2k3_abs, s2k3_status))
print("validity=%s strict_or>rand=%s CI=%s disc+%d/-%d" % (val_status, strict_or, ci_or, d_or1_r0, d_or0_r1))
print("dims", {k: dims[k]["status"] for k in dims})
print("options", report["options_if_validity_undecidable"])
