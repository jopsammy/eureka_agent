"""
M5 剧本式验证库 · 灵敏度 / 噪声控制实验（纯标准库）

三组:
  (a) 标签噪声 0–30%
  (b) 校准误差: π 误估 (π1 缩放) + 特征缺失 (q 失效)
  (c) 成本/损失比 ρ = ΔL/c 变化

判据:
  * 过敏感 = 微小扰动下 决策翻转率>0.10 或 regret 跳变(>2x+1e-3s)
  * 过迟钝 = 应当变化的指标几乎不变 (range<阈值) 且 翻转率<0.01 ⇒ 判据恒真/无区分力
  * 信息论下界是约束不是目标: 不要求达到下界, 只要求"不假绿、可区分"
"""

import random
import time
from array import array

from scenarios import gen_scenario, INFORMATIVE_CLASSES, BANDS, C_S, DL_S
from policies import run_policy
from oracle import auroc, regret, CalibAcc

SENS_SEEDS = [0, 1]
SENS_N = 600

FLIP_TH = 0.10
REGRET_RATIO_TH = 2.0
REGRET_ABS_FLOOR = 1e-3
INSENS_AUROC_RANGE = 0.02
INSENS_ECE_RANGE = 0.01
INSENS_PROTECT_RANGE = 0.02
INSENS_FLIP = 0.01


def _build(classes, n=SENS_N, seeds=SENS_SEEDS):
    cache = []
    for cls in classes:
        for bi in range(len(BANDS)):
            for sd in seeds:
                cache.append(gen_scenario(cls, bi, sd, n))
    return cache


def _mk(cfg_base, **kw):
    c = dict(cfg_base)
    c.update(kw)
    return c


def _batch(cache, policy, cfg):
    dec = bytearray()
    scores = array("d")
    labels = array("b")
    cal = CalibAcc()
    prot = 0
    abst = 0
    reg = 0.0
    n = 0
    c_s = cfg["c_s"]
    dL = cfg["dL_s"]
    for data in cache:
        d, a, s = run_policy(data, policy, cfg)
        dec.extend(d)
        scores.extend(s)
        labels.extend(data["y"])
        pt = data["p_true"]
        yy = data["y"]
        nn = data["n"]
        for i in range(nn):
            reg += regret(bool(d[i]), pt[i], c_s, dL)
            if d[i]:
                prot += 1
            if a[i]:
                abst += 1
            cal.add(s[i], yy[i])
        n += nn
    ca = cal.final()
    return {
        "n": n,
        "decisions": dec,
        "auroc": auroc(scores, labels),
        "ece": ca["ece"],
        "brier": ca["brier"],
        "protect_rate": (prot / n) if n else None,
        "abstain_rate": (abst / n) if n else None,
        "regret_mean_s": (reg / n) if n else None,
    }


def _flip(a, b):
    n = len(a)
    if n == 0:
        return None
    diff = 0
    for x, y in zip(a, b):
        if x != y:
            diff += 1
    return diff / n


def _run_grid(cache, policy, cfgs, ref_idx):
    results = []
    for cfg in cfgs:
        c = dict(cfg)
        ln = c.get("label_noise", 0.0)
        if ln > 0.0:
            c["rng"] = random.Random(9001 + int(ln * 1000) * 7 + (0 if policy == "safe" else 13))
        results.append(_batch(cache, policy, c))
    ref_dec = results[ref_idx]["decisions"]
    for r in results:
        r["flip_rate"] = _flip(r["decisions"], ref_dec)
    return results


def _series(res, key):
    return [r[key] for r in res]


def _max_abs_range(vals):
    vv = [v for v in vals if v is not None]
    if len(vv) < 2:
        return 0.0
    return max(vv) - min(vv)


