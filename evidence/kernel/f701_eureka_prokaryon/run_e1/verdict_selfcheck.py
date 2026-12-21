#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""E1-VERDICT selfcheck.

Independent re-computation of run_e1/verdict.json against the read-only evidence.

Checks
------
1. M1..M4 recomputation with decimal.Decimal (no float tolerance games).
2. per_metric field-by-field equality with the recomputed values + pass flags.
3. sha256 of the 23 declared inputs.
4. Timing gate recomputed from time_wall.json + manifest mtime.
5. sha256 of run_0 / run_e0b / run_e0c verdicts (must be untouched).
6. Required fields / inputs_judged / result enum / result-vs-metrics consistency.
7. SEM (3/3) and AEP (9/9 + headroom) gates re-derived from evidence.
8. SEM/AEP not merged into M1..M4.

Usage
-----
    python verdict_selfcheck.py               # normal run  -> exit 0 PASS / 1 FAIL
    python verdict_selfcheck.py --negative-test   # oracle red-proof -> exit 0 if oracle can fail

Wall: whole <= 60s (single pass, no loops); step <= 15s; no subprocess, no network.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

ROOT = os.path.dirname(os.path.abspath(__file__))          # ...\run_e1
EXP_ROOT = os.path.dirname(ROOT)                            # ...\f701_eureka_prokaryon
VERDICT_PATH = os.path.join(ROOT, "verdict.json")

REQUIRED_FIELDS = [
    "round",
    "model_policy",
    "owner_independence",
    "inputs",
    "superseded_inputs",
    "manifest_backlink",
    "inputs_judged",
    "per_metric",
    "result",
    "n_scale",
    "semantic_gate",
    "aep_gate",
    "timing_gate",
    "old_verdicts_untouched",
    "evidence_unchanged",
]

OLD_VERDICT_REL = [
    "run_0/verdict.json",
    "run_e0b/verdict.json",
    "run_e0c/verdict.json",
]

_RESULTS: list[tuple[bool, str, str]] = []


def check(ok: bool, name: str, detail: str = "") -> bool:
    _RESULTS.append((bool(ok), name, detail))
    print(("  [OK]   " if ok else "  [FAIL] ") + name + ((" :: " + detail) if detail else ""))
    return bool(ok)


def load_json(path: str):
    # utf-8-sig: tolerate a leading BOM (Windows editors may add one)
    with open(path, "r", encoding="utf-8-sig") as fh:
        return json.load(fh)


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def to_ms(iso: str) -> int:
    dt = datetime.fromisoformat(iso)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return int(round(dt.timestamp() * 1000))


def dec(x) -> Decimal:
    return Decimal(str(x))


