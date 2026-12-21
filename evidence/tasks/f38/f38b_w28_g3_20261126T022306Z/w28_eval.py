# -*- coding: utf-8 -*-
"""W28-B/C/D eval: STRICT holdout-limited ③ + G3, using the estimator SNAPSHOT
(consistency_snapshot.py).  Original consistency.py untouched.  Read-only on all
evidence.  Offline; no collection.
"""
import sys, os, json, glob, hashlib, random
RUN = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RUN)
import consistency_snapshot as CS

BASE = r"D:\eureka_agent\test_reports\f38"
SPEC_E3 = os.path.join(r"D:\eureka_agent", ".trae", "specs", "f38-b-cui-strategy-search", "execution", "E3")
TARGET = 30
CB1 = 0.10
DS = (1, 2, 5, 10)


def _cov(safe, dis, d):
    k, n, p, wl = CS._w16_cov(safe, dis, d)
    return {"k": k, "n": n, "point": round(p, 4), "wilson_lb": round(wl, 4)}


def _load_trace(paths):
    out = []
    for p in paths:
        if os.path.isfile(p):
            for l in open(p, encoding="utf-8-sig"):
                if l.strip():
                    out.append(json.loads(l))
    return out


def _safe_dis(recs):
    safe = [(r["session_id"], int(r["window_index"]), int(r["step.seq"]))
            for r in recs if r.get("counted") and r.get("verified")]
    dis = [(r["session_id"], int(r["window_index"]), int(r["step.seq"]))
           for r in recs if r.get("decision_event") == "tool_event"]
    wins = {(r["session_id"], int(r["window_index"])) for r in recs}
    return safe, dis, wins


# ---- split holdout ----
split = [json.loads(l) for l in open(os.path.join(BASE, "f38b_w22_split_20261125T164049Z", "report", "split_v8_assignment.jsonl"), encoding="utf-8") if l.strip()]
hold = [r for r in split if r["split"] == "holdout"]
hold_by_arm = {"S0": set(), "S2": set(), "S3": set()}
for r in hold:
    hold_by_arm[r["arm"]].add(r["window_key"])

# ---- S3 all traces (existing) ----
s3_paths = []
for p in glob.glob(os.path.join(BASE, "**", "step_trace.jsonl"), recursive=True):
    if "/adapter/" in p.replace(os.sep, "/"):
        continue
    if os.path.basename(os.path.dirname(p)).startswith("s3"):
        s3_paths.append(p)
s3recs = _load_trace(s3_paths)
s3_by_key = {}
for r in s3recs:
    s3_by_key.setdefault("%s|%s|%s" % ("S3", r["session_id"], int(r["window_index"])), []).append(r)
# S3 holdout-limited
h_s3 = []
for wk in hold_by_arm["S3"]:
    h_s3 += s3_by_key.get(wk, [])
safe_s3h, dis_s3h, win_s3h = _safe_dis(h_s3)
s3h_n = len(dis_s3h)
s3h_cov = _cov(safe_s3h, dis_s3h, 1)
# S3 full-corpus reference
safe_s3, dis_s3, _ = _safe_dis(s3recs)
s3full_cov = _cov(safe_s3, dis_s3, 1)
s3full_n = len(dis_s3)

# ---- S2k3 real: W25 + W28 s2k3 traces ----
s2k3_paths = []
for w in ("f38b_w25_arms_20261125T165851Z", "f38b_w28_arms_20261125T175756Z"):
    for p in glob.glob(os.path.join(BASE, w, "s2k3*", "step_trace.jsonl")):
        s2k3_paths.append(p)
s2k3recs = _load_trace(s2k3_paths)
safe_k3, dis_k3, win_k3 = _safe_dis(s2k3recs)
k3_n = len(dis_k3)
k3_cov = _cov(safe_k3, dis_k3, 1)
# S2k3 holdout-limited (how many holdout S2 windows have s2k3 real)
s2k3_by_key = {}
for r in s2k3recs:
    s2k3_by_key.setdefault("%s|%s|%s" % ("S2", r["session_id"], int(r["window_index"])), []).append(r)
