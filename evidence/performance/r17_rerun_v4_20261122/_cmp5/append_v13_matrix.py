"""CMP5: append the V13 / SMOKE8H block to COMPARISON_MATRIX_V4.json.

Existing keys are preserved verbatim (dict order retained); only new v13_* keys are added.
Follows the same append pattern as _harness/cmp4_append_v8_matrix.py.
"""
import json
import os

BASE = r"D:\eureka_agent\test_reports\r17_rerun_v4_20261122"
MATRIX = os.path.join(BASE, "COMPARISON_MATRIX_V4.json")
RECOMP = os.path.join(BASE, "_cmp5", "cmp5_recompute_v4.json")

rec = json.load(open(RECOMP, encoding="utf-8"))
v12 = rec["R17_ROOT_N21V12"]
v13 = rec["R17_ROOT_N21V13"]
s8 = rec["R17_FLIP55_SMOKE8"]
res = rec["resource_verification"]

mat = json.load(open(MATRIX, encoding="utf-8"))

mat["v13_role"] = "independent comparison leaf CMP5 (read-only; no sampling; no stack start/stop; not self-review)"
mat["v13_appended_at"] = "2026-11-23"
mat["v13_run_dir"] = "runs/R17_ROOT_N21V13 (+ runs/R17_FLIP55_SMOKE8, runs/R17_ROOT_N21V12)"
mat["v13_recompute_artifact"] = "_cmp5/cmp5_recompute_v4.json (independent; runner recompute NOT reused)"
mat["v13_four_value"] = {
    "V13": "BLOCKED(resource_pressure)",
    "SMOKE8H": "UNDECIDABLE(insufficient_valid_samples)",
    "V12": "BLOCKED(resource_pressure:avail_below_floor) [supervisor]",
    "note": "BLOCKED/UNDECIDABLE are process states, not product red/green; not a PASS/FAIL adjudication",
}

mat["v13_recompute_vs_summary"] = {
    "R17_ROOT_N21V13": {
        "attempts": {"recomputed": v13["attempts"], "summary": 15},
        "valid_n": {"recomputed_kpi": v13["valid_n_kpi"], "summary": 5,
                    "strict_contract5_only": v13["valid_n_strict_contract5_only"],
                    "delta_from_natural_exclusion": v13["contract5_minus_kpi"]},
        "natural_completion_n": {"recomputed": v13["natural_completion_n"], "summary": 2},
        "invalid_by_class_excl_natural": v13["invalid_by_class_excl_natural"],
        "D_total_ms": v13["kpi"]["D_total_ms"],
        "identity_ms": v13["kpi"]["identity_ms"],
        "max_node": v13["kpi"]["max_node"],
        "case_seconds_measured": v13["case_seconds_measured"],
        "flip_wait_ms": v13["flip_wait_ms"],
        "verdict": "identical to SUMMARY (BLOCKED(resource_pressure))",
    },
    "R17_FLIP55_SMOKE8": {
        "attempts": {"recomputed": s8["attempts"], "summary": 8},
        "valid_n": {"recomputed_kpi": s8["valid_n_kpi"], "summary": 4,
                    "strict_contract5_only": s8["valid_n_strict_contract5_only"],
                    "delta_from_natural_exclusion": s8["contract5_minus_kpi"]},
        "natural_completion_n": {"recomputed": s8["natural_completion_n"], "summary": 2},
        "invalid_by_class_excl_natural": s8["invalid_by_class_excl_natural"],
        "D_total_ms": s8["kpi"]["D_total_ms"],
        "identity_ms": s8["kpi"]["identity_ms"],
        "max_node": s8["kpi"]["max_node"],
        "case_seconds_measured": s8["case_seconds_measured"],
        "flip_wait_ms": s8["flip_wait_ms"],
        "verdict": "identical to SUMMARY (UNDECIDABLE(insufficient_valid_samples))",
    },
    "R17_ROOT_N21V12": {
        "attempts": {"recomputed": v12["attempts"], "summary": 6},
        "valid_n": {"recomputed_kpi": v12["valid_n_kpi"], "summary": 3},
        "natural_completion_n": {"recomputed": v12["natural_completion_n"], "summary": 0},
        "D_total_ms": v12["kpi"]["D_total_ms"],
        "summary_verdict_field": None,
        "note": "SUMMARY.verdict=null (runner never finalized); run-level BLOCKED comes from supervision-n21v12.json",
    },
}

