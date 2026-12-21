#!/usr/bin/env python3
"""E0-VERDICT independent self-check (run2 evidence).

Checks performed:
 1. Re-read the 12 judged inputs (4 baseline + 4 fixed-run2 + 4 adaptive-run2)
    plus threshold_manifest.json. Recompute M1/M2/M3/M4 with an INDEPENDENT
    implementation (decimal.Decimal + explicit comparisons), not reusing any
    authoring function, and assert field-by-field equality with verdict.json.
 2. Verify sha256 of the 12 judged inputs against verdict.json
    (proves evidence_unchanged=true).
 3. Verify the timing gate from real evidence time fields:
      baseline_end < manifest.mtime < fixed.start      (primary_ok)
      manifest.mtime < adaptive.start                  (secondary_ok)
    using each case's time_wall.json started_at/finished_at + manifest file mtime;
    assert primary_ok/secondary_ok match verdict.json.
 4. Verify run1 files are registered in verdict.json but NOT used as judged
    inputs (not present in evidence_sha256).
 Exit 0 if all pass, 1 otherwise.
"""

from __future__ import annotations

import glob
import hashlib
import json
import os
import sys
from datetime import datetime
from decimal import Decimal

BASE = os.path.dirname(os.path.abspath(__file__))

CHECKS: list[tuple[bool, str]] = []


def check(ok: bool, label: str, detail: str = "") -> None:
    CHECKS.append((bool(ok), label))
    print(f"{'PASS' if ok else 'FAIL'}  {label}" + (f"  :: {detail}" if detail else ""))


def load(rel: str) -> dict:
    with open(os.path.join(BASE, rel), "r", encoding="utf-8") as fh:
        return json.load(fh)


