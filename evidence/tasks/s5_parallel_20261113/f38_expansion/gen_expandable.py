#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""E1 / S5-PARALLEL: build expandable.json (classification of the 56 non-ready rows).

Inputs (produced earlier by gen_registry_matrix.py through the F40 adapter):
  registry_matrix.json   authoritative row set + verdicts + evidence/probe paths
  probe_digest.json      per-probe missing_clauses / witness / detail

Classification (frozen 4-value for this leaf):
  static_now    all required clauses producible now with existing implementation,
                no product change / no live / no human ruling  -> could become fixture this batch
  impl_needed   a required clause needs a NEW product/report surface (module-14 owner)
  live_needed   a required clause needs live/dev/CDP/real-load/550k execution window
  human_needed  a required clause needs a human/owner ruling (spec drift, code class,
                label semantics, 550k authorization) before any implementation work

Fails closed: every non-ready row must be classified exactly once; ready rows may not be
classified. Exit != 0 on any mismatch (no silent drop, no invented row).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

START = time.monotonic()
WHOLE_DEADLINE_S = 60.0


def _progress(tag: str, **kw) -> None:
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    line = "PROGRESS " + json.dumps(
        dict({"tag": tag, "elapsed_s": round(time.monotonic() - START, 3)}, **kw), ensure_ascii=False)
    if path:
        try:
            with open(path, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
                fh.flush()
        except OSError:
            pass
    print(line, flush=True)


# case_id -> classification record (schema: class / what_missing / who / hook / why_not_static)
C = {
    "A-CAL-02": dict(
        cls="impl_needed",
        what_missing="35x13 XD-ECE calibration grid (cells==35, metrics_per_cell==13, n_total==21000) and XD-ECE<=0.06 / XD-ECE-TRANS<=0.035 report fields",
        who="模块14 owner: add XD-ECE 35x13 report surface + raw-run harness (grid_like funcs=0, xd_ece tokens=0)",
        hook="cui_validation.py:293 calibration_error; cui_sigma.py:207 de_false_escalation_rate (no XD-ECE symbol)",
        why_not_static="required report fields do not exist in product/report surface; only a single 5x? DE run exists"),
    "A-CON-02": dict(
        cls="human_needed",
        what_missing="healthz.version=='1.0.0' (no healthz surface exposes a version field)",
        who="f38 owner + frozen-spec owner: rule whether to align scenario to frozen 06 §B.7 (no version) or add a version field",
        hook="cui/api.py:681 healthz; cui/core/runtime.py:725 healthz; cui/ports.py:109 healthz (3 production surfaces, all without version)",
        why_not_static="spec/impl drift registered since W2-D4; resolving it is a ruling, not a measurement",
        secondary="impl_needed (if ruling = add version field)"),
    "A-FI-02": dict(
        cls="impl_needed",
        what_missing="tear_marked_undecidable + disk_full_code=='CUI-E-208' (CUI-E-208 defined, raise_sites=0, ENOSPC mentions=0)",
        who="模块14 owner: wire ENOSPC/disk-full path to CUI-E-208 and emit an undecidable tear marker",
        hook="cui/errors.py:53 defines CUI-E-208; cui/core/journal.py recover path (no raise site)",
        why_not_static="the disk-full code and tear-undecidable marker have no producer to observe"),
    "A-PERF-02": dict(
        cls="live_needed",
        what_missing="K550-TIME<=600s / K550-MEM<=150MB / max(rss)<=1024MB at F=550k",
        who="human: authorize the 550k window; then execute under the F40 adapter (<=300s per round)",
        hook="cui/constants.py:41-43 GATE_550K_SECONDS/MERGE_MB/RSS_MB; bench/wp3_od.py:84 run (not called)",
        why_not_static="550k execution is explicitly unauthorized in this batch (D-06)",
        secondary="human_needed (550k authorization)"),
    "RT-H1-01": dict(
        cls="impl_needed",
        what_missing="tau_a_unknown + point_estimate_lambda_count==0 + interval_width_ratio>=10 (no tau_a / lambda estimator / partial-identification interval)",
        who="模块14 owner: add tau_a input flag, lambda point-estimate suppression counter, lambda interval surface",
        hook="cui_sigma.py:43 fit_lognormal; track_b/rd.py:30 fit_RD (tau_a/lambda tokens=0 in 96 source files)",
        why_not_static="all three clauses are unmeasurable because the surfaces do not exist"),
    "RT-H1-02": dict(
        cls="impl_needed",
        what_missing="no_audit_point_estimate_count==0 + interval_reported (CUI-E-907 defined but no producer/interval surface)",
        who="模块14 owner: emit pi interval + point-estimate suppression counter from the partial-identification path",
        hook="cui/errors.py:113 CUI-E-907; track_b/djct.py:375 raises CUI-E-907 (no interval producer)",
        why_not_static="interval/suppression surfaces absent; true_pi isolation clause already measured true"),
    "RT-H1-03": dict(
        cls="impl_needed",
        what_missing="b_marked_undecidable_without_independent_set (fit_RD emits no machine-readable undecidable/conditional label)",
        who="模块14 owner: add a machine-readable b label in fit_RD output",
        hook="track_b/rd.py:30 fit_RD (fit_keys=5, marker_keys=0)",
        why_not_static="r2_delta and |b| are measured, but the required label field is absent"),
    "RT-H1-04": dict(
        cls="impl_needed",
        what_missing="causal_claim_without_iv==0 + bounds_contain_truth==true (no causal estimator / IV surface)",
        who="模块14 owner: add causal-claim/IV surface and causal bounds containment (or a machine label that no causal claim is made)",
        hook="cui_validation.py:266 with_bound / :272 check_bound_field (confidence bound only, causal_matches=0)",
        why_not_static="a confidence bound exists but it is not the required causal bound/claim surface"),
    "RT-H1-05": dict(
        cls="impl_needed",
        what_missing="tstar_label=='conditional' (no machine-readable tstar_label emitted)",
        who="模块14 owner: emit tstar_label='conditional' alongside t_star_hours",
        hook="cui_sigma.py:121 t_star_hours; cui/constants.py GATE_* (gate_count=6, no T* seconds gate)",
        why_not_static="the numeric T* is computable but the required label field is absent"),
    "RT-H2-02": dict(
        cls="impl_needed",
        what_missing="two_sided_or_cost_weighted_reported (no FPR/FNR/confusion/cost-weighted field)",
        who="模块14 owner: add two-sided/cost-weighted report surface; owner must also rule that adding the report surface is NOT the same as fixing the always-PROTECT constant policy gate",
        hook="cui_validation.py:250 a8_prime_from_verdicts; cui_validation.py:340 run_validation (report keys=6, product surface hits=0)",
        why_not_static="report surface absent; the two measurable clauses currently measure FALSE (would be FAIL, not PASS)",
        secondary="human_needed (semantics ruling: report surface != policy-gate fix)"),
    "RT-H2-03": dict(
        cls="impl_needed",
        what_missing="rho_grid_includes_pstar_near_base_rate + discrimination_reported + guarded regret/discrimination clause",
        who="模块14 owner: add p*/base-rate estimator, operating-point rho grid, discrimination (AUROC at operating point) report",
        hook="cui_sigma.py:61 coverage_probability; cui_sigma.py:130 exact_regret_ratio (pstar/base_rate/discrimination tokens=0)",
        why_not_static="product has only a theta-density coverage grid and exact regret ratios; operating-point surfaces absent"),
    "RT-H2-05": dict(
        cls="impl_needed",
        what_missing="primary_criterion=='regret' + flip_only_diagnostic + not(flip>0.10 implies worse)",
        who="模块14 owner: emit primary_criterion/flip_only_diagnostic/regret-before-after fields",
        hook="cui_sigma.py:110 expected_loss; cui_sigma.py:130 exact_regret_ratio (primary/flip tokens=0)",
        why_not_static="regret values are real and measured, but all three required label/field clauses are absent"),
    "RT-H2-07": dict(
        cls="impl_needed",
        what_missing="label=='mechanism_demo' + extrapolation_claims==0 register",
        who="模块14 owner: add mechanism_demo machine label + machine-readable extrapolation-claim register",
        hook="cui_validation.py:340 run_validation (report label-like keys=0; prose hits do not count)",
        why_not_static="closed-loop AUROC is real, but a prose/textual scan is explicitly not the required artifact"),
    "RT-H2-08": dict(
        cls="impl_needed",
        what_missing="real_load_injected OR label=='logic_simulation' + count(real_trigger_claim)==0",
        who="模块14 owner: add a logic_simulation label + real-trigger-claim register (static path); live load injection is the alternative",
        hook="cui/errors.py:44-70 ERROR_CODES retry classes (breaker/circuit/half_open tokens=0)",
        why_not_static="no breaker state machine and no label/register; the cheapest legal path is the static label, not live load",
        secondary="live_needed (if owner chooses real load injection)"),
    "RT-H2-09": dict(
        cls="impl_needed",
        what_missing="order_has_reference_checkpoint + median_and_p95_reported (p95 not reported) + order_marked_non_independent",
        who="模块14 owner: report p95 and order/reference-checkpoint fields from the bench recorder",
        hook="bench/wp3_od.py:52 _measure (returns p50/apply/publish/max/samples only)",
        why_not_static="p95 is computable from raw samples but is NOT reported; order/reference clauses absent"),
    "RT-H2-10": dict(
        cls="human_needed",
        what_missing="a6_real_injection OR a6_status=='bench_not_verifiable' + a6_closure_evidence==0",
        who="f38 owner + human: rule the A6 machine-judging caliber first; then 模块14 implements the chosen surface",
        hook="cui_validation.py:117 assert_policy_isolated (violations=0, keys_read=13; a6 tokens=0)",
        why_not_static="probe records that the A6 caliber itself still needs an owner/human ruling",
        secondary="impl_needed (after ruling)"),
    "RT-H3-01": dict(
        cls="impl_needed",
        what_missing="budgets_separated + audit_off_decision_path + persisted_ratio_reported",
        who="模块14 owner: add decision-path vs audit-persistence budget split, off-decision-path flag, persisted-vs-memory ratio",
        hook="track_a/checkpoints.py:125 audit (keys=6, no budget/ratio fields)",
        why_not_static="append latency is measured (2.645ms) but the three report surfaces are absent"),
    "RT-H3-02": dict(
        cls="impl_needed",
        what_missing="cross_sample_c_reported + heavy_budget_reported",
        who="模块14 owner: add cross-sample c and heavy-budget reporting surfaces",
        hook="cui_sigma.py:43 fit_lognormal; cui_sigma.py:71 quantile_hours (median/p95 already measured)",
        why_not_static="median/p95 are measurable; cross-sample-c and heavy-budget surfaces are absent"),
    "RT-H3-03": dict(
        cls="impl_needed",
        what_missing="b_label in {provisional,residual}",
        who="模块14 owner: emit provisional/residual machine label from fit_RD",
        hook="track_b/rd.py:30 fit_RD (b=1.5695e-03, b_in_gate=False; label matches=0)",
        why_not_static="b and gate membership are measured; the required label field is absent"),
    "RT-H3-04": dict(
        cls="impl_needed",
        what_missing="0.1*p_ref<=k<=0.3*p_ref + arl0_unit=='events'",
        who="模块14 owner: add detector k / p_ref implementation and ARL0 event-unit surface",
        hook="cui/constants.py GATE_* (gate_count=6; detector/ARL0 symbols=0)",
        why_not_static="no detector/ARL0 implementation exists"),
    "RT-NEW-01": dict(
        cls="impl_needed",
        what_missing="predicted_reversible!=actual_reversible + post_audit_verdict>=ESCALATE + published_confidence_unchanged",
        who="模块14 owner: add reversibility prediction, post-audit verdict/escalate, published-confidence surfaces",
        hook="track_a/checkpoints.py:125 audit (keys=6, no verdict/escalate/confidence)",
        why_not_static="nearest audit surface has none of the three fields"),
    "RT-NEW-02": dict(
        cls="impl_needed",
        what_missing="drift_alarm==true + action=='soft_downweight' + silent_pass==0",
        who="模块14 owner: add drift detector (EWMA/CUSUM), soft-downweight action, silent-pass counter",
        hook="track_a/checkpoints.py:125 audit (drift_alarm/soft_downweight/silent_pass tokens=0)",
        why_not_static="no drift detector/action surfaces exist"),
    "RT-U-17": dict(
        cls="live_needed",
        what_missing="max_pairwise_p50_diff_ms<=5 at F=550k + serialize_count==256",
        who="human: authorize 550k; 模块14 owner: add publish-flat/serialize_count surface",
        hook="cui/root/tree.py:752 CUI-E-225 guard; cui/constants.py:29 SHARD_COUNT_FIXED",
        why_not_static="F=550k unauthorized; publish-flat/serialize_count symbols=0 (measured only 1k/10k/70k builds)",
        secondary="impl_needed (publish-flat surface)"),
    "RT-U-18": dict(
        cls="live_needed",
        what_missing="rss_peak<=1024MB / merge_mem<=150MB / (time<=600s or CUI-E-225) / lost_entries==0 at F=550k",
        who="human: authorize the 550k window; then run the guarded build under the adapter",
        hook="cui/root/tree.py:752 guard (live=True); cui/constants.py:41-43 gates",
        why_not_static="the clause explicitly requires the 550k window; 70k is measured but is not the clause"),
    "RT-U-19": dict(
        cls="human_needed",
        what_missing="(restore_success==1 or err_9xx==1) — product returns CUI-E-202 (2xx class), scenario requires 9xx",
        who="f38 owner + human: rule the error-code class drift (scenario vs implementation) before any re-judge",
        hook="cui/errors.py:47 CUI-E-202; track_b/cas.py:285-499 raise sites; cui/api.py:1204 restore",
        why_not_static="measurement is complete and stable; the gap is a deliberate un-ruled spec/impl drift",
        secondary="impl_needed (if ruling = change error class)"),
    "RT-U-20": dict(
        cls="impl_needed",
        what_missing="measured_rto<=bound + sa_recomputed==true + self_reported_metric_used_for_gate==false + metric_forgery_accepted==0",
        who="模块14 owner: add measured RTO/SA recompute surface + acceptance gate that ignores self-reported metrics",
        hook="cui/api.py:1204 restore (receipt keys lack rto_ms); forged metrics already ignored (echoed=False)",
        why_not_static="forgery is ignored, but no measured-RTO/SA/gate surface exists to evaluate the clauses",
        secondary="live_needed (if RTO/SA must be measured under a disaster window)"),
}

O3_NOTE = dict(
    cls="live_needed",
    what_missing="live injection executor not wired (registry kind=live -> UNDECIDABLE(live_injection_executor_not_wired))",
    who="模块14/runner owner: implement the live injection executor; human: authorize the live window (out of this batch)",
    hook=".trae/specs/f38-cui-panguan-system/scenarios/oracles/registry.py:243 (live gate); scenarios/runner.py; b_destructive.yaml / b_scenarios.yaml / refine/b_u_01_05.yaml / refine/b_u_06_08.yaml",
    why_not_static="B-DES/B-SCN/B-U cases are destructive/scenario injections by design; static execution would not be the clause",
)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args(argv)
    out_dir = os.path.abspath(args.out_dir)

    t0 = time.monotonic()
    with open(os.path.join(out_dir, "registry_matrix.json"), "r", encoding="utf-8") as fh:
        matrix = json.load(fh)
    with open(os.path.join(out_dir, "probe_digest.json"), "r", encoding="utf-8") as fh:
        digest = json.load(fh)
    if time.monotonic() - t0 > 30:
        raise RuntimeError("STALL/step_deadline_exceeded loading inputs")
    _progress("inputs_loaded", rows=matrix["total"])

    probes = digest.get("probes") or {}
    rows = matrix["rows"]
    ready = [r for r in rows if r["fixture_ready"]]
    non_ready = [r for r in rows if not r["fixture_ready"]]

    out = []
    problems = []
    seen = set()
    for r in non_ready:
        cid = r["case_id"]
        if cid in seen:
            problems.append("duplicate_non_ready_case:%s" % cid)
            continue
        seen.add(cid)
        rec = C.get(cid)
        if rec is None:
            if r["phase"] == "O-3":
                rec = dict(O3_NOTE)
            else:
                problems.append("unclassified_non_ready:%s" % cid)
                continue
        probe = probes.get(cid) or {}
        out.append({
            "case_id": cid,
            "assertion_id": r["assertion_id"],
            "phase": r["phase"],
            "kind": r["kind"],
            "registry_verdict": r["verdict"],
            "class": rec["cls"],
            "secondary_class": rec.get("secondary"),
            "missing_clauses": r.get("missing_clauses") or probe.get("missing_clauses") or [],
            "what_missing": rec["what_missing"],
            "who_must_act": rec["who"],
            "existing_impl_hook": rec["hook"],
            "why_not_static_now": rec["why_not_static"],
            "evidence_path": r.get("probe_path"),
            "probe_observation_occurred": (probe.get("observation_occurred")
                                           if probe else r.get("probe_observation_occurred")),
        })

    # ready rows must not be classified
    for r in ready:
        if r["case_id"] in C:
            problems.append("classified_but_ready:%s" % r["case_id"])

    counts = {}
    for o in out:
        counts[o["class"]] = counts.get(o["class"], 0) + 1
    phase_counts = {}
    for o in out:
        phase_counts.setdefault(o["phase"], {})
        phase_counts[o["phase"]][o["class"]] = phase_counts[o["phase"]].get(o["class"], 0) + 1

    static_now = [o["case_id"] for o in out if o["class"] == "static_now"]
    result = {
        "generated_by": "test_reports/s5_parallel_20261113/f38_expansion/gen_expandable.py",
        "source_matrix": os.path.join(out_dir, "registry_matrix.json"),
        "source_probe_digest": os.path.join(out_dir, "probe_digest.json"),
        "definition": {
            "static_now": "all required clauses producible now with existing implementation; no product change/live/ruling",
            "impl_needed": "required clause needs a new product/report surface (module-14 owner)",
            "live_needed": "required clause needs live/dev/CDP/real-load/550k execution window",
            "human_needed": "required clause needs a human/owner ruling before implementation",
        },
        "rows_total": len(rows),
        "ready_rows": len(ready),
        "non_ready_rows": len(non_ready),
        "classified_rows": len(out),
        "class_counts": counts,
        "phase_class_counts": phase_counts,
        "static_now_count": len(static_now),
        "static_now_ids": static_now,
        "problems": problems,
        "entries": out,
    }
    with open(os.path.join(out_dir, "expandable.json"), "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)

    _progress("done", non_ready=len(non_ready), classified=len(out), static_now=len(static_now))
    print(json.dumps({
        "rows_total": len(rows), "ready_rows": len(ready), "non_ready_rows": len(non_ready),
        "classified_rows": len(out), "class_counts": counts,
        "static_now_count": len(static_now), "problems": problems,
    }, ensure_ascii=False, indent=2))
    return 0 if not problems and len(out) == len(non_ready) else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"error": "%s:%s" % (exc.__class__.__name__, exc)}, ensure_ascii=False))
        sys.exit(1)
