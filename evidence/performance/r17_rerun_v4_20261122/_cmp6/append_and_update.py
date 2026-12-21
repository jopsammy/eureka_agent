import json, os, datetime

base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ---- 1. append markdown section to matrix + report (old text preserved) ----
section_path = os.path.join(base, "_cmp6", "V14_SECTION.md")
section = open(section_path, encoding="utf-8").read()
sep = "\n\n---\n\n"
for name in ["COMPARISON_MATRIX_V4.md", "COMPARISON_REPORT_V4.md"]:
    p = os.path.join(base, name)
    with open(p, "a", encoding="utf-8", newline="\n") as f:
        f.write(sep + section)

# ---- 2. update matrix json with v14_* keys (preserve existing keys/values) ----
jp = os.path.join(base, "COMPARISON_MATRIX_V4.json")
d = json.load(open(jp, encoding="utf-8"))

d["v14_role"] = "independent comparison leaf CMP6 (read-only evidence + test-domain report; not executor, not self-review)"
d["v14_appended_at"] = datetime.datetime.now().isoformat(timespec="seconds")
d["v14_run_dir"] = os.path.join(base, "runs", "R17_ROOT_N21V14")
d["v14_recompute_artifact"] = os.path.join(base, "_cmp6", "cmp6_recompute_v14.json")
d["v14_method"] = "valid = gate5(CONTRACT_V4 §5 fields) AND not natural_completion; percentile=nearest-rank; recomputed directly from samples.jsonl (does not reuse runner RECOMPUTE_V14.by)"

d["v14_authenticity"] = {
    "new_batch": "runs/R17_ROOT_N21V14 (distinct from V6/V7/V8/V12/V13)",
    "fresh_userdata_archive_ts": "2026-11-23T10:32:44",
    "fresh_userdata_archive_detail": "userData-70 -> userData-70.archived-20261123T103244 (150084 files / 2068.4MB, verified)",
    "v14_boot_ts": "2026-11-23T10:33:55",
    "v13_boot_ts": "2026-11-23T04:49:16",
    "fresh_later_than_v13": True,
    "overlap_with_hist_case_ids": {},
    "no_old_sample_merged": True,
    "f1_prebusy_redfirst": "_harness/f1_redfirst.RED-before-fix.json + .GREEN-after-fix.json (2026-11-22 23:39, before V14 boot)",
    "flip55_env": "R17_FLIP_WATCH_S=55 (boot.env_keys); samples flip_window_s=55.0",
    "model_binding": "deepseek:deepseek-flash, agent_model_bound=true",
}

d["v14_recompute_vs_summary"] = {
    "v14": {
        "attempts": 30, "valid_n": 9, "invalid_n": 21, "natural_completion_n": 2,
        "valid_n_gate5_only": 10, "valid_n_after_natural_exclusion": 9,
        "invalid_by_class": {"invalid(cdp_unstable)": 3, "invalid(dom_flip_missing)": 1,
                             "invalid(gate_not_reached)": 3, "invalid(natural_completion)": 2,
                             "invalid(other:injection_not_established)": 3,
                             "invalid(other:preflight_failed:bridge_healthy)": 2,
                             "invalid(other:tree_short_model)": 7},
        "invalid_raw_by_reason": {"RuntimeError:cdp_unreachable: timed out": 3,
                                  "gate_not_reached_while_busy": 3, "injection_not_established": 3,
                                  "natural_completion": 2, "no_terminal_dom_flip_observed": 1,
                                  "preflight_failed:bridge_healthy": 2, "tree_short_model": 7},
        "D_total_ms": {"n": 9, "p50": 1164.8, "p95": 1731.4, "min": 868.1, "max": 1731.4, "mean": 1228.87},
        "identity_ms": {"n": 9, "p50": 0.0, "p95": 0.0, "min": 0.0, "max": 0.0, "mean": 0.0},
        "max_node": {"n": 9, "p50": 10, "p95": 11, "min": 10, "max": 11, "mean": 10.33},
        "case_seconds": {"n": 30, "p50": 49.618, "p95": 98.819, "min": 2.532, "max": 104.806, "mean": 56.76},
        "diff_vs_summary": "none except rounding (mean 1228.9 vs 1228.87; p50 49.6 vs 49.618)",
    },
    "fresh_smoke8": {
        "attempts": 8, "valid_n": 3, "natural_completion_n": 3, "valid_n_gate5_only": 6,
        "invalid_by_class": {"invalid(natural_completion)": 3, "invalid(other:tree_short_model)": 2},
        "D_total_ms": {"n": 3, "p50": 947.0, "p95": 1005.4, "min": 901.5, "max": 1005.4, "mean": 951.3},
        "diff_vs_summary": "none except rounding",
    },
    "p0_smoke_v14": {"attempts": 3, "valid_n": 2, "real_pointer_gate": "2/3 PASS"},
}

d["v14_real_pointer"] = {
    "kpi_dom_click_count": 0,
    "all_attempts": {"n": 30, "pointer_real": 27, "trusted_ge2": 12, "in_anchor": 12,
                     "dom_click_false": 27, "dom_click_true": 0, "pointer_not_real": 0,
                     "note": "3 pointer_mode=null are cdp_unstable (no action reached)"},
    "valid": {"n": 9, "pointer_real": 9, "trusted_ge2": 9, "in_anchor": 9,
              "dom_click_false": 9, "dom_click_true": 0, "pointer_not_real": 0},
    "valid_all_interrupted": True,
}

