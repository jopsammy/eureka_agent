#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CMP3 append: add V7 + smoke8 blocks to COMPARISON_MATRIX_V4.json (preserve old keys)."""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MATRIX = os.path.join(ROOT, "COMPARISON_MATRIX_V4.json")
REC = json.load(open(os.path.join(ROOT, "_harness", "cmp3_recompute_v7.json"), encoding="utf-8"))
PROBE = json.load(open(os.path.join(ROOT, "_harness", "cmp3_attribution_probe.json"), encoding="utf-8"))

j = json.load(open(MATRIX, encoding="utf-8"))

v7 = REC["v7_root_n21_parallel_prompt"]
sm = REC["smoke8_parallel_prompt"]

j["v7_appended_at"] = "2026-11-22"
j["v7_prompt_label"] = "parallel_v4 (tree_prompt_parallel_v4; children=4; ping_n=1)"
j["v7_oracle_version_label"] = "v4b (same oracle as V6; tree prompt differs)"

j["v7_parallel_prompt"] = {
    "prompt_variant_isolation": {
        "v6_tree_prompt": "v3 sequential (no prompt_variant field in V6 stop_pilot.json; ref PAR_SMOKE8.md §4 'v3 顺序树')",
        "v7_tree_prompt": "parallel_v4 (28/30 stop_pilot.json carry prompt_variant=parallel_v4; 2 absent are pre-injection failures S2-03 step_timeout, S3-05 preflight)",
        "oracle_version": "both v4b (t_ui_basis=state:cancelled on valid)",
        "valid_predicate_unchanged": "CONTRACT_V4 §5 unchanged; GATE_FIX_V4.md:61 'valid 判据（CONTRACT_V4 §5）不改'; independent predicate audit mismatch=0 for V6 and V7; redfirst_tree_v4.json proves the prompt change only alters fan-out construction (RED old sequential violates fan-out contract, GREEN parallel_v4 passes).",
        "do_not_merge": "V6 (sequential prompt) and V7 (parallel prompt) are NOT the same distribution; no pooled stats.",
    },
    "samples_sha256": v7["samples_sha256"],
    "recompute_artifact": "test_reports/r17_rerun_v4_20261122/_harness/cmp3_recompute_v7.json",
    "attempts": v7["attempts"],
    "valid_n": v7["valid_n_sample_flag"],
    "invalid_n": v7["invalid_n"],
    "valid_flag_vs_predicate_mismatches": v7["valid_flag_vs_predicate_mismatches"],
    "invalid_by_class": v7["invalid_by_class"],
    "invalid_by_reason": v7["invalid_raw_by_reason"],
    "dom_flip_missing_subclasses": PROBE["v7_dom_flip_missing_subdivision"],
    "dom_flip_reveal_rescued_after_window": PROBE["v7_dom_flip_reveal_rescued_after_window"],
    "D_total_ms": v7["D_total_ms"],
    "D_total_values": v7["D_total_values_sorted"],
    "identity_ms": v7["identity_ms"],
    "identity_scope": "instrument_consistency(t_ui-t_stop)",
    "t_ui_basis_valid": v7["t_ui_basis_valid"],
    "max_node_dist_all": v7["max_node_all_attempts_dist"],
    "max_node_valid": v7["max_node_ms"],
    "real_pointer_audit": v7["real_pointer_all_attempts"],
    "real_pointer_audit_valid": v7["real_pointer_valid_kpi"],
    "kpi_samples_from_dom_click": 0,
    "recompute_vs_summary": v7["vs_summary"],
    "cdp_health": v7["cdp_health"],
    "four_value": {
        "verdict": "UNDECIDABLE(insufficient_valid_samples)",
        "why_not_FAIL": "product_anomaly_n=0; all 24 invalid are step/model/observation/preflight classes; no instrument-established product red.",
        "why_not_BLOCKED": "preflight ok=true; avail_min=7063.0MB >= 6144; RSS_peak=58.3MB <= 1024; cdp_pre_gate_fail=0/30; 15/30 post_read timeouts all recovered (recovery ok=true, cdp_post_ok=true 30/30); one case-level BLOCKED (S3-05 preflight) did not stop the run; stop reason=wall_budget (elapsed 3175.6s + 600s restart reserve > 3600s).",
    },
    "failure_class_matrix": {
        "invalid(dom_flip_missing)": {
            "n": 11,
            "sub": {"B_dom_read_timeout": 7, "B_dom_succeeded": 4},
            "evidence": "kernel terminal=1 interrupted on all 11; 7 have root_dom_at_end={error: TimeoutError:} + reveal TimeoutError; 4 have root_dom_at_end.state=succeeded (S1-01,S1-03,S2-01,S4-02), 3 of which reveal to cancelled after the 30s window (not counted as t_ui).",
            "anchor": "R9 (candidate, not confirmed); B-class sub-form candidate aligned with ROOT_DOM_PROJECTION_CHAIN C1/C2",
        },
        "invalid(gate_not_reached)": {
            "n": 5,
            "sub": {"gate_not_reached_while_busy": 4, "root_idle_before_gate": 1},
            "evidence": "4x gate_class=root_completed/completed, trusted_n=0, max_node=13/13/13/10; 1x gate_class=root_idle/lease_expired (S5-03), max_node=13.",
            "anchor": "R10 (candidate, not confirmed); root_idle lease candidate from DIAGNOSIS_NODEGROWTH",
        },
        "invalid(other:tree_short_model)": {
            "n": 4,
            "sub": {"model_no_fanout(max_node=1)": 4},
            "evidence": "all 4 max_node=1, gate_class root_k_pending/root_idle/root_completed, tree_short_reason=model_no_fanout(max_node=1,db_nodes=1/1/3/1), prompt_variant=parallel_v4 children=4; whole-round no fan-out (not narrow).",
            "anchor": "R8 (candidate, not confirmed)",
        },
        "invalid(other:injection_not_established)": {
            "n": 2,
            "evidence": "S1-06, S5-06: focus/type timeout with the 3s wall of that batch; pointer_mode=real trusted_n=0; no click. 5s focus/type wall applied after this batch, not live-validated.",
            "anchor": "R7 analog (candidate, not confirmed)",
        },
        "invalid(other:step_timeout:inject_prompt)": {
            "n": 1,
            "evidence": "S2-03: failure.kind=step_timeout, err=timeout_26.0s, submitted=true; no resend after submit (no second run).",
            "anchor": "R7 (candidate, not confirmed)",
        },
        "invalid(other:preflight_failed:port_owner_consistent)": {
            "n": 1,
            "evidence": "S3-05: case-level BLOCKED, transient port-owner inconsistency at 22:36; not injected.",
            "anchor": "instrument/preflight (candidate); case-level only",
        },
    },
    "scope_magnitude_check": {
        "kind": "root/child scope magnitude (CONTRACT_V4 §4) — NOT a regression, NOT an equality",
        "root_n": v7["D_total_ms"]["n"],
        "root_p50": v7["D_total_ms"]["p50"],
        "root_p95": v7["D_total_ms"]["p95"],
        "child_canon_p50": REC["p5_canon_child_stop_reference"]["p50"],
        "child_canon_p95": REC["p5_canon_child_stop_reference"]["p95"],
        "ratios": REC["root_child_ratios"]["v7_vs_p5_canon"],
        "reading": "p50 5.17x and p95 4.75x both > 2x => consistent with expected root/child scope difference; not < 1.2x so no target/oracle-confusion signal; cross-target ratio is not regression/improvement.",
        "c2_same_stack": "P5_SS_N21V4 valid_n=0 => cannot_compare (unchanged).",
        "c3_decomposition": "A_main/B_render/D_commit/D_DOM ABSENT in V7 samples => no_data",
    },
}

