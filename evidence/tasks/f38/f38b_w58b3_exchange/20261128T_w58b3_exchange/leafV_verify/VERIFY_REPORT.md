# W58-B3 Leaf V — Independent Recompute Report

## Method (one line)
Re-implemented from scratch (stdlib+numpy only, **no import of harness_w58b3 / any bench module**): shape generators, crash model `p_i=0.01·h_i/mean(h)` (clip .99), inclusive coverage `covered[i]⇔i∈[0,d−1]∨∃a∈sel:a≤i≤a+d`, Wilson LB (z=1.95996…), and a self-contained O(C·n²) exactly-m DP; κ=ρ_S−ρ_q, κ/ρ=κ/ρ_S·100%.

## DP self-validation → PASS
- Brute force n≤8: **166 cases, 0 fails**, max_abs_err=3.6e-15.
- Medium-n vs a *structurally different* triple-loop dp-table DP: **137 cases, 0 fails**, max_abs_err=0.0.
- Coverage semantics self-check (covered_mask vs direct per-step def): pass (0 mismatch).
- seeds: shape=101; crash=20261128 (common random numbers across cells); R=5000; n=400; events≈20000.

## 9-cell results (n=400, target Wilson-LB ≥ 0.90)

| shape | d | C_S | C_q | ρ_S | ρ_q | κ/ρ(%) | lb_S | lb_q |
|-------|---|-----|-----|-----|-----|--------|------|------|
| A | 1  | 178 | 163 | 0.4450 | 0.4075 | 8.43  | 0.9019 | 0.9003 |
| A | 10 | 32  | 29  | 0.0800 | 0.0725 | 9.38  | 0.9084 | 0.9020 |
| A | 50 | 6   | 6   | 0.0150 | 0.0150 | 0.00  | 0.9004 | 0.9242 |
| C | 1  | 186 | 162 | 0.4650 | 0.4050 | 12.90 | 0.9622 | 0.9007 |
| C | 10 | 33  | 29  | 0.0825 | 0.0725 | 12.12 | 0.9622 | 0.9058 |
| C | 50 | 7   | 6   | 0.0175 | 0.0150 | 14.29 | 0.9998 | 0.9404 |
| D | 1  | 188 | 123 | 0.4700 | 0.3075 | 34.57 | 0.9250 | 0.9002 |
| D | 10 | 34  | 22  | 0.0850 | 0.0550 | 35.29 | 0.9878 | 0.9034 |
| D | 50 | 7   | 4   | 0.0175 | 0.0100 | 42.86 | 0.9998 | 0.9041 |

## Deviation note (self-computed only; no main-runner values available)
- Direction is plausible: contiguous clusters (D) → largest q-advantage (35–43%); scattered small-r spike with large d (A,d=50) → ≈0. Structure monotonically consistent.
- Some `lb_S` overshoot 0.90 (e.g. C d=1/d=10 ≈0.962, D d=50 ≈0.9998) — this is the frozen "first m whose exactly-m optimal weighted placement reaches target" definition jumping when a high-hazard cluster enters the coverage window; a property of the frozen κ definition, not a DP defect. A main runner with identical semantics should reproduce it.

## Three-valued status
- Computation: **已闭合** (9/9 cells computed; DP validations passed). Claim ceiling: **model-conditional** (not product/causal).

## Evidence
- `verify_indep.py` (implementation), `verify_results.json` (full results + seeds + command).
- Recompute: `python "...\leafV_verify\verify_indep.py"` (ran 2.28s; internal 280s deadline).