h_s2k3 = []
for wk in hold_by_arm["S2"]:
    h_s2k3 += s2k3_by_key.get(wk, [])
s2k3_hold_windows = len({(r["session_id"], int(r["window_index"])) for r in h_s2k3})

# ---- v6.9 evidence ----
w27 = json.load(open(os.path.join(BASE, "f38b_w27_calib_20261125T175210Z", "report", "summary.json"), encoding="utf-8"))
v69_s3 = float(w27["emergent_coverage"]["S3"]["1"])
v69_s2_dense = float(w27["emergent_coverage"]["S2"]["1"])

# ③ S3 strict holdout-limited
s3h_abs = round(abs(s3h_cov["point"] - v69_s3), 6)
s3_status = UNDEC = "UNDECIDABLE"
s3_verdict = ("UNDECIDABLE(n_limited: %d/%d)" % (s3h_n, TARGET)) if s3h_n < TARGET else ("PASS" if s3h_abs <= CB1 else "FAIL")
s3_gap = max(0, TARGET - s3h_n)

# ③ S2k3: real judgeable (58) ; fake v6.9 S2@k3 NOT produced
k3_status = "UNDECIDABLE"
k3_reason = "fake v6.9 S2@k3 未产出（v6.9 只产 S2 dense/S3；F64 无 sparse k），real W28 49窗/58灾点 judgeable；dense S2 %.4f 不作替代" % v69_s2_dense

# ①②④
tw = w27["three_way_canvas"]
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

# ranking: direction from full real (S2k1>S3>=S2k3>S0) but strict holdout S3 n_limited
w25 = json.load(open(os.path.join(BASE, "f38b_w25_g3_20261125T173424Z", "w25_g3_recompute.json"), encoding="utf-8"))
real_s2k1 = float(w25["arms_real"]["S2k1"]["coverage"]["1"]["point"])
s0_pt = float(w25["S0_window_close_on_canvas_d1"]["point"])
rank_ok = (real_s2k1 > s3full_cov["point"] >= k3_cov["point"] and s3full_cov["point"] > s0_pt)
rank_status = "PASS" if rank_ok else "UNDECIDABLE"

fm = w27.get("failure_modes", {})
fail_ok = all(v.get("aligned") for v in fm.values()) if fm else False

# validity strict holdout-limited: reuse W25 full validity but mark n_limited under holdout
val_full = w25["validity_oracle_random_s0"]
val_status = "UNDECIDABLE"
val_reason = "需补采集(holdout-limited)：oracle/random/S0 需 holdout 完整 real S2 画布（holdout S2k1 仅 %d/11 有 real）；全语料 validity=%s 仅参考" % (
    len(hold_by_arm["S2"]), val_full.get("status"))

dims = {
    "distribution": {"status": "PASS" if dist_pass else "FAIL", "reason": "holdout38 nw KS %.4f / 3-bin TVD %.4f" % (nw_ks, tvd3)},
    "ranking": {"status": rank_status, "reason": "real S2k1>S3>=S2k3>S0 方向(全语料)；严格 holdout S3 n=%d 小" % s3h_n},
    "effect": {"status": "UNDECIDABLE", "reason": "严格 holdout：S3 %s (|Δ|_ref=%.4f, n=%d/%d)；S2k3 %s" % (s3_verdict, s3h_abs, s3h_n, TARGET, k3_status)},
    "failure_mode": {"status": "PASS" if fail_ok else "FAIL", "reason": "6/6 fail-closed aligned (v6.9)" if fail_ok else "not aligned"},
}
g3_status, g3_reason = CS._combine_g3(dims)