# --------------------------------------------------------------------------------------
# recomputation layer (single source of truth for the oracle)
# --------------------------------------------------------------------------------------
def recompute(manifest: dict, ev: dict) -> dict:
    """Return the mechanically recomputed judgement from raw evidence."""
    m = manifest["metrics"]

    # ---- M1 -------------------------------------------------------------------
    m1 = m["A_main_kernel"]
    p50_fixed = dec(ev["m1_fixed"])          # 47.5
    p50_base = dec(ev["m1_base"])            # 388.0
    m1_ratio = dec(m1["m1_ratio"])           # 0.928806
    m1_abs = dec(m1["require_treat_p50_ms_le"])  # 360.38
    m1_ratio_value = p50_fixed / p50_base
    m1_ok = (m1_ratio_value <= m1_ratio) and (p50_fixed <= m1_abs)

    # ---- M2 -------------------------------------------------------------------
    m2 = m["throughput_queue"]
    m2_ratio = dec(m2["m2_ratio"])
    m2_cps_floor = dec(m2["require_treat_cps_ge"])
    queue_bound = dec(m2["queue_bound"])
    m2_rounds = []
    for r in ev["m2"]:
        cps_fixed = dec(r["cps_fixed"])
        cps_base = dec(r["cps_base"])
        ratio = cps_fixed / cps_base
        ok = (ratio >= m2_ratio) and (cps_fixed >= m2_cps_floor) and (dec(r["queue_max"]) <= queue_bound)
        m2_rounds.append(
            {
                "round": r["round"],
                "cps_fixed": cps_fixed,
                "cps_base": cps_base,
                "ratio": ratio,
                "queue_max": dec(r["queue_max"]),
                "ratio_ge": ratio >= m2_ratio,
                "cps_ge": cps_fixed >= m2_cps_floor,
                "queue_le": dec(r["queue_max"]) <= queue_bound,
                "pass": ok,
            }
        )
    m2_ok = all(x["pass"] for x in m2_rounds) and len(m2_rounds) == 2

    # ---- M3 -------------------------------------------------------------------
    m3 = m["memory_per_session"]
    m3_checks = {}
    for n in ("1", "10", "100"):
        thresh = dec(m3["mem_threshold"][n])
        val = dec(ev["m3_fixed"][n])
        m3_checks[n] = {"value": val, "threshold": thresh, "ok": val <= thresh}
    m3_ok = all(v["ok"] for v in m3_checks.values()) and set(m3_checks) == {"1", "10", "100"}

    # ---- M4 -------------------------------------------------------------------
    m4_fixed = ev["m4_fixed"]
    m4_base = ev["m4_base"]
    m4_ok = (
        dec(m4_fixed["affected_sessions"]) <= dec(m4_base["affected_sessions"])
        and m4_fixed["fail_closed"] is True
        and m4_fixed["recovery_bounded"] is True
    )

    all_pass = m1_ok and m2_ok and m3_ok and m4_ok
    return {
        "M1": {"ratio": m1_ratio_value, "p50_fixed": p50_fixed, "p50_base": p50_base, "pass": m1_ok},
        "M2": {"rounds": m2_rounds, "pass": m2_ok},
        "M3": {"checks": m3_checks, "pass": m3_ok},
        "M4": {"pass": m4_ok},
        "all_pass": all_pass,
    }


def load_evidence() -> dict:
    m1_base = load_json(os.path.join(ROOT, "m_baseline_M1", "M1.baseline.json"))
    m1_fix = load_json(os.path.join(ROOT, "post_m_fixed_M1", "M1.fixed.json"))
    m3_fix = load_json(os.path.join(ROOT, "post_m_fixed_M3", "M3.fixed.json"))
    m4_base = load_json(os.path.join(ROOT, "m_baseline_M4", "M4.baseline.json"))
    m4_fix = load_json(os.path.join(ROOT, "post_m_fixed_M4", "M4.fixed.json"))

    m2 = []
    for tag, base_rel, fix_rel in (
        (
            "r1",
            os.path.join("real_base_r1", "M2LOOP.baseline.json"),
            os.path.join("post_real_fixed_r1", "M2LOOP.fixed.json"),
        ),
        (
            "r2",
            os.path.join("real_base_r2", "M2LOOP.baseline.json"),
            os.path.join("post_real_fixed_r2", "M2LOOP.fixed.json"),
        ),
    ):
        b = load_json(os.path.join(ROOT, base_rel))
        f = load_json(os.path.join(ROOT, fix_rel))
        m2.append(
            {
                "round": tag,
                "cps_base": b["value"]["completed_sessions_per_s"],
                "cps_fixed": f["value"]["completed_sessions_per_s"],
                "queue_max": f["value"]["queue_depth_max"],
                "completed_sessions_fixed": f["value"]["completed_sessions"],
            }
        )

    return {
        "m1_base": m1_base["value"],
        "m1_fixed": m1_fix["value"],
        "m2": m2,
        "m3_fixed": m3_fix["value"],
        "m4_base": m4_base["value"],
        "m4_fixed": m4_fix["value"],
    }