j["smoke8_parallel_prompt"] = {
    "role": "parallel-prompt yield smoke (8 attempts) BEFORE the formal n21; NOT the n21 arm",
    "samples_sha256": sm["samples_sha256"],
    "attempts": sm["attempts"],
    "valid_n": sm["valid_n_sample_flag"],
    "invalid_n": sm["invalid_n"],
    "invalid_by_class": sm["invalid_by_class"],
    "invalid_by_reason": sm["invalid_raw_by_reason"],
    "D_total_ms": sm["D_total_ms"],
    "D_total_values": sm["D_total_values_sorted"],
    "identity_ms": sm["identity_ms"],
    "identity_scope": "instrument_consistency(t_ui-t_stop)",
    "max_node_valid": sm["max_node_ms"],
    "max_node_dist_all": sm["max_node_all_attempts_dist"],
    "real_pointer_audit": sm["real_pointer_all_attempts"],
    "real_pointer_audit_valid": sm["real_pointer_valid_kpi"],
    "kpi_samples_from_dom_click": 0,
    "recompute_vs_summary": sm["vs_summary"],
    "cdp_health": sm["cdp_health"],
    "tree_short_note": "single tree_short (S2-02) is PARTIAL fan-out max_node=9 (2 children fanned out, 2 self-only), unlike V7's 4 total no-fanout max_node=1.",
    "four_value": {
        "verdict": "UNDECIDABLE(insufficient_valid_samples)",
        "note": "smoke only (8 attempts / 6 valid); stop reason attempts_budget; not a run-level n21 verdict; does not enter any KPI comparison.",
    },
    "scope_magnitude_check": {
        "ratios": REC["root_child_ratios"]["smoke8_vs_p5_canon"],
        "reading": "same scope direction (>2x) as V7; smoke only, not a distribution conclusion.",
    },
}