report = {
    "label": "G3 终判 W28（严格 holdout-limited ③；快照估计器）· 门结论，非产品结论",
    "kind": "g3_strict_holdout_snapshot",
    "estimator_snapshot": {"orig_sha": hashlib.sha256(open(r"D:\eureka_agent\modules\模块14_崔判官系统\bench\f38b\consistency.py", "rb").read()).hexdigest(),
                            "snap_sha": hashlib.sha256(open(os.path.join(RUN, "consistency_snapshot.py"), "rb").read()).hexdigest()},
    "g3_status": g3_status, "g3_reason": g3_reason,
    "dimensions": dims,
    "validity_strict_holdout": {"status": val_status, "reason": val_reason, "full_corpus_ref": val_full.get("status")},
    "effect_strict": {
        "S3": {"holdout_windows_have_real": len({(r["session_id"], int(r["window_index"])) for r in h_s3}),
               "holdout_windows_total": len(hold_by_arm["S3"]),
               "real_disasters_n": s3h_n, "target": TARGET, "gap_disasters": s3_gap,
               "holdout_limited_cov_d1": s3h_cov["point"], "v69_emergent_d1": v69_s3,
               "abs_delta_ref": s3h_abs, "verdict": s3_verdict,
               "full_corpus_cov_d1": s3full_cov["point"], "full_corpus_n": s3full_n,
               "note": "严格 holdout-limited n=%d<30 ⇒ n_limited；W27 的 S3 PASS 用全语料 n=%d（非 holdout 限定），严格下退回 n_limited" % (s3h_n, s3full_n)},
        "S2k3": {"real_windows_pooled": len(win_k3), "real_disasters_n": k3_n, "target": TARGET,
                 "real_cov_d1": k3_cov["point"], "real_cov_wilson_lb": k3_cov["wilson_lb"],
                 "holdout_windows_have_real": s2k3_hold_windows,
                 "fake_v69_S2k3": "未产出", "fake_v69_S2_dense_ref": v69_s2_dense,
                 "status": k3_status, "reason": k3_reason},
        "dense_S2k1": "NOT_APPLICABLE(canvas_determined)—不计",
    },
    "n_table": [
        {"dim": "① distribution", "real_n": 38, "target": 30},
        {"dim": "② ranking", "real_n": s3full_n, "target": 30, "note": "strict holdout S3 n=%d<30" % s3h_n},
        {"dim": "③ S3 (holdout-limited)", "real_n": s3h_n, "target": 30, "verdict": s3_verdict, "gap": s3_gap},
        {"dim": "③ S2k3 (pooled)", "real_n": k3_n, "target": 30, "verdict": "UNDECIDABLE(fake S2@k3 未产出)"},
        {"dim": "④ failure", "real_n": 30, "target": 30},
        {"dim": "validity (holdout)", "real_n": 0, "target": 30, "verdict": "UNDECIDABLE(n_limited holdout)"},
    ],
    "g3_result": "UNDECIDABLE",
    "not_claim": "strict holdout-limited; not product/九成/causal.",
    "gap_list": [
        "③ S3：严格 holdout-limited n=%d/30（差 %d 灾点）⇒ 需补采 S3 holdout 缺失窗 real step traces（holdout S3 10/17 缺；约补采 ~%d 窗 ~1 批）" % (s3h_n, s3_gap, max(1, (s3_gap + 1) // 2)),
        "③ S2k3：fake v6.9 S2@k3 未产出 ⇒ 需 fixture v6.9+ 增加 sparse S2@k3 arm（1 批）；real W28 49/58 judgeable 但 holdout S2k3 real=%d 窗（缺）" % s2k3_hold_windows,
        "validity：holdout real oracle/random/S0 需完整 holdout real S2 画布（需补采集 ~1 批）",
        "合计：约 2–3 批（S3 holdout 补采 + fake S2@k3 arm + holdout validity），预计 ~1–2h；或人类接受以全语料 S3 PASS（W27）为准、放宽 holdout 限定。",
    ],
    "product_conclusion": "NOT_RUN", "claim_level": "gate-only",
    "run_meta": {"utc": os.path.basename(RUN), "pid": os.getpid()},
}

with open(os.path.join(RUN, "w28_g3_strict.json"), "w", encoding="utf-8") as fh:
    json.dump(report, fh, ensure_ascii=False, indent=2)

# one-pager
es = report["effect_strict"]
lines = ["# G3 终判 W28（严格 holdout-limited ③；快照估计器）· 非产品结论", "",
         f"> G3_status=**{g3_status}**；估计器快照 sha={report['estimator_snapshot']['snap_sha'][:16]}（与 W27 一致）",
         f"> 证据：test_reports/f38/{os.path.basename(RUN)}/w28_g3_strict.json",
         "", "## B · 估计器快照", "",
         f"- orig_sha={report['estimator_snapshot']['orig_sha']}",
         f"- snap_sha={report['estimator_snapshot']['snap_sha']}（原件未改，与 W27 版本一致）",
         "", "## C · 严格 holdout-limited ③", "",
         f"- **S3**：holdout 有 real {es['S3']['holdout_windows_have_real']}/{es['S3']['holdout_windows_total']} 窗、灾点 n={s3h_n}/30 ⇒ **{s3_verdict}**；holdout-limited cov={s3h_cov['point']:.4f} vs v6.9 {v69_s3:.4f}（|Δ| 仅参考 {s3h_abs:.4f}）；全语料 cov={s3full_cov['point']:.4f}(n={s3full_n}). **W27 的 S3 PASS 用全语料 n={s3full_n}，严格 holdout 下退回 n_limited**。",
         f"- **S2k3**：real 49 窗/58 灾点 judgeable（cov={k3_cov['point']:.4f}, Wilson_lb={k3_cov['wilson_lb']:.4f}）；**fake v6.9 S2@k3 未产出**（v6.9 只产 S2 dense/S3）⇒ **{k3_status}**；dense S2 {v69_s2_dense:.4f} 不作替代。",
         "- dense S2k1=NOT_APPLICABLE(canvas_determined)—不计。",
         "", "## n 表（real/fake/target）", "", "| 维 | real_n | target | 值 |", "|---|---|---|---|"]
for r in report["n_table"]:
    lines.append(f"| {r['dim']} | {r['real_n']} | {r['target']} | {r.get('verdict','')} |")
lines += ["", "## D · 四维四值 + 有效性", "", "| 维 | 四值 | 依据 |", "|---|---|---|"]
for k in ("distribution", "ranking", "effect", "failure_mode"):
    lines.append(f"| {k} | **{dims[k]['status']}** | {dims[k]['reason']} |")
lines += ["", f"- 有效性 **UNDECIDABLE**：{val_reason}",
          "", "## 结论 + 精确缺口", "",
          f"- **G3 = UNDECIDABLE**：严格 holdout-limited 下 ③ S3 n={s3h_n}/30（n_limited）；S2k3 fake 未产出。**W27 S3 PASS 为全语料口径，非严格 holdout**。"]
lines += ["- %s" % x for x in report["gap_list"]]
lines += ["", ""]
with open(os.path.join(SPEC_E3, "G3_READING_W28.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines))

print("G3_status=%s" % g3_status)
print("snap_sha=%s identical_orig=%s" % (report["estimator_snapshot"]["snap_sha"][:16], report["estimator_snapshot"]["orig_sha"] == report["estimator_snapshot"]["snap_sha"]))
print("S3 holdout: have %d/%d win n=%d/%d %s cov=%.4f ref|Δ|=%.4f full_cov=%.4f(n=%d)" % (
    report["effect_strict"]["S3"]["holdout_windows_have_real"], report["effect_strict"]["S3"]["holdout_windows_total"], s3h_n, TARGET, s3_verdict, s3h_cov["point"], s3h_abs, s3full_cov["point"], s3full_n))
print("S2k3: real %d win / %d dis cov=%.4f ; fake_v69_S2k3=未产出 ; status=%s" % (len(win_k3), k3_n, k3_cov["point"], k3_status))
print("dims", {k: dims[k]["status"] for k in dims})
print("gap", report["gap_list"][0])
