# -*- coding: utf-8 -*-
"""
Q3 校准轮 · 独立盲复标 · 比对与统计
读 verify/sample_labels.json + verify/_key_*.json + _sample_meta.json
输出 verify/compare_result.json（数值）并打印摘要（供写 md）
可复跑：python compare.py
统计：混淆矩阵 / 一致率 / 分层比例重估 + Beta-Jeffreys 蒙特卡洛 95% + FPC / L3 修正
"""
import json, io, sys, os, random
import numpy as np

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
OUT = "test_reports/promo_research/q3_gap/verify"
rng = np.random.default_rng(20261207)

labels = json.load(open(f"{OUT}/sample_labels.json", encoding="utf-8"))
qkey = json.load(open(f"{OUT}/_key_questions.json", encoding="utf-8"))
l3key = json.load(open(f"{OUT}/_key_l3special.json", encoding="utf-8"))
skey = json.load(open(f"{OUT}/_key_session.json", encoding="utf-8"))
meta = json.load(open(f"{OUT}/_sample_meta.json", encoding="utf-8"))

def norm_their_q(x):
    return "非决策" if x == "undecided" else x
def norm_their_s(x):
    return "非决策" if x in ("P", "ND", "U") else x

LQ = ["L1", "L2", "L3", "非决策"]
LS = ["L2", "L3", "非决策"]

def confusion(pairs, rows, cols):
    """pairs = list of (their, mine). rows/cols ordered labels."""
    m = {r: {c: 0 for c in cols} for r in rows}
    for th, my in pairs:
        if th in m and my in m[th]:
            m[th][my] += 1
    agree = sum(m[r][r] for r in rows if r in cols)
    return m, agree, len(pairs)

def beta_ci(k, n):
    "Jeffreys binomial 95% CI (point = k/n)"
    if n == 0: return (float('nan'),)*3
    a = rng.beta(k + 0.5, n - k + 0.5, 200000)
    return (k / n, float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5)))

def strat_prop(strata, Nmap, cats):
    """
    strata: dict stratum -> list of (mine_label)
    Nmap:   dict stratum -> N_h
    returns point & CI per category via Beta-Jeffreys MC + FPC, and total N.
    """
    N = sum(Nmap.values())
    draws = {c: np.zeros(200000) for c in cats}
    for h, labs in strata.items():
        N_h = Nmap[h]; n_h = len(labs)
        fpc = 1.0 if n_h <= 1 else max(0.0, (N_h - n_h) / max(1, N_h - 1))
        for c in cats:
            k = sum(1 for x in labs if x == c)
            p = k / n_h if n_h else 0.0
            d = rng.beta(k + 0.5, n_h - k + 0.5, 200000)
            d = p + (d - p) * (fpc ** 0.5)   # apply FPC on deviation
            draws[c] += (N_h / N) * d
    out = {}
    # point estimates (weighted)
    for c in cats:
        pt = 0.0
        for h, labs in strata.items():
            k = sum(1 for x in labs if x == c); n_h = len(labs)
            pt += (Nmap[h] / N) * (k / n_h if n_h else 0)
        out[c] = {"point": pt,
                  "lo": float(np.percentile(draws[c], 2.5)),
                  "hi": float(np.percentile(draws[c], 97.5))}
    return out, N

# ================= question (D2) =================
qpairs = []
qstrata = {}
for qid, my in labels["question"].items():
    thl = qkey[qid]["layer"]              # original stratum label (undecided keeps key)
    qpairs.append((norm_their_q(thl), my))
    qstrata.setdefault(thl, []).append(my)
qm, qagree, qn = confusion(qpairs, LQ, LQ)
Nmap_q = {h: meta["q_strata"][h] for h in qstrata}
qdensity, Nq = strat_prop(qstrata, Nmap_q, LQ)

# ================= session =================
spairs = []
sstrata = {}
for sid, my in labels["session"].items():
    th = norm_their_s(skey[sid]["judge"])
    mth = skey[sid]["month"]
    spairs.append((th, my))
    sstrata.setdefault(mth, []).append(my)
sm, sagree, sn = confusion(spairs, LS, LS)
Nmap_s = meta["session_month_pool"]
sdensity, Ns = strat_prop(sstrata, Nmap_s, LS)

# ================= L3 special =================
l3_labs = list(labels["l3special"].values())
k_l3 = sum(1 for x in l3_labs if x == "L3")
n_l3 = len(l3_labs)
p_l3, p_lo, p_hi = beta_ci(k_l3, n_l3)
# their D2 counts
their_L1, their_L2, their_L3 = meta["q_strata"]["L1"], meta["q_strata"]["L2"], meta["q_strata"]["L3"]
corr_l3_point = their_L3 + p_l3 * (their_L1 + their_L2)
corr_l3_lo = their_L3 + p_lo * (their_L1 + their_L2)
corr_l3_hi = their_L3 + p_hi * (their_L1 + their_L2)
# pooled with the 80-sample's their-in-{L1,L2} subset
pool_l3 = k_l3; pool_n = n_l3
for qid, my in labels["question"].items():
    th = norm_their_q(qkey[qid]["layer"])
    if th in ("L1", "L2"):
        pool_n += 1
        if my == "L3": pool_l3 += 1
