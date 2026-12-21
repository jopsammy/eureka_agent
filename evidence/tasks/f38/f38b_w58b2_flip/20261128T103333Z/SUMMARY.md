# W58-B2 evidence index (flip map)

run_dir: `test_reports/f38/f38b_w58b2_flip/20261128T103333Z/`
claim ceiling: **model-conditional**; not product-ready / not closed; final acceptance = human.

## instrument / code
- `w58b2_lib.py`  — fast vectorised exact DP (O(C·n·(d+1))), inclusive loss, crash sim,
  per-replicate bootstrap, Wilson CI, qhat/proxy, null. READ-ONLY reuses v4 risk_family.
- `validate_dp.py` → `dp_validate.log` — fast DP vs W54 proven `dp_place` + brute force:
  **400 cases, 0 mismatch, VERDICT PASS**.
- `run_w58b2.py` — passes: spike (per r) / shapes / cvcurve / sens / proxy / det.
- `analyze.py`, `final_det.py` — analyses.

## results (raw)
- `results_spike_r{10,30,50,200}.json` — spike grid MC (per-cell null, R_EV=400, R_TRAIN=80).
- `results_det.json` — **deterministic expected** opportunity/realisation (no MC noise) full d-grid.
- `results_shapes.json` — pareto + cluster (per-cell null).
- `results_cvcurve.json` — CV→opportunity dense curve (MC, d=3).
- `results_sens.json` — density ρ0∈{0.05,0.10,0.20} sensitivity.
- `results_proxy.json` — estimator-bottleneck vs observability σ∈{0.1,0.3,0.5,1.0} (MC).

## analyses
- `final_det_summary.json` — definitive deterministic tables, region tally, d* drift.
- `analysis_summary.json`, `analysis_console.txt` — MC analyses.

## red-before-green (5 pairs)
- `redgreen.py`, `redgreen_result.json`, `RED.log`, `GREEN.log` — 5/5 all_ok.
  P1 (REQUIRED): "opportunity⇒realisation" RED raised.

## independent recompute (different implementation; §8-6)
- `indep_recompute.json` — independent agent; did NOT run the runner; verified CV exact,
  DP optimality (max abs diff 0.0), deterministic expected opportunity, P1 counterexample.
  Finding: MC R=400 has up to ~4pp finite-sample noise → deterministic expected used as headline.

## runtime / wall
- `runtime_*.json` — each pass elapsed, wall_ok, RSS (~40MB). All single-run ≤ ~42s, ≤5min.

## frozen files untouched (verify by mtime)
- v2/v3/v4, PREREG_W58.md, NEXT_ROUND_SPEC_W58.md — not modified (read-only imports).
