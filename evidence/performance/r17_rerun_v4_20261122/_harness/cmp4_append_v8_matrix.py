import json, math, hashlib

BASE = r'D:\eureka_agent\test_reports\r17_rerun_v4_20261122'
SAMPLES = BASE + r'\runs\R17_ROOT_N21V8\samples.jsonl'
MATRIX = BASE + r'\COMPARISON_MATRIX_V4.json'
OUT_ART = BASE + r'\_harness\cmp4_recompute_v8.json'

rows = [json.loads(l) for l in open(SAMPLES, encoding='utf-8').read().splitlines() if l.strip()]


def nr(vals, q):
    v = sorted(vals)
    k = max(1, math.ceil(q / 100.0 * len(v)))
    return v[k - 1]


def st(vals):
    vals = [x for x in vals if x is not None]
    return {"n": len(vals), "p50": nr(vals, 50), "p95": nr(vals, 95),
            "min": min(vals), "max": max(vals), "mean": round(sum(vals) / len(vals), 1),
            "mean_exact": sum(vals) / len(vals)}


def contract5(r):
    return (r.get('verdict') == 'PASS' and r.get('pointer_mode') == 'real'
            and r.get('dom_click_used') is False and (r.get('trusted_n') or 0) >= 2
            and r.get('hit_inAnchor') is True and r.get('t_stop_from_trusted') is True
            and r.get('terminal_count') == 1 and r.get('D_total') is not None
            and (r.get('max_node') is not None and r.get('max_node') >= 10)
            and (r.get('identity_ms') is not None and r.get('identity_ms') <= 2))


from collections import Counter
strict = [r for r in rows if contract5(r)]
valid = [r for r in strict if not r.get('natural_completion')]
naturals = [r for r in rows if r.get('natural_completion')]
D = [r.get('D_total') for r in valid]

inv_class = dict(Counter(r.get('invalid_class') for r in rows if not r.get('natural_completion') and not r.get('valid')))
inv_reason = dict(Counter(r.get('invalid_reason') for r in rows if not r.get('valid')))

natural_cases = [r['case_id'] for r in naturals]
interrupted = [r for r in rows if r.get('terminal_reason') == 'interrupted']
raw_noflip = [r for r in rows if r.get('root_dom_no_flip') is True]

