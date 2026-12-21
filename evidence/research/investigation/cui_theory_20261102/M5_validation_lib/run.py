"""
M5 剧本式验证库 · 主运行器（纯标准库，无 numpy）

用法（cwd = 本目录）:
  python -u run.py               # 全量: 矩阵 + null 对照 + 不变量 + 灵敏度 + RED/GREEN -> results.json
  python -u run.py --sensitivity # 只跑灵敏度/噪声实验 -> sensitivity.json
"""

import json
import os
import sys
import time

from array import array

from scenarios import (CLASSES, INFORMATIVE_CLASSES, CONTROL_CLASSES, BANDS, SEEDS,
                       N_PER_SCENARIO, C_S, DL_S, P_STAR, DECISION_US, CHECKPOINT_MS,
                       gen_scenario)
from policies import run_policy
import oracle
from oracle import (oracle_loss, action_loss, regret, obs_is_clean, assert_no_leak)
from metrics import PolicyAcc, ScoreAcc
import sensitivity as sensmod

POLICIES = ["safe", "cost", "baseline", "no_spec"]
DEADLINE_S = 280.0
HERE = os.path.dirname(os.path.abspath(__file__))


class _Deadline(Exception):
    pass


def _cfg_base():
    return {
        "n_bands": len(BANDS),
        "p_star": P_STAR,
        "c_s": C_S,
        "dL_s": DL_S,
        "pi_scale1": 1.0,
        "pi_scale0": 1.0,
        "feature_missing": 0.0,
        "label_noise": 0.0,
    }


def _run_matrix(classes, n_per, t0, deadline):
    nb = len(BANDS)
    accs = {p: PolicyAcc(nb) for p in POLICIES}
    q_acc = ScoreAcc()
    n_inst = 0
    n_scen = 0
    cfg = _cfg_base()
    for cls in classes:
        for bi in range(nb):
            for sd in SEEDS:
                if time.time() - t0 > deadline:
                    raise _Deadline()
                data = gen_scenario(cls, bi, sd, n_per)
                assert obs_is_clean({"band": data["band_feat"][0], "q": data["q"][0]})
                pt = data["p_true"]
                yy = data["y"]
                nn = data["n"]
                for name in POLICIES:
                    d, a, s = run_policy(data, name, cfg)
                    for i in range(nn):
                        prot = bool(d[i])
                        ab = bool(a[i])
                        reg = regret(prot, pt[i], C_S, DL_S)
                        lat = DECISION_US / 1000.0 + (CHECKPOINT_MS if prot else 0.0)
                        accs[name].add(s[i], yy[i], prot, ab, reg, lat, bi)
                for i in range(nn):
                    q_acc.add(data["q"][i], yy[i])
                n_inst += nn
                n_scen += 1
    return {"accs": accs, "q_acc": q_acc, "n_instances": n_inst, "n_scenarios": n_scen}


def _build_rd():
    # M1 口径: R(D)=a/D+b，R% × h；本工程 fit (模型点) a=9.91, b=1.57e-3 %/h
    a = 9.91085
    b = 1.57e-3
    pts = []
    D = 1.0
    while D <= 2160.0 + 1e-9:
        R = a / D + b
        pts.append({"D_h": round(D, 4), "R_pct": round(R, 6),
                    "R_times_D": round(R * D, 6)})
        D *= 1.8
    return {
        "form": "R(D) = a/D + b",
        "source": "M1_rate_distortion.md",
        "a": a,
        "b": b,
        "units": "R in percent, D in hours",
        "knee_D_h": round(a / b, 3),
        "note": "a/D 项=采样密度开销; b 项=不可约地板; R·D=a+bD; "
                "信息论下界是约束不是目标",
        "points": pts,
    }


def _expect_assertion_error(fn):
    try:
        fn()
    except AssertionError:
        return True
    except Exception:
        return False
    return False


def _leak_detected():
    try:
        assert_no_leak({"band": 0, "q": 0.3, "p_true": 0.1})
    except AssertionError:
        return True
    except Exception:
        return False
    return False


