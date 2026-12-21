"""CMP2: append the V6 (oracle v4b) block to COMPARISON_MATRIX_V4.json.

Read-only over evidence. Only rewrites COMPARISON_MATRIX_V4.json inside the V4
test-domain write surface, preserving every pre-existing key/entry verbatim and
appending V6 material. Idempotent guard: refuses to duplicate the V6 block.
"""
import json
from pathlib import Path

ROOT = Path(r"D:\eureka_agent\test_reports\r17_rerun_v4_20261122")
MATRIX = ROOT / "COMPARISON_MATRIX_V4.json"
RECOMPUTE = ROOT / "_harness" / "cmp2_recompute_v6.json"

m = json.loads(MATRIX.read_text(encoding="utf-8"))
rc = json.loads(RECOMPUTE.read_text(encoding="utf-8"))

if "v6_oracle_v4b" in m:
    raise SystemExit("v6_oracle_v4b already present; refusing to duplicate (edit deliberately)")

D = rc["D_total_ms"]
I = rc["identity_ms"]

v6_group = {
    "group": "R17_ROOT_N21V6",
    "oracle_version_label": "v4b",
    "target": "root session",
    "action": "composer pause (real CDP pointer)",
    "n": rc["attempts"],
    "valid_n": rc["valid_n"],
    "p50": D.get("p50"),
    "p95": D.get("p95"),
    "min": D.get("min"),
    "max": D.get("max"),
    "mean": D.get("mean"),
    "identity": "n=13; all 0.0ms; <=2ms 13/13; scope=instrument_consistency(t_ui-t_stop) (NOT cross-process)",
    "t_ui_basis_distribution_valid": rc["t_ui_basis_valid"],
    "four_value": "UNDECIDABLE(insufficient_valid_samples)",
    "four_value_basis": "valid_n=13<21 and budget exhausted (attempts 32/60, segments 8/8, wall 3060.7s/3600s); product_anomaly_n=0; preflight ok; resources ok (avail_min 6801.3MB, RSS_peak 58.4MB)",
    "comparability": "C1 counterpart still absent; root samples never merged into P5; instrument is v4b (strict root DOM terminal flip), NOT the V4 pre-fix oracle",
    "evidence": [
        "test_reports/r17_rerun_v4_20261122/runs/R17_ROOT_N21V6/samples.jsonl",
        "test_reports/r17_rerun_v4_20261122/runs/R17_ROOT_N21V6/SUMMARY.json",
        "test_reports/r17_rerun_v4_20261122/runs/R17_ROOT_N21V6/RECOMPUTE_V6.json",
        "test_reports/r17_rerun_v4_20261122/runs/R17_ROOT_N21V6/REPORT.md",
        "test_reports/r17_rerun_v4_20261122/runs/R17_ROOT_N21V6/N21V6_FAILURE_CLASSES.md",
        "test_reports/r17_rerun_v4_20261122/_harness/cmp2_recompute_v6.json",
    ],
}

# Preserve existing P5_SS / P5_CANON entries verbatim; append the V6 group.
m["groups"].append(v6_group)