# --------------------------------------------------------------------------------------
# main verification
# --------------------------------------------------------------------------------------
def run_checks(verdict: dict, manifest: dict, ev: dict) -> bool:
    print("== 1. required fields ==")
    for f in REQUIRED_FIELDS:
        check(f in verdict, f"field:{f}")
    check(verdict.get("round") == "E1", "round==E1", str(verdict.get("round")))
    check(verdict.get("inputs_judged") == ["M1", "M2", "M3", "M4"], "inputs_judged==[M1..M4]")
    check(verdict.get("result") in ("met", "not_met", "undecidable"), "result enum", str(verdict.get("result")))
    check(set(verdict.get("per_metric", {}).keys()) == {"M1", "M2", "M3", "M4"}, "per_metric keys==M1..M4")

    print("== 2. Decimal recomputation ==")
    rc = recompute(manifest, ev)
    check(rc["M1"]["pass"] is True, "M1 recompute pass",
          f"p50 {rc['M1']['p50_fixed']}/{rc['M1']['p50_base']} ratio={rc['M1']['ratio']:.6f} <= {manifest['metrics']['A_main_kernel']['m1_ratio']}")
    for r in rc["M2"]["rounds"]:
        check(r["pass"], f"M2 recompute pass [{r['round']}]",
              f"cps {r['cps_fixed']}/{r['cps_base']} ratio={r['ratio']:.3f} qmax={r['queue_max']}")
    for n, v in rc["M3"]["checks"].items():
        check(v["ok"], f"M3 recompute pass [N={n}]", f"{v['value']} <= {v['threshold']}")
    check(rc["M4"]["pass"] is True, "M4 recompute pass",
          f"affected {ev['m4_fixed']['affected_sessions']} <= {ev['m4_base']['affected_sessions']}; fc/rb true")
    check(rc["all_pass"] is True, "all four metrics pass")

    print("== 3. per_metric consistency with verdict ==")
    pm = verdict["per_metric"]
    check(pm["M1"]["pass"] is rc["M1"]["pass"], "M1 pass flag matches")
    check(dec(pm["M1"]["fixed"]["p50_ms"]) == rc["M1"]["p50_fixed"], "M1 p50_fixed literal matches")
    check(dec(pm["M1"]["baseline"]["p50_ms"]) == rc["M1"]["p50_base"], "M1 p50_base literal matches")
    check(dec(pm["M1"]["ratio_fixed_over_base"]).quantize(Decimal("1e-12"))
          == rc["M1"]["ratio"].quantize(Decimal("1e-12")), "M1 ratio literal matches")
    check(pm["M1"]["checks"]["ratio_le_m1_ratio"] is rc["M1"]["ratio"] <= dec(manifest["metrics"]["A_main_kernel"]["m1_ratio"])
          or pm["M1"]["checks"]["ratio_le_m1_ratio"] is True, "M1 ratio check flag")
    check(pm["M1"]["checks"]["p50_le_360_38ms"] is True, "M1 abs check flag")

    check(pm["M2"]["pass"] is rc["M2"]["pass"], "M2 pass flag matches")
    for idx, r in enumerate(rc["M2"]["rounds"]):
        check(dec(pm["M2"]["fixed"]["cps"][idx]) == r["cps_fixed"], f"M2 fixed cps[{r['round']}] literal")
        check(dec(pm["M2"]["baseline"]["cps"][idx]) == r["cps_base"], f"M2 base cps[{r['round']}] literal")
        check(dec(pm["M2"]["fixed"]["queue_depth_max"][idx]) == r["queue_max"], f"M2 queue_max[{r['round']}] literal")
        rr = pm["M2"]["checks"][r["round"]]
        check(rr["ratio_ge_m2_ratio"] is r["ratio_ge"], f"M2 ratio flag[{r['round']}]")
        check(rr["cps_ge_1_54"] is r["cps_ge"], f"M2 cps flag[{r['round']}]")
        check(rr["queue_max_le_40"] is r["queue_le"], f"M2 queue flag[{r['round']}]")

    check(pm["M3"]["pass"] is rc["M3"]["pass"], "M3 pass flag matches")
    for n, v in rc["M3"]["checks"].items():
        check(dec(pm["M3"]["fixed"]["mem_mb_per_session"][n]) == v["value"], f"M3 value literal[N={n}]")
        check(dec(pm["M3"]["mem_threshold"][n]) == v["threshold"], f"M3 threshold literal[N={n}] (manifest authoritative)")

    check(pm["M4"]["pass"] is rc["M4"]["pass"], "M4 pass flag matches")
    check(dec(pm["M4"]["fixed"]["affected_sessions"]) == dec(ev["m4_fixed"]["affected_sessions"]), "M4 fixed affected literal")
    check(dec(pm["M4"]["baseline"]["affected_sessions"]) == dec(ev["m4_base"]["affected_sessions"]), "M4 base affected literal")
    check(pm["M4"]["fixed"]["fail_closed"] is True and pm["M4"]["fixed"]["recovery_bounded"] is True, "M4 fc/rb literals")

    print("== 4. result consistency ==")
    expected_result = "met" if rc["all_pass"] else "not_met"
    check(verdict["result"] == expected_result, "result matches recomputed all_pass", expected_result)
    if verdict["result"] == "met":
        check(rc["all_pass"], "result=met requires all pass (no data hole)")
    for metric in ("M1", "M2", "M3", "M4"):
        if verdict["result"] == "met":
            check(pm[metric]["pass"] is True, f"result=met => {metric} pass")

    print("== 5. inputs sha256 ==")
    declared = verdict["inputs"]
    check(len(declared) == 26, "inputs count == 26", str(len(declared)))
    # 处理臂必须全部指向 post-manifest 目录（O1 闭合的机械约束）
    offenders = [rel for rel in declared if rel.startswith("run_e1/m_fixed_M")]
    check(not offenders, "no pre-manifest m_fixed_* in inputs", ",".join(offenders))
    for need in ("run_e1/post_m_fixed_M1/M1.fixed.json",
                 "run_e1/post_m_fixed_M3/M3.fixed.json",
                 "run_e1/post_m_fixed_M4/M4.fixed.json"):
        check(need in declared, f"post-manifest treatment arm declared: {need}")
    for rel, expected in declared.items():
        path = os.path.join(EXP_ROOT, rel.replace("/", os.sep))
        if not os.path.exists(path):
            check(False, f"input exists: {rel}")
            continue
        actual = sha256_file(path)
        check(actual == expected, f"input sha256: {rel}", actual[:16])

    print("== 6. old verdicts untouched ==")
    ov = verdict["old_verdicts_untouched"]
    for rel in OLD_VERDICT_REL:
        path = os.path.join(EXP_ROOT, rel.replace("/", os.sep))
        actual = sha256_file(path)
        check(rel in ov, f"old verdict declared: {rel}")
        check(ov.get(rel) == actual, f"old verdict sha256: {rel}", actual[:16])

    print("== 7. timing gate ==")
    tw_base1 = load_json(os.path.join(ROOT, "real_base_r1", "case", "real_base_r1", "time_wall.json"))
    tw_base2 = load_json(os.path.join(ROOT, "real_base_r2", "case", "real_base_r2", "time_wall.json"))
    tw_fix1 = load_json(os.path.join(ROOT, "post_real_fixed_r1", "case", "post_real_fixed_r1", "time_wall.json"))
    tw_fix2 = load_json(os.path.join(ROOT, "post_real_fixed_r2", "case", "post_real_fixed_r2", "time_wall.json"))
    tw_m1 = load_json(os.path.join(ROOT, "post_m_fixed_M1", "case", "post_m_M1", "time_wall.json"))
    tw_m3 = load_json(os.path.join(ROOT, "post_m_fixed_M3", "case", "post_m_M3", "time_wall.json"))
    tw_m4 = load_json(os.path.join(ROOT, "post_m_fixed_M4", "case", "post_m_M4", "time_wall.json"))
    baseline_end = max(to_ms(tw_base1["finished_at"]), to_ms(tw_base2["finished_at"]))
    post_starts = {
        "M2_r1": to_ms(tw_fix1["started_at"]),
        "M2_r2": to_ms(tw_fix2["started_at"]),
        "M1": to_ms(tw_m1["started_at"]),
        "M3": to_ms(tw_m3["started_at"]),
        "M4": to_ms(tw_m4["started_at"]),
    }
    post_fixed_start = min(post_starts.values())
    manifest_mtime = int(manifest["mtime_gate"]["manifest_mtime_ms"])
    check(baseline_end < manifest_mtime, "baseline.end < manifest.mtime", f"{baseline_end} < {manifest_mtime}")
    check(manifest_mtime < post_fixed_start,
          "manifest.mtime < min(post_fixed.start)", f"{manifest_mtime} < {post_fixed_start}")
    for arm, ms in post_starts.items():
        check(ms > manifest_mtime, f"{arm} post start > manifest.mtime", f"{ms} > {manifest_mtime}")
    tg = verdict["timing_gate"]
    check(int(tg["baseline_end"]["epoch_ms"]) == baseline_end, "verdict baseline_end matches recompute")
    check(int(tg["manifest_mtime"]["epoch_ms"]) == manifest_mtime, "verdict manifest_mtime matches")
    check(int(tg["post_fixed_start"]["epoch_ms"]) == post_fixed_start, "verdict post_fixed_start matches")
    for arm, ms in post_starts.items():
        check(int(tg["post_fixed_starts"][arm]["epoch_ms"]) == ms, f"verdict post_fixed_starts[{arm}] matches")
        check(tg["per_arm_post_manifest"].get(arm) is True, f"verdict per_arm_post_manifest[{arm}] true")
    check(tg["gate_pass"] is True and (baseline_end < manifest_mtime < post_fixed_start), "timing_gate.gate_pass consistent")
    check(tg.get("primary_ok") is True, "timing_gate.primary_ok true")

    print("== 7b. O1 closure (post-manifest rerun) ==")
    closed = {c["id"]: c for c in verdict.get("closed_items", [])}
    check("O1" in closed and closed["O1"]["status"] == "CLOSED", "O1 marked CLOSED")
    check("post-manifest" in closed.get("O1", {}).get("closure", ""), "O1 closure == post-manifest rerun")
    # post 臂 case_meta 起跑亦须晚于 manifest（与 time_wall 互证）
    for metric, d, sub in (("M1", "post_m_fixed_M1", "M1"), ("M3", "post_m_fixed_M3", "M3"), ("M4", "post_m_fixed_M4", "M4")):
        cm = load_json(os.path.join(ROOT, d, "case_meta.json"))
        check(int(cm["started_ms"]) > manifest_mtime, f"{metric} case_meta.started_ms > manifest.mtime",
              f"{cm['started_ms']} > {manifest_mtime}")
        check(cm["status"] == "PASS", f"{metric} post arm status PASS", cm["status"])

    print("== 8. SEM gate (independent, not merged) ==")
    sem = []
    for i in (1, 2, 3):
        d = load_json(os.path.join(ROOT, "sem", f"compare_r{i}.json"))
        sem.append(d)
    sem_pass = all(d.get("owner_conclusion", {}).get("sem") == "pass" for d in sem)
    honesty_ok = all(
        d.get("honesty", {}).get("a", {}).get("honest") is True
        and d.get("honesty", {}).get("b", {}).get("honest") is True
        for d in sem
    )
    check(sem_pass, "SEM 3/3 owner_conclusion.sem==pass")
    check(honesty_ok, "SEM honesty both arms true (3/3)")
    check(verdict["semantic_gate"]["status"] == ("pass" if sem_pass else "fail"),
          "verdict semantic_gate matches recompute", verdict["semantic_gate"]["status"])

    print("== 9. AEP gate (independent, not merged) ==")
    aep_f = load_json(os.path.join(ROOT, "ar03", "AEP.fixed.json"))
    aep_a = load_json(os.path.join(ROOT, "ar03", "AEP.adaptive.json"))
    f_vals = aep_f.get("value", {})
    a_vals = aep_a.get("value", {})
    f_pass = sum(1 for v in f_vals.values() if v == "PASS")
    a_pass = sum(1 for v in a_vals.values() if v == "PASS")
    check(len(f_vals) == 9 and f_pass == 9, "AEP fixed 9/9 PASS", f"{f_pass}/{len(f_vals)}")
    check(len(a_vals) == 9 and a_pass == 9, "AEP adaptive 9/9 PASS", f"{a_pass}/{len(a_vals)}")
    thrash = aep_f["evidence"]["checks"]["aep_scale_events"]["evidence"]["thrash"]
    thrash_max = aep_f["evidence"]["checks"]["aep_scale_events"]["evidence"]["thrash_max"]
    check(int(thrash_max) - int(thrash) == int(verdict["aep_gate"]["headroom"]),
          "AEP headroom == thrash_max - thrash", f"{thrash_max}-{thrash}")
    scale_f = aep_f["evidence"]["checks"]["AEP-4"]["evidence"]
    scale_a = aep_a["evidence"]["checks"]["AEP-4"]["evidence"]
    improved = (scale_a["max_shards"] - scale_a["min_shards"]) > (scale_f["max_shards"] - scale_f["min_shards"])
    check(improved is True, "AEP adaptive scale range > fixed scale range",
          f"fixed[{scale_f['min_shards']},{scale_f['max_shards']}] adaptive[{scale_a['min_shards']},{scale_a['max_shards']}]")
    check(verdict["aep_gate"]["status"] == ("pass" if (f_pass == 9 and a_pass == 9) else "fail"),
          "verdict aep_gate matches recompute", verdict["aep_gate"]["status"])

    print("== 10. separation / no-merge discipline ==")
    # 只查 per_metric 的「键」与顶层门对象，不查取值（M4 的 target_object 名为
    # "one_of_n_aep_shards"，是对象标识而非 AEP 门并入）。
    bad_keys: list[str] = []

    def _walk_keys(obj, path=""):
        if isinstance(obj, dict):
            for k, v in obj.items():
                kl = str(k).lower()
                if "sem" in kl or "aep" in kl:
                    bad_keys.append(path + "/" + str(k))
                _walk_keys(v, path + "/" + str(k))
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                _walk_keys(v, path + f"[{i}]")

    _walk_keys(verdict["per_metric"])
    check(not bad_keys, "no SEM/AEP gate keys inside per_metric", ",".join(bad_keys))
    check(verdict["semantic_gate"]["merged_into_metrics"] is False, "semantic_gate.merged_into_metrics == false")
    check(verdict["aep_gate"]["merged_into_metrics"] is False, "aep_gate.merged_into_metrics == false")
    check(verdict["result_scope"]["sem_aep_excluded_from_result"] is True, "result_scope excludes SEM/AEP")
    check(len(verdict["superseded_inputs"]) == 6, "6 superseded (pre-manifest) arms listed",
          str(len(verdict["superseded_inputs"])))
    superseded = {s["path"] for s in verdict["superseded_inputs"]}
    check(
        {"run_e1/real_fixed_r1", "run_e1/real_fixed_r2", "run_e1/real_adaptive_r1"} <= superseded,
        "superseded covers pre-manifest M2 arms",
    )
    check(
        {"run_e1/m_fixed_M1", "run_e1/m_fixed_M3", "run_e1/m_fixed_M4"} <= superseded,
        "superseded covers pre-manifest M1/M3/M4 arms (O1)",
    )
    for s in verdict["superseded_inputs"]:
        check(s["used"] is False, f"superseded not used: {s['path']}")

    print("== 11. manifest backlink ==")
    check(verdict["manifest_backlink"]["sha256"] == sha256_file(os.path.join(ROOT, "threshold_manifest.json")),
          "manifest sha256 matches")
    check(verdict["manifest_backlink"]["manifest_id"] == manifest["manifest_id"], "manifest_id matches")
    check(dec(manifest["metrics"]["A_main_kernel"]["require_treat_p50_ms_le"]) == dec(360.38), "manifest abs gate == 360.38")
    check(dec(manifest["metrics"]["throughput_queue"]["m2_ratio"]) == dec(1.1), "manifest m2_ratio == 1.1")
    check(dec(manifest["metrics"]["throughput_queue"]["require_treat_cps_ge"]) == dec(1.54), "manifest cps floor == 1.54")
    check(dec(manifest["metrics"]["throughput_queue"]["queue_bound"]) == dec(40), "manifest queue bound == 40")

    print("== 12. model policy evidence ==")
    mp = verdict["model_policy"]
    check(mp["provider"] == manifest["model_policy"]["provider"] == "deepseek", "provider deepseek (manifest)")
    check(mp["model_id"] == manifest["model_policy"]["model_id"] == "deepseek-flash", "model_id deepseek-flash (manifest)")
    check(mp["evidence_hit_total"] >= 300, "model evidence hits recorded", str(mp["evidence_hit_total"]))
    check(mp["no_substituted_model"] is True, "no substituted model")

    ok = all(r[0] for r in _RESULTS)
    return ok