mat["v13_resource_block_verification"] = {
    "V13": {
        "verdict": "BLOCKED(resource_pressure)",
        "gate": "pre-case avail floor 6144MB",
        "evidence": "SUMMARY.segments[3].resource_gate (ok=false, avail=5970.1 < 6144, waited 120012.5ms, 13 polls ALL below floor)",
        "sustained_sub6144": True,
        "polls_below_floor": 13,
        "polls_window_s": 120.0,
        "exact_stop": "blocked_case_id=R17ROOTV4-S3-04-...; never injected (no sample row); bounded wait not unbounded",
        "budget_not_exhausted": {"wall_s": 1181.0, "wall_budget_s": 3600, "attempts": 15, "attempt_max": 60, "segments": 3, "segments_max": 8},
        "adapter_resource_blocks_in_run": {"n": 7, "cases": ["S2-01","S2-02","S2-03","S2-04","S2-05","S2-06","S3-03"],
                                            "raw_cause": "result.json status=BLOCKED reason=resource_avail_low (recorded as invalid(other:stop_pilot_json_missing))"},
    },
    "V12": {
        "verdict": "BLOCKED(resource_pressure:avail_below_floor)",
        "evidence": res["R17_ROOT_N21V12"],
        "sustained_sub6144": False,
        "correction": "single 5s supervisor poll at t=501.6s (avail=6070.6); preceding 6644.1 -> 6458.7 -> 6070.6 = rapid drop, NOT a sustained below-floor run",
        "exact_stop": "kill rc=0, two explicit PIDs of the runner's own tree; exit=killed_by_supervisor",
        "budget_not_exhausted": {"runner_elapsed_s": 454.6, "supervisor_wall_s": 502.4, "wall_budget_s": 3600, "supervisor_deadline_s": 3900},
        "adapter_resource_block_in_run": {"case_id": "S1-06", "raw_cause": "status=BLOCKED reason=resource_avail_low"},
    },
    "SMOKE8H": {
        "supervision_verdict": "NOT_TRIGGERED",
        "min_avail_mb_supervisor": 6396.9,
        "min_avail_mb_summary": 6706.5,
        "note": "no resource breach; resource precondition not the stop cause",
    },
    "distinction": "BLOCKED = precondition/resource not met, measurement path not entered (or not completed). NOT a product red/green. V13 enters the valid path for 5 samples but the run-level stop is a resource precondition, so it does not enter KPI PASS/FAIL adjudication.",
}