failure_class_matrix = [
    {
        "class": "invalid(other:tree_short_model)",
        "n": 7,
        "raw_reason": "tree_short_model",
        "case_ids": [
            "R17ROOTV4-S2-02-20261122T123606Z",
            "R17ROOTV4-S3-01-20261122T124227Z",
            "R17ROOTV4-S4-02-20261122T125045Z",
            "R17ROOTV4-S5-04-20261122T130204Z",
            "R17ROOTV4-S6-03-20261122T130807Z",
            "R17ROOTV4-S7-03-20261122T131751Z",
            "R17ROOTV4-S7-06-20261122T132314Z",
        ],
        "evidence": "stop_pilot.json: tree_short_model=true, gate_class=root_k_pending, gate_subreason=gate_tree, last_poll.db_nodes=1 (S2-02), inject.ok=true; samples max_node in {1,1,6,6,8,5,2}, trusted_n=0",
        "anchor": "R8",
        "status": "candidate, not confirmed",
    },
    {
        "class": "invalid(other:step_timeout:inject_prompt)",
        "n": 6,
        "raw_reason": "step_timeout:inject_prompt",
        "case_ids": [
            "R17ROOTV4-S4-05-20261122T125449Z",
            "R17ROOTV4-S5-01-20261122T125841Z",
            "R17ROOTV4-S5-03-20261122T130058Z",
            "R17ROOTV4-S6-02-20261122T130706Z",
            "R17ROOTV4-S7-02-20261122T131657Z",
            "R17ROOTV4-S7-04-20261122T132058Z",
        ],
        "evidence": "stop_pilot.json: failure.step=inject_prompt, kind=step_timeout, err=timeout_30.0s, elapsed_ms=30004.1, gate_class=wall; partial_rec shows open_cdp/ensure_agents/ensure_madoka_eureka/read_ui_snapshot/bind_active_root ok then inject_prompt hang; samples max_node=null, pointer_mode=null, trusted_n=0; adapter_wall 44.923-49.228s",
        "anchor": "R7",
        "status": "candidate, not confirmed",
    },
    {
        "class": "invalid(dom_flip_missing)",
        "n": 3,
        "raw_reason": "no_terminal_dom_flip_observed",
        "subclass": "A_run_not_terminated|root_dom_state=None (3/3)",
        "case_ids": [
            "R17ROOTV4-S2-06-20261122T124017Z",
            "R17ROOTV4-S3-03-20261122T124445Z",
            "R17ROOTV4-S6-04-20261122T131109Z",
        ],
        "evidence": "stop_pilot.json: root_dom_no_flip=true, root_dom_state_at_flip=null, t_ui=null, terminal.count=1 (interrupted), selfcheck.ok=true, flip_observe_window_s=30; root_dom_at_end=succeeded for S2-06/S3-03, TimeoutError for S6-04",
        "anchor": "R9",
        "status": "candidate, not confirmed",
    },
    {
        "class": "invalid(gate_not_reached)",
        "n": 2,
        "raw_reason": "gate_not_reached_while_busy",
        "case_ids": [
            "R17ROOTV4-S4-04-20261122T125319Z",
            "R17ROOTV4-S4-06-20261122T125547Z",
        ],
        "evidence": "stop_pilot.json (S4-04): gate_class=root_completed, gate_subreason=completed, truth_at_gate_end.terminal_reason=completed, busy=false, last_poll root_busy=false, seen_node_ge_min=true; reason text 'while_busy' contradicted by second evidence source",
        "anchor": "R10",
        "status": "candidate, not confirmed",
    },
    {
        "class": "invalid(other:selfcheck_failed)",
        "n": 1,
        "raw_reason": "selfcheck_failed",
        "case_ids": ["R17ROOTV4-S2-05-20261122T123912Z"],
        "evidence": "stop_pilot.json: selfcheck.ok=false, selfcheck.terminal_ingress_gt0=false, terminal.count=0, terminal.waited_ms=16001.5, but root DOM flip t_ui_basis=state:cancelled and D_total=1132.2 computed; excluded by CONTRACT_V4 §5 terminal_count!=1",
        "anchor": "R11",
        "status": "candidate, not confirmed",
    },
]

scope_ratio = {
    "kind": "scope_magnitude_check (CONTRACT_V4 §4), NOT a C-comparison and NOT a regression",
    "root_arm": "R17_ROOT_N21V6 (root-stop, oracle v4b)",
    "child_arm_reference": "P5_CANON_REFERENCE (child-stop, dev-77 different stack)",
    "p50_ratio": 5.2754,
    "p95_ratio": 9.1079,
    "min_ratio": 4.9891,
    "max_ratio": 4.8235,
    "mean_ratio": 5.6892,
    "reading": "p50 and p95 both > 2x => consistent with the expected root/child scope difference (stop-all root vs stop-one child); NOT < 1.2x, so no target/oracle-confusion signal; cross-target ratio must not be read as regression or improvement (CONTRACT_V4 §1/§3/§4).",
}

