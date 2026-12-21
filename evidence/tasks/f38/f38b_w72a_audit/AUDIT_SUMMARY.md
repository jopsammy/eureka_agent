# W72-A apparatus & confound audit — summary

- audited claim set: scale-law v5 (`modules/模块14_崔判官系统/bench/f38b/v5/w72a/scale_model.py`).
- selected evidence: `test_reports/f38/f38b_w72a_scale/20261201T064551Z/`.
- this dir: `test_reports/f38/f38b_w72a_audit/`. Read-only import of v5; scripts wrote only here.
- all probe scripts have in-script deadline (<=110s), fixed seeds, three-valued notes; no closure claim.

## 1. streaming memory (audit_mem.json) — PASS
- L=1e7 single `run_session_mc`: peak RSS delta **+1.02 MB**, python tracemalloc peak **0.633 MB**.
- L=1e6: +3.82 MB / 0.993 MB. L ratio 10x but py-peak ratio **0.64** => streaming, not O(L).
- O(L) reference would be ~80 MB (8 B/step). No full-sequence storage found. claim 5 (streaming O(1)) holds.

## 2. independent Fano (audit_fano.json) — reproduces, but W-tuned
- independent per-step Bernoulli (own RNG): W=20 fano = 1.96 / 2.08 / 2.04 at L=1e5/1e6/1e7 (~2.05).
- strong W sensitivity: W=10 -> 1.42–1.48; W=50 -> 3.6–3.9. analytic Fano(W)=1+W*Var(h)/E[h] (slope 0.0584).
- "Fano≈2.05" pins W=20; it is not a scale-invariant statistic. Claim 1's Fano is real but **W-selected**.
- "no burst": i.i.d. within region => autocorr 0 by construction; `fault_stats` computes ac but never returns it (unmeasured). Fair as a model fact, not an empirical check.

## 3. seed sensitivity (audit_seed_cvar.json) — N* stable
- fresh seeds: block A N*=**2002**, block B N*=**3032** (main: 2.7e3) — all inside 2–5e3.
- Spearman A=0.94, B=0.90 (5pt); rel_adv saturates ~0.18–0.20 after 1e4 (flat, with rank inversions 1e5>1e6).
- O_exp advantage paired CI all >0 and significant: 1e3 +0.19, 1e4 +1.69, 1e5 +1.79, 1e6 +1.77, 1e7 +1.82.

## 4. R-assumption (audit_R.json) — hypothesis REFUTED (advantage does NOT vanish)
- fixed_R64: adv 0.174 / 0.201 / 0.183 at L=1e4/1e5/1e6.
- R=L/1000 (region_len=1000 fixed): 0.215 / 0.215 / 0.202 — **flat**.
- R=L/100 (region_len=100 fixed): 0.189 / 0.190 / 0.186 — **flat**.
=> R-cap is NOT the driver; advantage robust to R growth once region_len > spacing (~20).

## 5. hazard-family confound (audit_hazard.json) — DOMINANT CONFOUND
mean held at 0.068, only the hot/cold gap shrinks (L/R fixed):
- extreme (.005/.131): adv **0.174 / 0.182**
- moderate (.030/.106): 0.038 / 0.048
- mild (.050/.086): -0.024 / 0.008
- near-uniform (.065/.071): -0.051 / -0.001
=> the ~19% is driven by the extreme bimodal separation (h_hi/h_lo≈26x), **not by scale**.

## 6. CVaR transient vs reversal (audit_seed_cvar.json) — real, not seed noise
paired bootstrap CI of (struct − qhat), >0 = qhat better:
- 1e3 **+0.111 [0.055,0.175]** qhat better (sig)
- 1e4 **+1.499 [1.283,1.693]** qhat better (sig)
- 1e5 **-2.031 [-2.861,-1.286]** struct better (sig)
- 1e6 -3.299 [-4.51,-2.27]; 1e7 -3.716 [-5.19,-2.27] struct better.
=> "brief mid-scale dominance then reversal" is genuine signal; "no stable qhat win" holds.

## 7. red-first validity (audit_redfirst.json) — 6/6 reproduce, 3/6 genuine
- reproduced 6/6; floor L=100: all 4 strategies identical exactly (region_len=10 < spacing 20).
- R1 `O_cov q>struct`: S-stride O_cov==1.0 exactly (S=d+1=20) and cov<=1 => impossible => construction self-consistency, not falsifier.
- R2/R6: floor identity q==s==o by construction => self-consistency.
- genuine falsifiers: **R3 (O_exp growth), R4 (CVaR reversal), R5 (overdispersion control)**.

## 8. implementation bug scan (audit_bugs.json)
- inclusive loss: unit test faults [0,5,19,20,21,40] -> losses [0,5,19,0,1,0], sum=25, cov=6/6. **correct**.
- structural_spacing = sqrt(2*13.6/0.068) = **20.0 = d+1** exactly (d=19 inclusive). consistent.
- `analytic_objectives` L507–513: `inv_s` computed then **unconditionally overwritten** by `1/s_eff` (dead branch). density only; O_exp/O_cov/O_cvar unaffected. confirmed equal=0.04144458.
- `fano_ok = any(...)` not `all(...)` (run_scale L275): weak apparatus gate.
- price rounding `S=max(1,round(s))`, density `ceil(ell/s)`: self-consistent for constant S; variable-S qhat placement is an approximation (lazy checkpoint grid), noted not fatal.

## Verdict
- Narrow claim (qhat beats structural by ~19–20% at large N under THIS extreme hazard; approaches oracle): **robust / HIGH**.
- "monotone scale law, N*≈2.7e3, power-law exponent −1.63, 10^8→20.6% growth": **LOW** — it is a floor→plateau threshold (at region_len≈spacing) plus a magnitude set by hazard separability; scale L does not drive the magnitude, and R-cap is not required. The 10^8≈20.6% equals the overdispersion ceiling (ceiling_rel=1.963/9.5=0.2066), not simulated growth.
- dominant confound = hazard-family separation; secondary = Fano W-tuning and trichotomy of red-first (only 3/6 genuine).