def _verdict(grid, series, ref_idx, small_idx, metric_key,
             insens_range, regret_ratio_th=REGRET_RATIO_TH,
             flip_th=FLIP_TH):
    per_policy = {}
    metric_ranges = {}
    max_flip = 0.0
    for pol, res in series.items():
        ts = False
        ev = []
        fr = res[small_idx]["flip_rate"]
        if fr is not None and fr > flip_th:
            ts = True
            ev.append({"reason": "flip_rate", "value": fr})
        reg_ref = res[ref_idx]["regret_mean_s"]
        reg_cur = res[small_idx]["regret_mean_s"]
        if reg_ref is not None and reg_cur is not None:
            if reg_cur > regret_ratio_th * reg_ref + REGRET_ABS_FLOOR:
                ts = True
                ev.append({"reason": "regret_jump", "ref": reg_ref, "cur": reg_cur})
        metric_range = _max_abs_range(_series(res, metric_key))
        pol_max_flip = 0.0
        for r in res:
            if r["flip_rate"] is not None:
                pol_max_flip = max(pol_max_flip, r["flip_rate"])
        ti = (metric_range < insens_range) and (pol_max_flip < INSENS_FLIP)
        per_policy[pol] = {
            "too_sensitive": ts,
            "too_insensitive": ti,
            "metric_range": metric_range,
            "max_flip_rate": pol_max_flip,
            "evidence": ev,
        }
        metric_ranges[pol] = metric_range
        max_flip = max(max_flip, pol_max_flip)

    too_sensitive = any(v["too_sensitive"] for v in per_policy.values())
    too_insensitive = all(v["too_insensitive"] for v in per_policy.values())
    too_sensitive_evidence = [{"policy": p, **e}
                              for p, v in per_policy.items() for e in v["evidence"]]

    return {
        "too_sensitive": too_sensitive,
        "too_insensitive": too_insensitive,
        "metric_key": metric_key,
        "metric_range": metric_ranges,
        "max_flip_rate": max_flip,
        "per_policy": per_policy,
        "thresholds": {
            "flip_rate": flip_th,
            "regret_ratio": regret_ratio_th,
            "insensitive_metric_range": insens_range,
            "insensitive_flip_rate": INSENS_FLIP,
        },
        "too_sensitive_evidence": too_sensitive_evidence,
    }


def _pack(series):
    out = {}
    for pol, res in series.items():
        out[pol] = {
            "auroc": _series(res, "auroc"),
            "ece": _series(res, "ece"),
            "brier": _series(res, "brier"),
            "regret_mean_s": _series(res, "regret_mean_s"),
            "protect_rate": _series(res, "protect_rate"),
            "abstain_rate": _series(res, "abstain_rate"),
            "flip_rate": _series(res, "flip_rate"),
        }
    return out