m["v6_oracle_v4b"] = {
    "oracle_version_label": "v4b",
    "oracle_definition": "post-fix strict root DOM terminal flip oracle: t_ui only from a root DOM terminal flip; every valid sample carries t_ui_basis=state:cancelled. This is NOT the V4 pre-fix oracle.",
    "oracle_version_isolation": {
        "v4_pre_fix": {
            "run": "R17_ROOT_N21V4",
            "t_ui_basis_all": {"None": 39},
            "root_dom_state_at_flip_all": {"None": 39},
            "valid_n": 7,
            "note": "samples lack t_ui_basis / root_dom_state_at_flip / root_dom_no_flip fields (pre-fix instrument); must not be pooled with V6.",
        },
        "v6_post_fix_v4b": {
            "run": "R17_ROOT_N21V6",
            "t_ui_basis_all": rc["t_ui_basis_all"],
            "t_ui_basis_valid": rc["t_ui_basis_valid"],
            "valid_n": 13,
        },
        "pooling_rule": "V4(7 valid) and V6(13 valid) are DIFFERENT instrument versions; never merged into a 20-sample distribution. Any 'R17 internal trend' is descriptive only.",
        "r17_internal_trend_descriptive_only": {
            "v4_p50": 763.4,
            "v4_p95": 845.9,
            "v6_p50": 1093.6,
            "v6_p95": 2355.3,
            "v6_over_v4_p50": 1.4325,
            "v6_over_v4_p95": 2.7844,
            "caveat": "different oracle version + different n (7 vs 13); descriptive only, not a trend claim.",
        },
    },
    "samples_sha256": rc["samples_sha256"],
    "recompute_artifact": "test_reports/r17_rerun_v4_20261122/_harness/cmp2_recompute_v6.json",
    "attempts": rc["attempts"],
    "valid_n": rc["valid_n"],
    "invalid_n": rc["invalid_n"],
    "invalid_by_class": rc["invalid_by_class"],
    "invalid_by_reason": rc["invalid_by_reason"],
    "dom_flip_missing_subclasses": rc["dom_flip_missing_subclasses"],
    "D_total_ms": D,
    "D_total_values": rc["D_total_values"],
    "identity_ms": I,
    "max_node_dist_all": rc["max_node_dist_all"],
    "max_node_dist_valid": rc["max_node_dist_valid"],
    "max_node_counts_all": rc["max_node_all"],
    "max_node_counts_valid": rc["max_node_valid"],
    "t_ui_basis_all": rc["t_ui_basis_all"],
    "t_ui_basis_valid": rc["t_ui_basis_valid"],
    "real_pointer_audit": {
        "all_attempts": rc["pointer_audit_all_attempts"],
        "valid_samples": rc["pointer_audit_valid_samples"],
        "kpi_dom_click_count": 0,
        "note": "13/13 KPI samples: pointer_mode=real, trusted_n>=2, hit.inAnchor=true, dom_click_used=false. Invalid rows with pointer_mode=real but trusted_n=0 (tree_short_model / gate_not_reached) are non-KPI and never enter the distribution.",
    },
    "recompute_vs_stored": {
        "RECOMPUTE_V6": {
            "attempts": 32,
            "valid_n": 13,
            "D_total_ms": {"n": 13, "p50": 1093.6, "p95": 2355.3, "min": 781.3, "max": 2355.3, "mean": 1241.3},
            "identity_ms": {"n": 13, "p50": 0.0, "p95": 0.0, "min": 0.0, "max": 0.0, "mean": 0.0},
            "max_node_ms": {"n": 13, "p50": 10, "p95": 13, "min": 10, "max": 13, "mean": 10.7},
            "invalid_by_class": {
                "invalid(other:tree_short_model)": 7,
                "invalid(other:selfcheck_failed)": 1,
                "invalid(dom_flip_missing)": 3,
                "invalid(gate_not_reached)": 2,
                "invalid(other:step_timeout:inject_prompt)": 6,
            },
        },
        "SUMMARY": {
            "attempts": 32,
            "valid_n": 13,
            "p50": 1093.6,
            "p95": 2355.3,
            "min": 781.3,
            "max": 2355.3,
            "mean": 1241.3,
            "max_node_ms": {"n": 13, "p50": 10.0, "p95": 13.0, "min": 10.0, "max": 13.0, "mean": 10.7},
        },
        "differences": [
            {
                "item": "D_total mean precision",
                "recomputed": 1241.346154,
                "stored": 1241.3,
                "verdict": "presentation only (RECOMPUTE/SUMMARY round to 1 decimal); no numeric conflict",
            }
        ],
        "valid_flag_vs_contract_5_mismatches": len(rc["valid_flag_vs_contract_5_mismatches"]),
    },
    "four_value": {
        "value": "UNDECIDABLE(insufficient_valid_samples)",
        "basis": "valid_n=13<21; budget exhausted (attempts 32/60, segments 8/8, wall 3060.7s/3600s, stop reason=wall_budget).",
        "not_fail_reason": "No instrument-established product anomaly: product_anomaly_n=0; every invalid is a step/model/oracle-observation/selfcheck class, not a product red.",
        "not_blocked_reason": "Preflight ok; resources ok (avail_min 6801.3MB >= 6144, RSS_peak 58.4MB <= 1024); each segment restarted with readiness_ok=true; CDP recovered within bounded windows; stop reason is budget, not precondition/resource failure.",
    },
    "failure_class_matrix": failure_class_matrix,
    "scope_magnitude_check": scope_ratio,
}

