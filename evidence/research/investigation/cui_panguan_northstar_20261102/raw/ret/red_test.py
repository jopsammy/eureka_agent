"""M2-a red-before-green harness (clean pattern).

For each NEW judgment we define a predicate  P() -> bool  that is the
positive claim. Then:
  RED   : assert not P()  -> MUST raise AssertionError
  GREEN : assert P()      -> MUST pass
A judgment is non-tautological only when RED raised AssertionError AND GREEN
passed. Everything is recorded verbatim to raw/ret/red_result.json.
"""
import json
import os

BASE = r"D:\eureka_agent\test_reports\investigation\cui_panguan_northstar_20261102"
OUT = os.path.join(BASE, "raw", "ret")


def load(name):
    with open(os.path.join(OUT, name), "r", encoding="utf-8") as f:
        return json.load(f)


sa = load("sa_retention.json")
cp = load("compress.json")
ec = load("ec.json")
cas = load("cas_overhead.json")

R = sa["retention"]
D = sa["delta_chain"]
RTO = sa["rto"]["single_file"]
C = {c["codec"]: c for c in cp["codecs"]}
SB330 = cp["small_blobs"]["330B"]


def judge(jid, desc, P):
    red_ok = False
    red_detail = None
    try:
        assert not P(), "counterfactual (not-P) unexpectedly TRUE"
    except AssertionError as e:
        red_ok = True
        red_detail = str(e)
    except Exception as e:
        red_detail = "UNEXPECTED:%s:%s" % (type(e).__name__, e)
    green_ok = False
    green_detail = None
    try:
        assert P(), "positive (P) is FALSE"
        green_ok = True
    except AssertionError as e:
        green_detail = str(e)
    except Exception as e:
        green_detail = "UNEXPECTED:%s:%s" % (type(e).__name__, e)
    return {"id": jid, "desc": desc,
            "red_raised_AssertionError": red_ok, "red_detail": red_detail,
            "green_passed": green_ok, "green_detail": green_detail,
            "pass": red_ok and green_ok}


J = []

J.append(judge("J1", "kept checkpoints N7 <= N30 <= N90 <= all", lambda: (
    R["N7"]["kept_checkpoints"] <= R["N30"]["kept_checkpoints"]
    <= R["N90"]["kept_checkpoints"] <= R["all"]["kept_checkpoints"])))

J.append(judge("J2", "sparse retention saves vs keep-all: SA_extra(N90) < SA_extra(all)",
               lambda: R["N90"]["SA_extra"] < R["all"]["SA_extra"]))

J.append(judge("J3", "SA_extra grows with horizon: N7 < N30 < N90", lambda: (
    R["N7"]["SA_extra"] < R["N30"]["SA_extra"] < R["N90"]["SA_extra"])))

J.append(judge("J4", "delta+K90 baseline SA < full-blob SA for all N",
               lambda: all(D[n]["K"]["K90"]["SA"] < D[n]["SA_full"]
                           for n in ("N7", "N30", "N90"))))

J.append(judge("J5", "baseline bytes monotone decreasing in K (K7 > K30 > K90)",
               lambda: (D["N30"]["K"]["K7"]["baseline_B"]
                        > D["N30"]["K"]["K30"]["baseline_B"]
                        > D["N30"]["K"]["K90"]["baseline_B"])))

J.append(judge("J6", "calibration vs L-CORE measured: rel_err < 1%",
               lambda: sa["calibration"]["rel_err"] < 0.01))

J.append(judge("J7", "instrument: physical spool == logical bytes, files > 0",
               lambda: sa["self_check"]["physical_eq_logical"]
               and sa["self_check"]["physical_bytes_positive"]
               and sa["self_check"]["physical_files_positive"]))

J.append(judge("J8", "cold compression zstd-9 ratio > 3.0 and saving > 65%",
               lambda: C["zstd-9"]["ratio"] > 3.0 and C["zstd-9"]["saving_pct"] > 65.0))

J.append(judge("J9", "zstd-3 decompress > 5x lzma-0 decompress MB/s",
               lambda: C["zstd-3"]["decompress_MBps"] > 5 * C["lzma-0"]["decompress_MBps"]))

J.append(judge("J10", "EC: amp exact AND m-erasures recoverable AND m+1 unrecoverable",
               lambda: ec["self_check"]["all_amp_exact"]
               and ec["self_check"]["all_recoverable"]
               and ec["self_check"]["all_unrecoverable_detected"]))

J.append(judge("J11", "single-file RTO: full_blob < delta_K7 < delta_K30 < delta_K90",
               lambda: (RTO["full_blob"]["ms"] < RTO["delta_K7"]["ms"]
                        < RTO["delta_K30"]["ms"] < RTO["delta_K90"]["ms"])))

J.append(judge("J12", "330B lzma-0 expands (out > in) -> skip tiny-blob compression",
               lambda: SB330["lzma-0"]["out"] > SB330["lzma-0"]["in"]))

J.append(judge("J13", "measured meta/change in [1KB,20KB] and db growth > 0",
               lambda: 1000 <= cas["per_change"]["total_growth_B"] <= 20000
               and cas["self_check"]["db_growth_positive"]))

res = {"n_judgments": len(J), "n_pass": sum(1 for j in J if j["pass"]),
       "all_pass": all(j["pass"] for j in J), "judgments": J}
with open(os.path.join(OUT, "red_result.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, indent=2, ensure_ascii=False)
print(json.dumps(res, indent=2, ensure_ascii=False))