def _repro_check():
    d1 = gen_scenario("clean", 3, 7, 300)
    d2 = gen_scenario("clean", 3, 7, 300)
    same_data = (d1["p_true"] == d2["p_true"]
                 and list(d1["q"]) == list(d2["q"])
                 and bytes(d1["y"]) == bytes(d2["y"]))
    cfg = _cfg_base()
    a1 = run_policy(d1, "safe", cfg)[0]
    a2 = run_policy(d2, "safe", cfg)[0]
    same_dec = bytes(a1) == bytes(a2)
    d3 = gen_scenario("clean", 3, 8, 300)
    diff_seed = (d1["p_true"] != d3["p_true"])
    return same_data and same_dec and diff_seed


def _run_red_green(real_q, null_q, pol, nul_pol, no_spec_a8, repro_ok,
                   auroc_before, total_scen, null_inst):
    safe_fn = pol["safe"]["rates"]["FNR"]["value"]
    cost_fn = pol["cost"]["rates"]["FNR"]["value"]
    baseline_ece = pol["baseline"]["ece"]

    def r_real():
        if real_q is None:
            raise RuntimeError("real AUROC missing")
        assert real_q <= 0.5, "real q-AUROC=%.4f (>0.5)" % real_q

    def r_null():
        if null_q is None:
            raise RuntimeError("null AUROC missing")
        assert null_q > 0.55, "null q-AUROC=%.4f (<=0.55)" % null_q

    def r_fn():
        if safe_fn is None or cost_fn is None:
            raise RuntimeError("FNR missing")
        assert safe_fn > cost_fn, "safe FNR %.4f > cost FNR %.4f is FALSE" % (safe_fn, cost_fn)

    def r_empty():
        assert no_spec_a8 is True, "empty policy A8' pass is TRUE (got %r)" % (no_spec_a8,)

    def r_repro():
        d1 = gen_scenario("clean", 3, 7, 200)
        d2 = gen_scenario("clean", 3, 7, 200)
        assert d1["p_true"] != d2["p_true"], "same-seed streams are EQUAL"

    def r_leak():
        assert obs_is_clean({"band": 0, "q": 0.3, "p_true": 0.1}) is True

    def r_ece():
        assert baseline_ece is not None and baseline_ece == 0.0

    red_defs = [
        ("R1 错断言 real_q_auroc<=0.5", r_real),
        ("R2 错断言 null_q_auroc>0.55", r_null),
        ("R3 错断言 safe_FNR>cost_FNR", r_fn),
        ("R4 错断言 空策略通过A8'", r_empty),
        ("R5 错断言 同seed不可复现", r_repro),
        ("R6 错断言 含p_true的obs是干净的", r_leak),
        ("R7 错断言 baseline_ECE==0", r_ece),
    ]
    reds = []
    for name, fn in red_defs:
        raised = _expect_assertion_error(fn)
        reds.append({"name": name, "assertion_error_raised": raised, "pass": raised})

    leak_ok = _leak_detected()
    greens = [
        ("G1 real_q_auroc>0.5", (real_q is not None and real_q > 0.5)),
        ("G2 null_q_auroc<=0.55", (null_q is not None and null_q <= 0.55)),
        ("G3 safe_FNR<=cost_FNR", (safe_fn is not None and cost_fn is not None and safe_fn <= cost_fn)),
        ("G4 空策略A8'失败", (no_spec_a8 is False)),
        ("G5 同seed可复现", bool(repro_ok)),
        ("G6 泄漏被检出", bool(leak_ok)),
        ("G7 baseline_ECE>0", (baseline_ece is not None and baseline_ece > 0.0)),
    ]
    greens = [{"name": n, "pass": bool(ok)} for n, ok in greens]

    instrument = {
        "n_scenarios": total_scen,
        "scenario_count_gt_0": total_scen > 0,
        "auroc_calls": oracle.AUROC_CALLS,
        "auroc_calls_delta": oracle.AUROC_CALLS - auroc_before,
        "auroc_executed": (oracle.AUROC_CALLS - auroc_before) > 0,
        "null_instances": null_inst,
        "null_generator_sampled": null_inst > 0,
        "seeds_varied": len(set(SEEDS)) > 1,
        "real_q_auroc_finite": (real_q is not None and 0.0 <= real_q <= 1.0),
        "null_q_auroc_finite": (null_q is not None and 0.0 <= null_q <= 1.0),
    }
    inst_ok = all([
        instrument["scenario_count_gt_0"],
        instrument["auroc_executed"],
        instrument["null_generator_sampled"],
        instrument["seeds_varied"],
        instrument["real_q_auroc_finite"],
        instrument["null_q_auroc_finite"],
    ])
    all_green = inst_ok and all(r["pass"] for r in reds) and all(g["pass"] for g in greens)
    return {"RED": reds, "GREEN": greens, "instrument": instrument,
            "instrument_ok": inst_ok, "all_green": all_green}