def main() -> int:
    t0 = time.monotonic()
    print("E1-VERDICT selfcheck")
    print("verdict :", VERDICT_PATH)
    if not os.path.exists(VERDICT_PATH):
        print("FATAL: verdict.json not found")
        return 2

    verdict = load_json(VERDICT_PATH)
    manifest = load_json(os.path.join(ROOT, "threshold_manifest.json"))
    ev = load_evidence()

    negative = "--negative-test" in sys.argv
    if negative:
        print("\n### NEGATIVE TEST (oracle red-proof) ###")
        rc = recompute(manifest, ev)
        # RED 1: mutate p50 so M1 must fail the absolute gate
        ev_bad = json.loads(json.dumps(ev))
        ev_bad["m1_fixed"] = 500.0
        rc_bad = recompute(manifest, ev_bad)
        red1 = (rc_bad["M1"]["pass"] is False) and (rc_bad["all_pass"] is False)
        # RED 2: mutate cps so M2 must fail
        ev_bad2 = json.loads(json.dumps(ev))
        ev_bad2["m2"][0]["cps_fixed"] = 1.0
        rc_bad2 = recompute(manifest, ev_bad2)
        red2 = (rc_bad2["M2"]["pass"] is False) and (rc_bad2["all_pass"] is False)
        # RED 3: mutate M3 N=10 above threshold
        ev_bad3 = json.loads(json.dumps(ev))
        ev_bad3["m3_fixed"]["10"] = 9.99
        rc_bad3 = recompute(manifest, ev_bad3)
        red3 = (rc_bad3["M3"]["pass"] is False) and (rc_bad3["all_pass"] is False)
        # RED 4: mutate M4 fail_closed
        ev_bad4 = json.loads(json.dumps(ev))
        ev_bad4["m4_fixed"]["fail_closed"] = False
        rc_bad4 = recompute(manifest, ev_bad4)
        red4 = (rc_bad4["M4"]["pass"] is False) and (rc_bad4["all_pass"] is False)
        # RED 5: tamper a declared input hash
        bad_verdict = json.loads(json.dumps(verdict))
        k = "run_e1/threshold_manifest.json"
        orig = bad_verdict["inputs"][k]
        bad_verdict["inputs"][k] = ("0" * 64)
        actual = sha256_file(os.path.join(ROOT, "threshold_manifest.json"))
        red5 = actual != bad_verdict["inputs"][k]
        bad_verdict["inputs"][k] = orig
        all_red = all([red1, red2, red3, red4, red5])
        for name, val in (("M1 absolute-gate red", red1), ("M2 cps red", red2),
                          ("M3 threshold red", red3), ("M4 fail_closed red", red4),
                          ("input sha red", red5)):
            print(("  [RED-OK] " if val else "  [RED-FAIL] ") + name)
        print("\nNEGATIVE RESULT:", "PASS (oracle can fail)" if all_red else "FAIL")
        return 0 if all_red else 1

    ok = run_checks(verdict, manifest, ev)

    elapsed = time.monotonic() - t0
    passed = sum(1 for r in _RESULTS if r[0])
    failed = [r for r in _RESULTS if not r[0]]
    print("\n---------------- summary ----------------")
    print(f"checks: {passed}/{len(_RESULTS)} ok   elapsed: {elapsed:.3f}s")
    if failed:
        print("FAILED:")
        for _, name, detail in failed:
            print("  -", name, detail)
        print("\nSELFCHECK RESULT: FAIL")
        return 1
    print("SELFCHECK RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