m.setdefault("comparisons", []).extend([
    {
        "id": "C2-v6-note",
        "title": "P5-canon (dev-77) vs P5-ss (dev-70) — V6 re-confirmation",
        "status": "cannot_compare",
        "detail": "Still cannot compare: P5_SS_N21V4 valid_n=0 (budget exhausted, stop reason=wall_budget). V6 is root-stop and is NOT a P5-ss substitute.",
        "not_done": "No tolerance; no equality/ratio claim; no merging.",
    },
    {
        "id": "C3-v6-note",
        "title": "public decomposition A_main / B_render / D_commit / D_DOM (same target only) — V6 re-check",
        "status": "no_data",
        "detail": "R17_ROOT_N21V6 sample rows expose D_total, identity_ms (instrument_consistency), max_node, terminal_count, t_ui_basis; A_main/B_render/D_commit/D_DOM are ABSENT. P5-ss valid_n=0. Cross-target decomposition remains forbidden.",
        "not_done": "No cross-target decomposition; no root/child decomposition ratio.",
    },
])

m.setdefault("discrepancies", []).extend([
    {
        "id": "V6-D1",
        "type": "instrument version difference (oracle)",
        "detail": "V4 is the pre-fix oracle (samples have no t_ui_basis/root_dom_state_at_flip; 39/39 None) while V6 is the post-fix strict root DOM oracle v4b (13/13 valid t_ui_basis=state:cancelled). They are different instruments; 7 + 13 must not become 20.",
        "numeric_effect": "none on each run; forbids pooling",
    },
    {
        "id": "V6-D2",
        "type": "reason label vs second evidence source",
        "detail": "Both invalid(gate_not_reached) samples carry raw reason 'gate_not_reached_while_busy', but stop_pilot.json shows gate_class=root_completed / gate_subreason=completed and truth terminal_reason=completed with busy=false. The 'while_busy' wording is contradicted by the second evidence source (consistent with GATE_ANALYSIS §1.1 mislabel pattern).",
        "numeric_effect": "none on valid_n; classification label only",
    },
    {
        "id": "V6-D3",
        "type": "near-valid selfcheck timing",
        "detail": "S2-05 has t_ui_basis=state:cancelled and D_total=1132.2 but terminal.count=0 (selfcheck.terminal_ingress_gt0=false, waited_ms=16001.5), so CONTRACT_V4 §5 excludes it. The computed D is not added to the distribution.",
        "numeric_effect": "valid_n stays 13; D=1132.2 excluded",
    },
    {
        "id": "V6-D4",
        "type": "mean precision",
        "detail": "Recomputed D_total mean 1241.346154 vs stored 1241.3 (1-dp). Presentation only.",
        "numeric_effect": "none",
    },
    {
        "id": "V6-D5",
        "type": "descriptive wall field choice",
        "detail": "N21V6_FAILURE_CLASSES quotes 44.9-49.2s for step_timeout, which matches adapter_wall_actual_s (44.923-49.228), not samples.wall_actual_s (43.967-48.295). Same events, different wall field.",
        "numeric_effect": "none",
    },
    {
        "id": "V6-D6",
        "type": "pointer field default on invalid rows",
        "detail": "Some invalid rows carry pointer_mode='real' with trusted_n=0 (tree_short_model / gate_not_reached) because the pause click was never performed. These are non-KPI; KPI valid samples are 13/13 trusted_n=2 and dom_click_used=false.",
        "numeric_effect": "none on KPI; audit note only",
    },
    {
        "id": "V6-D7",
        "type": "cleanup instrument bookkeeping",
        "detail": "CLEANUP_V6.json aggregate_verdict=FAIL is caused by 8779 (this instance's OWN HSG) being compared against a record-only shared-face baseline; residue=[] and all ports free. Bookkeeping artifact, not a run/preflight failure.",
        "numeric_effect": "none",
    },
])

