# E2b — Gate Ledger (post-AR1 treatment_v2)

- **Experiment**: E2b (AR1 streaming-cancel + M4 equal seeds + AEP scale_events)
- **Baseline**: pristine `opencode` 1.19.0, sha256 `bb731f311416df16691fa16763eb87657c4a5f5f3bcff5202718c416e8f7ab1a`
- **Treatment**: `e2b/treatment_v2/*` (post-AR1). `e2/treatment/*` is **SUPERSEDED** (pre-AR1, `turns_failed` 158–170) and is **not** used.
- **Model policy**: deepseek / `deepseek-flash`; `v4pro_hits_allowed = 0`; no other model id appears in this report.
- **Thresholds**: read verbatim from `e2b/threshold_manifest.json` — not re-derived here.
- **Statistical scope**: M1 W1 n=20 (5 latency samples recorded in JSON), M1 W2 n=10 (5 recorded); M2 n=3 reps; M3 single per N; M4 one seed-set of 4 sessions; AEP/SEM pass-fail; N=50/100 scale = single rep each.
- **N scale provenance (round 2)**: the first sweep `e2b/scale/**` is **SUPERSEDED_WINDOW_MISMATCH** (arms/cases used different steady windows) and is not judged. The judging input is `e2b/scale_lfl/**`: auto-shard capacity fix (`n_shards = max(2, ceil(N/16)+1)`, cap 16), **identical** `--steady-ms 45000 --warmup-ms 1000 --drain-ms 8000 --poll-ms 200 --max-api-calls 3000` in every cell. **Tier B** = `e2b/scale_lfl2/**` (A0 steady, `--warmup-ms 15000`); its STALL units and `scale_lfl/_probe_warm15` are instrument/warmup trials, not judged. `e2b/verdict.json.n_scale` still carries the earlier `BLOCKED(resource)` declaration (`evidence_status=unverified_declaration`); it is **not** modified here. The N rows below are capacity measurements with **no threshold gate** and **no extensibility claim**.

| ID | Gate | Threshold (source) | Observed (decisive) | Status |
|----|------|--------------------|---------------------|--------|
| G0 | Procedure / mtime ordering | prereg.mtime < baseline.start; baseline.end < manifest.mtime < fixed.start (`threshold_manifest.mtime_gate`) | prereg `1794383976152` < baseline start `1794383985348`; baseline end `1794384339514` < manifest `1794384354893` < fixed start `1794385607321` | **PASS** |
| G1 | A_main_kernel W1 | treat p50 ≤ **291.72 ms** (`A_main_kernel.W1.require_treat_p50_ms_le`) | **95.5 ms** (ratio 0.3274; **3.98× faster**) | **PASS** |
| G2 | A_main_kernel W2 | treat p50 ≤ **367.12 ms** (`A_main_kernel.W2`) | **223.0 ms** (ratio 0.6074; **1.75× faster**; AR1 fix = 9.11× vs E2 2032.5 ms) | **PASS** |
| G3 | throughput_queue W1 | treat cps ≥ **1.247** (`throughput_queue.W1.require_treat_cps_ge`) | **44.07 turns/s** (effective 132.2 events/s; cps 38.88×) | **PASS** |
| G4 | throughput_queue W2 | treat cps ≥ **1.98** (`throughput_queue.W2`) | **23.20 turns/s** (effective 116.0 events/s; cps 12.89×) | **PASS** |
| G5 | memory_per_session W1 | mem[N] ≤ threshold: N20 **1.208**, N50 **1.1618**, N100 **1.0** MB/session | N20 **0.286**, N50 **0.117**, N100 **0.060** MB/session — all under | **PASS** |
| G6 | crash_recovery W1 | affected ≤ base **1.0** AND fail_closed AND recovery_bounded AND total_sessions == **4** | affected **0.50** (2/4 ≤ 4/4); fail_closed **true**; recovery_bounded **true**; total **4 == 4** | **PASS** |
| G7 | AEP (fixed + adaptive) | 9 keys all PASS incl. `aep_scale_events` | fixed **9/9**, adaptive **9/9** | **PASS** |
| G8 | SEM W2 | 3/3 reps pass (registered deviations not failures) | **3/3 pass**; equivalent on `seq_gapless`; text/terminal/event/tool differ as registered deviations | **PASS** |
| G9 | N=50 / N=100 like-for-like capacity evidence | no N threshold exists in the frozen manifest (`n_scale.N_measured=[20]`); capacity evidence only | auto-shards: N=50 → **5 shards / cap 80**, N=100 → **8 shards / cap 128**, `covers_n=true`; **blocking shard-down = 0** (prev `n_shards=2`, 200 HTTP errors/case, `EUREKA_SHARD_DOWN` 166/200 + 175/200); AEP fixed **9/9** at **5 shards**; all 8 Tier A cells share identical params; Tier B (A0 steady, warmup 15 s) W1 37.13→35.62 cps (−4%), W2 N=100 15.47 cps (W2 N=50 + baselines UNDECIDABLE) | **CAPACITY_FIXED** |
| G9a | N=50 (W1 and W2), like-for-like | capacity point; baseline collapsed/floor → no exceed | W1 baseline **0.2667 cps** (12 turns) → fixed **17.978 cps** (809), ratio **67.4×**, `baseline_collapsed=true`; W2 baseline **0.1556 cps** (7 turns) → fixed **8.800 cps** (396), ratio **56.6×**, `baseline_collapsed=true`. Both ratios `denominator_floor_or_collapsed=true` | **NO EXCEED CONCLUSION** |
| G9b | N=100 (W1 and W2), like-for-like | capacity point; baseline collapsed/floor → no exceed | W1 baseline **0.1111 cps** (5 turns) → fixed **17.533 cps** (789), ratio **157.8×**; W2 baseline **0.0222 cps** (1 turn) → fixed **9.067 cps** (408), ratio **408×**. Both `baseline_collapsed=true` and `baseline_floor=true`; ratio is a lower bound only. Fixed `turns_failed` 209/260 disclosed | **NO EXCEED CONCLUSION** |

