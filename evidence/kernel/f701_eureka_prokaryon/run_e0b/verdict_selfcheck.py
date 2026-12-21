#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""E0b independent verdict self-check (final arm re-run).

Independently recomputes M1/M2/M3/M4 with Decimal, compares every recorded
field in verdict.json, re-hashes the 12 judged input files, recomputes the
timing gate from the real time_wall.json fields
(baseline.end < manifest.mtime < final_fixed.start; adaptive => null), and
verifies the old E0 verdict sha256 is unchanged.

Exit code: 0 when all checks PASS, 1 otherwise.
"""

import json
import os
import sys
import hashlib
import datetime
from decimal import Decimal, getcontext

getcontext().prec = 40

BASE = os.path.dirname(os.path.abspath(__file__))
CHECKS = []
WARNINGS = []


def add(name, ok, detail=""):
    CHECKS.append((name, bool(ok), detail))


def load(rel):
    with open(os.path.join(BASE, rel), "r", encoding="utf-8") as f:
        return json.load(f)


def D(x):
    return Decimal(str(x))


def approx(a, b, tol=Decimal("1e-9")):
    a, b = D(a), D(b)
    return abs(a - b) <= tol * max(Decimal(1), abs(b))


def sha256(rel):
    with open(os.path.join(BASE, rel), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def epoch_ms(iso):
    return int(datetime.datetime.fromisoformat(iso).timestamp() * 1000)


# ---------------------------------------------------------------------------
# Load
# ---------------------------------------------------------------------------
v = load("verdict.json")
man = load("threshold_manifest.json")

# ---------------------------------------------------------------------------
# M1
# ---------------------------------------------------------------------------
m1_fixed = D(load(os.path.join("m1m3", "a0", "M1.fixed.json"))["value"])
m1_base = D(load(os.path.join("m1m3", "base", "M1.baseline.json"))["value"])
m1_ratio = m1_fixed / m1_base
m1_thr = D(man["metrics"]["A_main_kernel"]["m1_ratio"])
m1_ge = D(man["metrics"]["A_main_kernel"]["require_treat_p50_ms_le"])
m1_pass = (m1_ratio <= m1_thr) and (m1_fixed <= m1_ge)

pm1 = v["per_metric"]["M1"]
add("M1.raw.p50_fixed", approx(pm1["raw"]["p50_fixed_ms"], m1_fixed))
add("M1.raw.p50_base", approx(pm1["raw"]["p50_base_ms"], m1_base))
add("M1.raw.ratio", approx(pm1["raw"]["ratio"], m1_ratio))
add("M1.threshold.m1_ratio", approx(pm1["threshold"]["m1_ratio"], m1_thr))
add("M1.threshold.require_treat_p50_ms_le", approx(pm1["threshold"]["require_treat_p50_ms_le"], m1_ge))
add("M1.pass", pm1["pass"] is m1_pass, "recomputed=%s verdict=%s ratio=%s" % (m1_pass, pm1["pass"], m1_ratio))

# ---------------------------------------------------------------------------
# M2 (E0b: completed_sessions_per_s, N=20) -- final real primary
# ---------------------------------------------------------------------------
cps_base = D(man["metrics"]["throughput_queue"]["baseline_completed_sessions_per_s"])
r1 = load(os.path.join("treatment", "final_real_n20_r1", "M2LOOP.fixed.json"))["value"]
r2 = load(os.path.join("treatment", "final_real_n20_r2", "M2LOOP.fixed.json"))["value"]
cps_fixed = (D(r1["completed_sessions_per_s"]) + D(r2["completed_sessions_per_s"])) / D(2)
m2_ratio = cps_fixed / cps_base
m2_thr = D(man["metrics"]["throughput_queue"]["m2_ratio"])
q_bound = D(man["metrics"]["throughput_queue"]["queue_bound"])
q_fixed = max(D(r1["queue_depth_max"]), D(r2["queue_depth_max"]))
m2_pass = (m2_ratio >= m2_thr) and (q_fixed <= q_bound)

pm2 = v["per_metric"]["M2"]
add("M2.raw.cps_fixed", approx(pm2["raw"]["cps_fixed"], cps_fixed))
add("M2.raw.cps_base", approx(pm2["raw"]["cps_base"], cps_base))
add("M2.raw.ratio", approx(pm2["raw"]["ratio"], m2_ratio))
add("M2.raw.queue_depth_max_fixed", approx(pm2["raw"]["queue_depth_max_fixed"], q_fixed))
add("M2.threshold.m2_ratio", approx(pm2["threshold"]["m2_ratio"], m2_thr))
add("M2.threshold.queue_bound", approx(pm2["threshold"]["queue_bound"], q_bound))
add("M2.queue_bounded", pm2["raw"]["queue_bounded"] is bool(q_fixed <= q_bound))
add("M2.pass", pm2["pass"] is m2_pass, "recomputed=%s verdict=%s ratio=%s q=%s" % (m2_pass, pm2["pass"], m2_ratio, q_fixed))

# ---------------------------------------------------------------------------
# M3
# ---------------------------------------------------------------------------
m3_fixed = load(os.path.join("m1m3", "a0", "M3.fixed.json"))["value"]
m3_thr = man["metrics"]["memory_per_session"]["mem_threshold"]
m3_pass = all(D(m3_fixed[n]) <= D(m3_thr[n]) for n in ["1", "10", "100"])
pm3 = v["per_metric"]["M3"]
add("M3.raw.mem_fixed", all(approx(pm3["raw"]["mem_fixed_mb_per_session"][n], m3_fixed[n]) for n in ["1", "10", "100"]))
add("M3.threshold.mem_threshold", all(approx(pm3["threshold"]["mem_threshold_mb"][n], m3_thr[n]) for n in ["1", "10", "100"]))
add("M3.per_n_pass", all(pm3["per_n_pass"][n] is (D(m3_fixed[n]) <= D(m3_thr[n])) for n in ["1", "10", "100"]))
add("M3.pass", pm3["pass"] is m3_pass, "recomputed=%s verdict=%s" % (m3_pass, pm3["pass"]))

# ---------------------------------------------------------------------------
# M4 (inherited E0, fixture_limited)
# ---------------------------------------------------------------------------
m4b = man["metrics"]["crash_recovery"]["baseline"]
m4_pass = (D(1.0) <= D(m4b["affected_ratio"])) and bool(m4b["fail_closed"]) and bool(m4b["recovery_bounded"])
pm4 = v["per_metric"]["M4"]
add("M4.affected_le_base", D(pm4["raw"]["affected_ratio_fixed"]) <= D(m4b["affected_ratio"]))
add("M4.fail_closed", pm4["raw"]["fail_closed_fixed"] is bool(m4b["fail_closed"]))
add("M4.recovery_bounded", pm4["raw"]["recovery_bounded_fixed"] is bool(m4b["recovery_bounded"]))
add("M4.measured_in_e0b_false", pm4["raw"]["measured_in_e0b"] is False)
add("M4.pass", pm4["pass"] is m4_pass, "recomputed=%s verdict=%s" % (m4_pass, pm4["pass"]))

# ---------------------------------------------------------------------------
# Result
# ---------------------------------------------------------------------------
all_pass = m1_pass and m2_pass and m3_pass and m4_pass
recomputed_result = "met" if all_pass else "not_met"
add("result.matches_formula", v["result"] == recomputed_result,
    "recomputed=%s verdict=%s" % (recomputed_result, v["result"]))
add("inputs_judged", v["inputs_judged"] == ["M1", "M2", "M3", "M4"], str(v["inputs_judged"]))
add("scope", v["scope"] == ["M1", "M2", "M3", "M4"], str(v["scope"]))
add("round", v["round"] == "E0b")
add("owner_not_in", v["owner_independence"]["owner_not_in"] is True)
add("superseded_excluded", v.get("superseded_excluded") == ["run_e0b/_superseded/**"], str(v.get("superseded_excluded")))

# ---------------------------------------------------------------------------
# 12 input sha256
# ---------------------------------------------------------------------------
expected_hashes = v["evidence_sha256"]
add("evidence.count_12", len(expected_hashes) == 12, "count=%d" % len(expected_hashes))
for rel, expected in expected_hashes.items():
    actual = sha256(rel[len("run_e0b/"):] if rel.startswith("run_e0b/") else rel)
    add("sha256:" + rel, actual == expected, "actual=%s expected=%s" % (actual[:16], expected[:16]))

# ---------------------------------------------------------------------------
# Timing gate
# ---------------------------------------------------------------------------
base_cases = [
    os.path.join("baseline", "real_r1", "case", "M2LOOP_baseline_real_r1", "time_wall.json"),
    os.path.join("baseline", "real_r2", "case", "M2LOOP_baseline_real_r2", "time_wall.json"),
    os.path.join("baseline", "fake_n20_r1", "case", "M2LOOP_base_n20_r1", "time_wall.json"),
    os.path.join("baseline", "fake_n20_r2", "case", "M2LOOP_base_n20_r2", "time_wall.json"),
    os.path.join("baseline", "fake_n50_r1", "case", "M2LOOP_base_n50_r1", "time_wall.json"),
    os.path.join("m1m3", "base", "M1", "base_m1", "time_wall.json"),
    os.path.join("m1m3", "base", "M3", "base_m3", "time_wall.json"),
]
final_fixed_cases = [
    os.path.join("treatment", "final_fake_n20_r1", "case", "final_fake_n20_r1", "time_wall.json"),
    os.path.join("treatment", "final_fake_n20_r2", "case", "final_fake_n20_r2", "time_wall.json"),
    os.path.join("treatment", "final_fake_n100_r1", "case", "final_fake_n100_r1", "time_wall.json"),
    os.path.join("treatment", "final_real_n20_r1", "case", "final_real_n20_r1", "time_wall.json"),
    os.path.join("treatment", "final_real_n20_r2", "case", "final_real_n20_r2", "time_wall.json"),
]
baseline_start = min(epoch_ms(load(p)["started_at"]) for p in base_cases)
baseline_end = max(epoch_ms(load(p)["finished_at"]) for p in base_cases)
final_fixed_start = min(epoch_ms(load(p)["started_at"]) for p in final_fixed_cases)
final_fixed_end = max(epoch_ms(load(p)["finished_at"]) for p in final_fixed_cases)
manifest_mtime = int(os.path.getmtime(os.path.join(BASE, "threshold_manifest.json")) * 1000)
embedded_mtime = int(man["mtime_gate"]["manifest_mtime_ms"])

tg = v["timing_gate"]
add("timing.manifest_mtime_matches_embedded", abs(manifest_mtime - embedded_mtime) <= 2,
    "file=%d embedded=%d" % (manifest_mtime, embedded_mtime))
add("timing.baseline_start_matches", tg["baseline_start_ms"] == baseline_start,
    "recomputed=%d verdict=%d" % (baseline_start, tg["baseline_start_ms"]))
add("timing.baseline_end_matches", tg["baseline_end_ms"] == baseline_end,
    "recomputed=%d verdict=%d" % (baseline_end, tg["baseline_end_ms"]))
add("timing.manifest_mtime_matches", tg["manifest_mtime_ms"] == manifest_mtime,
    "recomputed=%d verdict=%d" % (manifest_mtime, tg["manifest_mtime_ms"]))
add("timing.final_fixed_start_matches", tg["final_fixed_start_ms"] == final_fixed_start,
    "recomputed=%d verdict=%d" % (final_fixed_start, tg["final_fixed_start_ms"]))
add("timing.final_fixed_end_matches", tg["final_fixed_end_ms"] == final_fixed_end,
    "recomputed=%d verdict=%d" % (final_fixed_end, tg["final_fixed_end_ms"]))
primary = baseline_end < manifest_mtime < final_fixed_start
add("timing.primary_ok_consistent", tg["primary_ok"] is primary,
    "recomputed=%s verdict=%s" % (primary, tg["primary_ok"]))
add("timing.primary_ok_true", primary is True, "baseline_end=%d manifest=%d fixed_start=%d" % (baseline_end, manifest_mtime, final_fixed_start))
add("timing.ineq1_consistent", tg["baseline_end_lt_manifest"] is (baseline_end < manifest_mtime))
add("timing.ineq2_consistent", tg["manifest_lt_final_fixed_start"] is (manifest_mtime < final_fixed_start))
add("timing.adaptive_null", tg["final_adaptive_start_ms"] is None)
add("timing.secondary_null", tg["secondary_ok"] is None)

# ---------------------------------------------------------------------------
# Certification
# ---------------------------------------------------------------------------
cert = v["certification"]
add("cert.timing_gate_ok", cert["timing_gate_ok"] is primary)
add("cert.certifiable", cert["certifiable_as_preregistered"] is primary,
    "timing_gate_ok=%s certifiable=%s" % (cert["timing_gate_ok"], cert["certifiable_as_preregistered"]))

# ---------------------------------------------------------------------------
# Old E0 verdict untouched
# ---------------------------------------------------------------------------
OLD_E0_SHA = "d75b7917cb1a93a8e87ccfda35423db5e43b1d74e1ff97d6063ad22c7313d41c"
old_path = os.path.join(BASE, "..", "run_0", "verdict.json")
with open(old_path, "rb") as f:
    old_sha = hashlib.sha256(f.read()).hexdigest()
add("old_e0.sha256", old_sha == OLD_E0_SHA, "actual=%s" % old_sha)
add("old_e0.verdict_field", v["old_e0_verdict_sha256"] == old_sha)
add("old_e0.untouched_flag", v["old_e0_verdict_untouched"] is True)

# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------
passed = sum(1 for _, ok, _ in CHECKS if ok)
failed = len(CHECKS) - passed
for name, ok, detail in CHECKS:
    tag = "PASS" if ok else "FAIL"
    line = "[%s] %s" % (tag, name)
    if detail and (not ok or name.startswith(("M1.pass", "M2.pass", "M3.pass", "M4.pass", "result.", "cert."))):
        line += "  (%s)" % detail
    print(line)

print("")
print("TIMING_GATE: baseline_start=%d baseline_end=%d manifest=%d final_fixed_start=%d final_fixed_end=%d" % (
    baseline_start, baseline_end, manifest_mtime, final_fixed_start, final_fixed_end))
print("TIMING_GATE primary_ok=%s (baseline_end<manifest=%s, manifest<final_fixed_start=%s); adaptive=null secondary_ok=null" % (
    primary, baseline_end < manifest_mtime, manifest_mtime < final_fixed_start))
print("CERTIFICATION: certifiable_as_preregistered=%s" % cert["certifiable_as_preregistered"])
print("")
print("TOTAL: %d PASS / %d FAIL  (exit=%d)" % (passed, failed, 0 if failed == 0 else 1))
sys.exit(0 if failed == 0 else 1)