mat["v13_smoke8h"] = {
    "v13_attempts": v13["attempts"],
    "v13_valid_n": v13["valid_n_kpi"],
    "v13_natural_completion_n": v13["natural_completion_n"],
    "v13_invalid_by_class_excl_natural": v13["invalid_by_class_excl_natural"],
    "v13_D_total_ms": v13["kpi"]["D_total_ms"],
    "v13_D_total_values_sorted": sorted([r["D_total"] for r in v13["kpi_rows"]]),
    "v13_identity_ms": v13["kpi"]["identity_ms"],
    "v13_identity_scope_note": v13["identity_scope_note"],
    "v13_max_node": v13["kpi"]["max_node"],
    "v13_case_seconds": v13["case_seconds_measured"],
    "v13_flip_wait_ms": v13["flip_wait_ms"],
    "v13_flip_late_rescued_n": v13["flip_late_rescued_n"],
    "v13_dom_succeeded_vs_interrupted_n": v13["dom_succeeded_vs_interrupted_n"],
    "v13_late_gt41": v13["late_gt41"],
    "v13_real_pointer_all": v13["pointer_audit_all"],
    "v13_real_pointer_kpi": v13["pointer_audit_kpi"],
    "v13_kpi_from_dom_click": v13["pointer_audit_kpi"]["dom_click_true_cases"],
    "v13_ratio_vs_p5_canon": v13["ratio_vs_p5_canon"],
    "smoke8h_attempts": s8["attempts"],
    "smoke8h_valid_n": s8["valid_n_kpi"],
    "smoke8h_natural_completion_n": s8["natural_completion_n"],
    "smoke8h_invalid_by_class_excl_natural": s8["invalid_by_class_excl_natural"],
    "smoke8h_D_total_ms": s8["kpi"]["D_total_ms"],
    "smoke8h_D_total_values_sorted": sorted([r["D_total"] for r in s8["kpi_rows"]]),
    "smoke8h_identity_ms": s8["kpi"]["identity_ms"],
    "smoke8h_max_node": s8["kpi"]["max_node"],
    "smoke8h_case_seconds": s8["case_seconds_measured"],
    "smoke8h_flip_wait_ms": s8["flip_wait_ms"],
    "smoke8h_flip_late_rescued_n": s8["flip_late_rescued_n"],
    "smoke8h_dom_succeeded_vs_interrupted_n": s8["dom_succeeded_vs_interrupted_n"],
    "smoke8h_late_gt41": s8["late_gt41"],
    "smoke8h_real_pointer_all": s8["pointer_audit_all"],
    "smoke8h_real_pointer_kpi": s8["pointer_audit_kpi"],
    "smoke8h_ratio_vs_p5_canon": s8["ratio_vs_p5_canon"],
}

mat["v13_flip55_effect"] = {
    "v13_flip_late_rescued": 0,
    "v13_dom_succeeded_vs_interrupted": 1,
    "v13_observations_gt41s": 2,
    "v13_gt41_detail": [
        {"case_id": "R17ROOTV4-S1-02-20261122T205421Z", "flip_wait_ms": 55062.9,
         "invalid_reason": "no_terminal_dom_flip_observed", "dom_succeeded_vs_interrupted": True,
         "note": "55s watch budget exhausted, no terminal flip; DOM ended succeeded while kernel interrupted -> never a stop"},
        {"case_id": "R17ROOTV4-S3-01-20261122T210545Z", "flip_wait_ms": 55735.7,
         "invalid_reason": "natural_completion", "note": "55s budget exhausted; root terminal=completed -> natural bucket"},
    ],
    "v13_valid_samples_max_flip_wait_ms": max(r.get("flip_wait_ms") or 0 for r in v13["kpi_rows"]) if v13["kpi_rows"] else None,
    "smoke8h_observations_gt41s": 0,
    "smoke8h_max_flip_wait_ms": s8["flip_wait_ms"]["max"],
    "valid_n_effect_vs_41s": "none: no valid sample in either batch relied on a 41s<t<=55s flip; the only >41s observations are non-stop rows (DOM-succeeded-vs-interrupted / natural_completion) under both windows",
    "counterfactual_caveat": "no same-batch 41s control; assessed from flip_wait/flip_late_rescued fields only (not an A/B experiment)",
}

mat["v13_completed_bucket"] = {
    "V13": {"natural_completion_n": 2, "cases": v13["natural_completion_cases"],
            "all_terminal_completed": v13["natural_completion_all_completed"],
            "all_excluded_from_kpi": v13["natural_completion_all_excluded_from_kpi"],
            "succeeded_counted_as_stop": v13["succeeded_without_stop_among_kpi"]},
    "SMOKE8H": {"natural_completion_n": 2, "cases": s8["natural_completion_cases"],
                "all_terminal_completed": s8["natural_completion_all_completed"],
                "all_excluded_from_kpi": s8["natural_completion_all_excluded_from_kpi"],
                "succeeded_counted_as_stop": s8["succeeded_without_stop_among_kpi"]},
    "note": "no terminal_reason=='succeeded' rows in either batch; completed->natural_completion excluded from KPI per contract header + V8 human ruling",
}

mat["v13_comparisons"] = {
    "C1": "absent (no same-instrument root-stop history set)",
    "C2": "cannot_compare (P5_SS_N21V4 valid_n=0 of 34 attempts)",
    "C3": "no_data (V13/SMOKE8H samples have no A_main/B_render/D_commit/D_DOM fields)",
    "R17xP5_direct": "forbidden (CONTRACT_V4 §3); ratios are scope-only, not regression",
}

