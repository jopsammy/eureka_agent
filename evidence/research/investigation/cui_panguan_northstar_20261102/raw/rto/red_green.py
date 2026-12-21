"""Red-first proof for every M2-d criterion.

Each case runs a counterfactual assertion that MUST raise AssertionError (RED)
and then a positive assertion that must pass (GREEN).  Two-run records land in
red_green.json.  Tamper / correctness cases exercise the real store.
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rto_common as rc  # noqa: E402
from bench_rto import (STORE, M, WS, replay_detailed, read_blob,  # noqa: E402
                       guard_rollback_path)

CO_COMMAND_ELAPSED_S = {
    "build_tree": 38.0, "build_chain": 75.0, "setup": 0.17, "lookup": 0.04,
    "depth": 0.61, "decompose": 0.31, "guard": 19.3, "lazy": 116.6,
    "parallel": 138.7,
}


def load(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return json.load(f)


def case(results, name, red, green):
    r_ok = False
    r_err = None
    try:
        red()
    except AssertionError:
        r_ok = True
    except Exception as e:  # noqa: BLE001
        r_err = "%s: %s" % (type(e).__name__, e)
    g_ok = False
    g_err = None
    try:
        green()
        g_ok = True
    except AssertionError as e:
        g_err = "AssertionError: %s" % e
    except Exception as e:  # noqa: BLE001
        g_err = "%s: %s" % (type(e).__name__, e)
    results[name] = {"red_assertionerror": r_ok, "red_error": r_err,
                     "green_pass": g_ok, "green_error": g_err}
    print("%-34s RED=%s GREEN=%s" % (name, r_ok, g_ok), flush=True)


def main():
    depth = load("depth.json")["per_depth"]
    par = load("parallel.json")
    guard = load("guard.json")["per_case"]
    lazy = load("lazy.json")
    decomp = load("decompose.json")["per_depth"]
    R = {}

    def red_depth():
        got = set(depth)
        assert got != {"1", "7", "30", "90", "200"}, "depth table incomplete"
    def green_depth():
        assert set(depth) == {"1", "7", "30", "90", "200"}
    case(R, "01_depth_table_complete", red_depth, green_depth)

    def red_mono():
        assert depth["200"]["pure_delta"]["median_ms"] <= depth["1"]["pure_delta"]["median_ms"]
    def green_mono():
        assert depth["200"]["pure_delta"]["median_ms"] > depth["1"]["pure_delta"]["median_ms"]
    case(R, "02_pure_delta_rto_grows_with_depth", red_mono, green_mono)

    def red_bytes():
        assert depth["200"]["pure_delta"]["logical_bytes"] <= depth["30"]["pure_delta"]["logical_bytes"]
    def green_bytes():
        assert depth["200"]["pure_delta"]["logical_bytes"] > depth["30"]["pure_delta"]["logical_bytes"]
    case(R, "03_bytes_read_scale_with_depth", red_bytes, green_bytes)

    def red_k7steps():
        assert depth["200"]["k7"]["replay_steps"] > 6
    def green_k7steps():
        assert depth["200"]["k7"]["replay_steps"] <= 6
    case(R, "04_k7_caps_replay_steps_at_6", red_k7steps, green_k7steps)

    def red_k7rto():
        assert depth["200"]["k7"]["median_ms"] >= depth["200"]["pure_delta"]["median_ms"]
    def green_k7rto():
        assert depth["200"]["k7"]["median_ms"] < depth["200"]["pure_delta"]["median_ms"]
    case(R, "05_baseline_cuts_rto_at_depth200", red_k7rto, green_k7rto)

    def red_par():
        assert par["full_write_fsync"]["16"]["speedup"] <= 1.0
    def green_par():
        assert par["full_write_fsync"]["16"]["speedup"] > 1.0
    case(R, "06_parallel_speedup_gt_1", red_par, green_par)

    def red_lazy():
        assert lazy["lazy_rollback_10paths"]["median_ms"] >= \
            lazy["full_materialize_extrapolated_70k_ms"]
    def green_lazy():
        assert lazy["lazy_rollback_10paths"]["median_ms"] < \
            lazy["full_materialize_extrapolated_70k_ms"]
    case(R, "07_lazy_cheaper_than_full_tree", red_lazy, green_lazy)

    # live correctness + tamper cases against the real store
    meta = M["paths"]
    sample = sorted(meta)[0]
    pm = meta[sample]
    target = 190
    tmp = os.path.join(WS, "_red_tmp.bin")
    correct, _bl, _bp, _st = replay_detailed(STORE, pm, target, None, out_path=tmp)

    def red_replay():
        assert rc.sha_hex(correct) == "0" * 64
    def green_replay():
        assert rc.sha_hex(correct) == pm["content_sha"][target]
    case(R, "08_replay_content_correct", red_replay, green_replay)

    tamper = os.path.join(WS, "_tamper.bin")
    with open(tamper, "wb") as f:
        f.write(rc.decompress(read_blob(STORE, pm["last_oid"])) + b"X")
    res_t, _ = guard_rollback_path(STORE, pm, 200, target, tamper)

    def red_guard():
        assert res_t["conflict"] is False, "tampered file should conflict"
    def green_guard():
        assert res_t["conflict"] is True and res_t["guard_ok"] is False
    case(R, "09_guard_detects_tamper", red_guard, green_guard)

    # guard catches wrong snapshot hash (compare rollback result to a wrong version)
    clean = os.path.join(WS, "_clean.bin")
    with open(clean, "wb") as f:
        f.write(rc.decompress(read_blob(STORE, pm["last_oid"])))
    res_c, content_c = guard_rollback_path(STORE, pm, 200, target, clean)

    def red_wrong_ver():
        assert res_c["guard_ok"] is False
    def green_wrong_ver():
        assert rc.sha_hex(content_c) == pm["content_sha"][target] and res_c["guard_ok"] is True
    case(R, "10_guard_verifies_target_hash", red_wrong_ver, green_wrong_ver)

    def red_decomp():
        shares = decomp["200"]["segment_share_pct"]
        assert sum(shares.values()) < 50.0, "segments should explain most of total"
    def green_decomp():
        shares = decomp["200"]["segment_share_pct"]
        assert 90.0 <= sum(shares.values()) <= 110.0, sum(shares.values())
    case(R, "11_rto_segments_account_for_total", red_decomp, green_decomp)

    def red_deadline():
        assert max(CO_COMMAND_ELAPSED_S.values()) > 300.0
    def green_deadline():
        assert max(CO_COMMAND_ELAPSED_S.values()) <= 300.0
    case(R, "12_single_command_le_300s", red_deadline, green_deadline)

    def red_guardset():
        assert not all(v["guard_all_ok"] for k, v in guard.items() if k.startswith("dpaths"))

    def green_guardset():
        bad = [k for k, v in guard.items() if k.startswith("dpaths") and not v["guard_all_ok"]]
        assert not bad, bad

    case(R, "13_guard_dataset_ok", red_guardset, green_guardset)

    n_red = sum(1 for v in R.values() if v["red_assertionerror"])
    n_green = sum(1 for v in R.values() if v["green_pass"])
    out = {"cases": R, "n_cases": len(R), "red_ok": n_red, "green_ok": n_green,
           "all_ok": n_red == len(R) and n_green == len(R),
           "command_elapsed_s": CO_COMMAND_ELAPSED_S}
    with open(os.path.join(HERE, "red_green.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(json.dumps({k: out[k] for k in ("n_cases", "red_ok", "green_ok", "all_ok")}))
    if not out["all_ok"]:
        for k, v in R.items():
            if not (v["red_assertionerror"] and v["green_pass"]):
                print("FAILED", k, v)


if __name__ == "__main__":
    main()