# append groups rows (preserve existing)
j["groups"].append({
    "group": "R17_ROOT_N21V7",
    "target": "root session",
    "action": "composer pause (real CDP pointer)",
    "n": v7["attempts"],
    "valid_n": v7["valid_n_sample_flag"],
    "p50": v7["D_total_ms"]["p50"],
    "p95": v7["D_total_ms"]["p95"],
    "min": v7["D_total_ms"]["min"],
    "max": v7["D_total_ms"]["max"],
    "identity": "6/6 0.0ms (instrument_consistency, NOT cross-process)",
    "four_value": "UNDECIDABLE(insufficient_valid_samples)",
    "comparable": "C1 hist absent; C2 cannot_compare; C3 no_data; cross-target not compared",
    "evidence_path": "runs/R17_ROOT_N21V7/{samples.jsonl,SUMMARY.json,REPORT.md,LEAF_P_N21V7_ATTRIBUTION.md}",
    "prompt_variant": "parallel_v4",
})
j["groups"].append({
    "group": "R17_PAR_SMOKE8",
    "target": "root session",
    "action": "composer pause (real CDP pointer)",
    "n": sm["attempts"],
    "valid_n": sm["valid_n_sample_flag"],
    "p50": sm["D_total_ms"]["p50"],
    "p95": sm["D_total_ms"]["p95"],
    "min": sm["D_total_ms"]["min"],
    "max": sm["D_total_ms"]["max"],
    "identity": "6/6 0.0ms (instrument_consistency)",
    "four_value": "UNDECIDABLE(insufficient_valid_samples) [smoke only]",
    "comparable": "smoke yield probe; not a KPI comparison",
    "evidence_path": "runs/R17_PAR_SMOKE8/{samples.jsonl,SUMMARY.json,PAR_SMOKE8.md}",
    "prompt_variant": "parallel_v4",
})

j["real_pointer_audit"]["R17_ROOT_N21V7"] = {
    "all_attempts": v7["real_pointer_all_attempts"],
    "valid_samples": v7["real_pointer_valid_kpi"],
    "kpi_samples_from_dom_click": 0,
}
j["real_pointer_audit"]["R17_PAR_SMOKE8"] = {
    "all_attempts": sm["real_pointer_all_attempts"],
    "valid_samples": sm["real_pointer_valid_kpi"],
    "kpi_samples_from_dom_click": 0,
}

j.setdefault("v7_comparisons_note", {})
j["v7_comparisons_note"] = {
    "C1": "R17(V7) vs R17-hist: still insufficient/absent (no historical root-stop dataset). V6 is not a C1 counterpart (different tree prompt); V4 is same target but pre-fix oracle => not a C1 same-instrument counterpart for V7. No merge.",
    "C2": "P5-canon(dev-77) vs P5-ss(dev-70): P5_SS_N21V4 valid_n=0 => cannot_compare (unchanged). V7 root samples never enter P5 denominator.",
    "C3": "A_main/B_render/D_commit/D_DOM absent in V7 => no_data; cross-target decomposition forbidden.",
}

j.setdefault("v7_unclosed_items", [])
j["v7_unclosed_items"] = [
    "V7 valid_n=6 < 21; distribution supports no PASS/FAIL.",
    "C1 absent; C2 cannot_compare (P5-ss valid_n=0); C3 no_data.",
    "V6 (sequential prompt) vs V7 (parallel_v4) isolated; no pooling.",
    "Failure-class anchors R7/R8/R9/R10 are candidates, not confirmed (read-only; no new injection/red-first run).",
    "5s focus/type inject wall not live-validated (applied after this batch).",
]
j.setdefault("v7_non_claims", [])
j["v7_non_claims"] = [
    "No product performance regression / F701-a / global closure / human live-test conclusion.",
    "No R17 x P5 equality or ratio-as-regression; no root samples into P5; no DOM-click into KPI.",
    "No V6+V7 pooling.",
]

json.dump(j, open(MATRIX, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("APPENDED v7 + smoke8 to", MATRIX)
print("top-level keys:", list(j.keys()))