m.setdefault("red_attribution_candidates", []).extend([
    {
        "id": "R7",
        "name": "step_timeout:inject_prompt",
        "status": "candidate, not confirmed",
        "three_piece": {
            "defect_stack": "none (no exception stack); step-level timeout in stop_pilot inject_prompt",
            "log_line": "stop_pilot.json failure={step:inject_prompt, kind:step_timeout, err:timeout_30.0s, elapsed_ms:30004.1, gate_class:wall}; progress/stdout heartbeat-only after bind_active_root",
            "state_snapshot": "6 samples: max_node=null, pointer_mode=null, trusted_n=0; adapter_wall 44.923-49.228s",
        },
        "attribution_argument": "Fails before any pointer action at the inject_prompt step wall (30s); step/mechanism layer, not a product anomaly (product_anomaly_n=0).",
    },
    {
        "id": "R8",
        "name": "tree_short_model (model-side tree expansion below gate)",
        "status": "candidate, not confirmed",
        "three_piece": {
            "defect_stack": "none; gate_class=root_k_pending, gate_subreason=gate_tree",
            "log_line": "progress polls node_count/db_nodes stay low (S2-02: node_count=1, db_nodes=1, 93 polls); stop_pilot tree_short_model=true; inject.ok=true (value_len 3023 -> empty)",
            "state_snapshot": "7 samples max_node in {1,1,6,6,8,5,2}, all < 10; trusted_n=0",
        },
        "attribution_argument": "Prompt injection succeeded but the tree never reached the >=10-node gate; model-side tree expansion shortfall, not a product red.",
    },
    {
        "id": "R9",
        "name": "dom_flip_missing / A_run_not_terminated",
        "status": "candidate, not confirmed",
        "three_piece": {
            "defect_stack": "none; root_dom_no_flip=true",
            "log_line": "stop_pilot.json root_dom_state_at_flip=null, t_ui=null, terminal.count=1 (interrupted), flip_observe_window_s=30",
            "state_snapshot": "3 samples: root_dom_at_end=succeeded (S2-06/S3-03) or TimeoutError (S6-04); target_terminal_count=null",
        },
        "attribution_argument": "Root DOM terminal fact absent within the 30s flip window while kernel terminal exists; matches ORACLE_DIAG two sub-shapes (stop-not-terminating-root-run vs projection-not-updated); final attribution unclosed.",
    },
    {
        "id": "R10",
        "name": "gate_not_reached label vs truth (mislabel candidate)",
        "status": "candidate, not confirmed",
        "three_piece": {
            "defect_stack": "none; classifier/gate label",
            "log_line": "stop_pilot.json (S4-04) gate_class=root_completed, gate_subreason=completed, truth_at_gate_end.terminal_reason=completed, busy=false",
            "state_snapshot": "2 samples max_node=13, trusted_n=0; last_poll root_busy=false",
        },
        "attribution_argument": "The raw reason says while_busy but the second evidence source says the root completed before the gate; label mismatch, no KPI effect.",
    },
    {
        "id": "R11",
        "name": "selfcheck_failed ingress timing",
        "status": "candidate, not confirmed",
        "three_piece": {
            "defect_stack": "none; selfcheck false",
            "log_line": "stop_pilot.json S2-05 selfcheck.terminal_ingress_gt0=false, terminal.count=0, terminal.waited_ms=16001.5",
            "state_snapshot": "root DOM flipped state:cancelled and D_total=1132.2 computed before the selfcheck terminal ingress was observed",
        },
        "attribution_argument": "DOM flip observed but kernel terminal ingress not seen within the selfcheck wait; timing/ingress candidate, excluded per §5, not a product red.",
    },
])

m.setdefault("unclosed_items", []).extend([
    "R17_ROOT_N21V6 valid_n=13<21 with budget exhausted => UNDECIDABLE(insufficient_valid_samples); the D_total distribution is not adjudicated.",
    "C2 still cannot_compare: P5_ss valid_n=0 (not a V6 failure; same-stack child arm has no valid samples).",
    "C3 still no_data: V6 samples lack A_main/B_render/D_commit/D_DOM; P5-ss valid_n=0.",
    "Oracle version isolation: V4 and V6 are different instruments; no pooled 20-sample distribution is produced.",
    "All V6 failure-class attributions (R7-R11) are candidates only; this read-only leaf ran no new injection / red-first execution.",
])

m.setdefault("non_claims", []).extend([
    "No product performance regression conclusion from the root/child ratio (cross-target, CONTRACT_V4 §1/§3/§4).",
    "No F701-a / global closure / human live-test conclusion.",
    "No merge of V4 pre-fix and V6 post-fix (v4b) samples.",
])

m["v6_appended_at"] = "2026-11-22"
m["v6_oracle_version_label"] = "v4b"

MATRIX.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
print("updated", MATRIX)
print("groups:", [g.get("group") for g in m["groups"]])
print("v6 valid_n:", m["v6_oracle_v4b"]["valid_n"])