art = {
    "schema": "cmp4_recompute_v8.v1",
    "role": "CMP4 independent comparison leaf (read-only; no sampling; no stack start/stop; not self-review)",
    "contract": "COMPARISON_CONTRACT_V4.md §4/§5/§6",
    "samples_sha256": hashlib.sha256(open(SAMPLES, 'rb').read()).hexdigest(),
    "percentile_method": "nearest-rank (rank=ceil(q/100*n), index=rank-1)",
    "attempts": len(rows),
    "valid_n": len(valid),
    "strict_contract5_valid_before_natural_exclusion": len(strict),
    "natural_completion_n": len(naturals),
    "natural_completion_cases": natural_cases,
    "invalid_by_class_excluding_natural": inv_class,
    "invalid_by_reason_including_natural": inv_reason,
    "valid_flag_vs_predicate_mismatches": sum(1 for r in rows if contract5(r) and not r.get('natural_completion') and not r.get('valid')),
    "D_total_ms": st(D),
    "D_total_values": sorted(D),
    "identity_ms": st([r.get('identity_ms') for r in valid]),
    "identity_scope": "instrument_consistency(t_ui-t_stop); D_total==t_ui-t_stop => tautological; NOT cross-process CONTRACT §4 identity",
    "max_node": st([r.get('max_node') for r in valid]),
    "dom_flip_gap": {
        "invalid_dom_flip_missing_n": sum(1 for r in rows if r.get('invalid_class') == 'invalid(dom_flip_missing)'),
        "raw_root_dom_no_flip_true_n": len(raw_noflip),
        "raw_no_flip_cases": [r['case_id'] for r in raw_noflip],
        "raw_no_flip_all_natural": all(r.get('natural_completion') for r in raw_noflip) if raw_noflip else True,
    },
    "interrupted_samples": {
        "n_terminal_reason_interrupted": len(interrupted),
        "t_ui_basis": dict(Counter(r.get('t_ui_basis') for r in interrupted)),
        "all_root_dom_no_flip_false": all(r.get('root_dom_no_flip') is False for r in interrupted),
    },
    "real_pointer_all_34": {
        "pointer_mode_real": sum(1 for r in rows if r.get('pointer_mode') == 'real'),
        "pointer_mode_none": sum(1 for r in rows if r.get('pointer_mode') is None),
        "dom_click_used_true": sum(1 for r in rows if r.get('dom_click_used') is True),
        "trusted_n_ge2": sum(1 for r in rows if (r.get('trusted_n') or 0) >= 2),
        "inAnchor_true": sum(1 for r in rows if r.get('hit_inAnchor') is True),
        "pointer_not_real_cases": [r['case_id'] for r in rows if r.get('invalid_class') == 'invalid(pointer_not_real)'],
    },
    "real_pointer_valid_11": {
        "pointer_mode_real": sum(1 for r in valid if r.get('pointer_mode') == 'real'),
        "trusted_n_ge2": sum(1 for r in valid if (r.get('trusted_n') or 0) >= 2),
        "inAnchor_true": sum(1 for r in valid if r.get('hit_inAnchor') is True),
        "dom_click_false": sum(1 for r in valid if r.get('dom_click_used') is False),
        "pointer_not_real": sum(1 for r in valid if r.get('invalid_class') == 'invalid(pointer_not_real)'),
        "kpi_from_dom_click": sum(1 for r in valid if r.get('dom_click_used') is True),
    },
}
json.dump(art, open(OUT_ART, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print("wrote", OUT_ART)

# ---- append v8 block to matrix (preserve old keys) ----
m = json.load(open(MATRIX, encoding='utf-8'))
old_keys = list(m.keys())

v8 = {
    "v8_attempts": 34,
    "v8_valid_n": 11,
    "v8_natural_completion_n": 5,
    "v8_strict_contract5_valid_before_natural_exclusion": 14,
    "v8_invalid_by_class_excluding_natural": inv_class,
    "v8_invalid_by_reason_including_natural": inv_reason,
    "v8_valid_flag_vs_predicate_mismatches": 0,
    "v8_D_total_ms": st(D),
    "v8_D_total_values": sorted(D),
    "v8_identity_ms": st([r.get('identity_ms') for r in valid]),
    "v8_identity_scope_note": "instrument_consistency(t_ui-t_stop); tautological D_total==t_ui-t_stop; NOT cross-process CONTRACT §4 identity; <=2ms trivially satisfied",
    "v8_max_node": st([r.get('max_node') for r in valid]),
    "v8_dom_flip_gap": art["dom_flip_gap"],
    "v8_interrupted_samples": art["interrupted_samples"],
    "v8_real_pointer_all_34": art["real_pointer_all_34"],
    "v8_real_pointer_valid_11": art["real_pointer_valid_11"],
    "v8_segments_n": 8,
    "v8_segments_with_cases": 7,
    "v8_wall_elapsed_s": 3031.7,
    "v8_wall_budget_s": 3600,
    "v8_max_attempts_cap": 60,
    "v8_resources": {"rss_peak_mb": 58.9, "avail_min_mb": 8250.9, "avail_start_mb": 13035.0},
    "v8_product_anomaly_n": 0,
    "v8_product_anomaly_cases": [],
    "v8_f1_validity": {
        "invalid_dom_flip_missing_n": art["dom_flip_gap"]["invalid_dom_flip_missing_n"],
        "raw_root_dom_no_flip_true_n": art["dom_flip_gap"]["raw_root_dom_no_flip_true_n"],
        "raw_no_flip_cases": art["dom_flip_gap"]["raw_no_flip_cases"],
        "raw_no_flip_classification": "both natural_completion (root terminal completed before/at pause); not B-class flip gap",
        "interrupted_terminal_reason_n": art["interrupted_samples"]["n_terminal_reason_interrupted"],
        "interrupted_t_ui_basis": art["interrupted_samples"]["t_ui_basis"],
        "v7_dom_flip_missing_n": 11,
        "v7_subdivision": {"B_dom_read_timeout_CDP": 7, "B_dom_succeeded_projection": 4},
        "delta_v7_to_v8": "11 -> 0",
        "f1_fix_present_static": True,
        "f1_fix_evidence": "EurekaAgentService.ts:1363-1368 preBusy capture before interruptKernelSession:1371; preBusyKernelIds passed :1385; sha256=4f45ce08492b45903782de622ad4ab634427a3a582c27f6eae52310f6fd62bc7 == doc after-fix",
        "p0_smoke_dom_flip_missing": 0,
        "f1_smoke_dom_flip_missing": 0,
        "attribution_caveat": "zeroing jointly attributable to (a) F1 preBusy fix removing B-class root-record-missing flip for interrupted sessions, and (b) 2 raw no-flip cases being natural completions excluded by completed-bucket ruling; not solely F1",
    },
    "v8_completed_bucket": {
        "natural_completion_n": 5,
        "cases": natural_cases,
        "all_terminal_reason_completed": all(r.get('terminal_reason') == 'completed' for r in naturals),
        "excluded_from_kpi": True,
        "valid_after_exclusion": len(valid),
        "strict_contract5_without_exclusion_valid": len(strict),
        "miscounted_interrupted_as_natural": False,
        "miscounted_natural_as_interrupted": False,
        "note": "S1-01/S1-03/S1-05 have D_total and t_ui_basis=state:cancelled yet terminal_reason=completed => excluded; S2-01/S3-03 have D_total null and root_dom_no_flip=true. None in KPI.",
        "redfirst_completed": "green_n=5 red_n=4 green_fail_n=0 red_fail_n=0 all_ok=true",
    },
    "v8_budget_projection": {
        "attempts": 34, "segments": 8, "segments_with_cases": 7,
        "wall_elapsed_s": 3031.7, "wall_budget_s": 3600, "max_attempts_cap": 60,
        "valid_per_attempt_overall": round(11 / 34, 4),
        "kpi_efficiency_valid_over_non_natural": round(11 / 29, 4),
        "per_attempt_wall_s": round(3031.7 / 34, 2),
        "projection_21_valid": {
            "using_38pct_kpi_plus_natural_overhead": "~65 attempts (55.4 non-natural + natural overhead 5/34)",
            "using_overall_32pct": "~65 attempts",
            "estimated_wall_s": round((21 / (11 / 34)) * (3031.7 / 34), 1),
            "within_max60": "60 * (11/34) = 19.4 valid expected (<21)",
            "within_wall_3600s": "3600/89.17 = 40.4 attempts -> 13.1 valid expected",
        },
        "label": "ESTIMATE (arithmetic projection only; NOT a conclusion; NOT a reachability/product claim)",
    },
    "v8_scope_vs_p5_canon": {
        "v8_root": {"n": 11, "p50": 1068.5, "p95": 2199.2, "min": 940.1, "max": 2199.2},
        "p5_canon": {"n": 21, "p50": 207.3, "p95": 258.6, "min": 156.6, "max": 488.3},
        "ratios": {"p50": 5.1544, "p95": 8.5043, "min": 6.0032, "max": 4.5038, "mean": 5.8677},
        "interpretation": "all >2x (scope difference); not <1.2x => no target/oracle confusion signal; NOT regression/improvement; cross-target not judged as regression",
        "C1": "missing (no root-stop same-instrument historical set; V6/V7 different prompt; V4 pre-fix oracle)",
        "C2": "cannot_compare (P5_SS_N21V4 valid_n=0)",
        "C3": "no_data (V8 samples lack A_main/B_render/D_commit/D_DOM)",
    },
    "v8_four_value": {
        "value": "UNDECIDABLE(insufficient_valid_samples)",
        "not_FAIL": "product_anomaly_n=0; invalid are step/model/observation/preflight/gate; no instrument-established product red; sample insufficient to judge",
        "not_BLOCKED": "preflight ok=true; avail 13022MB>=6144; RSS peak 58.9MB<=1024; cdp_pre_gate_fail=0; real-pointer P0 gate >=2/3 (3/3 real, 2/3 trusted+inAnchor); budget-exhausted, not precondition/instance failure",
        "basis": "valid_n=11<21 and wall budget exhausted (3031.7s/3600s; 8/8 segments; 34 attempts; stop reason=wall_budget -> seg8 wall_budget_restart_reserve 0 cases)",
    },
    "v8_failure_matrix": [
        {"class": "invalid(other:tree_short_model)", "n": 6,
         "cases": ["S2-04(max1)", "S2-05(max1)", "S3-02(max6)", "S3-04(max1)", "S6-01(max1)", "S7-02(max2)"],
         "detail": "4 model_no_fanout(max_node=1) + 2 partial fanout (max6, max2); no pause executed", "red_anchor": "R8", "status": "candidate"},
        {"class": "invalid(other:injection_not_established)", "n": 5,
         "cases": ["S4-02", "S6-03", "S7-03", "S7-04", "S7-06"],
         "detail": "prompt injection not established (pointer_mode null/real trusted0); observation not established", "red_anchor": "R7-like", "status": "candidate"},
        {"class": "invalid(gate_not_reached)", "n": 2,
         "cases": ["S3-05(max13)", "S5-01(max12)"],
         "detail": "gate_not_reached_while_busy; root tree built but busy gate not reached", "red_anchor": "R10", "status": "candidate"},
        {"class": "invalid(other:step_timeout:inject_prompt)", "n": 2,
         "cases": ["S4-03", "S4-04"],
         "detail": "inject_prompt step timeout; pointer_mode null trusted0", "red_anchor": "R7", "status": "candidate"},
        {"class": "invalid(pointer_not_real)/hit_not_in_anchor", "n": 1,
         "cases": ["S3-06"],
         "detail": "pointer_mode=real trusted_n=2 hit_inAnchor=true BUT t_stop=null t_stop_from_trusted=false D_total=null => not a usable real-pointer KPI sample; label(hit_not_in_anchor) vs field(hit_inAnchor=true) inconsistent => candidate", "red_anchor": "label-inconsistency candidate", "status": "candidate"},
        {"class": "invalid(other:injection_unconfirmed_after_submit)", "n": 1,
         "cases": ["S4-01"], "detail": "submitted but injection unconfirmed", "red_anchor": "candidate", "status": "candidate"},
        {"class": "invalid(other:root_not_resolved)", "n": 1,
         "cases": ["S4-05"], "detail": "root session not resolved", "red_anchor": "candidate", "status": "candidate"},
        {"class": "invalid(natural_completion)", "n": 5,
         "cases": ["S1-01", "S1-03", "S1-05", "S2-01", "S3-03"],
         "detail": "root terminal_reason=completed (natural); human ruling: not KPI, not DOM-flip gap; NOT a red anchor", "red_anchor": "n/a (excluded by ruling)", "status": "excluded"},
    ],
    "v8_discrepancies": [
        {"id": "V8-D1", "field": "D_total.mean", "independent_exact": 1280.2727272727273, "stored": 1280.3, "note": "1-decimal presentation only; no criterion impact (same shape as V7-D1)"},
        {"id": "V8-D2", "field": "invalid_n", "note": "SUMMARY invalid_n=23 includes natural_completion 5; RECOMPUTE separates natural (invalid_by_class excl natural=18). Totals reconcile: 11 valid + 18 other + 5 natural = 34. Representation difference, not numeric."},
        {"id": "V8-D3", "field": "identity_ms", "note": "identity is instrument_consistency(t_ui-t_stop) and tautological (D_total==t_ui-t_stop); CONTRACT §4 cross-process identity (A_main/B_render) unavailable; <=2ms is trivially satisfied, not an independent cross-process check."},
        {"id": "V8-D4", "field": "S3-06 invalid label", "note": "hit_inAnchor=true but invalid_reason=hit_not_in_anchor / invalid_class=invalid(pointer_not_real); underlying invalidity is real (t_stop=null, D_total=null, t_stop_from_trusted=false). Label/field inconsistency = candidate, not a KPI misclassification."},
    ],
    "v8_unclosed_items": [
        "V8 valid_n=11<21 => no PASS/FAIL distribution judgement.",
        "Cross-process identity not available in V8 (no A_main/B_render); identity criterion is instrument_consistency only.",
        "C1 missing (no root-stop same-instrument historical set); C2 cannot_compare (P5-ss valid_n=0); C3 no_data.",
        "All failure classes are candidate; no new injection / red-first in this read-only leaf.",
        "F1 runtime end-to-end not re-run (static + reused live evidence only); V8 dom_flip zeroing is jointly attributed (F1 fix + 2 natural completions).",
        "Budget arithmetic projection is ESTIMATE: at observed rate, 21 valid not reachable within 60 attempts / 3600s.",
    ],
    "v8_non_claims": [
        "product performance regression", "F701-a", "global closure", "human live-test conclusion",
        "R17 x P5 equality/regression", "root samples into P5 denominator", "DOM-click into KPI",
        "V6/V7/V8 pooled distributions", "F1 alone caused the dom_flip zeroing",
    ],
}
m['v8_role'] = "independent comparison leaf CMP4 (read-only; no sampling; no stack start/stop; not self-review)"
m['v8_appended_at'] = "2026-11-22"
m['v8_oracle_version_label'] = "v4b"
m['v8_prompt_label'] = "parallel_v4 (same tree prompt as V7; F1 preBusy fix present)"
m['v8_run_dir'] = "runs/R17_ROOT_N21V8"
m['v8_recompute_artifact'] = "_harness/cmp4_recompute_v8.json"
m['v8_root_n21'] = v8
# keep old keys first, append new
json.dump(m, open(MATRIX, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print("old_keys", len(old_keys), "new_keys", len(m.keys()), "added", [k for k in m if k.startswith('v8')][:6], "...")
print("old keys preserved:", all(k in m for k in old_keys))