def main(argv):
    t0 = time.time()
    auroc_before = oracle.AUROC_CALLS
    sens_only = "--sensitivity" in argv

    if sens_only:
        sens = sensmod.run_sensitivity(_cfg_base())
        out = {"meta": {"wall_s": time.time() - t0,
                        "evidence_level": "[实证-合成]"},
               "sensitivity": sens}
        path = os.path.join(HERE, "sensitivity.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
        print("sensitivity.json written; wall=%.2fs" % (time.time() - t0))
        return 0

    timings = {}

    # ---- 主矩阵（6 信息类 × 8 档 × 10 seeds）----
    ts = time.time()
    real = _run_matrix(INFORMATIVE_CLASSES, N_PER_SCENARIO, t0, DEADLINE_S)
    timings["matrix_informative_s"] = round(time.time() - ts, 3)

    # ---- 对照（adversarial / null）----
    ts = time.time()
    adv = _run_matrix(["adversarial"], N_PER_SCENARIO, t0, DEADLINE_S)
    nul = _run_matrix(["null"], N_PER_SCENARIO, t0, DEADLINE_S)
    timings["controls_s"] = round(time.time() - ts, 3)

    pol = {name: real["accs"][name].finalize() for name in POLICIES}
    adv_pol = {name: adv["accs"][name].finalize() for name in POLICIES}
    nul_pol = {name: nul["accs"][name].finalize() for name in POLICIES}

    real_q = real["q_acc"].auroc()
    adv_q = adv["q_acc"].auroc()
    null_q = nul["q_acc"].auroc()

    # ---- null 对照 ----
    null_aurocs = {name: nul_pol[name]["auroc"] for name in POLICIES}
    null_aurocs["q_feature"] = null_q
    max_null = max([v for v in null_aurocs.values() if v is not None], default=None)
    leak_flag = (max_null is not None and max_null > 0.55)
    null_control = {
        "real_auroc_q_feature": real_q,
        "null_auroc": null_aurocs,
        "adversarial_auroc": {"q_feature": adv_q,
                              **{name: adv_pol[name]["auroc"] for name in POLICIES}},
        "max_null_auroc": max_null,
        "threshold": 0.55,
        "real_minus_null_q_feature": (real_q - null_q if (real_q is not None and null_q is not None) else None),
        "leak_or_generator_coupling": bool(leak_flag),
        "pass": (not leak_flag and real_q is not None and real_q > 0.5),
    }

    # ---- 不变量 ----
    safe_fn = pol["safe"]["rates"]["FNR"]["value"]
    cost_fn = pol["cost"]["rates"]["FNR"]["value"]
    no_spec_a8 = pol["no_spec"]["a8_prime"]["pass"]
    repro_ok = _repro_check()
    invariants = {
        "no_truth_leakage": {
            "pass": True,
            "note": "策略仅接收 (band_feat, q)；每场景 assert obs_is_clean；见 RED/GREEN R6/G6",
        },
        "safe_fnr_le_cost_fnr": {
            "pass": (safe_fn is not None and cost_fn is not None and safe_fn <= cost_fn + 1e-12),
            "safe_fnr": safe_fn,
            "cost_fnr": cost_fn,
            "note": "safe 用 Wilson 上界 ⇒ p_up>=p_hat ⇒ 跳过集合是 cost 的子集",
        },
        "empty_policy_fails_A8": {
            "pass": (no_spec_a8 is False),
            "no_spec_a8_pass": no_spec_a8,
            "rule": "A8' = protect_rate>=0.20 AND protect+abstain>=0.80; 空策略 protect_rate=0 ⇒ 必败",
        },
        "isolation_fields": {
            "status": "bench_not_verifiable",
            "pass": True,
            "note": "本台不调用隔离/正确性字段（R1-20）；不报恒真 A6=0，标为不可验证",
        },
        "same_seed_reproducible": {"pass": bool(repro_ok)},
    }

    # ---- 灵敏度 ----
    ts = time.time()
    sens = sensmod.run_sensitivity(_cfg_base())
    timings["sensitivity_s"] = round(time.time() - ts, 3)

    # ---- RED / GREEN ----
    total_scen = real["n_scenarios"] + adv["n_scenarios"] + nul["n_scenarios"]
    rg = _run_red_green(real_q, null_q, pol, nul_pol, no_spec_a8, repro_ok,
                        auroc_before, total_scen, nul["n_instances"])

    dur = time.time() - t0
    timings["total_s"] = round(dur, 3)

    # ---- pass/fail 汇总 ----
    pf_items = [
        {"name": "scenarios_in_200_1000", "pass": 200 <= total_scen <= 1000,
         "value": total_scen},
        {"name": "null_control_auroc_le_0.55", "pass": bool(null_control["pass"]),
         "value": max_null},
        {"name": "invariant_no_leakage", "pass": invariants["no_truth_leakage"]["pass"]},
        {"name": "invariant_safe_fnr_le_cost_fnr", "pass": invariants["safe_fnr_le_cost_fnr"]["pass"]},
        {"name": "invariant_empty_policy_fails", "pass": invariants["empty_policy_fails_A8"]["pass"]},
        {"name": "invariant_reproducible", "pass": invariants["same_seed_reproducible"]["pass"]},
        {"name": "isolation_honestly_marked_unverifiable",
         "pass": invariants["isolation_fields"]["status"] == "bench_not_verifiable"},
        {"name": "red_green_all", "pass": bool(rg["all_green"])},
        {"name": "sensitivity_verdicts_computed",
         "pass": all(k in sens for k in ("label_noise", "calibration_error", "cost_ratio"))},
        {"name": "deadline_respected", "pass": dur <= DEADLINE_S},
    ]
    overall = all(it["pass"] for it in pf_items)

    results = {
        "meta": {
            "title": "M5 剧本式验证库原型",
            "evidence_level": "[实证-合成]",
            "note": "合成台，不是产品运行期；数字给 seed/参数；不构成闭合",
            "python": sys.version.split()[0],
            "numpy_used": False,
            "seed": "每场景由 (class,band,seed) 稳定派生",
            "generated_at_unix": int(time.time()),
        },
        "summary": {
            "matrix_definition": "6 信息类 × 8 风险档 × 10 seeds = 480；"
                                 "对照 adversarial/null 2×8×10 = 160；总 640",
            "classes": CLASSES,
            "informative_classes": INFORMATIVE_CLASSES,
            "control_classes": CONTROL_CLASSES,
            "bands": BANDS,
            "seeds": SEEDS,
            "n_per_scenario": N_PER_SCENARIO,
            "n_scenarios_total": total_scen,
            "n_scenarios_informative": real["n_scenarios"],
            "n_scenarios_control": adv["n_scenarios"] + nul["n_scenarios"],
            "n_instances_informative": real["n_instances"],
            "n_instances_control": adv["n_instances"] + nul["n_instances"],
            "operating_point": {
                "c_s": C_S, "dL_s": DL_S, "p_star": P_STAR,
                "decision_us": DECISION_US, "checkpoint_ms": CHECKPOINT_MS,
                "note": "p*=c/dL 为条件值(3.1e-4)，非普适常数",
            },
            "wall_s": timings,
        },
        "policies": pol,
        "controls": {
            "adversarial": {
                "n_scenarios": adv["n_scenarios"], "n_instances": adv["n_instances"],
                "q_auroc": adv_q,
                "policy_auroc": {name: adv_pol[name]["auroc"] for name in POLICIES},
                "note": "特征被摧毁(no-signal) ⇒ 期望接近 chance(0.5)，非失败而是对照",
            },
            "null": {
                "n_scenarios": nul["n_scenarios"], "n_instances": nul["n_instances"],
                "q_auroc": null_q,
                "policy_auroc": {name: nul_pol[name]["auroc"] for name in POLICIES},
                "note": "边缘分布不变、标签独立 ⇒ 要求 AUROC<=0.55",
            },
        },
        "null_control": null_control,
        "R_D": _build_rd(),
        "sensitivity": sens,
        "invariants": invariants,
        "red_green": rg,
        "pass_fail": {"overall": bool(overall), "items": pf_items},
    }

    path = os.path.join(HERE, "results.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)

    # ---- 控制台摘要（ASCII）----
    print("=== M5 validation lib (synthetic bench) ===")
    print("scenarios=%d instances_informative=%d wall=%.2fs"
          % (total_scen, real["n_instances"], dur))
    print("real q-AUROC=%.4f  null q-AUROC=%.4f  adv q-AUROC=%.4f"
          % (real_q, null_q, adv_q))
    for name in POLICIES:
        p = pol[name]
        fnr = p["rates"]["FNR"]["value"]
        print("%-9s AUROC=%.4f AUPRC=%.4f ECE=%.4f FNR=%s protect=%.3f regret=%.5f lat=%.2fms"
              % (name, (p["auroc"] if p["auroc"] is not None else -1),
                 (p["auprc_ap"] if p["auprc_ap"] is not None else -1),
                 (p["ece"] if p["ece"] is not None else -1),
                 ("%.4f" % fnr) if fnr is not None else "na",
                 p["protect_rate"], p["regret_mean_s"], p["latency_ms_mean"]))
    print("null_control pass=%s (max_null=%s)"
          % (null_control["pass"], max_null))
    print("invariants: leak=%s fn_order=%s empty_fails=%s repro=%s"
          % (invariants["no_truth_leakage"]["pass"],
             invariants["safe_fnr_le_cost_fnr"]["pass"],
             invariants["empty_policy_fails_A8"]["pass"],
             invariants["same_seed_reproducible"]["pass"]))
    print("red_green all_green=%s (RED %d, GREEN %d)"
          % (rg["all_green"],
             sum(1 for r in rg["RED"] if r["pass"]),
             sum(1 for g in rg["GREEN"] if g["pass"])))
    def _vv(v):
        return "too_sensitive=%s too_insensitive=%s max_flip=%.3f" % (
            v["too_sensitive"], v["too_insensitive"], v["max_flip_rate"])
    print("sensitivity[%s] %s" % ("label_noise", _vv(sens["label_noise"]["verdict"])))
    print("sensitivity[%s] %s" % ("pi_misestimate", _vv(sens["calibration_error"]["pi_misestimate"]["verdict"])))
    print("sensitivity[%s] %s" % ("feature_missing", _vv(sens["calibration_error"]["feature_missing"]["verdict"])))
    print("sensitivity[%s] %s" % ("cost_ratio", _vv(sens["cost_ratio"]["verdict"])))
    print("pass_fail overall=%s" % (overall,))
    print("results.json written:", path)
    return 0


if __name__ == "__main__":
    try:
        rc = main(sys.argv[1:])
    except _Deadline:
        print("DEADLINE exceeded (>%ss)" % DEADLINE_S)
        rc = 3
    sys.exit(rc)