mat["v13_discrepancies"] = [
    {"id": "C5-D1", "type": "contract §5 predicate gap",
     "detail": "strict §5 predicate yields V13=6 / SMOKE8H=6; applying the completed->natural_completion exclusion yields 5 / 4 = SUMMARY. The exclusion is in the contract header and V8 ruling but is NOT encoded in §5; a naive §5-only recompute over-counts by the natural rows.",
     "impact": "no numeric mismatch once exclusion is applied; recommended to encode 'natural_completion is not True' in §5"},
    {"id": "C5-D2", "type": "artifact-level",
     "detail": "R17_ROOT_N21V12 SUMMARY.verdict=null (runner never finalized). Run-level BLOCKED(resource_pressure:avail_below_floor) lives in supervision-n21v12.json + BLOCKED-n21v12.flag; a SUMMARY-only reader sees 'no verdict'.",
     "impact": "do not treat SUMMARY null as a product conclusion; use supervision evidence"},
    {"id": "C5-D3", "type": "framing correction",
     "detail": "The 'avail<6144 sustained' claim holds for V13 (13 consecutive polls over ~120s) but NOT for V12 (single 5s-poll breach at t=501.6s: 6644.1 -> 6458.7 -> 6070.6).",
     "impact": "V12 = single-poll floor breach with exact stop; V13 = sustained below-floor wait then stop"},
    {"id": "C5-D4", "type": "dual-sampler resource numbers",
     "detail": "SUMMARY resources.avail_min vs supervisor min_avail differ: V12 6141.4 vs 6070.6; SMOKE8H 6706.5 vs 6396.9. Different samplers/intervals.",
     "impact": "use supervisor for the breach verdict; SUMMARY numbers are runner-side"},
    {"id": "C5-D5", "type": "classification label under-reports cause",
     "detail": "V13's 7 invalid(other:stop_pilot_json_missing) are actually adapter status=BLOCKED reason=resource_avail_low (result.json). Same for V12 S1-06.",
     "impact": "resource attribution is real and supports BLOCKED; the class label hides it (candidate labeling issue, not product)"},
    {"id": "C5-D6", "type": "identity semantics",
     "detail": "identity_ms = |D_total-(t_ui-t_stop)| is a trivially-zero instrument-consistency identity (max abs 1.5e-4 ms), NOT cross-process identity (no A_main/B_render).",
     "impact": "<=2ms is trivially satisfied; not independent cross-process verification"},
    {"id": "C5-D7", "type": "minor",
     "detail": "V13 flip_wait_ms max 55735.7 exceeds the 55000ms watch budget by ~735ms (loop granularity).",
     "impact": "none on judgement"},
]

mat["v13_unclosed_items"] = [
    "V13 valid_n=5 < 21 and SMOKE8H valid_n=4 < 21 -> no PASS/FAIL distribution adjudication.",
    "V13 four value = BLOCKED(resource_pressure) = process state (resource precondition), not a product red/green.",
    "C1 absent / C2 cannot_compare (P5-ss valid_n=0) / C3 no_data.",
    "identity is instrument-consistency only; no cross-process identity fields.",
    "DOM-succeeded-vs-interrupted (1) and natural_completion (2) are excluded from KPI; no confirmed defect anchor (read-only, no new injection).",
    "No same-batch 41s control; flip55 valid_n effect assessed counterfactually from sample fields.",
]

mat["v13_non_claims"] = [
    "No product performance regression / improvement conclusion.",
    "No F701-a statement.",
    "No global closure.",
    "No human live-test conclusion.",
    "No R17<->P5 equivalence or ratio-as-regression.",
    "BLOCKED / UNDECIDABLE not rewritten as PASS or FAIL.",
]

with open(MATRIX, "w", encoding="utf-8") as f:
    json.dump(mat, f, ensure_ascii=False, indent=1)
print("appended v13_* keys:", [k for k in mat if k.startswith("v13_")])