p_pool, plo2, phi2 = beta_ci(pool_l3, pool_n)
corr_pool_point = their_L3 + p_pool * (their_L1 + their_L2)
corr_pool_lo = their_L3 + plo2 * (their_L1 + their_L2)
corr_pool_hi = their_L3 + phi2 * (their_L1 + their_L2)

# ================= their vs mine proportions & R2 real rate =================
their_q_prop = {
    "L1": meta["q_strata"].get("L1", 0) / Nq,
    "L2": meta["q_strata"].get("L2", 0) / Nq,
    "L3": meta["q_strata"].get("L3", 0) / Nq,
    "非决策": meta["q_strata"].get("undecided", 0) / Nq,
}
# session: R2 within-400 real rate & per-month
r2_real = 1808 / 7384
s_real_point = sdensity["L2"]["point"] + sdensity["L3"]["point"]
s_real_lo = sdensity["L2"]["lo"] + sdensity["L3"]["lo"]  # approx, not exact joint
s_real_hi = sdensity["L2"]["hi"] + sdensity["L3"]["hi"]
s_real_cnt_point = s_real_point * Ns

res = {
    "seed": 20261207,
    "question": {
        "n": qn, "strata_sampled": {h: len(v) for h, v in qstrata.items()},
        "confusion_rows_their_cols_mine": qm,
        "agreement": qagree / qn, "agree_k": qagree,
        "their_prop": their_q_prop,
        "my_density_reweighted": qdensity,
        "N": Nq,
    },
    "session": {
        "n": sn, "strata_sampled": {h: len(v) for h, v in sstrata.items()},
        "confusion_rows_their_cols_mine": sm,
        "agreement": sagree / sn, "agree_k": sagree,
        "my_density_reweighted": sdensity,
        "real_rate_point": s_real_point, "real_rate_ci_approx": [s_real_lo, s_real_hi],
        "real_count_point": s_real_cnt_point,
        "r2_real_rate": r2_real, "N_candidate_pool": Ns,
    },
    "l3_special": {
        "n": n_l3, "k_mine_L3": k_l3, "p_myL3_given_theirL12": p_l3,
        "p_ci": [p_lo, p_hi],
        "corrected_D2_L3_point": corr_l3_point,
        "corrected_D2_L3_ci": [corr_l3_lo, corr_l3_hi],
        "pooled_n": pool_n, "pooled_k": pool_l3, "pooled_p": p_pool,
        "corrected_D2_L3_pooled_point": corr_pool_point,
        "corrected_D2_L3_pooled_ci": [corr_pool_lo, corr_pool_hi],
        "their_D2": {"L1": their_L1, "L2": their_L2, "L3": their_L3},
    },
}
json.dump(res, open(f"{OUT}/compare_result.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---- print summary ----
def show_conf(m, rows, cols, title):
    print(f"\n=== {title} ===")
    print("their\\mine\t" + "\t".join(cols))
    for r in rows:
        print(r + "\t" + "\t".join(str(m[r][c]) for c in cols))

print("QUESTION n=", qn, "agreement=", f"{qagree}/{qn}", f"{qagree/qn:.3f}")
show_conf(qm, LQ, LQ, "question confusion (rows=their, cols=mine)")
print("q strata sampled:", {h: len(v) for h, v in qstrata.items()})
print("their D2 prop:", {c: round(their_q_prop[c], 4) for c in LQ})
print("MY reweighted D2 density:")
for c in LQ:
    print(f"  {c}: {qdensity[c]['point']:.4f}  [{qdensity[c]['lo']:.4f}, {qdensity[c]['hi']:.4f}]  ~count {qdensity[c]['point']*Nq:.0f}")

print("\nSESSION n=", sn, "agreement=", f"{sagree}/{sn}", f"{sagree/sn:.3f}")
show_conf(sm, LS, LS, "session confusion (rows=their, cols=mine)")
print("MY reweighted session density (candidate pool N=%d):" % Ns)
for c in LS:
    print(f"  {c}: {sdensity[c]['point']:.4f}  [{sdensity[c]['lo']:.4f}, {sdensity[c]['hi']:.4f}]  ~count {sdensity[c]['point']*Ns:.0f}")
print("real(L2+L3) point=%.4f approxCI=[%.4f,%.4f] count~%.0f ; R2 real rate=%.4f (%.0f/7384)" % (
    s_real_point, s_real_lo, s_real_hi, s_real_cnt_point, r2_real, r2_real*7384))

print("\nL3 SPECIAL: n=%d k_mine_L3=%d p=%.3f CI=[%.3f,%.3f]" % (n_l3, k_l3, p_l3, p_lo, p_hi))
print("  corrected D2 L3 (35 + p*(450+729)) = %.0f  CI=[%.0f,%.0f]" % (corr_l3_point, corr_l3_lo, corr_l3_hi))
print("  pooled n=%d k=%d p=%.3f -> corrected %.0f CI=[%.0f,%.0f]" % (pool_n, pool_l3, p_pool, corr_pool_point, corr_pool_lo, corr_pool_hi))