def run_sensitivity(cfg_base):
    t0 = time.time()
    info_cache = _build(INFORMATIVE_CLASSES)
    cen_cache = _build(["censored"])

    result = {
        "subset": {
            "classes_informative": INFORMATIVE_CLASSES,
            "seeds": SENS_SEEDS,
            "n_per_scenario": SENS_N,
            "n_scenarios_informative": len(info_cache),
            "n_scenarios_censored": len(cen_cache),
            "note": "灵敏度子集（小样本，仅示意方向，不外推）",
        },
        "criteria_note": (
            "信息论下界是约束不是目标：不要求达到下界，只要求不违反；"
            "验证目标=不假绿、可区分。过敏感=微小扰动翻转率>0.10 或 regret 跳变>2x+1e-3s；"
            "过迟钝=应变化指标 range<阈值 且 翻转率<0.01（判据恒真/无区分力）"
        ),
    }

    # ---- (a) 标签噪声 ----
    grid_ln = [0.0, 0.05, 0.1, 0.2, 0.3]
    series_ln = {}
    for policy in ("safe", "cost"):
        cfgs = [_mk(cfg_base, label_noise=e) for e in grid_ln]
        res = _run_grid(info_cache, policy, cfgs, ref_idx=0)
        series_ln[policy] = res
    v_ln = _verdict(grid_ln, series_ln, ref_idx=0, small_idx=1, metric_key="auroc",
                    insens_range=INSENS_AUROC_RANGE)
    result["label_noise"] = {
        "grid": grid_ln,
        "reference": 0.0,
        "series": _pack(series_ln),
        "verdict": v_ln,
    }

    # ---- (b) 校准误差: π 误估 + 特征缺失 ----
    grid_pi = [0.5, 0.75, 1.0, 1.25, 1.5, 2.0]
    series_pi = {}
    for policy in ("safe", "cost"):
        cfgs = [_mk(cfg_base, pi_scale1=g) for g in grid_pi]
        res = _run_grid(cen_cache, policy, cfgs, ref_idx=2)
        series_pi[policy] = res
    v_pi = _verdict(grid_pi, series_pi, ref_idx=2, small_idx=3, metric_key="ece",
                    insens_range=INSENS_ECE_RANGE)

    grid_fm = [0.0, 0.25, 0.5, 0.75, 1.0]
    series_fm = {}
    for policy in ("safe", "cost"):
        cfgs = [_mk(cfg_base, feature_missing=g) for g in grid_fm]
        res = _run_grid(info_cache, policy, cfgs, ref_idx=0)
        series_fm[policy] = res
    v_fm = _verdict(grid_fm, series_fm, ref_idx=0, small_idx=1, metric_key="auroc",
                    insens_range=INSENS_AUROC_RANGE)

    result["calibration_error"] = {
        "pi_misestimate": {
            "grid_pi_scale1": grid_pi,
            "reference": 1.0,
            "subset": "censored only",
            "series": _pack(series_pi),
            "verdict": v_pi,
        },
        "feature_missing": {
            "grid_missing_frac": grid_fm,
            "reference": 0.0,
            "subset": "informative",
            "series": _pack(series_fm),
            "verdict": v_fm,
        },
    }

    # ---- (c) 成本/损失比 ρ = ΔL/c ----
    grid_rho = [10.0, 31.6, 100.0, 316.0, 1000.0, 3162.0, 10000.0, 3225.8]
    grid_rho.sort()
    ref_idx = grid_rho.index(3225.8)
    series_rho = {}
    for policy in ("safe", "cost"):
        cfgs = []
        for rho in grid_rho:
            cfgs.append(_mk(cfg_base, p_star=1.0 / rho, dL_s=C_S * rho, c_s=C_S))
        res = _run_grid(info_cache, policy, cfgs, ref_idx=ref_idx)
        series_rho[policy] = res
    # small perturbation index: nearest neighbour of reference in rho grid
    if ref_idx > 0:
        small_idx = ref_idx - 1
    else:
        small_idx = ref_idx + 1
    v_rho = _verdict(grid_rho, series_rho, ref_idx=ref_idx, small_idx=small_idx,
                     metric_key="protect_rate", insens_range=INSENS_PROTECT_RANGE)
    result["cost_ratio"] = {
        "grid_rho": grid_rho,
        "p_star_grid": [1.0 / r for r in grid_rho],
        "reference_rho": 3225.8,
        "reference_p_star": 1.0 / 3225.8,
        "series": _pack(series_rho),
        "verdict": v_rho,
        "note": "AUROC/ECE 不应随 p* 变化（score 不依赖阈值）——这是自检项；"
                "protect_rate/regret/flip 应变化",
    }

    # 自检：cost_ratio 下 safe/cost 的 AUROC 应近似不变（阈值不改变 score）
    auroc_stability = {}
    for pol in ("safe", "cost"):
        vals = [v for v in _series(series_rho[pol], "auroc") if v is not None]
        auroc_stability[pol] = _max_abs_range(vals)
    result["cost_ratio"]["auroc_stability_range"] = auroc_stability

    result["wall_s"] = round(time.time() - t0, 3)
    return result


if __name__ == "__main__":
    from scenarios import C_S as _C
    cfg = {"n_bands": len(BANDS), "p_star": _C / DL_S, "c_s": _C, "dL_s": DL_S,
           "pi_scale1": 1.0, "pi_scale0": 1.0, "feature_missing": 0.0, "label_noise": 0.0}
    import json
    r = run_sensitivity(cfg)
    print(json.dumps({k: r[k].get("verdict") for k in
                      ("label_noise",)}, ensure_ascii=False, indent=1))
    print("wall=%.2fs" % r["wall_s"])
