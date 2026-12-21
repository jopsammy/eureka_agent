"""M2-b / red_test.py

Red-before-green for every new judgment. Each RED is a counterfactual
assertion that MUST raise AssertionError; each GREEN must pass.
Loads the sibling JSON evidence files. Emits raw/dedup/red_result.json.

stdlib only.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return json.load(f)


def must(cond, msg="condition is false"):
    if not cond:
        raise AssertionError(msg)


def run_case(name, red, green):
    rec = {"name": name}
    try:
        red()
        rec["red_raised_AssertionError"] = False
        rec["red_error"] = "no AssertionError (judgment may be tautological)"
    except AssertionError as e:
        rec["red_raised_AssertionError"] = True
        rec["red_error"] = str(e)
    try:
        green()
        rec["green_passed"] = True
        rec["green_error"] = None
    except AssertionError as e:
        rec["green_passed"] = False
        rec["green_error"] = str(e)
    rec["pass"] = rec["red_raised_AssertionError"] and rec["green_passed"]
    return rec


def main():
    de = load("dedup_events.json")
    bl = load("bloom.json")
    cms = load("cms.json")
    rc = load("rabin_cdc.json")
    mb = load("math_bounds.json")
    cr = load("crt.json")
    mk = load("merkle.json")
    gc = load("graph_closure.json")

    cases = []
    w = de["write_dedup"]
    dp = gc["dedup_bipartite"]
    curve = bl["curve"]
    nb = next(r for r in bl["net_benefit"]["rows"]
              if r["check_cost"].startswith("local stat miss"))
    nb_rows = bl["net_benefit"]["rows"]
    rv = rc["variants"]
    bd = mb["birthday"]["550000"]
    rev = gc["reverse_closure_dependents"]

    cases.append(run_case(
        "write_exact_dedup_is_zero",
        lambda: must(w["byte_saving"] > 0.5, "RED byte_saving>0.5"),
        lambda: must(w["byte_saving"] <= 1e-6, "GREEN byte_saving=%r" % w["byte_saving"])))

    cases.append(run_case(
        "chunk_dedup_beats_file_dedup",
        lambda: must(dp["chunk_lower_bound_saving"] < dp["whole_file_cas_saving"], "RED chunk<file"),
        lambda: must(dp["chunk_lower_bound_saving"] > dp["whole_file_cas_saving"] * 10, "GREEN")))

    cases.append(run_case(
        "bloom_fp_matches_theory",
        lambda: must(all(c["empirical_fp"] / c["theoretical_fp"] > 2.0 for c in curve), "RED all ratio>2"),
        lambda: must(len(curve) >= 5 and all(
            0.5 <= c["empirical_fp"] / c["theoretical_fp"] <= 2.0 for c in curve), "GREEN")))

    cases.append(run_case(
        "bloom_net_benefit_positive",
        lambda: must(all(r["saving_native_us"] < 0 for r in nb_rows), "RED all native saving<0"),
        lambda: must(nb["saving_native_us"] > 0 and nb["worth_it_native"]
                     and any(r["check_cost"].startswith("remote")
                             and r["saving_python_us"] > 0 for r in nb_rows), "GREEN")))

    cases.append(run_case(
        "cms_within_epsN",
        lambda: must(any(c["frac_over_epsN"] > 0.5 for c in cms["configs"]), "RED frac>0.5"),
        lambda: must(len(cms["configs"]) >= 6 and all(c["frac_over_epsN"] == 0.0 for c in cms["configs"]), "GREEN")))

    cases.append(run_case(
        "rabin_boundary_stability",
        lambda: must(rv["rabin_rho9_512_8192"]["boundary_stability_mean"] < 0.5, "RED rabin<0.5"),
        lambda: must(rv["rabin_rho9_512_8192"]["boundary_stability_mean"] > 0.9
                     and rv["fixed_4096"]["boundary_stability_mean"] == 0.0, "GREEN")))

    cases.append(run_case(
        "cdc_reuse_beats_fixed",
        lambda: must(rv["rabin_rho9_512_8192"]["chunk_reuse_mean"] < rv["fixed_4096"]["chunk_reuse_mean"], "RED rabin<fixed"),
        lambda: must(rv["rabin_rho9_512_8192"]["chunk_reuse_mean"] > rv["fixed_4096"]["chunk_reuse_mean"] * 2, "GREEN")))

    cases.append(run_case(
        "collision_bounds_550k",
        lambda: must(bd["128"] > 1e-10, "RED 128-bit>1e-10"),
        lambda: must(bd["64"] < 1e-6 and bd["128"] < 1e-20, "GREEN")))

    cases.append(run_case(
        "merkle_proof_size",
        lambda: must(mk["binary"]["proof_bytes_mean"] > 10000, "RED proof>10000"),
        lambda: must(mk["binary"]["depth"] == 20 and mk["binary"]["proof_bytes_mean"] == 640.0
                     and mk["binary"]["verify_ok"] == 200, "GREEN")))

    cases.append(run_case(
        "merkle_tamper_detected",
        lambda: must(not mk["tamper"]["binary_detected"] or not mk["tamper"]["fanout16_detected"], "RED tamper undetected"),
        lambda: must(mk["tamper"]["binary_detected"] and mk["tamper"]["fanout16_detected"], "GREEN")))

    cases.append(run_case(
        "crt_roundtrip_and_erasure",
        lambda: must(cr["reconstruction_1_erasure"]["rate"] < 0.99, "RED erasure<0.99"),
        lambda: must(cr["correctness"]["rate"] == 1.0 and cr["reconstruction_1_erasure"]["rate"] == 1.0, "GREEN")))

    cases.append(run_case(
        "crt_space_overhead_positive",
        lambda: must(cr["space_bytes"]["bitpacked_6x52b"] < 32, "RED bitpacked<32"),
        lambda: must(cr["space_bytes"]["bitpacked_6x52b"] > 32, "GREEN")))

    cases.append(run_case(
        "reverse_closure_monotone",
        lambda: must(rev[0]["mean"] > rev[-1]["mean"], "RED closure(1)>closure(20)"),
        lambda: must(rev[0]["mean"] < rev[-1]["mean"], "GREEN")))

    cases.append(run_case(
        "dedup_lower_bound_matches_spool",
        lambda: must(not dp["spool_matches_lower_bound"], "RED spool mismatch"),
        lambda: must(dp["spool_matches_lower_bound"] and dp["chunk_nodes"] > 0, "GREEN")))

    cg = load("chunk_granularity.json")
    walls = [de.get("wall_s"), bl.get("wall_s"), cms.get("wall_s"),
             rc.get("wall_s"), cg.get("wall_s"), cr.get("wall_s"),
             mk.get("wall_s"), gc.get("wall_s")]
    cases.append(run_case(
        "single_run_le_300s",
        lambda: must(any((x or 0) > 300 for x in walls), "RED any wall>300"),
        lambda: must(all((x or 0) <= 300 for x in walls), "GREEN %r" % walls)))

    res = {
        "n_judgments": len(cases),
        "n_pass": sum(1 for c in cases if c["pass"]),
        "all_pass": all(c["pass"] for c in cases),
        "cases": cases,
    }
    with open(os.path.join(HERE, "red_result.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
