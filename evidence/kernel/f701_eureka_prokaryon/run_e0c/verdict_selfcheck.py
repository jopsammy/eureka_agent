#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""E0c-VERDICT self-check (v2: post-manifest treatment arms).

Independently recomputes M1-M4 from raw run artifacts with Decimal, checks
verdict.json field-by-field, input sha256, the timing gate
(baseline.end < manifest.mtime < post_fixed.start, manifest < post_adaptive.start),
the superseded/pre-manifest registration, the model evidence hit counts, and the
two old verdict sha256 values.

Exit code 0 = verdict internally consistent, 1 = inconsistency.
Gate *predicate values* are printed as [GATE] observations: a gate FAIL is a
finding to report, not a self-check inconsistency.

Read-only.
"""
import hashlib
import json
import os
import re
import sys
from decimal import Decimal as D, getcontext

getcontext().prec = 28

HERE = os.path.dirname(os.path.abspath(__file__))
RUN_E0C = HERE
FP_ROOT = os.path.dirname(HERE)  # f701_eureka_prokaryon
RUN_E0B = os.path.join(FP_ROOT, "run_e0b")
RUN_0 = os.path.join(FP_ROOT, "run_0")

PASS = []
FAIL = []


def ck(name, ok, detail=""):
    (PASS if ok else FAIL).append((name, detail))
    print(("[PASS] " if ok else "[FAIL] ") + name + ((" | " + str(detail)) if detail else ""))


def jload(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def dec(x):
    return D(str(x))


def rjoin(*p):
    return os.path.join(RUN_E0C, *p)


# ---------------------------------------------------------------- raw inputs
manifest = jload(rjoin("threshold_manifest.json"))
flat = jload(rjoin("threshold_manifest.flat.json"))
baseref = jload(rjoin("baseline_reference.json"))

base_m2 = [jload(rjoin("real_base_r1", "M2LOOP.baseline.json")),
           jload(rjoin("real_base_r2", "M2LOOP.baseline.json"))]
fixed_m2 = [jload(rjoin("post_real_fixed_r1", "M2LOOP.fixed.json")),
            jload(rjoin("post_real_fixed_r2", "M2LOOP.fixed.json"))]
adaptive_m2 = jload(rjoin("post_real_adaptive_r1", "M2LOOP.adaptive.json"))
fake_fixed_m2 = jload(rjoin("post_fake_fixed_r1", "M2LOOP.fixed.json"))
m4_base = jload(rjoin("m4_base", "M4.baseline.json"))
m4_fixed = jload(rjoin("post_m4_fixed", "M4.fixed.json"))

m1_base = jload(os.path.join(RUN_E0B, "m1m3", "base", "M1.baseline.json"))
m3_base = jload(os.path.join(RUN_E0B, "m1m3", "base", "M3.baseline.json"))
m1_fixed = jload(os.path.join(RUN_E0B, "m1m3", "a0", "M1.fixed.json"))
m3_fixed = jload(os.path.join(RUN_E0B, "m1m3", "a0", "M3.fixed.json"))

sem = jload(rjoin("sem_compare_real.json"))
aep_fixed = jload(rjoin("aep_fixed", "AEP.fixed.json"))
aep_adaptive = jload(rjoin("aep_adaptive", "AEP.adaptive.json"))

verdict = jload(rjoin("verdict.json"))

# ------------------------------------------------------------ thresholds
m1_ratio = dec(manifest["metrics"]["A_main_kernel"]["m1_ratio"])
p50_base_declared = dec(manifest["metrics"]["A_main_kernel"]["baseline_p50_ms"])
m1_thr = dec(manifest["metrics"]["A_main_kernel"]["require_treat_p50_ms_le"])
m2_ratio = dec(manifest["metrics"]["throughput_queue"]["m2_ratio"])
queue_bound = dec(manifest["metrics"]["throughput_queue"]["queue_bound"])
mem_thr = {k: dec(v) for k, v in manifest["metrics"]["memory_per_session"]["mem_threshold"].items()}

# manifest v2 sanity: derived_from must NOT include the treatment/M4 run
ck("manifest v2 derived_from contains only baseline sources",
   "post_" not in manifest.get("derived_from", "")
   and "M4.fixed" not in manifest.get("derived_from", "")
   and "baseline" in manifest.get("derived_from", ""),
   manifest.get("derived_from"))
ck("manifest v2 mtime_gate.note declares post-manifest rerun",
   any(tok in manifest.get("mtime_gate", {}).get("note", "")
       for tok in ("post-manifest", "manifest 之后", "重跑")),
   manifest.get("mtime_gate", {}).get("note"))
ck("flat mirror is value-identical to manifest v2 (may be stale by mtime)",
   dec(flat["m1_ratio"]) == m1_ratio and dec(flat["m2_ratio"]) == m2_ratio
   and dec(flat["queue_bound"]) == queue_bound
   and {k: dec(v) for k, v in flat["mem_threshold"].items()} == mem_thr,
   flat.get("manifest_id"))

# ------------------------------------------------------------ M1
p50_fixed = dec(m1_fixed["value"])
p50_base = dec(m1_base["value"])
m1_computed_ratio = p50_fixed / p50_base
m1_pass = m1_computed_ratio <= m1_ratio
ck("M1 p50_base agrees across E0b M1 / manifest / baseline_reference",
   p50_base == p50_base_declared == dec(baseref["p50_ms"]), p50_base)
ck("M1 threshold == p50_base * m1_ratio", m1_thr == p50_base_declared * m1_ratio, m1_thr)
ck("M1 pass (p50_fixed/p50_base <= m1_ratio)",
   m1_pass, "%s/%s=%s <= %s" % (p50_fixed, p50_base, m1_computed_ratio, m1_ratio))

# ------------------------------------------------------------ M2 (post-manifest)
cps_base_reps = [dec(x["value"]["completed_sessions_per_s"]) for x in base_m2]
cps_fixed_reps = [dec(x["value"]["completed_sessions_per_s"]) for x in fixed_m2]
cps_base = sum(cps_base_reps) / len(cps_base_reps)
cps_fixed = sum(cps_fixed_reps) / len(cps_fixed_reps)
m2_ratio_measured = cps_fixed / cps_base
qmax_fixed = max(int(x["value"]["queue_depth_max"]) for x in fixed_m2)
m2_pass = (m2_ratio_measured >= m2_ratio) and (cps_fixed >= dec("0.6")) and (dec(qmax_fixed) <= queue_bound)

ck("M2 baseline cps reps agree with E0c real baseline files",
   [dec(x) for x in manifest["metrics"]["throughput_queue"]["baseline_cps"]] == cps_base_reps,
   cps_base_reps)
ck("M2 baseline cps mean agrees with baseline_reference",
   cps_base == dec(baseref["completed_sessions_per_s"])
   == dec(manifest["metrics"]["throughput_queue"]["baseline_cps_mean"]), cps_base)
ck("M2 judged treatment files are the post-manifest arms",
   all("post_real_fixed_r" in x["source_files"][0].replace("\\", "/") for x in fixed_m2),
   [x["source_files"][0] for x in fixed_m2])
ck("M2 pass (ratio>=m2_ratio AND cps_fixed>=0.6 AND queue<=bound)",
   m2_pass, "ratio=%s (>=%s), cps=%s (>=0.6), qmax=%s (<=%s)"
   % (m2_ratio_measured, m2_ratio, cps_fixed, qmax_fixed, queue_bound))

# ------------------------------------------------------------ M3
m3_pass = True
for n in ("1", "10", "100"):
    v = dec(m3_fixed["value"][n])
    ok = v <= mem_thr[n]
    m3_pass = m3_pass and ok
    ck("M3 N=%s fixed(%s) <= threshold(%s)" % (n, v, mem_thr[n]), ok)
m3_base_vals = {k: dec(v) for k, v in m3_base["value"].items()}
ck("M3 baseline values agree with manifest baseline_mem / baseline_reference",
   m3_base_vals == {k: dec(v) for k, v in manifest["metrics"]["memory_per_session"]["baseline_mem"].items()}
   and m3_base_vals == {k: dec(v) for k, v in baseref["mem_mb_per_session"].items()}, m3_base_vals)

# ------------------------------------------------------------ M4 (post-manifest)
aff_fixed = dec(m4_fixed["value"]["affected_ratio"])
aff_base = dec(m4_base["value"]["affected_ratio"])
fc_fixed = bool(m4_fixed["value"]["fail_closed"])
rb_fixed = bool(m4_fixed["value"]["recovery_bounded"])
m4_pass = (aff_fixed <= aff_base) and fc_fixed and rb_fixed
ck("M4 judged treatment file is the post-manifest arm",
   "post_m4_fixed" in m4_fixed["source_files"][0], m4_fixed["source_files"][0])
ck("M4 baseline agrees with baseline_reference / manifest",
   aff_base == dec(baseref["affected_ratio"])
   == dec(manifest["metrics"]["crash_recovery"]["baseline"]["affected_ratio"])
   and bool(m4_base["value"]["fail_closed"]) is True
   and bool(m4_base["value"]["recovery_bounded"]) is True, aff_base)
ck("M4 pass (affected_fixed<=affected_base AND fail_closed AND recovery_bounded)",
   m4_pass, "%s<=%s, fc=%s, rb=%s" % (aff_fixed, aff_base, fc_fixed, rb_fixed))

all_pass = m1_pass and m2_pass and m3_pass and m4_pass
computed_result = "met" if all_pass else "not_met"

# ------------------------------------------------------------ verdict fields
ck("verdict.round == 'E0c'", verdict.get("round") == "E0c", verdict.get("round"))
ck("verdict.inputs_judged == [M1,M2,M3,M4]",
   verdict.get("inputs_judged") == ["M1", "M2", "M3", "M4"], verdict.get("inputs_judged"))
ck("verdict.result matches independent M1-M4 recomputation",
   verdict.get("result") == computed_result, "%s vs %s" % (verdict.get("result"), computed_result))

for key, val in (("M1", m1_pass), ("M2", m2_pass), ("M3", m3_pass), ("M4", m4_pass)):
    pm = verdict.get("per_metric", {}).get(key, {})
    ck("verdict.per_metric.%s.pass == %s" % (key, val), pm.get("pass") is val, pm.get("pass"))

ck("verdict M1 raw p50 matches recomputation",
   dec(verdict["per_metric"]["M1"]["raw"]["p50_fixed_ms"]) == p50_fixed
   and dec(verdict["per_metric"]["M1"]["raw"]["p50_base_ms"]) == p50_base)
ck("verdict M2 raw cps match recomputation",
   dec(verdict["per_metric"]["M2"]["raw"]["cps_fixed"]) == cps_fixed
   and dec(verdict["per_metric"]["M2"]["raw"]["cps_base"]) == cps_base
   and int(verdict["per_metric"]["M2"]["raw"]["queue_depth_max_fixed"]) == qmax_fixed)
ck("verdict M3 raw matches recomputation",
   {k: dec(v) for k, v in verdict["per_metric"]["M3"]["raw"]["mem_fixed_mb_per_session"].items()}
   == {k: dec(v) for k, v in m3_fixed["value"].items()})
ck("verdict M4 raw matches recomputation",
   dec(verdict["per_metric"]["M4"]["raw"]["affected_ratio_fixed"]) == aff_fixed
   and dec(verdict["per_metric"]["M4"]["raw"]["affected_ratio_base"]) == aff_base)

# ------------------------------------------------------------ superseded inputs
sup = verdict.get("superseded_inputs", [])
sup_paths = [s["path"] if isinstance(s, dict) else s for s in sup]
for expect in ["run_e0c/real_fixed_r1/M2LOOP.fixed.json",
               "run_e0c/real_fixed_r2/M2LOOP.fixed.json",
               "run_e0c/m4_fixed/M4.fixed.json"]:
    ck("superseded_inputs registers " + expect, expect in sup_paths, len(sup_paths))
ck("no superseded pre-manifest run appears in judged inputs",
   not any(p in verdict.get("inputs", []) for p in sup_paths),
   [p for p in sup_paths if p in verdict.get("inputs", [])])
ck("every superseded entry carries reason superseded_by_post_manifest",
   all(isinstance(s, dict) and s.get("reason") == "superseded_by_post_manifest" for s in sup))

# ------------------------------------------------------------ gates NOT merged
ck("SEM gate registered separately with a valid status",
   verdict.get("semantic_gate", {}).get("status") in ("pass", "partial", "blocked"),
   verdict.get("semantic_gate", {}).get("status"))
ck("AEP gate registered separately with a valid status",
   verdict.get("aep_gate", {}).get("status") in ("pass", "partial", "blocked", "undecidable"),
   verdict.get("aep_gate", {}).get("status"))
ck("verdict.result is a pure function of M1-M4 (SEM/AEP not merged)",
   verdict.get("result") == computed_result
   and "semantic_gate" not in json.dumps(verdict.get("per_metric", {}))
   and "aep_gate" not in json.dumps(verdict.get("per_metric", {}))
   and not any(k in verdict.get("per_metric", {}) for k in ("SEM", "AEP", "semantic", "aep")),
   computed_result)
ck("verdict.semantic_gate.fields == sem_compare_real.json fields",
   {k: bool(v) for k, v in verdict["semantic_gate"].get("fields", {}).items()}
   == {k: bool(v) for k, v in sem["fields"].items()})
m = re.search(r"undecidable_keys=\[(.*?)\]", aep_fixed["reason"])
aep_expected = sorted(x.strip().strip("'\"") for x in m.group(1).split(",")) if m else []
ck("verdict.aep_gate.undecidable_keys == AEP.fixed undecidable keys",
   sorted(verdict["aep_gate"].get("undecidable_keys", [])) == aep_expected,
   verdict["aep_gate"].get("undecidable_keys"))
ck("AEP source statuses are UNDECIDABLE (both arms)",
   aep_fixed["status"] == "UNDECIDABLE" and aep_adaptive["status"] == "UNDECIDABLE"
   and verdict["aep_gate"].get("status") == "undecidable")

# ------------------------------------------------------------ model policy + evidence counts
mp = verdict.get("model_policy", {})
ck("model_policy.model_id == 'deepseek-flash'", mp.get("model_id") == "deepseek-flash", mp.get("model_id"))
ck("model_policy.provider == 'deepseek'", mp.get("provider") == "deepseek", mp.get("provider"))


def count_assistant_models(run_dir):
    x = jload(rjoin(run_dir, "events_dump.json"))
    n_assist = 0
    models = {}
    for c in x.get("cases", []):
        for e in c.get("events", []):
            if e.get("type") == "message.assistant":
                n_assist += 1
                mm = re.search(r'"model"\s*:\s*"([^"]+)"', e.get("data_head") or "")
                if mm:
                    models[mm.group(1)] = models.get(mm.group(1), 0) + 1
    return n_assist, models


n_a0, models_a0 = count_assistant_models("real_fixed_r1")
n_post, models_post = count_assistant_models("post_real_fixed_r1")
ck("A0 (real_fixed_r1) message.assistant rows present", n_a0 > 0, n_a0)
ck("A0 (real_fixed_r1) every assistant row carries model=deepseek-flash",
   models_a0 == {"deepseek-flash": n_a0}, models_a0)
ck("post_real_fixed_r1 every assistant row carries model=deepseek-flash",
   models_post == {"deepseek-flash": n_post}, models_post)
ck("verdict model_policy records the measured A0 hit counts",
   int(mp.get("a0_events", {}).get("assistant_rows", -1)) == n_a0
   and int(mp.get("a0_events", {}).get("rows_with_model_deepseek_flash", -1)) == n_a0,
   mp.get("a0_events"))

# baseline opencode log evidence
log_path = rjoin("real_base_r1", "baseline_root", "data", "opencode", "log", "opencode.log")
log_txt = open(log_path, encoding="utf-8", errors="replace").read()
stream_hits = len(re.findall(r"providerID=deepseek\s+modelID=deepseek-flash", log_txt))
runtime_hits = len(re.findall(r"llm\.provider=deepseek\s+llm\.model=deepseek-flash", log_txt))
ck("baseline opencode.log has providerID=deepseek modelID=deepseek-flash lines",
   stream_hits > 0 and runtime_hits > 0, "stream=%d runtime=%d" % (stream_hits, runtime_hits))
ck("verdict model_policy records baseline log hit counts",
   int(mp.get("baseline_log", {}).get("stream_hits", -1)) == stream_hits
   and int(mp.get("baseline_log", {}).get("runtime_hits", -1)) == runtime_hits,
   mp.get("baseline_log"))

# ------------------------------------------------------------ timing gate
def cm_ms(run):
    x = jload(rjoin(run, "case_meta.json"))
    return int(x["started_ms"]), int(x["finished_ms"])


b1s, b1f = cm_ms("real_base_r1")
b2s, b2f = cm_ms("real_base_r2")
f1s, f1f = cm_ms("post_real_fixed_r1")
f2s, f2f = cm_ms("post_real_fixed_r2")
a1s, a1f = cm_ms("post_real_adaptive_r1")

baseline_end = max(b1f, b2f)
baseline_start = min(b1s, b2s)
post_fixed_start = min(f1s, f2s)
post_fixed_end = max(f1f, f2f)
post_adaptive_start = a1s
manifest_mtime_file = os.stat(rjoin("threshold_manifest.json")).st_mtime_ns // 1_000_000
manifest_mtime_declared = int(manifest["mtime_gate"]["manifest_mtime_ms"])

ck("manifest declared mtime_ms == actual file mtime (<=2ms)",
   abs(manifest_mtime_declared - manifest_mtime_file) <= 2,
   "%s vs %s" % (manifest_mtime_declared, manifest_mtime_file))

pred_a = baseline_end < manifest_mtime_file
pred_b = manifest_mtime_file < post_fixed_start
pred_c = manifest_mtime_file < post_adaptive_start
gate_ok = pred_a and pred_b
print("[GATE] baseline.end(%s) < manifest.mtime(%s) = %s" % (baseline_end, manifest_mtime_file, pred_a))
print("[GATE] manifest.mtime(%s) < post_fixed.start(%s) = %s (margin %s ms)"
      % (manifest_mtime_file, post_fixed_start, pred_b, post_fixed_start - manifest_mtime_file))
print("[GATE] manifest.mtime < post_adaptive.start(%s) = %s (margin %s ms)"
      % (post_adaptive_start, pred_c, post_adaptive_start - manifest_mtime_file))
print("[GATE] primary_ok = %s" % gate_ok)

tg = verdict.get("timing_gate", {})
ck("verdict.timing_gate.baseline_end_ms matches recomputation", int(tg.get("baseline_end_ms")) == baseline_end)
ck("verdict.timing_gate.post_fixed_start_ms matches recomputation", int(tg.get("post_fixed_start_ms")) == post_fixed_start)
ck("verdict.timing_gate.post_adaptive_start_ms matches recomputation", int(tg.get("post_adaptive_start_ms")) == post_adaptive_start)
ck("verdict.timing_gate predicate flags match recomputation",
   bool(tg.get("baseline_end_lt_manifest")) is bool(pred_a)
   and bool(tg.get("manifest_lt_post_fixed_start")) is bool(pred_b)
   and bool(tg.get("manifest_lt_post_adaptive_start")) is bool(pred_c))
ck("verdict.timing_gate.primary_ok matches recomputed gate", bool(tg.get("primary_ok")) is bool(gate_ok),
   "%s vs %s" % (tg.get("primary_ok"), gate_ok))
ck("verdict top-level primary_ok present and equals recomputed gate",
   "primary_ok" in verdict and bool(verdict.get("primary_ok")) is bool(gate_ok), verdict.get("primary_ok"))
cert = verdict.get("certification", {})
ck("certification block coherent with gate (gate_ok=%s)" % gate_ok,
   bool(cert.get("timing_gate_ok")) is bool(gate_ok)
   and bool(cert.get("primary_ok")) is bool(gate_ok)
   and bool(cert.get("certifiable_as_preregistered")) is bool(gate_ok)
   and (gate_ok or bool(tg.get("violation"))))

# time_wall cross-check (second granularity) must not contradict the ms ordering
def tw(run):
    import glob
    p = glob.glob(rjoin(run, "case", "*", "time_wall.json"))
    return jload(p[0]) if p else None


tw_b2, tw_f1, tw_a1 = tw("real_base_r2"), tw("post_real_fixed_r1"), tw("post_real_adaptive_r1")
ck("time_wall files present for baseline/fixed/adaptive", all(x is not None for x in (tw_b2, tw_f1, tw_a1)))
if all(x is not None for x in (tw_b2, tw_f1, tw_a1)):
    ck("time_wall: baseline finishes no later than post_fixed starts (s granularity)",
       tw_b2["finished_at"] <= tw_f1["started_at"], "%s <= %s" % (tw_b2["finished_at"], tw_f1["started_at"]))
    ck("time_wall: post_adaptive starts at/after post_fixed start (s granularity)",
       tw_a1["started_at"] >= tw_f1["started_at"], "%s >= %s" % (tw_a1["started_at"], tw_f1["started_at"]))
    ck("verdict timing_gate records the ms-vs-second resolution limitation honestly",
       "second" in json.dumps(tg, ensure_ascii=False).lower()
       or "秒" in json.dumps(tg, ensure_ascii=False))

# ------------------------------------------------------------ evidence sha256
recorded_sha = verdict.get("evidence_sha256", {})
sha_ok = True
for rel, expected in recorded_sha.items():
    live = sha256(os.path.join(FP_ROOT, rel.replace("/", os.sep)))
    ok = live == expected
    sha_ok = sha_ok and ok
    ck("sha256 unchanged: " + rel, ok, live[:16])
ck("verdict.evidence_unchanged == True and all input shas match",
   verdict.get("evidence_unchanged") is True and sha_ok)

required = [
    "run_e0c/threshold_manifest.json",
    "run_e0c/baseline_reference.json",
    "run_e0c/real_base_r1/M2LOOP.baseline.json",
    "run_e0c/real_base_r2/M2LOOP.baseline.json",
    "run_e0c/post_real_fixed_r1/M2LOOP.fixed.json",
    "run_e0c/post_real_fixed_r2/M2LOOP.fixed.json",
    "run_e0c/post_real_adaptive_r1/M2LOOP.adaptive.json",
    "run_e0c/m4_base/M4.baseline.json",
    "run_e0c/post_m4_fixed/M4.fixed.json",
    "run_e0b/m1m3/base/M1.baseline.json",
    "run_e0b/m1m3/base/M3.baseline.json",
    "run_e0b/m1m3/a0/M1.fixed.json",
    "run_e0b/m1m3/a0/M3.fixed.json",
    "run_e0c/sem_compare_real.json",
    "run_e0c/aep_fixed/AEP.fixed.json",
    "run_e0c/aep_adaptive/AEP.adaptive.json",
]
missing = [r for r in required if r not in recorded_sha]
ck("all required post-manifest judged inputs are hashed in evidence_sha256", not missing, missing)

# superseded evidence hashes (registered, prove untouched)
sup_sha = verdict.get("superseded_evidence_sha256", {})
ck("superseded evidence hashes registered and matching",
   bool(sup_sha) and all(sha256(os.path.join(FP_ROOT, rel.replace("/", os.sep))) == v for rel, v in sup_sha.items()),
   len(sup_sha))

# ------------------------------------------------------------ old verdicts
old = verdict.get("old_verdicts_untouched", {})
for key, rel in (("run_0", "run_0/verdict.json"), ("run_e0b", "run_e0b/verdict.json")):
    live = sha256(os.path.join(FP_ROOT, rel.replace("/", os.sep)))
    ck("%s sha256 recorded == live" % rel, old.get(key, {}).get("sha256") == live, live[:16])
    ck("%s untouched flag true" % rel, old.get(key, {}).get("untouched") is True)
ck("run_0/verdict.json sha256 == pre-existing value",
   sha256(os.path.join(RUN_0, "verdict.json")) == "d75b7917cb1a93a8e87ccfda35423db5e43b1d74e1ff97d6063ad22c7313d41c")
ck("run_e0b/verdict.json sha256 == pre-existing value",
   sha256(os.path.join(RUN_E0B, "verdict.json")) == "192935638dc5bf58bfb0d1f842a5d484155eac38852a6c6a2a775981856fd642")

# ------------------------------------------------------------ misc
ns = verdict.get("n_scale", {})
ck("n_scale records N=20 measured", int(ns.get("N_measured")) == 20, ns.get("N_measured"))
ck("n_scale records N=50/N=100 not run with reasons",
   bool(ns.get("N_50_reason")) and bool(ns.get("N_100_reason")))
ck("verdict.md exists", os.path.exists(rjoin("verdict.md")))
ck("manifest_backlink points at run_e0c manifest",
   "threshold_manifest.json" in json.dumps(verdict.get("manifest_backlink", {})))
ck("owner_independence declared", verdict.get("owner_independence", {}).get("owner_not_in") is True)

print("")
print("SUMMARY: PASS=%d FAIL=%d" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED CHECKS:")
    for name, detail in FAIL:
        print("  - %s | %s" % (name, detail))
    sys.exit(1)
print("RESULT: ALL CHECKS PASS")
sys.exit(0)