d["v14_completed_bucket"] = {
    "natural_n": 2,
    "natural_cases": ["R17ROOTV4-S1-04-20261123T025851Z", "R17ROOTV4-S1-05-20261123T030045Z"],
    "natural_terminal_reasons": ["completed", "completed"],
    "natural_in_valid_set": [],
    "excluded_from_kpi": True,
    "dom_succeeded_vs_interrupted_n": 0,
    "succeeded_counted_as_stop": False,
}

d["v14_failure_classes"] = {
    "tree_short_model": 7, "gate_not_reached": 3, "cdp_unstable": 3,
    "injection_not_established": 3, "preflight_failed_bridge_healthy": 2,
    "dom_flip_missing": 1, "natural_completion": 2,
    "red_anchor_scope": "classifier/instrument-level red-first only (redfirst_tree/gate/timeout/inject/flip55_v4.json); product root cause = candidate, not conclusion",
}

d["v14_bottleneck"] = {
    "per_attempt_top_loss": "tree_short_model 7/30 = 23.3% (33.3% of 21 invalid); model node growth did not reach max_node>=10",
    "throughput_throttle": "cdp_unstable / post_case_cdp_unrecovered: 5 of 8 segments (3,4,5,6,8) ended early; case counts [6,6,1,3,1,4,6,3]=30 vs 48 if all capped -> 18 attempts lost",
    "arithmetic": {
        "attempt_ceilings": "segments<=8 x cap6 = 48; global max_attempts=60",
        "observed_valid_rate": "9/30 = 30.0%",
        "valid_at_48": "48 x 30% = 14.4 (14)",
        "valid_at_60": "60 x 30% = 18.0 (18)",
        "required_rate_for_21_at_48": "21/48 = 43.75%",
        "required_rate_for_21_at_60": "21/60 = 35.0%",
        "conclusion": "21 valid NOT reachable at observed 30% yield under either ceiling (14/18 < 21; incl natural 16/20 < 21); bottleneck is yield, not merely attempts",
    },
    "status": "candidate (not product regression conclusion)",
}

d["v14_comparisons"] = {
    "C1_r17_v4_vs_r17_hist": "same target/click/oracle; V14=fresh userData+F1+flip55; distribution delta attributed to instrument/env (not extrapolated)",
    "C2_p5_canon_vs_p5_ss": "cannot_compare (P5-ss runs/P5_SS_N21V4 valid_n=0, attempts=34)",
    "C3_public_decomposition": "no_data (no A_main/B_render fields; identity=instrument_consistency)",
    "root_vs_p5_canon_scope": {
        "root_v14": {"p50": 1164.8, "p95": 1731.4},
        "p5_canon": {"p50": 207.3, "p95": 258.6, "n": 21, "source": "test_reports/f701a/p5_20261121_final/REPORT.md"},
        "p50_ratio": round(1164.8 / 207.3, 4),
        "p95_ratio": round(1731.4 / 258.6, 4),
        "both_gt_2x": True,
        "note": "scope-only comparison; NOT regression; CONTRACT_V4 §1/§3",
    },
}

d["v14_four_value"] = {
    "v14": "UNDECIDABLE(insufficient_valid_samples)",
    "reason": "valid_n=9 < 21; budget exhausted (attempts 30/60, segments 8/8, wall 3277s/3600s)",
    "not_pass": "valid_n=9 < 21",
    "not_fail": "product_anomaly_n=0, dom_succeeded_vs_interrupted=0, flip_late_rescued=0",
    "not_blocked_resource": "avail_min=7421.5MB>6144; startup 10309.4MB>=7500; restart gates ok; restart_skipped_low_mem=0; RSS 58.8MB<=1024",
    "not_blocked_cdp": "cdp_unstable=3 are case-level; cdp_dead_segments_consecutive=1<3; bounded restart recovers gate 2/2 (seg-3 via 11 attempts/60.5s) -> not persistent",
    "not_blocked_bridge": "preflight_failed:bridge_healthy=2 are case-level BLOCKED samples (trusted_n=0), not run-level precondition failure",
    "smoke8": "UNDECIDABLE(insufficient_valid_samples) (valid_n=3<21, smoke budget 8/2)",
    "p0_real_pointer_gate": "2/3 PASS",
}

d["v14_discrepancies"] = [
    {"id": "C6-D1", "note": "mechanical gate5-only = 10/30 (V14) and 6/8 (smoke) because natural samples satisfy mechanical fields; frozen contract excludes completed->natural -> 9/3. Not a defect."},
    {"id": "C6-D2", "note": "identity_ms is instrument-consistency |D_total-(t_ui-t_stop)| (max 0), NOT cross-process identity (no A_main/B_render)."},
    {"id": "C6-D3", "note": "rounding only (mean 1228.9 vs 1228.87; case_seconds p50 49.6 vs 49.618)."},
]

d["v14_unclosed_items"] = [
    "valid_n=9<21 -> no PASS/FAIL distribution verdict",
    "cross-process identity not established (instrument-consistency only)",
    "C3 public decomposition no_data",
    "C2 cannot_compare (P5-ss valid_n=0)",
    "failure classes are candidates; classifier/instrument red-first only; product root cause unclosed",
    "F1 preBusy / flip55 artifact-level red-first, not independently re-proven in running build",
]

d["v14_non_claims"] = [
    "no product performance regression/improvement conclusion",
    "no F701-a claim", "no global closure", "no human live-test conclusion",
    "no R17 x P5 equality/ratio as regression", "no root samples into P5 denominator",
    "no DOM-click into KPI", "BLOCKED/UNDECIDABLE not written as PASS/FAIL",
]

with open(jp, "w", encoding="utf-8", newline="\n") as f:
    json.dump(d, f, ensure_ascii=False, indent=1)

print("appended markdown to matrix+report; updated matrix json keys; total json keys =", len(d))