def sha256_of(rel: str) -> str:
    rel = rel.replace("\\", "/")
    if rel.startswith("run_0/"):
        rel = rel[len("run_0/"):]
    h = hashlib.sha256()
    with open(os.path.join(BASE, rel), "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def dec(x) -> Decimal:
    return Decimal(str(x))


def approx(a: float, b: float, tol: float = 1e-12) -> bool:
    return abs(float(a) - float(b)) <= tol


def iso_to_ms(iso: str) -> int:
    dt = datetime.strptime(iso, "%Y-%m-%dT%H:%M:%S%z")
    return int(dt.timestamp() * 1000)


def case_time_walls(case_rel: str) -> list[dict]:
    d = os.path.join(BASE, case_rel)
    hits = glob.glob(os.path.join(d, "**", "time_wall.json"), recursive=True)
    out = []
    for h in hits:
        with open(h, "r", encoding="utf-8") as fh:
            out.append(json.load(fh))
    return out


def main() -> int:
    manifest = load("threshold_manifest.json")
    verdict = load("verdict.json")

    m1b = load("baseline/M1.baseline.json")
    m2b = load("baseline/M2.baseline.json")
    m3b = load("baseline/M3.baseline.json")
    m4b = load("baseline/M4.baseline.json")
    m1f = load("treatment_fixed/M1.fixed.json")
    m2f = load("treatment_fixed/M2.fixed.json")
    m3f = load("treatment_fixed/M3.fixed.json")
    m4f = load("treatment_fixed/M4.fixed.json")
    m1a = load("treatment_adaptive/M1.adaptive.json")
    m2a = load("treatment_adaptive/M2.adaptive.json")
    m3a = load("treatment_adaptive/M3.adaptive.json")
    m4a = load("treatment_adaptive/M4.adaptive.json")

    pm = verdict["per_metric"]

    # ---------------- M1 (independent recompute, fixed = judged arm) --------
    p50f = m1f["value"]
    p50b = m1b["value"]
    add_ok = bool(m1f["evidence"]["detail"]["additional_ok"])
    m1_ratio = manifest["metrics"]["A_main_kernel"]["m1_ratio"]
    m1_ratio_calc = dec(p50f) / dec(p50b)
    m1_recomputed = (m1_ratio_calc <= dec(m1_ratio)) and add_ok
    check(m1_recomputed == bool(pm["M1"]["pass"]),
          "M1 pass matches verdict.json", f"recomputed={m1_recomputed} verdict={pm['M1']['pass']}")
    check(approx(float(m1_ratio_calc), float(pm["M1"]["ratio"])),
          "M1 ratio matches verdict.json", f"recomputed={float(m1_ratio_calc)}")
    check(dec(p50f) <= dec(manifest["metrics"]["A_main_kernel"]["require_treat_p50_ms_le"]),
          "M1 absolute gate: p50_fixed <= require_treat_p50_ms_le",
          f"{p50f} <= {manifest['metrics']['A_main_kernel']['require_treat_p50_ms_le']}")

    # ---------------- M2 ---------------------------------------------------
    tf = m2f["value"]
    tb = m2b["value"]
    d = m2f["evidence"]["detail"]
    obs_tput = bool(d["throughput_observable"])
    obs_queue = bool(d["queue_observable"])
    m2_ratio = manifest["metrics"]["throughput_queue"]["m2_ratio"]
    qbound = manifest["metrics"]["throughput_queue"]["queue_bound"]
    qmax = d["queue_depth_max_window"]
    m2_ratio_calc = dec(tf) / dec(tb)
    m2_recomputed = obs_tput and obs_queue and (m2_ratio_calc >= dec(m2_ratio)) and (int(qmax) <= int(qbound))
    check(m2_recomputed == bool(pm["M2"]["pass"]),
          "M2 pass matches verdict.json", f"recomputed={m2_recomputed} verdict={pm['M2']['pass']}")
    check(approx(float(m2_ratio_calc), float(pm["M2"]["ratio"])),
          "M2 ratio matches verdict.json", f"recomputed={float(m2_ratio_calc)}")
    check(m2_recomputed is False, "M2 actually fails (decisive failure item)")

    # ---------------- M3 ---------------------------------------------------
    mem_f = m3f["value"]
    thr = manifest["metrics"]["memory_per_session"]["mem_threshold"]
    m3_recomputed = all(dec(mem_f[k]) <= dec(thr[k]) for k in thr)
    per_n = {k: dec(mem_f[k]) <= dec(thr[k]) for k in thr}
    check(m3_recomputed == bool(pm["M3"]["pass"]),
          "M3 pass matches verdict.json", f"recomputed={m3_recomputed} verdict={pm['M3']['pass']}")
    check(per_n == pm["M3"]["per_n_pass"], "M3 per-N pass map matches verdict.json", str(per_n))

    # ---------------- M4 ---------------------------------------------------
    aff_f = m4f["value"]["affected_ratio"]
    aff_b = m4b["value"]["affected_ratio"]
    fc = bool(m4f["value"]["fail_closed"])
    rb = bool(m4f["value"]["recovery_bounded"])
    m4_recomputed = (dec(aff_f) <= dec(aff_b)) and fc and rb
    check(m4_recomputed == bool(pm["M4"]["pass"]),
          "M4 pass matches verdict.json", f"recomputed={m4_recomputed} verdict={pm['M4']['pass']}")

    # ---------------- result ----------------------------------------------
    all_pass = m1_recomputed and m2_recomputed and m3_recomputed and m4_recomputed
    expected_result = "met" if all_pass else "not_met"
    check(verdict["result"] == expected_result,
          "result matches recomputation", f"recomputed={expected_result} verdict={verdict['result']}")

    # ---------------- adaptive reference (not merged into result) ---------
    ar = verdict["adaptive_reference"]
    a_m1 = (dec(m1a["value"]) / dec(m1b["value"]) <= dec(m1_ratio)) and bool(m1a["evidence"]["detail"]["additional_ok"])
    da = m2a["evidence"]["detail"]
    a_m2 = (bool(da["throughput_observable"]) and bool(da["queue_observable"])
            and (dec(m2a["value"]) / dec(m2b["value"]) >= dec(m2_ratio))
            and int(da["queue_depth_max_window"]) <= int(qbound))
    a_m3 = all(dec(m3a["value"][k]) <= dec(thr[k]) for k in thr)
    a_m4 = (dec(m4a["value"]["affected_ratio"]) <= dec(m4b["value"]["affected_ratio"])
            and bool(m4a["value"]["fail_closed"]) and bool(m4a["value"]["recovery_bounded"]))
    check(a_m1 == bool(ar["M1"]["pass"]), "adaptive M1 pass matches verdict.json")
    check(a_m2 == bool(ar["M2"]["pass"]), "adaptive M2 pass matches verdict.json")
    check(a_m3 == bool(ar["M3"]["pass"]), "adaptive M3 pass matches verdict.json")
    check(a_m4 == bool(ar["M4"]["pass"]), "adaptive M4 pass matches verdict.json")
    a_all = a_m1 and a_m2 and a_m3 and a_m4
    check((ar["adaptive_result_if_main_arm"] == ("met" if a_all else "not_met")),
          "adaptive-caliber result matches verdict.json")

    # ---------------- evidence sha256 (evidence_unchanged) ----------------
    recorded = verdict["evidence_sha256"]
    check(len(recorded) == 12, "exactly 12 judged input sha256 recorded", f"n={len(recorded)}")
    for rel, want in recorded.items():
        got = sha256_of(rel)
        check(got == want, f"sha256 {rel}", f"got={got[:16]} want={want[:16]}")
    check(bool(verdict["evidence_unchanged"]) is True, "evidence_unchanged flagged true")

    # ---------------- run1 registration: present but NOT judged -----------
    run1 = verdict["run1_registration"]["files"]
    check(len(run1) == 8, "8 run1 files registered", f"n={len(run1)}")
    for rel in run1:
        p = os.path.join(BASE, rel.replace("run_0/", "", 1).replace("\\", "/"))
        check(os.path.exists(p), f"run1 archived exists {rel}")
        check(rel not in recorded, f"run1 NOT a judged input (absent from evidence_sha256) {rel}")

    # ---------------- timing gate (real evidence time fields) -------------
    base_cases = ["baseline/M1_baseline", "baseline/M2_baseline_v2probe",
                  "baseline/M3_baseline", "baseline/M4_baseline"]
    fixed_cases = [f"treatment_fixed/M{i}_fixed_run2" for i in (1, 2, 3, 4)]
    adap_cases = [f"treatment_adaptive/M{i}_adaptive_run2" for i in (1, 2, 3, 4)]

    base_fin = [iso_to_ms(t["finished_at"]) for c in base_cases for t in case_time_walls(c) if t.get("finished_at")]
    fixed_sta = [iso_to_ms(t["started_at"]) for c in fixed_cases for t in case_time_walls(c) if t.get("started_at")]
    adap_sta = [iso_to_ms(t["started_at"]) for c in adap_cases for t in case_time_walls(c) if t.get("started_at")]

    check(len(base_fin) > 0, "baseline time_wall finished_at found", f"n={len(base_fin)}")
    check(len(fixed_sta) > 0, "fixed time_wall started_at found", f"n={len(fixed_sta)}")
    check(len(adap_sta) > 0, "adaptive time_wall started_at found", f"n={len(adap_sta)}")

    baseline_end = max(base_fin)
    fixed_start = min(fixed_sta)
    adaptive_start = min(adap_sta)
    manifest_mtime = int(os.path.getmtime(os.path.join(BASE, "threshold_manifest.json")) * 1000)

    primary_ok = (baseline_end < manifest_mtime) and (manifest_mtime < fixed_start)
    secondary_ok = (manifest_mtime < adaptive_start)

    tg = verdict["timing_gate"]
    check(baseline_end == int(tg["baseline_end"]), "timing_gate.baseline_end matches recompute",
          f"{baseline_end} vs {tg['baseline_end']}")
    check(manifest_mtime == int(tg["manifest_mtime"]), "timing_gate.manifest_mtime matches recompute",
          f"{manifest_mtime} vs {tg['manifest_mtime']}")
    check(fixed_start == int(tg["fixed_start"]), "timing_gate.fixed_start matches recompute",
          f"{fixed_start} vs {tg['fixed_start']}")
    check(adaptive_start == int(tg["adaptive_start"]), "timing_gate.adaptive_start matches recompute",
          f"{adaptive_start} vs {tg['adaptive_start']}")
    check(primary_ok == bool(tg["primary_ok"]), "primary_ok matches recompute",
          f"recomputed={primary_ok}")
    check(secondary_ok == bool(tg["secondary_ok"]), "secondary_ok matches recompute",
          f"recomputed={secondary_ok}")
    check(primary_ok is True, "primary timing gate satisfied (baseline_end < manifest < fixed_start)")
    check(secondary_ok is True, "secondary timing gate satisfied (manifest < adaptive_start)")
    check(tg["secondary_manifest"] is None, "secondary_manifest is null (no AEP manifest)")
    check(tg["secondary_manifest_timing_ok"] is None, "secondary AEP timing gate is null (n/a)")

    # ---------------- structural / honesty flags -------------------------
    check(verdict["red_green_side_by_side"] is True, "red_green_side_by_side=true")
    check(verdict["result"] in ("met", "not_met", "undecidable"), "result is an allowed token")
    check(verdict["secondary_aep"]["status"] == "MISSING", "secondary_aep=MISSING (independent gate)")
    check(verdict["semantic"]["status"] == "BLOCKED", "semantic=BLOCKED (independent gate)")
    check(verdict["manifest_backlink"]["primary"] == "run_0/threshold_manifest.json",
          "manifest_backlink.primary points to current manifest")

    # ---------------- summary --------------------------------------------
    total = len(CHECKS)
    passed = sum(1 for ok, _ in CHECKS if ok)
    failed = total - passed
    print("-" * 64)
    print(f"SUMMARY: PASS={passed} FAIL={failed} TOTAL={total}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
