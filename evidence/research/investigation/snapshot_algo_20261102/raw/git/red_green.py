import json, os, sys

B = r"D:\eureka_agent\test_reports\investigation\snapshot_algo_20261102\_bench\git"


def load(name):
    with open(os.path.join(B, name), "r", encoding="utf-8-sig") as f:
        return json.load(f)


t70 = load("result_t70.json")
t550nB = load("result_t550n_B.json")
t550nR = load("result_t550n_rest.json")
t550wB13 = load("result_t550w_B13.json")
t550wB10100 = load("result_t550w_B10100.json")
t550wR = load("result_t550w_rest.json")
ver = load("result_verify.json")
st = load("result_startup.json")
side = {n: load("result_sidecar_%s.json" % n) for n in
        ["t70", "t70_F1", "t70_F100", "t550n", "t550n_F1", "t550n_F100", "t550w"]}

results = []


def check(name, fn, expect):
    try:
        fn()
        outcome = "pass"
    except AssertionError:
        outcome = "AssertionError"
    ok = (outcome == "pass") if expect == "pass" else (outcome == "AssertionError")
    results.append({"check": name, "expect": expect, "outcome": outcome, "ok": ok})


# 1. E reverse-apply integrity (red-first, then green)

def red_e():
    assert t70["E"]["100"]["verified"] != t70["E"]["100"]["expected"]
def green_e():
    assert t70["E"]["100"]["verified"] == t70["E"]["100"]["expected"]
check("E_reverse_verified_100_t70", red_e, "red")
check("E_reverse_verified_100_t70", green_e, "pass")


def red_side():
    assert side["t550n"]["median_ms"] >= 300
def green_side():
    assert side["t550n"]["median_ms"] < 300
check("sidecar_inc_t550n_under_300", red_side, "red")
check("sidecar_inc_t550n_under_300", green_side, "pass")


def red_scale():
    assert t550nB["B"]["10"]["median_ms"] <= t70["B"]["10"]["median_ms"]
def green_scale():
    assert t550nB["B"]["10"]["median_ms"] > t70["B"]["10"]["median_ms"]
check("full_import_550k_slower_than_70k", red_scale, "red")
check("full_import_550k_slower_than_70k", green_scale, "pass")


def red_wt():
    assert t70["A"]["median"]["10"]["write_tree_ms"] >= 1500
def green_wt():
    assert t70["A"]["median"]["10"]["write_tree_ms"] < 1500
check("warm_writetree_70k_below_1500", red_wt, "red")
check("warm_writetree_70k_below_1500", green_wt, "pass")


def red_counts():
    assert any(not v["disk_files_match"] for v in ver)
def green_counts():
    assert all(v["disk_files_match"] and v["git_ls_files"] == v["expected_files"]
               and v["git_ls_tree"] == v["expected_files"] for v in ver)
check("instrument_selfcheck_counts", red_counts, "red")
check("instrument_selfcheck_counts", green_counts, "pass")


def all_rcs():
    rcs = []
    for row in t70["A"]["segments"]["10"]:
        rcs += row["rcs"]
    for k in ("B", "C"):
        for F, v in t70[k].items():
            rcs += [r["rc"] for r in v["runs"]]
    for k in ("1", "3", "10", "100"):
        rcs += [t550nR["C"][k]["runs"][i]["rc"] for i in range(3)]
        rcs += [t550nB["B"][k]["runs"][i]["rc"] for i in range(3)]
    rcs += [t550nR["D"][k]["name_only_rc"] for k in ("1", "3", "10", "100")]
    rcs += [t550nR["D"][k]["numstat_rc"] for k in ("1", "3", "10", "100")]
    rcs += [t550nR["E"][k]["gen_rc"] for k in ("1", "10", "100")]
    rcs += [t550nR["E"][k]["apply_rc"] for k in ("1", "10", "100")]
    for d in (t550wB13, t550wB10100):
        for F, v in d["B"].items():
            rcs += [r["rc"] for r in v["runs"]]
    for k in ("1", "3", "10", "100"):
        rcs += [t550wR["C"][k]["runs"][i]["rc"] for i in range(3)]
    rcs += [t550wR["E"][k]["apply_rc"] for k in ("1", "10", "100")]
    rcs += [side[n]["runs"][i]["ok"] for n in side for i in range(len(side[n]["runs"]))]
    return rcs


def red_rc():
    assert any(r not in (0, True) for r in all_rcs())
def green_rc():
    assert all(r in (0, True) for r in all_rcs())
check("all_measurement_rc_zero", red_rc, "red")
check("all_measurement_rc_zero", green_rc, "pass")


def red_startup():
    assert st["median_ms"] > t70["B"]["10"]["median_ms"]
def green_startup():
    assert st["median_ms"] < t70["B"]["10"]["median_ms"]
check("startup_less_than_full_import", red_startup, "red")
check("startup_less_than_full_import", green_startup, "pass")

summary = {"checks": results, "all_ok": all(r["ok"] for r in results)}
print(json.dumps(summary, ensure_ascii=False, indent=2))
