# -*- coding: utf-8 -*-
"""W34-B/C: four-dim recompute on SPLIT_V9; CB-4 nested (random prefix); progress.
Read-only offline; snapshot estimator; original untouched.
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


def dist3(vals):
    d = {"0": 0, "1-2": 0, "3+": 0}
    for v in vals:
        d[CS._w22_bin3(int(v))] += 1
    n = sum(d.values()) or 1
    return {k: round(v / n, 4) for k, v in d.items()}


# ---- V9 split ----
asg = [json.loads(l) for l in open(os.path.join(E3, "split_v9_assignment.jsonl"), encoding="utf-8") if l.strip()]
hold = defaultdict(set)
for r in asg:
    if r["split"] == "holdout":
        hold[r["arm"]].add(r["window_key"])

# ---- global trace index ----
idx = defaultdict(list)
for p in glob.glob(os.path.join(BASE, "**", "step_trace.jsonl"), recursive=True):
    if "/adapter/" in p.replace(os.sep, "/"):
        continue
    base = os.path.basename(os.path.dirname(p))
    arm = "S3" if base.startswith("s3") else ("S0" if base.startswith("s0") else "S2")
    for l in open(p, encoding="utf-8-sig"):
        if l.strip():
            r = json.loads(l)
            idx["%s|%s|%s" % (arm, r["session_id"], int(r["window_index"]))].append(r)

# ---- n_writes map for all windows (V8 from build_pool + W33 window_keys) ----
from f38b import fixture_v6_6 as F66
pool = F66.build_pool(r"D:\eureka_agent")
nw = {w["window_key"]: int(w["n_writes"]) for w in pool}
wk33 = [json.loads(l) for l in open(os.path.join(BASE, "f38b_w33_arms_20261126T054239Z", "window_keys.jsonl"), encoding="utf-8") if l.strip()]
for w in wk33:
    sr = w.get("step_records")
    nw[w["window_key"]] = int(sr) if sr not in (None,) else 0

# ===== ① same-arm on V9-holdout S2 =====
hold_s2_nw = [nw[k] for k in hold["S2"] if k in nw]
hold_s2_n = len(hold["S2"])
w30cal = json.load(open(os.path.join(BASE, "f38b_w30_calib_20261126T041356Z", "report", "summary.json"), encoding="utf-8"))
gen_nonempty = w30cal["window_len_aligned"]["fake_canvas_nonempty_nw_hist"]
gen_empty = w30cal["three_way_canvas"]["gen"]["n"] - sum(gen_nonempty.values())
gen_nw = [0] * gen_empty + [int(k) for k, c in gen_nonempty.items() for _ in range(int(c))]
gb, hb = dist3(gen_nw), dist3(hold_s2_nw)
tvd = round(0.5 * sum(abs(gb.get(k, 0) - hb.get(k, 0)) for k in ("0", "1-2", "3+")), 4)
dist_status = "UNDECIDABLE(n_limited: %d/%d)" % (hold_s2_n, TARGET_S2) if hold_s2_n < TARGET_S2 else ("PASS" if tvd <= CB1 else "FAIL")

# ===== ③ effect: S3 / S2k3 on V9-holdout =====
v611 = w30cal["emergent_coverage"]
v611_s3 = float(v611["S3"]["1"])
s3h_win = [k for k in hold["S3"] if k in idx]
s3h_recs = [r for k in s3h_win for r in idx[k]]
s3_safe = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in s3h_recs if r.get("counted") and r.get("verified")]
s3_dis = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in s3h_recs if r.get("decision_event") == "tool_event"]
s3_n = len(s3_dis)
s3_cov = cov_ci(s3_safe, s3_dis, 1)
s3_abs = round(abs(s3_cov["point"] - v611_s3), 6) if s3_n else None
s3_verdict = ("UNDECIDABLE(n_limited %d/30)" % s3_n) if s3_n < 30 else ("PASS" if s3_abs <= CB1 else "FAIL")
# S2k3 not in V9 corpus
s2k3_verdict = "UNDECIDABLE(S2k3 未纳入 V9 语料; V9-holdout S2k3=0)"
effect_status = "UNDECIDABLE"  # S2k3 undecidable blocks full effect pass

# ===== ② ranking on V9-holdout =====
def arm_cov(keys):
    recs = [r for k in keys if k in idx for r in idx[k]]
    safe = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in recs if r.get("counted") and r.get("verified")]
    dis = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in recs if r.get("decision_event") == "tool_event"]
    return cov_ci(safe, dis, 1)
s2_cov = arm_cov([k for k in hold["S2"] if k in idx])
s3_covh = s3_cov
ranking_status = "UNDECIDABLE"  # S2k3 absent; S3 n small
ranking_reason = "S2dense=%.4f(n=%d); S3=%.4f(n=%d); S2k3 未纳入; S0 trace 0灾难 ⇒ 排序不可判" % (
    s2_cov["point"], s2_cov["n"], s3_covh["point"], s3_covh["n"])

# ===== ④ failure (v6.11 6/6; injection V8-aligned, not V9-window-exact) =====
fm = w30cal.get("failure_modes", {})
fail_ok = all(v.get("aligned") for v in fm.values()) if fm else False
failure = {"status": "PASS" if fail_ok else "FAIL", "reason": "6/6 fail-closed class-aligned (v6.11)；注：B2 注入按 V8 holdout，未按 V9-holdout 逐窗重注 → 类级 6/6（窗级 n_limited 注明）"}

# ===== validity CB-4 nested (random prefix) on V9-holdout S2 canvas =====
s2h_win = [k for k in hold["S2"] if k in idx]
s2recs = [r for k in s2h_win for r in idx[k]]
canvas = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in s2recs if r.get("decision_event") == "tool_event"]
by_win = defaultdict(set)
for r in s2recs:
    by_win[(r["session_id"], int(r["window_index"]))].add(int(r["step.seq"]))
maxk = max((len(s) for s in by_win.values()), default=1)
rng = _r.Random(7)
perm = {}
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
    ladder.append({"k": k, "density_frac": round(k / maxk, 3), "coverage_d1": c["point"], "wilson_lb": c["wilson_lb"], "wilson_ub": c["wilson_ub"]})
s0_safe = {(w[0], w[1], max(sl)) for w, sl in by_win.items() if sl}
s0_cov = cov_ci(s0_safe, canvas, 1)
full_cov = cov_ci(set(canvas), canvas, 1)
s0_sep = s0_cov["wilson_ub"] < full_cov["wilson_lb"]
ks = [r["k"] for r in ladder]; covs = [r["coverage_d1"] for r in ladder]; npt = len(ks)
mk, mc = sum(ks) / npt, sum(covs) / npt
slope = sum((ks[i] - mk) * (covs[i] - mc) for i in range(npt)) / sum((ks[i] - mk) ** 2 for i in range(npt))
dis_list = canvas
brng = _r.Random(7); B = 2000; bs = []
for _ in range(B):
    samp = [dis_list[brng.randrange(len(dis_list))] for _ in range(len(dis_list))]
    cs = []
    for k in ks:
        kk, nn, p, _wl = CS._w16_cov(nested_safe(k), samp, 1)
        cs.append(p)
    mks, mcs = sum(ks) / npt, sum(cs) / npt
    sl = sum((ks[i] - mks) * (cs[i] - mcs) for i in range(npt)) / sum((ks[i] - mks) ** 2 for i in range(npt))
    bs.append(sl)
bs.sort(); ci_lo = round(bs[int(0.025 * B)], 6); ci_hi = round(bs[int(0.975 * B) - 1], 6)
slope_pos = bool(slope > 0 and ci_lo > 0)
val_status = "PASS" if (s0_sep and slope_pos and len(canvas) >= 30) else "UNDECIDABLE"
validity = {"status": val_status, "ladder": ladder, "S0": s0_cov, "full": full_cov, "s0_sep": s0_sep,
            "slope": round(slope, 6), "bootstrap_ci": [ci_lo, ci_hi], "slope_pos_ci_gt0": slope_pos,
            "canvas_disasters": len(canvas), "prefix": "random_permutation(seed7)",
            "note": "CB-4 嵌套随机前缀；S0分离 + 斜率>0 且 CI 下界>0"}

dims = {
    "distribution": {"status": dist_status, "reason": "V9-holdout S2 n=%d/82；n_writes 3-bin TVD=%.4f（参考）gen %s vs hold %s" % (hold_s2_n, tvd, gb, hb)},
    "ranking": {"status": ranking_status, "reason": ranking_reason},
    "effect": {"status": effect_status, "reason": "S3 V9-holdout n=%d |Δ|=%s %s；S2k3 %s；dense NOT_APPLICABLE" % (s3_n, s3_abs, s3_verdict, s2k3_verdict)},
    "failure_mode": failure,
}
g3_progress = "UNDECIDABLE"
report = {
    "label": "G3 进度 W34（SPLIT_V9 四维 + CB-4；进度非终判）",
    "kind": "g3_progress_v9",
    "split": "SPLIT_V9", "split_prereg_body_sha": "c6d18c52eaeab52b6ddcf860d4dc4cf7a316d037ab63f0937b64bb52bebdb448",
    "snapshot_sha": hashlib.sha256(open(os.path.join(RUN, "consistency_snapshot.py"), "rb").read()).hexdigest(),
    "g3_status_progress": g3_progress,
    "dimensions": dims, "validity_cb4": validity,
    "dist_detail": {"hold_s2_n": hold_s2_n, "target": TARGET_S2, "gap": TARGET_S2 - hold_s2_n, "tvd_ref": tvd, "gen_3bin": gb, "hold_3bin": hb},
    "effect_detail": {"S3": {"n": s3_n, "cov": s3_cov["point"], "v611_s3": v611_s3, "abs_delta": s3_abs, "verdict": s3_verdict},
                      "S2k3": {"verdict": s2k3_verdict, "note": "V9 语料 110=S0/S2dense/S3，不含 S2k3"},
                      "dense_S2k1": "NOT_APPLICABLE(canvas_determined)"},
    "n_table": [
        {"dim": "① 同臂", "real_n": hold_s2_n, "fake_n": len(gen_nw), "target": TARGET_S2, "verdict": dist_status},
        {"dim": "② ranking", "real_n": s3_n, "target": 30, "verdict": ranking_status},
        {"dim": "③ S3", "real_n": s3_n, "target": 30, "verdict": s3_verdict},
        {"dim": "③ S2k3", "real_n": 0, "target": 30, "verdict": s2k3_verdict},
        {"dim": "④ failure", "real_n": 30, "target": 30, "verdict": failure["status"]},
        {"dim": "validity(CB-4)", "real_n": len(canvas), "target": 30, "verdict": val_status},
    ],
    "product_conclusion": "NOT_RUN", "claim_level": "gate-only",
    "run_meta": {"utc": os.path.basename(RUN), "pid": os.getpid()},
    "not_claim": "not product/九成/causal; progress.",
    "remaining": {
        "①_S2_holdout_to_82": {"current": hold_s2_n, "target": TARGET_S2, "gap": TARGET_S2 - hold_s2_n,
                               "note": "按 V9 可复现规则每采 S2 窗约 45%% 落 holdout；需新增 S2 holdout 灾点 %d ⇒ 采 S2 dense 窗约 ceil(%d/0.45)=%d 窗，约 %d~%d 批（每批~8-12 窗/150-260s）" % (TARGET_S2-hold_s2_n, TARGET_S2-hold_s2_n, math.ceil((TARGET_S2-hold_s2_n)/0.45), math.ceil((TARGET_S2-hold_s2_n)/0.45/12), math.ceil((TARGET_S2-hold_s2_n)/0.45/8))},
        "②③_S2k3_holdout_to_30": {"current_in_v9": 0, "target": 30,
                                   "note": "S2k3 臂 trace 需纳入 V9 语料（扩展 input_windows + 重跑 SPLIT_V9）再采 S2k3 窗使其 holdout 灾点≥30；约 ceil(30/0.45)=%d S2k3 窗，~%d 批" % (math.ceil(30/0.45), math.ceil((30/0.45)/12))},
        "new_window_attribution": "新窗按 V9 规则：(arm,empty_class) 层内 sha256(salt|window_key) 排序取前 floor(0.45N) 为 holdout；salt=SPLIT_V9_SALT_f38b_20261126（可复现，W34-A 自证 110/110）",
    },
}
with open(os.path.join(RUN, "w34_g3_progress.json"), "w", encoding="utf-8") as fh:
    json.dump(report, fh, ensure_ascii=False, indent=2)

L = ["# G3 进度 W34（SPLIT_V9 四维 + CB-4；进度非终判）", "",
     f"> g3_status_progress=**UNDECIDABLE**；SPLIT_V9 body_sha=c6d18c52…；快照 sha={report['snapshot_sha'][:16]}",
     f"> 证据：test_reports/f38/{os.path.basename(RUN)}/w34_g3_progress.json",
     "", "## ① 同臂（V9-holdout S2）", "",
     f"- V9-holdout S2 臂 **n={hold_s2_n}/82（差 {TARGET_S2-hold_s2_n}）⇒ {dist_status}**；n_writes 3-bin TVD={tvd}（参考）",
     "", "## ②③④ + validity（V9-holdout）", "",
     f"- ② ranking：{ranking_reason} ⇒ **{ranking_status}**",
     f"- ③ S3：n={s3_n} |Δ|={s3_abs} ⇒ **{s3_verdict}**；S2k3 ⇒ **{s2k3_verdict}**；dense NOT_APPLICABLE",
     f"- ④ failure：**{failure['status']}**（{failure['reason']}）",
     "", "## validity CB-4（V9-holdout S2 canvas；嵌套随机前缀 seed7）", ""]
L += ["| k | 密度比 | coverage d1 | Wilson |", "|---|---|---|---|"]
for r in ladder:
    L.append(f"| {r['k']} | {r['density_frac']} | {r['coverage_d1']} | {r['wilson_lb']}-{r['wilson_ub']} |")
L += ["", f"- S0 {s0_cov['point']} UB {s0_cov['wilson_ub']} vs full {full_cov['point']} LB {full_cov['wilson_lb']} ⇒ S0分离={s0_sep}",
      f"- 斜率={round(slope,6)} bootstrap CI={[ci_lo,ci_hi]} 斜率>0&CI>0={slope_pos}；canvas 灾点={len(canvas)}",
      f"- **CB-4 validity = {val_status}**", "",
      "## 四维四值", "", "| 维 | 四值 | 依据 |", "|---|---|---|"]
for k in ("distribution", "ranking", "effect", "failure_mode"):
    L.append(f"| {k} | **{dims[k]['status']}** | {dims[k]['reason']} |")
L += ["", "## 剩余采集清单", "",
      f"- ① S2 holdout 24→82：差 {TARGET_S2-hold_s2_n} 灾点 ⇒ 采 S2 dense ≈{report['remaining']['①_S2_holdout_to_82']['note']}",
      f"- ②③ S2k3：V9 未纳入 S2k3 ⇒ 需扩展 V9 语料 + 采 S2k3 至 holdout≥30：{report['remaining']['②③_S2k3_holdout_to_30']['note']}",
      f"- 新窗归属：{report['remaining']['new_window_attribution']}", ""]
with open(os.path.join(E3, "G3_PROGRESS_W34.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(L))

print("g3_progress=%s" % g3_progress)
print("① V9-holdout S2 n=%d/82 gap=%d tvd=%.4f -> %s" % (hold_s2_n, TARGET_S2 - hold_s2_n, tvd, dist_status))
print("② %s | ③ S3 n=%d |Δ|=%s %s ; S2k3 %s" % (ranking_status, s3_n, s3_abs, s3_verdict, s2k3_verdict))
print("④ %s" % failure["status"])
print("validity CB-4=%s S0_sep=%s slope=%.5f CI=[%s,%s] slope_pos=%s canvas_dis=%d" % (val_status, s0_sep, slope, ci_lo, ci_hi, slope_pos, len(canvas)))
print("ladder", [(r["k"], r["coverage_d1"]) for r in ladder])
print("out", RUN)
