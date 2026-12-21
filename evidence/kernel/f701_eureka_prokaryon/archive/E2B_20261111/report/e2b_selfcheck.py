#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""E2b self-check (E2B-REPORT): recompute headline numbers from RAW evidence
and assert they match e2b_stats.json. Read-only. Exit 0 = all checks pass."""

from __future__ import annotations

import json
import os
import sys

E2B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []
checks = 0


def load(*parts):
    with open(os.path.join(E2B, *parts), "r", encoding="utf-8") as fh:
        return json.load(fh)


def approx(a, b, tol=1e-6):
    return abs(float(a) - float(b)) <= tol


def argv_params(unit):
    """Timing/call args actually recorded in scale_lfl/<unit>/case/<unit>/cmd.json."""
    cmd = load("scale_lfl", unit, "case", unit, "cmd.json")
    argv = cmd.get("argv") or []
    kv = {}
    i = 0
    while i < len(argv):
        tok = str(argv[i])
        if tok.startswith("--"):
            k = tok[2:]
            if i + 1 < len(argv) and not str(argv[i + 1]).startswith("--"):
                kv[k] = argv[i + 1]
                i += 2
            else:
                kv[k] = True
                i += 1
        else:
            i += 1
    return {k: int(kv.get(k)) for k in (
        "steady-ms", "warmup-ms", "drain-ms", "poll-ms", "max-api-calls")}


def check(name, cond, detail):
    global checks
    checks += 1
    if cond:
        print("PASS  %-46s %s" % (name, detail))
    else:
        print("FAIL  %-46s %s" % (name, detail))
        fails.append(name)


def main():
    # E2B_STATS_PATH lets the red-first-proof harness point the same checks at a
    # deliberately corrupted copy (so a RED result proves the check is not vacuous).
    stats_path = os.environ.get("E2B_STATS_PATH") or os.path.join(
        E2B, "stats", "e2b_stats.json")
    with open(stats_path, "r", encoding="utf-8") as fh:
        stats = json.load(fh)
    ablation = load("stats", "e2b_ablation.json")

    # ---- M1 recompute from raw ----
    for wl, bpath, tpath in [
        ("W1", ("baseline", "M1_w1", "M1.baseline.json"), ("treatment_v2", "M1_w1", "M1.fixed.json")),
        ("W2", ("baseline", "M1_w2", "M1.baseline.json"), ("treatment_v2", "M1_w2", "M1.fixed.json")),
    ]:
        b = load(*bpath)["value"]
        t = load(*tpath)["value"]
        cell = stats["metrics"]["M1"]["workloads"][wl]
        check("M1 %s baseline value" % wl, approx(cell["baseline"]["value"], b), "%.4f" % b)
        check("M1 %s treatment value" % wl, approx(cell["treatment"]["value"], t), "%.4f" % t)
        check("M1 %s ratio %.2fx" % (wl, b / t), approx(cell["ratio_base_over_treat"], b / t, 1e-3),
              "src=%.4f" % (b / t))

    # ---- M2 recompute ----
    for wl, bdir, tdir in [
        ("W1", "fake_loop", "fake_loop"),
        ("W2", "real_loop", "real_loop"),
    ]:
        eff_b, eff_t, cps_b, cps_t, q_t = [], [], [], [], []
        for i in (1, 2, 3):
            bd = load("baseline", "%s_r%d" % (bdir, i), "M2LOOP.baseline.json")["evidence"]["detail"]
            td = load("treatment_v2", "%s_r%d" % (tdir, i), "M2LOOP.fixed.json")["evidence"]["detail"]
            eff_b.append(bd["effective_per_s"])
            eff_t.append(td["effective_per_s"])
            cps_b.append(bd["completed_turns_per_s"])
            cps_t.append(td["completed_turns_per_s"])
            q_t.append(td["queue_depth_max"])
        cell = stats["metrics"]["M2"]["workloads"][wl]
        check("M2 %s eff base mean" % wl, approx(cell["baseline"]["effective_per_s"]["mean"], sum(eff_b) / 3, 1e-6),
              "%.4f" % (sum(eff_b) / 3))
        check("M2 %s eff treat mean" % wl, approx(cell["treatment"]["effective_per_s"]["mean"], sum(eff_t) / 3, 1e-6),
              "%.4f" % (sum(eff_t) / 3))
        check("M2 %s cps base mean" % wl, approx(cell["baseline"]["completed_turns_per_s"]["mean"], sum(cps_b) / 3, 1e-6),
              "%.4f" % (sum(cps_b) / 3))
        check("M2 %s cps treat mean" % wl, approx(cell["treatment"]["completed_turns_per_s"]["mean"], sum(cps_t) / 3, 1e-6),
              "%.4f" % (sum(cps_t) / 3))
        check("M2 %s eff ratio" % wl,
              approx(cell["ratio"]["effective_events_per_s"], (sum(eff_t) / 3) / (sum(eff_b) / 3), 1e-3),
              "%.4f" % ((sum(eff_t) / 3) / (sum(eff_b) / 3)))
        check("M2 %s cps ratio" % wl,
              approx(cell["ratio"]["completed_turns_per_s_cps"], (sum(cps_t) / 3) / (sum(cps_b) / 3), 1e-3),
              "%.4f" % ((sum(cps_t) / 3) / (sum(cps_b) / 3)))
        check("M2 %s queue treat vals" % wl, cell["treatment"]["queue_depth_max"]["values"] == q_t,
              str(q_t))

    # ---- M3 ----
    m3_b = load("baseline", "M3", "M3.baseline.json")["value"]
    m3_t = load("treatment_v2", "M3", "M3.fixed.json")["value"]
    m3 = stats["metrics"]["M3"]
    for n in ("20", "50", "100"):
        p = next(x for x in m3["per_n"] if x["n"] == int(n))
        check("M3 N=%s baseline" % n, approx(p["baseline_mb_per_session"], m3_b[n]), "%.6f" % m3_b[n])
        check("M3 N=%s treatment" % n, approx(p["treatment_mb_per_session"], m3_t[n]), "%.6f" % m3_t[n])
        check("M3 N=%s under threshold" % n, p["treatment_under_threshold"] and m3_t[n] <= p["threshold_mb"],
              "%.4f<=%.4f" % (m3_t[n], p["threshold_mb"]))

    # ---- M4 ----
    m4_b = load("baseline", "M4", "M4.baseline.json")["value"]
    m4_t = load("treatment_v2", "M4", "M4.fixed.json")["value"]
    m4 = stats["metrics"]["M4"]
    check("M4 base affected", approx(m4["baseline"]["affected_ratio"], m4_b["affected_ratio"]),
          "%.2f" % m4_b["affected_ratio"])
    check("M4 treat affected", approx(m4["treatment"]["affected_ratio"], m4_t["affected_ratio"]),
          "%.2f" % m4_t["affected_ratio"])
    check("M4 total equal 4", m4_b["total_sessions"] == m4_t["total_sessions"] == 4,
          "%d==%d" % (m4_b["total_sessions"], m4_t["total_sessions"]))
    check("M4 fail_closed+bounded", m4_t["fail_closed"] and m4_t["recovery_bounded"],
          "both true")

    # ---- AEP ----
    for arm, p in [("fixed", ("treatment_v2", "aep_fixed", "AEP.fixed.json")),
                   ("adaptive", ("treatment_v2", "aep_adaptive", "AEP.adaptive.json"))]:
        v = load(*p)["value"]
        npass = sum(1 for k in stats["metrics"]["AEP"]["checked_keys"] if v.get(k) == "PASS")
        check("AEP %s 9/9" % arm, npass == 9, "%d/9" % npass)

    # ---- SEM ----
    sem_pass = 0
    for i in (1, 2, 3):
        d = load("sem_compare_r%d.json" % i)
        sem_pass += 1 if d.get("owner_conclusion", {}).get("sem") == "pass" else 0
    check("SEM 3/3 pass", sem_pass == 3, "%d/3" % sem_pass)

    # ---- ablation ----
    check("ablation invariants equal", ablation["invariants_equal"] is True,
          "fixed==adaptive on 9 keys")
    check("ablation readmodel UNMEASURED", ablation["readmodel"] == "UNMEASURED",
          ablation["readmodel"])

    # ---- superseded hygiene (SOFT-1: two DISTINCT trees, never merged) ----
    sup = [s["path"] for s in stats["superseded"]]
    check("superseded lists e2b/treatment (pre-AR1)",
          "e2b/treatment/*" in sup, "yes")
    check("superseded lists e2/treatment (E2-era)",
          "e2/treatment/*" in sup, "yes")
    check("superseded lists E2 report", any("E2_REPORT" in s for s in sup), "yes")
    sup_e2b = next((s for s in stats["superseded"] if s["path"] == "e2b/treatment/*"), {})
    check("pre-AR1 entry carries turns_failed 170/169/158",
          all(x in sup_e2b.get("reason", "") for x in ("170", "169", "158")),
          sup_e2b.get("reason", "")[:70])
    check("superseded excludes scale STALL cells from judgement",
          ("e2b/scale/w1_n50_base" in sup and "e2b/scale/w1_n100_fixed" in sup), "yes")
    ji = stats.get("judged_inputs", [])
    check("judged_inputs = treatment_v2 + scale_lfl cells",
          ("e2b/treatment_v2/*" in ji)
          and any(j.startswith("e2b/scale_lfl/") for j in ji)
          and not any(j.startswith("e2b/scale/") for j in ji),
          "%d inputs" % len(ji))
    check("superseded lists e2b/scale as window mismatch",
          any(s.get("path") == "e2b/scale/*"
              and "SUPERSEDED_WINDOW_MISMATCH" in s.get("reason", "")
              for s in stats.get("superseded", [])), "yes")

    # ---- SOFT-2: SEM baseline reuse ----
    ss = stats.get("sem_source", {})
    check("sem_source reuses E2 pristine baseline",
          "e2/baseline/sem_r1..3" in json.dumps(ss, ensure_ascii=False), "yes")
    check("sem_source records e2b baseline as BLOCKED(resource)",
          ss.get("e2b_own_baseline_sem", {}).get("status", "").startswith("BLOCKED"),
          ss.get("e2b_own_baseline_sem", {}).get("status", ""))
    raw_blocked = all(
        load("baseline", "sem_r%d" % i, "case", "sem_r%d" % i, "result.json").get("status") == "BLOCKED"
        for i in (1, 2, 3))
    check("raw e2b/baseline/sem_r1..3 all BLOCKED", raw_blocked, "3/3 BLOCKED")

    # ---- SOFT-3: M4 D-T2 candidate registered ----
    dq = stats.get("data_quality", [])
    dt2 = next((d for d in dq if d.get("id") == "D-T2"), None)
    check("D-T2 candidate registered (M4 shared_pids)", dt2 is not None, "present" if dt2 else "missing")
    if dt2:
        blob = json.dumps(dt2, ensure_ascii=False)
        check("D-T2 says isolation = killed_pid_not_shared_kernel + owner",
              "killed_pid_not_shared_kernel" in blob and "owner" in blob, "yes")
        check("D-T2 says shared_pids informational only",
              "informational only" in blob, "yes")
    m4_self = load("treatment_v2", "M4", "M4.fixed.json")["selfcheck"]
    rec = next((x for x in m4_self if x.get("name") == "instance_not_shared_kernel"), {})
    check("M4 raw detail still shows shared_pids + ok=true (contradiction preserved)",
          "shared_pids" in rec.get("detail", "") and rec.get("ok") is True,
          rec.get("detail", "")[:60])

    # ---- N scale: recompute every cell from raw evidence ----
    nsc = stats["metrics"]["N_SCALE"]
    check("N_SCALE marked SUPERSEDED_WINDOW_MISMATCH",
          nsc.get("status") == "SUPERSEDED_WINDOW_MISMATCH", nsc.get("status"))
    check("N_SCALE points to like-for-like replacement",
          nsc.get("superseded_by") == "metrics.N_SCALE_LFL", nsc.get("superseded_by"))
    check("N_SCALE forbids cross-N curve",
          nsc["comparison_policy"]["cross_n_curve_allowed"] is False, "False")
    raw_cases = {
        ("W1", 50): ("w1_n50_base_b", "M2LOOP.baseline.json", "w1_n50_fixed", "M2LOOP.fixed.json"),
        ("W1", 100): ("w1_n100_base", "M2LOOP.baseline.json", "w1_n100_fixed_b", "M2LOOP.fixed.json"),
        ("W2", 50): ("w2_n50_base", "M2LOOP.baseline.json", "w2_n50_fixed", "M2LOOP.fixed.json"),
        ("W2", 100): ("w2_n100_base", "M2LOOP.baseline.json", "w2_n100_fixed", "M2LOOP.fixed.json"),
    }
    for (wl, n), (bd, bf, td, tf) in raw_cases.items():
        rb = load("scale", bd, bf)["evidence"]["detail"]
        rt = load("scale", td, tf)["evidence"]["detail"]
        cell = next(c for c in nsc["workloads"][wl]["cells"] if c["n"] == n)
        check("N_SCALE %s N=%d baseline cps" % (wl, n),
              approx(cell["baseline"]["cps"], rb["completed_turns_per_s"], 1e-6),
              "%.6f" % rb["completed_turns_per_s"])
        check("N_SCALE %s N=%d treatment cps" % (wl, n),
              approx(cell["treatment"]["cps"], rt["completed_turns_per_s"], 1e-6),
              "%.6f" % rt["completed_turns_per_s"])
        check("N_SCALE %s N=%d baseline turns/window" % (wl, n),
              cell["baseline"]["completed_turns"] == rb["completed_turns"]
              and cell["window_s"]["baseline"] == rb["window_s"],
              "%s turns / %ss" % (rb["completed_turns"], rb["window_s"]))
        check("N_SCALE %s N=%d qmax" % (wl, n),
              cell["baseline"]["queue_depth_max"] == rb["queue_depth_max"]
              and cell["treatment"]["queue_depth_max"] == rt["queue_depth_max"],
              "%s / %s" % (rb["queue_depth_max"], rt["queue_depth_max"]))
        check("N_SCALE %s N=%d ratio" % (wl, n),
              approx(cell["ratio"]["cps"], rt["completed_turns_per_s"] / rb["completed_turns_per_s"], 1e-3),
              "%.2f" % (rt["completed_turns_per_s"] / rb["completed_turns_per_s"]))
        check("N_SCALE %s N=%d collapsed rule" % (wl, n),
              cell["baseline_collapsed"] == (rb["completed_turns_per_s"] < 1.0),
              "collapsed=%s" % cell["baseline_collapsed"])
        check("N_SCALE %s N=%d same-window flag" % (wl, n),
              cell["same_window"] == (rb["window_s"] == rt["window_s"]),
              "%s vs %s" % (rb["window_s"], rt["window_s"]))
        check("N_SCALE %s N=%d turns_failed disclosed" % (wl, n),
              cell["treatment"]["turns_failed"] == rt.get("turns_failed"),
              str(rt.get("turns_failed")))
    # N=20 cells derive from the frozen 3-rep closed loop (md table numbers)
    for wl, dirn in (("W1", "fake_loop"), ("W2", "real_loop")):
        cell20 = next(c for c in nsc["workloads"][wl]["cells"] if c["n"] == 20)
        for arm, key in (("baseline", "M2LOOP.baseline.json"), ("treatment", "M2LOOP.fixed.json")):
            reps = [load("baseline" if arm == "baseline" else "treatment_v2",
                         "%s_r%d" % (dirn, i), key)["evidence"]["detail"] for i in (1, 2, 3)]
            check("N_SCALE %s N=20 %s events/s mean" % (wl, arm),
                  approx(cell20[arm]["events_per_s_window"],
                         sum(r["events_per_s_window"] for r in reps) / 3, 1e-6),
                  "%.2f" % (sum(r["events_per_s_window"] for r in reps) / 3))
            check("N_SCALE %s N=20 %s completed_turns mean" % (wl, arm),
                  approx(cell20[arm]["completed_turns"],
                         sum(r["completed_turns"] for r in reps) / 3, 1e-6),
                  "%.2f" % (sum(r["completed_turns"] for r in reps) / 3))
    # headline ratios
    w1c = nsc["workloads"]["W1"]["cells"]
    w2c = nsc["workloads"]["W2"]["cells"]
    check("N=20 W1 cps ratio 38.88", approx(w1c[0]["ratio"]["cps"], 38.8824, 1e-3), "38.88")
    check("N=20 W2 cps ratio 12.89", approx(w2c[0]["ratio"]["cps"], 12.8889, 1e-3), "12.89")
    check("N=50 W1 ratio 63.1 (not 63.2)",
          approx(w1c[1]["ratio"]["cps"], 63.125, 1e-3), "%.3f" % w1c[1]["ratio"]["cps"])
    check("N=100 W1 ratio ~1892", approx(w1c[2]["ratio"]["cps"], 1891.96, 0.05), "%.2f" % w1c[2]["ratio"]["cps"])
    check("N=50 W2 ratio 9.54", approx(w2c[1]["ratio"]["cps"], 9.5417, 1e-3), "%.4f" % w2c[1]["ratio"]["cps"])
    check("N=100 W2 ratio 78.0", approx(w2c[2]["ratio"]["cps"], 78.0002, 1e-3), "%.4f" % w2c[2]["ratio"]["cps"])
    check("all N=50/100 cells flagged baseline_collapsed",
          all(c["baseline_collapsed"] for c in w1c[1:] + w2c[1:]), "4/4")
    check("no N>20 cell is like-for-like except W2 N=50",
          [c["ratio_valid_like_for_like"] for c in w1c + w2c] == [True, False, False, True, False, False],
          str([c["ratio_valid_like_for_like"] for c in w1c + w2c]))

    # ---- like-for-like N scale: recompute all 8 cells from raw evidence ----
    lfl = stats["metrics"]["N_SCALE_LFL"]
    check("LFL same_params=true", lfl.get("same_params") is True, "True")
    for k, v in (("steady_ms", 45000), ("warmup_ms", 1000), ("drain_ms", 8000),
                 ("poll_ms", 200), ("max_api_calls", 3000)):
        check("LFL param %s=%s" % (k, v), lfl.get("params", {}).get(k) == v,
              str(lfl.get("params", {}).get(k)))
    raw_lfl = {
        ("W1", 50): ("lfl_w1_n50_base", "M2LOOP.baseline.json",
                     "lfl_w1_n50_fixed", "M2LOOP.fixed.json"),
        ("W1", 100): ("lfl_w1_n100_base", "M2LOOP.baseline.json",
                      "lfl_w1_n100_fixed", "M2LOOP.fixed.json"),
        ("W2", 50): ("lfl_w2_n50_base", "M2LOOP.baseline.json",
                     "lfl_w2_n50_fixed", "M2LOOP.fixed.json"),
        ("W2", 100): ("lfl_w2_n100_base", "M2LOOP.baseline.json",
                      "lfl_w2_n100_fixed", "M2LOOP.fixed.json"),
    }
    lfl_shard_down = 0
    raw_param_sets = []
    for (wl, n), (bd, bf, td, tf) in raw_lfl.items():
        raw_param_sets.append(argv_params(bd))
        raw_param_sets.append(argv_params(td))
        bdet = load("scale_lfl", bd, bf)["evidence"]["detail"]
        tdet = load("scale_lfl", td, tf)["evidence"]["detail"]
        bcap = load("scale_lfl", bd, "shard_capacity.json")
        tcap = load("scale_lfl", td, "shard_capacity.json")
        lfl_shard_down += sum(1 for e in (bdet.get("errors") or [])
                              if "EUREKA_SHARD_DOWN" in str(e))
        lfl_shard_down += sum(1 for e in (tdet.get("errors") or [])
                              if "EUREKA_SHARD_DOWN" in str(e))
        cell = next(c for c in lfl["workloads"][wl]["cells"] if c["n"] == n)
        tag = "LFL %s N=%d" % (wl, n)
        check(tag + " shard_capacity.json exists",
              os.path.exists(os.path.join(E2B, "scale_lfl", td, "shard_capacity.json")),
              "%d bytes" % os.path.getsize(
                  os.path.join(E2B, "scale_lfl", td, "shard_capacity.json")))
        check(tag + " baseline cps", approx(cell["baseline"]["cps"],
              bdet["completed_turns_per_s"], 1e-6), "%.6f" % bdet["completed_turns_per_s"])
        check(tag + " treatment cps", approx(cell["treatment"]["cps"],
              tdet["completed_turns_per_s"], 1e-6), "%.6f" % tdet["completed_turns_per_s"])
        check(tag + " baseline turns", cell["baseline"]["turns"] == bdet["completed_turns"],
              str(bdet["completed_turns"]))
        check(tag + " treatment turns", cell["treatment"]["turns"] == tdet["completed_turns"],
              str(tdet["completed_turns"]))
        check(tag + " turns_failed traced", 
              cell["baseline"]["turns_failed"] == bdet.get("turns_failed")
              and cell["treatment"]["turns_failed"] == tdet.get("turns_failed"),
              "%s / %s" % (bdet.get("turns_failed"), tdet.get("turns_failed")))
        check(tag + " n_shards/capacity/covers",
              cell["n_shards"] == tcap["n_shards"] == bcap["n_shards"]
              and cell["capacity"] == tcap["capacity"] == bcap["capacity"]
              and cell["covers_n"] == tcap["covers_n"] is True,
              "%d shards / cap %d" % (tcap["n_shards"], tcap["capacity"]))
        check(tag + " same_params flag", cell["same_params"] is True, "True")
        check(tag + " same 45s windows",
              bdet.get("window_s") == tdet.get("window_s") == 45.0,
              "%s/%s" % (bdet.get("window_s"), tdet.get("window_s")))
        check(tag + " baseline_collapsed rule",
              cell["baseline_collapsed"] == (bdet["completed_turns_per_s"] < 1.0),
              "collapsed=%s" % cell["baseline_collapsed"])
        check(tag + " baseline_floor rule",
              cell["baseline_floor"] == (bdet["completed_turns"] <= 5),
              "floor=%s" % cell["baseline_floor"])
        check(tag + " denominator_floor_or_collapsed",
              cell["denominator_floor_or_collapsed"]
              == (cell["baseline_collapsed"] or cell["baseline_floor"]), "yes")
        check(tag + " ratio", approx(cell["ratio"],
              tdet["completed_turns_per_s"] / bdet["completed_turns_per_s"], 1e-3),
              "%.4f" % (tdet["completed_turns_per_s"] / bdet["completed_turns_per_s"]))

    check("LFL raw cmd.json params identical across 8 units",
          len(raw_param_sets) == 8 and all(p == raw_param_sets[0] for p in raw_param_sets),
          str(raw_param_sets[0]))
    check("LFL stats same_params matches raw cmd.json",
          lfl.get("same_params") is True
          and all(p == raw_param_sets[0] for p in raw_param_sets), "True")
    check("LFL stats params verified from cmd.json",
          lfl.get("params", {}).get("verified_from_cmd_json") == raw_param_sets[0],
          str(lfl.get("params", {}).get("verified_from_cmd_json")))

    sf = lfl.get("shard_fix", {})
    check("shard_fix auto_shards=true", sf.get("auto_shards") is True, "True")
    check("shard_fix n50=5 / n100=8", (sf.get("n50"), sf.get("n100")) == (5, 8),
          "%s/%s" % (sf.get("n50"), sf.get("n100")))
    check("shard_fix shard_down_observed=0", sf.get("shard_down_observed") == 0,
          str(sf.get("shard_down_observed")))
    check("shard_fix prev_shard_down=200", sf.get("prev_shard_down") == 200,
          str(sf.get("prev_shard_down")))
    check("shard_fix transient shard-down traced",
          sf.get("shard_down_transient_errors_detail") == lfl_shard_down,
          "%d detail errors" % lfl_shard_down)
    check("shard_fix all cases PASS", sf.get("all_cases_pass") is True, "True")

    plateau = lfl.get("capacity_plateau", {})
    check("capacity_plateau W1 flat", plateau.get("workloads", {}).get("W1", {}).get("flat") is True, "True")
    check("capacity_plateau W2 flat", plateau.get("workloads", {}).get("W2", {}).get("flat") is True, "True")
    check("capacity_plateau band 8.8-18 cps",
          8.8 <= plateau.get("cps_band", [0, 0])[0]
          and plateau.get("cps_band", [0, 0])[1] <= 18.0,
          str(plateau.get("cps_band")))

    aep_lfl_raw = load("scale_lfl", "aep_fixed_n50", "AEP.fixed.json")["value"]
    aep_lfl_n = sum(1 for v in aep_lfl_raw.values() if v == "PASS")
    aas = lfl.get("aep_after_scale", {})
    check("AEP after scale 9/9 from raw", aas.get("pass_count") == aep_lfl_n == 9, "%d/9" % aep_lfl_n)
    check("AEP after scale at 5 shards",
          aas.get("n_shards") == 5
          and load("scale_lfl", "aep_fixed_n50", "shard_capacity.json")["n_shards"] == 5, "5")
    check("AEP baseline BLOCKED (pristine, expected)",
          load("scale_lfl", "aep_base_n50", "case_meta.json")["status"] == "BLOCKED", "BLOCKED")

    lfl_sup = lfl.get("superseded_window_mismatch", [])
    check("LFL supersedes all 8 old scale cells",
          len(lfl_sup) == 8 and all(s.get("status") == "SUPERSEDED_WINDOW_MISMATCH"
                                    for s in lfl_sup), "%d cells" % len(lfl_sup))

    # ---- CAPACITY_FIX_LFL: Tier A + Tier B + shard fix + failure composition ----
    cap = stats["metrics"].get("CAPACITY_FIX_LFL", {})
    check("CAPACITY_FIX_LFL present", bool(cap), "present" if cap else "missing")

    def classify(errs):
        c = {"blocking_shard_down": 0, "transient_409": 0,
             "not_ready_503": 0, "client_10048": 0, "other": 0}
        for e in errs or []:
            s = str(e)
            if "EUREKA_SHARD_DOWN" in s:
                c["transient_409" if "409" in s else "blocking_shard_down"] += 1
            elif "EUREKA_NOT_READY" in s:
                c["not_ready_503"] += 1
            elif "WinError 10048" in s:
                c["client_10048"] += 1
            else:
                c["other"] += 1
        return c

    tier_a = cap.get("tier_a", {})
    ta_cells = tier_a.get("cells", [])
    ta_comp = {"blocking_shard_down": 0, "transient_409": 0,
               "not_ready_503": 0, "client_10048": 0, "other": 0}
    for c in ta_cells:
        fn = "M2LOOP.baseline.json" if c["arm"] == "baseline" else "M2LOOP.fixed.json"
        raw = load("scale_lfl", c["unit"].split("/")[-1], fn)
        det = raw["evidence"]["detail"]
        tcap = load("scale_lfl", c["unit"].split("/")[-1], "shard_capacity.json")
        tag = "TIER_A %s N=%d %s" % (c["workload"], c["n"], c["arm"])
        check(tag + " status PASS", raw.get("status") == "PASS", raw.get("status"))
        check(tag + " cps", approx(c["cps"], det["completed_turns_per_s"], 1e-6),
              "%.6f" % det["completed_turns_per_s"])
        check(tag + " turns", c["turns"] == det["completed_turns"],
              str(det["completed_turns"]))
        check(tag + " turns_failed", c["turns_failed"] == det.get("turns_failed"),
              str(det.get("turns_failed")))
        check(tag + " shards/capacity/covers",
              (c["n_shards"], c["capacity"], c["covers_n"]) ==
              (tcap["n_shards"], tcap["capacity"], tcap["covers_n"]),
              "%d/%d/%s" % (tcap["n_shards"], tcap["capacity"], tcap["covers_n"]))
        comp = classify(det.get("errors"))
        check(tag + " failure composition", c["failure_composition"] == comp, str(comp))
        for k in ("blocking_shard_down", "transient_409", "not_ready_503",
                  "client_10048", "other"):
            ta_comp[k] += comp[k]
    check("TIER_A has 8 unit cells", len(ta_cells) == 8, "%d cells" % len(ta_cells))
    check("TIER_A failure composition aggregate",
          tier_a.get("failure_composition") == ta_comp, str(ta_comp))

    pairs = tier_a.get("pairs", [])
    check("TIER_A has 4 same-N pairs", len(pairs) == 4, "%d pairs" % len(pairs))
    for p in pairs:
        tag = "TIER_A pair %s N=%d" % (p["workload"], p["n"])
        raw_b = load("scale_lfl", "lfl_%s_n%d_base" % (p["workload"].lower(), p["n"]),
                     "M2LOOP.baseline.json")["evidence"]["detail"]
        raw_t = load("scale_lfl", "lfl_%s_n%d_fixed" % (p["workload"].lower(), p["n"]),
                     "M2LOOP.fixed.json")["evidence"]["detail"]
        ratio = raw_t["completed_turns_per_s"] / raw_b["completed_turns_per_s"]
        check(tag + " cps pair", approx(p["baseline_cps"], raw_b["completed_turns_per_s"], 1e-6)
              and approx(p["fixed_cps"], raw_t["completed_turns_per_s"], 1e-6),
              "%.6f/%.6f" % (raw_b["completed_turns_per_s"], raw_t["completed_turns_per_s"]))
        check(tag + " ratio", approx(p["ratio"], ratio, 1e-3), "%.4f" % ratio)
        check(tag + " denominator flag",
              p["denominator_floor_or_collapsed"]
              == (raw_b["completed_turns_per_s"] < 1.0 or raw_b["completed_turns"] <= 5),
              "flag=%s" % p["denominator_floor_or_collapsed"])
    check("TIER_A all ratios denominator-flagged",
          tier_a.get("denominator_floor_or_collapsed_all") is True, "4/4")

    sf = cap.get("shard_fix", {})
    check("CAP shard_fix exact field set",
          (sf.get("auto"), sf.get("n50"), sf.get("n100"), sf.get("capacity"),
           sf.get("covers_n"), sf.get("blocking_shard_down"),
           sf.get("prev_http_errors_per_case"), sf.get("prev_shard_down_ratio")) ==
          (True, 5, 8, [80, 128], True, 0, 200, "166/200,175/200"),
          str({k: sf.get(k) for k in ("auto", "n50", "n100", "capacity", "covers_n",
                                      "blocking_shard_down", "prev_http_errors_per_case",
                                      "prev_shard_down_ratio")}))
    check("CAP blocking shard-down == 0", sf.get("blocking_shard_down") == 0, "0")
    check("CAP covers_n", sf.get("covers_n") is True, "True")

    tier_b = cap.get("tier_b", {})
    tb_comp = {"blocking_shard_down": 0, "transient_409": 0,
               "not_ready_503": 0, "client_10048": 0, "other": 0}
    for c in tier_b.get("measured", []):
        unit = c["unit"].split("/")[-1]
        raw = load("scale_lfl2", unit, "M2LOOP.fixed.json")
        det = raw["evidence"]["detail"]
        tag = "TIER_B %s N=%d" % (c["workload"], c["n"])
        check(tag + " status PASS", raw.get("status") == "PASS", raw.get("status"))
        check(tag + " cps", approx(c["cps"], det["completed_turns_per_s"], 1e-6),
              "%.6f" % det["completed_turns_per_s"])
        check(tag + " turns", c["turns"] == det["completed_turns"], str(det["completed_turns"]))
        check(tag + " warmup ready", c["warmup_ready_all"] is True, "True")
        comp = classify(det.get("errors"))
        check(tag + " failure composition", c["failure_composition"] == comp, str(comp))
        for k in ("blocking_shard_down", "transient_409", "not_ready_503",
                  "client_10048", "other"):
            tb_comp[k] += comp[k]
    check("TIER_B measured_count == 3", tier_b.get("measured_count") == 3,
          str(tier_b.get("measured_count")))
    check("TIER_B has 4 cells (W2 N=50 = UNDECIDABLE)",
          tier_b.get("cell_count") == 4
          and any(c["workload"] == "W2" and c["n"] == 50
                  and c["state"] == "UNDECIDABLE" for c in tier_b.get("cells", [])),
          str([(c["workload"], c["n"], c["state"]) for c in tier_b.get("cells", [])]))
    check("TIER_B W2 N=50 not measured (UNDECIDABLE)",
          all(x["workload"] != "W2" or x["n"] != 50 for x in tier_b.get("measured", [])), "yes")
    check("TIER_B 2 fixed STALL units", tier_b.get("stall_count") == 2
          and all(x["status"] == "STALL" and x["state"] == "UNDECIDABLE"
                  for x in tier_b.get("stall", [])),
          str([x["unit"].split("/")[-1] for x in tier_b.get("stall", [])]))
    check("TIER_B 2 baseline STALL units", tier_b.get("baseline_stall_count") == 2
          and all(x["status"] == "STALL" for x in tier_b.get("baseline_stall", [])),
          str([x["unit"].split("/")[-1] for x in tier_b.get("baseline_stall", [])]))
    check("TIER_B undecidable_count == 4", tier_b.get("undecidable_count") == 4, "4")
    check("TIER_B failure composition aggregate",
          tier_b.get("failure_composition") == tb_comp, str(tb_comp))

    fc = cap.get("failure_composition", {})
    total_comp = {k: ta_comp[k] + tb_comp[k] for k in ta_comp}
    check("failure_composition totals match raw",
          all(fc.get(k) == total_comp[k] for k in total_comp), str(total_comp))
    check("failure_composition blocking==0", fc.get("blocking_shard_down") == 0, "0")
    check("failure_composition sums to raw error count",
          sum(total_comp.values()) ==
          sum(c["errors_count"] for c in ta_cells)
          + sum(c["errors_count"] for c in tier_b.get("measured", [])),
          "%d" % sum(total_comp.values()))

    plateau = cap.get("plateau", {})
    w1 = plateau.get("W1", {})
    check("CAP plateau W1 37.13 -> 35.62 (-4%)",
          approx(w1.get("n50_cps"), 37.133333, 1e-5)
          and approx(w1.get("n100_cps"), 35.622222, 1e-5)
          and -5.0 <= (w1.get("delta_pct") or 0) <= -3.0
          and w1.get("flat") is True,
          "%.3f->%.3f (%s%%)" % (w1.get("n50_cps"), w1.get("n100_cps"), w1.get("delta_pct")))
    check("CAP plateau W2 measured only at N=100",
          plateau.get("W2", {}).get("n50_state") == "UNDECIDABLE (STALL)"
          and approx(plateau.get("W2", {}).get("n100_cps"), 15.466667, 1e-5),
          "N=50 UNDECIDABLE / N=100 %.3f" % plateau.get("W2", {}).get("n100_cps"))
    check("CAP plateau does not claim scaling",
          "not evidence of scaling" in plateau.get("statement", ""), "yes")
    aas2 = cap.get("aep_after_scale", {})
    check("CAP AEP 9/9 at 5 shards", aas2.get("pass_count") == 9
          and aas2.get("n_shards") == 5, "9/9 @5")

    # ---- report text carries the N disclosure ----
    md = open(os.path.join(E2B, "report", "E2B_REPORT.md"), encoding="utf-8").read()
    check("report has N scaling chapter", "N scaling evidence" in md, "yes")
    check("report has like-for-like section", "like-for-like" in md.lower(), "yes")
    check("report marks old scale SUPERSEDED_WINDOW_MISMATCH",
          "SUPERSEDED_WINDOW_MISMATCH" in md, "yes")
    check("report states denominator-collapse rule",
          "denominator artefact" in md or "denominator collapse" in md
          or "denominator-flagged" in md, "yes")
    check("report states cross-N is not a curve", "not a scaling curve" in md, "yes")
    check("report keeps both superseded trees", "e2b/treatment/*" in md and "e2/treatment/*" in md, "yes")
    check("report has §3.5 capacity-fix section",
          "Shard capacity fix + like-for-like" in md or "shard capacity fix + like-for-like" in md.lower(),
          "yes")
    check("report keeps Tier B UNDECIDABLE", "UNDECIDABLE" in md, "yes")
    check("report discloses residual failure composition",
          "client_10048" in md or "WinError 10048" in md, "yes")
    check("report does not claim extensibility", "not claim extensibility" in md.lower()
          or "no extensibility claim" in md.lower(), "yes")

    # ---- charts exist & non-trivial ----
    charts = [
        "fig1_four_metrics_two_workloads.png", "fig2_n_sweep.png",
        "fig3_latency_distributions.png", "fig4_forest_ci.png",
        "fig5_equivalence_matrix.png", "fig6_queue_resources.png", "fig7_ablation_aep.png",
        "fig8_scale_capacity.png", "fig9_lfl_n_scale.png", "fig10_shard_fix.png",
    ]
    for c in charts:
        p = os.path.join(E2B, "report", "charts", c)
        check("chart %s" % c, os.path.exists(p) and os.path.getsize(p) > 10000,
              "%d bytes" % (os.path.getsize(p) if os.path.exists(p) else -1))

    # ---- HTML references all charts ----
    html = open(os.path.join(E2B, "report", "E2B_REPORT.html"), encoding="utf-8").read()
    for c in charts:
        check("html refs %s" % c, ("charts/" + c) in html, "present")

    # ---- no v4-pro reference in new artifacts ----
    for rel in ["report/E2B_REPORT.md", "report/E2B_REPORT.html", "report/E2B_GATES.md"]:
        txt = open(os.path.join(E2B, *rel.split("/")), encoding="utf-8").read().lower()
        # allow the explicit "no v4-pro" statement; flag only model-id usage
        bad = ("deepseek-v4-pro" in txt) or ("deepseek-v4pro" in txt)
        check("no v4-pro model id in %s" % rel, not bad, "clean" if not bad else "FOUND")

    print("\n%d checks, %d failed" % (checks, len(fails)))
    if fails:
        print("FAILED:", ", ".join(fails))
        return 1
    print("SELF-CHECK: ALL PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())