## Reading the ledger

- **G9 = `CAPACITY_FIXED`, not `PASS`.** The round-2 like-for-like cells share identical 45 s params and prove the capacity fix (`covers_n=true`, blocking `shard_down=0`, AEP 9/9 at 5 shards). They have no threshold in the manifest and are **capacity points**, not a scalability curve. Tier B (A0 steady, warmup 15 s) adds the warm plateau (W1 37.13→35.62 cps, −4%) and keeps 4 UNDECIDABLE units (W2 N=50 + both baselines) as UNDECIDABLE.
- **The first sweep `e2b/scale/**` is `SUPERSEDED_WINDOW_MISMATCH`.** It mixed steady windows (20/30/60 s), so its ratios (W1 63.1× / 1892×; W2 9.5× / 78×) are not used. Kept on disk for traceability.
- **Like-for-like baselines still collapse.** All four baseline cells satisfy `baseline_collapsed` (cps < 1.0: W1 0.2667 / 0.1111; W2 0.1556 / 0.0222) and the two N=100 cells also satisfy `baseline_floor` (turns ≤ 5). Ratios W1 **67.4× / 157.8×**, W2 **56.6× / 408×** carry `denominator_floor_or_collapsed=true` — **not** exceed results and **not** a scaling conclusion.
- **Turn failures are disclosed, not zero.** Baseline `turns_failed=0`; fixed arms are 78 / 209 (W1 N=50/100) and 73 / 260 (W2 N=50/100). All cases PASS with `in_flight_at_end=0`; the counts do not enter `cps`.
- **n=1 at N=50/100** → no CI, no dispersion, no p-values.
- **G3/G4 use cps** because that is what the frozen manifest gates on. The **design-primary** M2 quantity is `effective_events_per_s` (W1 **5.22×**, W2 **4.42×**). Both are true measurements of different things; the report never conflates them.
- **G5 note**: the M3 lightweight RSS probe did measure N=20/50/100 (`samples_n=120`). This is separate from the M1/M2 closed-loop load sweep. The baseline N=100 value is negative (−0.706 MB/session) = **measurement noise**, not a real memory reduction.
- **G7/G8 are invariant/pass-fail**, not statistical effect sizes. No p-values are implied.
- **Holm / p-values**: not reported — every test cell has **n < 6** (M1 n=5 recorded samples; M2 n=3 reps; M3/M4/AEP/SEM single-measurement or invariant pass-fail). Per owner policy this is a deliberate omission, not a failed correction.

