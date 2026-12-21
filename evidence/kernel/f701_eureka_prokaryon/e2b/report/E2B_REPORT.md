> **SOFT 更正（2026-11-11）**：
> **(SOFT-1)** `superseded` 正确集合 = `e2b/treatment/*`（pre-AR1，real_loop `turns_failed` 170/169/158）+ `e2/treatment/*`（E2 旧轮，整体 superseded）+ `e2b/scale/**`（首轮 N 扫描，`SUPERSEDED_WINDOW_MISMATCH`）；判定只用 `e2b/treatment_v2/*` + `e2b/scale_lfl/**`（本轮 like-for-like 有效件）。
> **(SOFT-2)** `e2b/baseline/sem_r*` 是 post-manifest 的 **BLOCKED(resource)** 臂（avail 6133.0/6110.1/6114.0 MB < 6144，无数据）；SEM 基线复用 **E2 `e2/baseline/sem_r1..3`**（同 pristine 二进制、同 prompts）。
> **(SOFT-3)** M4 selfcheck `instance_not_shared_kernel` 明细自相矛盾 → 登记 **D-T2 候选**；隔离由 `killed_pid_not_shared_kernel` 与 owner 校验支撑，`shared_pids` 字段仅供参考。
> 详见 `E2B_CORRECTIONS.md`。

# E2b — Eureka Prokaryon throughput / latency / recovery report (post-AR1)

> **Round**: E2b (supersedes the E2 report; does **not** overwrite E2).
> **Treatment**: `e2b/treatment_v2/*` — AR1 streaming-cancel applied, M4 equal seeds (4), AEP `scale_events` counter (build A1.2). **Plus** `e2b/scale_lfl/**` for the round-2 like-for-like N=50/100 capacity points (auto-shard capacity fix), and `e2b/scale_lfl3/**` for the P1 capacity/readiness + D-T2 probe-reuse fix (§3.6).
> **Baseline**: pristine `opencode` 1.19.0 (npm), sha256 `bb731f311431…f7ab1a`, `dev_tree_used=false`.
> **Model**: `deepseek/deepseek-flash` only; no other model id appears in this report.
> **Owner**: E2B-REPORT (statistics & reporting). Thresholds, verdicts and evidence are **not** re-judged here — only aggregated.

---

## 0. Superseded artifacts, judged inputs, and source hygiene

### 0.1 Two distinct superseded trees (do not merge them)

| Path | What it is | Status |
|---|---|---|
| `e2b/treatment/*` | **pre-AR1** (real_loop `turns_failed` 170/169/158; AR1 streaming-cancel not applied) | **SUPERSEDED** by `e2b/treatment_v2/*`; kept on disk, not judged |
| `e2/treatment/*` | **E2-era** treatment (older round) | **SUPERSEDED** overall; kept on disk, not judged |

### 0.2 Other superseded artifacts

- `e2/report/E2_REPORT.md`, `E2_REPORT.html`, `E2_REPORT_v1.html` (v1 used cps-only axes), `E2_REPORT_v2.md`, `E2_GATES.md`, `E2_CORRECTIONS.md` → **SUPERSEDED**.
- `e2/stats/e2_stats.json`, `e2_stats_corrected.json`, `e2_w1m2_recompute.json` → **SUPERSEDED**.
- `e2/report/charts/*.png` → **SUPERSEDED** by `e2b/report/charts/*.png`.
- **`e2b/scale/**` (entire first N=50/100 sweep) → **SUPERSEDED_WINDOW_MISMATCH**. The two STALL cells (`w1_n50_base`, `w1_n100_fixed`) were replaced by same-round `_b` reruns, but the whole tree still mixed steady windows across arms (e.g. 30 s vs 60 s), so no N=50/100 pair in it is like-for-like. Kept on disk for traceability; **not judged**. Replaced by `e2b/scale_lfl/**` (round 2, auto-shard capacity fix, identical params in every cell).

The machine-readable list is in `e2b/stats/e2b_stats.json → superseded`.

### 0.3 Judged inputs (whitelist)

```
e2b/treatment_v2/*
e2b/scale_lfl/lfl_w1_n50_base    e2b/scale_lfl/lfl_w1_n50_fixed
e2b/scale_lfl/lfl_w1_n100_base   e2b/scale_lfl/lfl_w1_n100_fixed
e2b/scale_lfl/lfl_w2_n50_base    e2b/scale_lfl/lfl_w2_n50_fixed
e2b/scale_lfl/lfl_w2_n100_base   e2b/scale_lfl/lfl_w2_n100_fixed
e2b/scale_lfl/aep_fixed_n50
e2b/scale_lfl3/w1_n50_base    e2b/scale_lfl3/w1_n50_fixed_d
e2b/scale_lfl3/w1_n100_base   e2b/scale_lfl3/w1_n100_fixed_d
e2b/scale_lfl3/w2_n50_base    e2b/scale_lfl3/w2_n50_fixed
e2b/scale_lfl3/w2_n100_base   e2b/scale_lfl3/w2_n100_fixed
```

The `e2b/scale_lfl3/**` eight units are the **P1 + D-T2 fix round** (§3.6). Its predecessor units in the same tree are `PROCESS_STEP` (not judged); `e2b/scale_lfl/**` and `e2b/scale_lfl2/**` are **SUPERSEDED for the P1/D-T2 judgement only** — their §3.4/§3.5 historical readings are kept, not rewritten.

The entire first sweep `e2b/scale/**` is **not** judged (`SUPERSEDED_WINDOW_MISMATCH`, see §0.2). Recorded in `e2b_stats.json → judged_inputs`.

### 0.4 SEM baseline source (SOFT-2)

`e2b/baseline/sem_r1..3` exists only as a **BLOCKED(resource)** arm — preflight `avail` 6133.0 / 6110.1 / 6114.0 MB < 6144 MB, so no SEM rows were produced. The SEM comparison therefore reuses the **E2 pristine baseline** `e2/baseline/sem_r1..3` (same `opencode` 1.19.0 binary, same 4 prompts, same extended profile). Recorded in `e2b_stats.json → sem_source` and in `sem_compare_r{1,2,3}.json`.

---

## 1. Headline (per workload — W1 and W2 are never merged)

| Workload | Metric | Baseline | Treatment (v2) | Result |
|----------|--------|----------|----------------|--------|
| **W1 (fake)** | M1 stop latency p50 | 380.0 ms | **95.5 ms** | **3.98× faster** |
| **W1 (fake)** | M2 throughput — cps headline | 1.133 turns/s | **44.07 turns/s** | **38.9×** (cps口径, N=20) |
| **W1 (fake)** | M2 throughput — design primary | 25.33 events/s | **132.2 events/s** | **5.22×** (`effective_events_per_s`, N=20) |
| **W1 (fake)** | M3 memory / session | see §2.3 | all under threshold | **within bound** (N=20/50/100) |
| **W1 (fake)** | M4 affected ratio | 4/4 = 1.0 | **2/4 = 0.5** | **halved**, fail-closed |
| **W2 (real flash)** | M1 stop latency p50 | 390.5 ms | **223.0 ms** | **1.75× faster** (AR1 fix: 9.11× vs E2 2032.5 ms) |
| **W2 (real flash)** | M2 throughput — cps headline | 1.8 turns/s | **23.2 turns/s** | **12.9×** (cps口径, N=20) |
| **W2 (real flash)** | M2 throughput — design primary | 26.27 events/s | **116.0 events/s** | **4.42×** (`effective_events_per_s`, N=20) |
| **W2 (real flash)** | SEM | — | — | **3/3 pass** (baseline reused from E2) |

### 1.1 N headline (capacity points — NOT an extensibility curve)

> **SUPERSEDED_WINDOW_MISMATCH.** The table below is the **first** N sweep (`e2b/scale/**`), which mixed steady windows across arms. It is retained for traceability only. The round-2 like-for-like result (same 45 s params, auto-shard capacity fix) is **§3.4**; the post-fix P1/D-T2 capacity result is **§3.6**; only those tables are judged.

| Workload | N=20 | N=50 (superseded) | N=100 (superseded) |
|---|---|---|---|
| **W1 (fake)** cps | **38.9×** (1.133 → 44.07) | 63.1× (0.533 → 33.67; window 30 vs 60 s) | baseline collapsed (0.0167 cps); 1892× is a denominator artefact |
| **W2 (real flash)** cps | **12.9×** (1.8 → 23.2) | 9.5× (0.8 → 7.63; baseline very low) | 78× (0.133 → 10.4); baseline collapsed; fixed arm depressed by 2224 `turns_failed` |

> **分母崩塌时比值不作扩展性结论.** Old N=50/100 baselines are very low (0.8 / 0.133 cps W2; 0.533 / 0.0167 cps W1) and their windows differ. The round-2 like-for-like baselines still collapse (< 1.0 cps), so even the §3.4 ratios (W1 67.4× / 157.8×; W2 56.6× / 408×) are **denominator-flagged** and are not throughput-scaling results. Each N is a **capacity point** only; cross-N cps is **not** a scaling curve.

---

## 2. Statistical summary

Bootstrap 95% CI: percentile, **10,000 resamples, seed `20261111`**, rep-block where ≥2 reps exist. Cliff's δ = P(baseline > treatment) − P(baseline < treatment) over all pairs. **p-values / Holm are not reported** because every cell has **n < 6** (see §2.7).

### 2.1 M1 — A_main_kernel (ms; lower is better)

| Workload | Arm | p50 | p95 | mean(recorded) | sd(recorded) | n recorded / total | bootstrap 95% CI (median) |
|---|---|---|---|---|---|---|---|
| W1 | baseline | 380.0 | 523.8 | 457.2 | 118.75 | 5 / 20 | [330.0, 634.0] |
| W1 | fixed | 95.5 | 170.9 | 105.8 | 49.65 | 5 / 20 | [44.0, 167.0] |
| W2 | baseline | 390.5 | 416.0 | 387.2 | 25.92 | 5 / 10 | [360.0, 425.0] |
| W2 | fixed | 223.0 | 279.9 | 248.8 | 31.25 | 5 / 10 | [214.0, 292.0] |

- **Ratio (baseline p50 / treatment p50)**: W1 **3.979×**, W2 **1.751×**. p95 ratio: W1 3.065×, W2 1.487×.
- **Cliff's δ**: W1 **+1.000 (large)**, W2 **+1.000 (large)** (δ>0 = baseline tends slower).
- **CI caveat**: only 5 of 20 (W1) / 5 of 10 (W2) latency samples are persisted in the JSON; the CI is computed over those recorded samples and is **indicative, not full-n**.

### 2.2 M2 — throughput / queue (higher is better)

| Workload | Quantity | Arm | Reps | mean | sd | ratio (T/B) | Cliff's δ |
|---|---|---|---|---|---|---|---|
| W1 | effective_events/s (primary) | baseline | 25.6, 25.4, 25.0 | 25.33 | 0.31 | — | — |
| W1 | effective_events/s (primary) | fixed | 132.0, 120.6, 144.0 | **132.2** | 11.70 | **5.218×** | −1.000 (large) |
| W1 | completed_turns/s (cps) | baseline | 1.2, 1.2, 1.0 | 1.133 | 0.115 | — | — |
| W1 | completed_turns/s (cps) | fixed | 44.0, 40.2, 48.0 | **44.07** | 3.90 | **38.88×** | −1.000 (large) |
| W2 | effective_events/s (primary) | baseline | 26.2, 26.6, 26.0 | 26.27 | 0.31 | — | — |
| W2 | effective_events/s (primary) | fixed | 117, 118, 113 | **116.0** | 2.65 | **4.416×** | −1.000 (large) |
| W2 | completed_turns/s (cps) | baseline | 1.8, 2.0, 1.6 | 1.80 | 0.20 | — | — |
| W2 | completed_turns/s (cps) | fixed | 23.4, 23.6, 22.6 | **23.20** | 0.53 | **12.889×** | −1.000 (large) |

- **Bootstrap 95% CI (rep-block, median)**: W1 effective baseline [25.0, 25.6], fixed [120.6, 144.0]; W2 effective baseline [26.0, 26.6], fixed [113.0, 118.0].
- **Queue depth max**: W1 baseline 20.0 → fixed **14.0** (15/14/13); W2 baseline 20.0 → fixed 20.0 (unchanged). W2 is real-provider-bound, not queue-bound, at N=20.
- **δ<0 = baseline tends lower** → treatment higher throughput. n=3 per arm → **very low power**; δ magnitude is reported for direction, not as a p-value.

### 2.3 M3 — memory per session (MB/session, RSS delta; lower is better)

| N | baseline | treatment (v2) | threshold | verdict |
|---|---|---|---|---|
| 20 | 0.208 | **0.286** | 1.208 | PASS |
| 50 | 0.162 | **0.117** | 1.1618 | PASS |
| 100 | −0.706 | **0.060** | 1.0 | PASS |

- `samples_n=120`, `sessions_created_total=100` (lightweight RSS probe, **separate** from the M1/M2 load sweep).
- **Baseline N=100 is negative (−0.706 MB/session) = measurement noise**, not a real memory reduction. Single measurement per N → no CI, no δ.

### 2.4 M4 — crash recovery (affected ratio; lower is better)

| Arm | affected | total | fail_closed | recovery_bounded | recovery elapsed |
|---|---|---|---|---|---|
| baseline | 4 | 4 | true | true | 10,240 ms (deadline 30,000 ms) |
| fixed (v2) | **2** | **4** | true | true | **47 ms** |

- Gate: affected ≤ base **AND** fail_closed **AND** recovery_bounded **AND** total_sessions equal (4) → **PASS**.
- Deterministic counts (4 seeds, 2 per shard); no CI / δ.
- **D-T2 candidate (SOFT-3)**: the selfcheck `instance_not_shared_kernel` detail reads `shared_pids=[3084, 19804, 23248] owners=[35672]` while `ok=true` — the field name reads as "our instance shares these kernel pids", but the check actually asserts the instance pid is **absent** from the shared-kernel pid set. Isolation is carried by `killed_pid_not_shared_kernel` (killed pid not in the shared set) plus the port-owner check (`pid_in_owner_tree=True`). `shared_pids` is informational only and is **not** a gate input; the M4 judgement uses only affected / fail_closed / recovery_bounded / total_sessions. Registered in `e2b_stats.json → data_quality`.

### 2.5 AEP — 9 invariants, fixed vs adaptive

| Arm | AEP-1 | AEP-2 | AEP-3 | AEP-4 | AEP-5 | scale_events | migration | oom | split_brain | total |
|---|---|---|---|---|---|---|---|---|---|---|
| fixed | P | P | P | P | P | P | P | P | P | **9/9** |
| adaptive | P | P | P | P | P | P | P | P | P | **9/9** |

`aep_scale_events` present in both. Adaptive AEP-4 relaxes `min_shards` to 1 (fixed = 2), still within bounds.

### 2.6 SEM — semantic alignment (W2, 3 reps × 4 prompts)

| Rep | owner verdict | seq_gapless | text / terminal / event / tool | honesty |
|---|---|---|---|---|
| r1 | **pass** | equal | differ → registered deviations | all true |
| r2 | **pass** | equal | differ → registered deviations | all true |
| r3 | **pass** | equal | differ → registered deviations | all true |

- Equivalent on `seq_gapless`. Text equal on non-tool prompts. The `f701_echo` tool sample triggers on the fixed arm only (baseline has no such tool) — registered deviation, not a failure.
- Baseline SEM reuses the **E2 pristine baseline** (`e2/baseline/sem_r1..3`); the E2b-owned baseline SEM arm `e2b/baseline/sem_r1..3` was **BLOCKED(resource)** with no data (see §0.4).

### 2.7 Multiple comparisons

`holm.reported = false`: every test cell has n < 6 (M1 n=5 recorded samples; M2 n=3 reps; M3/M4/AEP/SEM single-measurement or invariant pass-fail; N=50/100 n=1). Per owner policy, **p-values and Holm adjustment are deliberately not reported**. Direction is conveyed by ratio + Cliff's δ + CI, not by significance claims.

---

## 3. N scaling evidence (N=20/50/100) — capacity points, not a curve

> **Status**: §3.1–§3.3 describe the **first** N sweep (`e2b/scale/**`) and are marked **SUPERSEDED_WINDOW_MISMATCH** (arms/cases used different steady windows). They are kept for traceability only. **§3.4 is the current like-for-like judgement input** (`e2b/scale_lfl/**`, identical 45 s params, auto-shard capacity fix) and **§3.5 consolidates the capacity fix + Tier A/B like-for-like evidence** (Tier B = A0 steady, with 4 UNDECIDABLE units). **§3.6 adds the P1 capacity/readiness + D-T2 probe fix and its like-for-like re-test (`e2b/scale_lfl3/**`), which is the current `CAPACITY_FIXED_VERIFIED` evidence.** No threshold gate, no exceed claim, no extrapolation in any table.

### 3.1 Per-arm capacity table (raw, per case)

| W | N | arm | reps | cps (turns/s) | completed turns | steady window | events/s (window) | q_max | turns_failed |
|---|---|---|---|---|---|---|---|---|---|
| W1 | 20 | baseline | 3 (mean) | 1.133 | 5.67 | 5 s | 23.67 | 20 | 0 |
| W1 | 20 | fixed | 3 (mean) | **44.07** | 220.33 | 5 s | 225.80 | 14 | 0 |
| W1 | 50 | baseline | 1 | 0.533 | 16 | 30 s | 26.23 | 50 | 0 |
| W1 | 50 | fixed | 1 | **33.67** | 2020 | 60 s | 195.85 | 25 | 0 |
| W1 | 100 | baseline | 1 | 0.0167 | 1 | 60 s | 30.43 | 100 | 0 (23 harness errors) |
| W1 | 100 | fixed | 1 | **31.53** | 946 | 30 s | 176.57 | 50 | 0 |
| W2 | 20 | baseline | 3 (mean) | 1.80 | 9.00 | 5 s | 16.67 | 20 | 0 |
| W2 | 20 | fixed | 3 (mean) | **23.20** | 116.00 | 5 s | 98.00 | 20 | 0 |
| W2 | 50 | baseline | 1 | 0.80 | 24 | 30 s | 24.93 | 50 | 0 |
| W2 | 50 | fixed | 1 | **7.63** | 229 | 30 s | 37.60 | 50 | 312 |
| W2 | 100 | baseline | 1 | 0.133 | 4 | 30 s | 29.23 | 100 | 0 (100 errors) |
| W2 | 100 | fixed | 1 | **10.40** | 208 | 20 s | 54.65 | 48 | 2224 |

- N=20 rows are the mean of the 3 frozen reps (`e2b/baseline|treatment_v2/{fake,real}_loop_r1..3`); N=50/100 rows are **single reps** from `e2b/scale/*`.
- `warmup_ready_all=false` in every N=50/100 cell → each capacity point is a **lower bound on a warm system**.

### 3.2 Same-N ratios (with collapse and window flags)

| W | N | cps ratio | effective ratio | same steady window | baseline_collapsed | reading |
|---|---|---|---|---|---|---|
| W1 | 20 | **38.9×** | 5.22× | yes (5/5 s) | no (1.133 cps) | normal closed-loop comparison |
| W1 | 50 | **63.1×** | 6.69× | **no** (30 s vs 60 s) | **yes** (0.533 cps) | baseline very low; ratio not an extensibility result |
| W1 | 100 | **1892×** | 5.29× | **no** (60 s vs 30 s) | **yes** (0.0167 cps) | denominator collapse (1 turn in 60 s) |
| W2 | 20 | **12.9×** | 4.42× | yes (5/5 s) | no (1.80 cps) | normal closed-loop comparison |
| W2 | 50 | **9.5×** | 2.71× | yes (30/30 s) | **yes** (0.80 cps) | baseline measurable but very low |
| W2 | 100 | **78×** | 3.18× | **no** (30 s vs 20 s) | **yes** (0.133 cps) | collapse + fixed arm depressed (2224 `turns_failed`) |

### 3.3 Disclosure (required reading before quoting any N>20 number)

1. **Steady windows differ across N.** N=20 uses `steady_ms=5000`; N=50/100 use 20/30/60 s depending on the case (recorded per cell in `evidence.detail.window_s`). cps is a rate, but the window selection differs → **cross-N cps must not be read as a scaling curve**. Only same-N, same-window pairs are like-for-like; mismatches are flagged in §3.2 (`same_window=no`).
2. **Baseline collapse rule.** `baseline_collapsed = baseline cps < 1.0 turn/s`. All four N=50/100 rows qualify (W1 0.533 / 0.0167; W2 0.80 / 0.133). Under collapse the ratio is an arithmetic artefact of a near-zero denominator — it is reported for completeness and **never** as a throughput-scaling or "unbounded speedup" claim.
3. **W2 N=100 is additionally harness-depressed.** The fixed arm logged 2224 `turns_failed` and 200 HTTP-level failures whose dominant cause is **`EUREKA_SHARD_DOWN` (166/200 in probe log; 175/200)**, i.e. fixed-pool shard/lease placement at 100 concurrent sessions (n_shards=2 → ~32 lease slots) — NOT primarily local socket exhaustion (WinError 10048 appears only secondarily); baseline arm's `outcomes.aborted` = 64/192/51 is likewise disclosed, and the baseline 100 errors. Its 10.4 cps is a **lower bound under a degraded harness**, not a capacity ceiling.
4. **W1 N=100 baseline logged 23 connection-refused errors**, so part of the baseline collapse is instrument/provider side — precisely why the ratio is not usable as a result.
5. **n=1 at N=50/100** → no dispersion, **no CI** is reported at those N. N=20 is a 3-rep mean and keeps its rep-block CI in §2.2.
6. **No gate.** G9 is capacity evidence, not PASS/FAIL on an exceed claim. The frozen independent verdict (`e2b/verdict.json`) predates these runs and is **not** modified by this report.

> **⚠ SUPERSEDED_WINDOW_MISMATCH (2026-11-11, round 2).** Every cell in §3.1–§3.3 belongs to the first sweep `e2b/scale/**`; the pairs used different steady windows (30 s vs 60 s etc.) and are therefore **not like-for-like**. This whole table is retained for history only. The judged result is §3.4.

### 3.4 Like-for-like N scaling (round 2, capacity-fix) — same params, still no exceed claim

> **Status**: `LIKE_FOR_LIKE_MEASURED`. The auto-shard capacity fix (`n_shards = max(2, ceil(N/16)+1)`, cap 16; `target_sessions_per_shard=16`) removed the `n_shards=2` / `EUREKA_SHARD_DOWN` bottleneck of the first sweep. All eight cells below used **identical parameters**: `--steady-ms 45000 --warmup-ms 1000 --drain-ms 8000 --poll-ms 200 --max-api-calls 3000`, completion = closed-loop turns. Each unit writes `run_dir/shard_capacity.json` and `case_meta.shard_capacity`.

| Unit | shards | capacity | covers_n | turns | cps | turns_failed |
|---|---|---|---|---|---|---|
| `lfl_w1_n50_base` | 5 | 80 | true | 12 | 0.2667 | 0 |
| `lfl_w1_n50_fixed` | 5 | 80 | true | **809** | **17.978** | 78 |
| `lfl_w1_n100_base` | 8 | 128 | true | 5 | 0.1111 | 0 |
| `lfl_w1_n100_fixed` | 8 | 128 | true | **789** | **17.533** | 209 |
| `lfl_w2_n50_base` | 5 | 80 | true | 7 | 0.1556 | 0 |
| `lfl_w2_n50_fixed` | 5 | 80 | true | **396** | **8.800** | 73 |
| `lfl_w2_n100_base` | 8 | 128 | true | 1 | 0.0222 | 0 |
| `lfl_w2_n100_fixed` | 8 | 128 | true | **408** | **9.067** | 260 |

- **`turns_failed` 回源更正**：任务简报表格把 8 格都写成 0；回源 `M2LOOP.*.json → evidence.detail.turns_failed` 显示 **baseline 均为 0，fixed 为 78 / 209 / 73 / 260**。该字段不影响 `completed_turns` / `cps`（全部 8 案 `status=PASS`、`in_flight_at_end=0`），但本报告按实测值列出，不按简报写 0。
- **Same-params flag**: `same_params=true` for every cell, **verified from the 8 run `cmd.json` argv** (`metrics.N_SCALE_LFL.params.verified_from_cmd_json`); all steady windows are 45 s, so the same-N pair is window-comparable (unlike §3.1–§3.3).
- **`baseline_collapsed`**（baseline cps < **1.0** turn/s）: **true for all four baselines** (0.2667 / 0.1111 / 0.1556 / 0.0222).
- **`baseline_floor`**（baseline turns ≤ **5**）: true for N=100 (W1 5 turns; W2 1 turn), false for N=50. Every ratio therefore carries **`denominator_floor_or_collapsed=true`**.

**Ratios (reported, denominator-flagged — not extensibility conclusions)**

| Workload | N | ratio (fixed / baseline cps) | denominator_floor_or_collapsed | reading |
|---|---|---|---|---|
| W1 (fake) | 50 | **67.4×** (0.2667 → 17.978) | **true** (collapsed) | denominator artefact; lower-bound only |
| W1 (fake) | 100 | **157.8×** (0.1111 → 17.533) | **true** (collapsed + floor) | denominator artefact; lower-bound only |
| W2 (real `deepseek-flash`) | 50 | **56.6×** (0.1556 → 8.800) | **true** (collapsed) | denominator artefact; lower-bound only |
| W2 (real `deepseek-flash`) | 100 | **408×** (0.0222 → 9.067) | **true** (collapsed + floor) | denominator artefact; lower-bound only |

**Shard fix ledger**

`auto_shards=true`; N=50 → **5 shards / capacity 80**, N=100 → **8 shards / capacity 128**; `covers_n=true` at both N. **Blocking shard-down cases = 0** (previous round: `n_shards=2`, 200 HTTP errors per degraded W2 case, with `EUREKA_SHARD_DOWN` 166/200 at N=50 and 175/200 at N=100). Transient 409 `EUREKA_SHARD_DOWN` responses still appear in the fixed-arm error logs (**38** in `evidence.detail.errors`; no case aborted) — disclosed, not hidden.

**Capacity plateau**

At the fixed 45 s window, A0 cps is near-flat from N=50 to N=100 while shards grow 5 → 8: **W1 17.978 → 17.533** (−2.5 %), **W2 8.800 → 9.067** (+3.0 %). The observed **8.8–18 cps** band is therefore a **plateau set by the shared write path / load, not by shard count**. Adding shards did not add throughput.

**Stability after scale**

`aep_fixed_n50` ran at **5 shards** and held **9/9 PASS** (AEP-1..5, `aep_migration`, `aep_oom`, `aep_scale_events`, `aep_split_brain`) → expanding shard capacity did not break invariants. `aep_base_n50` is **BLOCKED** by design (AEP controls exist only on A0; pristine baseline has none) — expected, not a regression.

**Reading rule**: the same-params flag makes these pairs comparable, but every baseline is collapsed (< 1.0 cps), so the 67.4× / 157.8× / 56.6× / 408× numbers are **not** extensibility, throughput-scaling, or "unbounded speedup" claims. They are reported for completeness only. Figures: `charts/fig8_scale_capacity.png` (cps + real `n_shards`, `covers_n` annotated) and `charts/fig9_lfl_n_scale.png` (like-for-like only; the old sweep is excluded).

### 3.5 Shard capacity fix + like-for-like (Tier A cold-ish vs Tier B A0 steady)

> **Status**: `CAPACITY_FIXED` (metric `metrics.CAPACITY_FIX_LFL`). **What was fixed is the blocking `EUREKA_SHARD_DOWN` path, not throughput**: `run_case.py` now defaults `--n-shards auto` → `n_shards = max(2, min(16, ceil(N/16)+1))`, `target_sessions_per_shard=16`, and every run writes `run_dir/shard_capacity.json` + `case_meta.shard_capacity`. Measured: **N=50 → 5 shards / capacity 80**, **N=100 → 8 shards / capacity 128**, `covers_n=true`, **blocking shard-down cases = 0** (previous round: `n_shards=2`, **200 HTTP errors per degraded W2 case**, of which `EUREKA_SHARD_DOWN` was **166/200** at N=50 and **175/200** at N=100).
>
> Two parameter tiers, never merged: **Tier A** = warmup 1000 ms (the eight judged like-for-like cells, §3.4); **Tier B** = A0 steady state, warmup 15000 ms (otherwise identical). Both are capacity evidence; **neither is an extensibility claim**.

**Tier A — identical parameters (`warmup 1000 / steady 45000 / drain 8000 / poll 200 / max-api 3000`)**

| Unit | shards | capacity | covers_n | turns | cps | turns_failed |
|---|---|---|---|---|---|---|
| `lfl_w1_n50_base` | 5 | 80 | true | 12 | 0.2667 | 0 |
| `lfl_w1_n50_fixed` | 5 | 80 | true | 809 | 17.978 | 78 |
| `lfl_w1_n100_base` | 8 | 128 | true | 5 | 0.1111 | 0 |
| `lfl_w1_n100_fixed` | 8 | 128 | true | 789 | 17.533 | 209 |
| `lfl_w2_n50_base` | 5 | 80 | true | 7 | 0.1556 | 0 |
| `lfl_w2_n50_fixed` | 5 | 80 | true | 396 | 8.800 | 73 |
| `lfl_w2_n100_base` | 8 | 128 | true | 1 | 0.0222 | 0 |
| `lfl_w2_n100_fixed` | 8 | 128 | true | 408 | 9.067 | 260 |

| Workload | N | ratio (fixed/base cps) | `denominator_floor_or_collapsed` |
|---|---|---|---|
| W1 | 50 | 67.4× | true (`baseline_collapsed`) |
| W1 | 100 | 157.8× | true (`baseline_collapsed` + `baseline_floor`) |
| W2 | 50 | 56.6× | true (`baseline_collapsed`) |
| W2 | 100 | 408× | true (`baseline_collapsed` + `baseline_floor`) |

Every Tier A pair is window-comparable (`same_params=true`, verified from the eight `cmd.json` argv), but **every ratio is a lower bound / denominator artefact** — no exceed conclusion.

**Tier B — A0 steady state (`warmup 15000 ms`, rest identical)**

| Unit | shards | capacity | turns | cps | turns_failed | `warmup_ready_all` | warmup wait | state |
|---|---|---|---|---|---|---|---|---|
| `w1_n50_fixed` | 5 | 80 | 1671 | **37.133** | 96 | true | 3.07 s | PASS |
| `w1_n100_fixed` | 8 | 128 | 1603 | **35.622** | 155 | true | 7.34 s | PASS |
| `w2_n100_fixed` | 8 | 128 | 696 | **15.467** | 133 | true | 8.11 s | PASS |
| `w2_n50_fixed` | 5 | 80 | — | — | — | — | — | **STALL → UNDECIDABLE** |
| `w2_n50_fixed_b` | 5 | 80 | — | — | — | — | — | **STALL → UNDECIDABLE** |
| `w1_n50_base` | 5 | 80 | — | — | — | — | — | **baseline STALL → UNDECIDABLE** |
| `w1_n100_base` | 8 | 128 | — | — | — | — | — | **baseline STALL → UNDECIDABLE** |

- **4 units are UNDECIDABLE** (`wall_stall:no-progress limit_s=30`): the two W2 N=50 A0 reps and both W1 baselines. They are **not** product red or green; no cps is imputed.
- Tier B baselines are therefore **UNDECIDABLE at steady state** — there is no A0-vs-baseline Tier B ratio. This is a stated limit, not a hidden one.

**Failure composition (`evidence.detail.errors`, every line classified; parts sum to the raw count)**

| Class | Tier A | Tier B | Total |
|---|---|---|---|
| `blocking_shard_down` | **0** | **0** | **0** |
| `transient_409` (`EUREKA_SHARD_DOWN`, non-blocking) | 38 | 29 | 67 |
| `not_ready_503` (`EUREKA_NOT_READY`, startup window) | 354 | 270 | 624 |
| `client_10048` (`WinError 10048`, probe urllib port exhaustion — **D-T2 instrument**) | 322 | 224 | 546 |
| `other` | 5 | 12 | 17 |

The **residual failures are instrument / startup-window**, not capacity: the client-side 10048 exhaustion lives in the probe's urllib pool, and `EUREKA_NOT_READY` is the boot window. None of them aborted a case (`blocking_shard_down=0`).

**Plateau**

- Tier B W1: **37.133 → 35.622 cps** from N=50 to N=100 (**−4.1 %**) while shards grow **5 → 8** → **capacity plateau**, not scaling.
- Tier B W2: N=100 = **15.467 cps**; N=50 = UNDECIDABLE (STALL).
- Across tiers the observed A0 band is **8.8–37 cps**, and it **depends on warmup and workload** (Tier A warmup 1 s vs Tier B warmup 15 s). This report **does not claim extensibility**.

**Stability after scale**: `aep_fixed_n50` ran at **5 shards** → **9/9 PASS** (AEP-1..5, migration, oom, scale_events, split_brain); `aep_base_n50` = **BLOCKED** (pristine has no AEP controls, expected).

**Figures**: `charts/fig8_scale_capacity.png` (dual axis cps + `n_shards`; Tier A/B colours; `covers_n` annotated; STALL shown as UNDECIDABLE, not 0) and `charts/fig10_shard_fix.png` (blocking SHARD_DOWN 200→0 + residual failure composition stacked by tier).

### 3.6 P1 capacity/readiness + D-T2 instrument fix, with like-for-like re-test

> **Status**: `CAPACITY_FIXED_VERIFIED` (metric `metrics.P1_DT2_FIX_LFL`). This section adds the **fix** to the capacity story: the earlier rounds removed the *blocking* shard-down path but still left `409 EUREKA_SHARD_DOWN` / `503 EUREKA_NOT_READY` / client `WinError 10048` on the fixed arm. P1 (fixed-pool capacity + readiness) and D-T2 (probe connection reuse) remove those residuals. The re-test is like-for-like with §3.4/§3.5: `steady 45000 / warmup 1000 / drain 8000 / poll 200 / max-api-calls 3000`, W1 = fake, W2 = real `deepseek-flash`, completion = closed-loop turns. **N=50/100 remain capacity points** — no extensibility claim.

**Code changes (facts, not measurements)**

| # | Area | Change |
|---|---|---|
| 1 | `aep/pool.py` | fixed capacity derived from declared N: `n_shards = max(min_shards, ceil(N/target) + 1)` (**+1 headroom**), fixed semantics kept; `wait_ready()` gates on per-shard `/healthz`; `place()` is capacity-aware and waits bounded `place_wait_ms` before 409 (fail-closed kept) |
| 2 | `aep/shard_worker.py` | serve first → self-check `/healthz` 2xx → then report `ready` |
| 3 | `session/http_keepalive.py` (new) + `session/router.py` | router→shard connection reuse; `mark_dead` only on process death / healthz failure (previously any transient `URLError` permanently removed capacity) |
| 4 | `session/http_api.py` | listen backlog 5 → 128 |
| 5 | `session/server.py` | `build_runtime()` waits until every shard is serviceable; failure → `EUREKA_POOL_NOT_READY` |
| 6 | `event/port.py` | shard→gateway write channel: thread-local keep-alive + ≤3 bounded reconnects (50/150/400 ms); only exhausted transients raise `EUREKA_NOT_READY` (with `transient_exhausted`) |
| 7 | `arms/arm_env.py` | `pool.wait_ready(30 s)` before opening the window; declared N read from `shard_capacity.json` |
| 8 | `metrics/probe_lib.py` + `loop_lib.py` | thread-local keep-alive, reconnect on failure, transient counters; `EUREKA_PROBE_NO_REUSE=1` for red-first |
| 9 | tests (new) | `aep/test_capacity.py` (8 cases) + `metrics/test_keepalive.py` (5 cases) |

**Before → after (same N, same workload; `before` = pre-fix capacity runs)**

| run | N | 409 (`EUREKA_SHARD_DOWN`) | 503 (`EUREKA_NOT_READY`) | 10048 | turns_failed | turns | cps |
|---|---|---|---|---|---|---|---|
| `b3_r1` (before) | 50 | **315** | **151** | **135** (45 in 200-line list) | 204 | 1161 | 25.80 |
| `b4_r1` (before) | 100 | **18** | **321** | **220** (73 in 200-line list) | 189 | 631 | 14.02 |
| `w1_n50_fixed_d` (after) | 50 | **0** | **0** | **0** | 0 | 2517 | **55.93** |
| `w1_n100_fixed_d` (after) | 100 | **0** | **0** | **0** | 4 | 2222 | **49.38** |
| `w2_n50_fixed` (after) | 50 | **0** | **0** | **0** | 0 | 2122 | **47.16** |
| `w2_n100_fixed` (after) | 100 | **0** | **0** | **0** | 0 | 2032 | **45.16** |

- **Counting note**: the 409/503 cells for `before` are **stdout full counts**; 10048 has two honest counts — the `errors` list is capped at 200 lines (45 / 73), the stdout scan is not (135 / 220). Both are shown. The `after` 10048 cells are zero under either count.
- **The 4 residual `turns_failed` at `w1_n100_fixed_d` are business-level `EUREKA_SESSION_TERMINAL`**, not capacity 409. They are counted in `turns_failed` and never in the 409 column; no capacity error remains.

**Full after-state (8 canonical like-for-like cells)**

| Unit | W | N | turns | cps | tf | 409 | 503 | 10048 |
|---|---|---|---|---|---|---|---|---|
| `w1_n50_base` | W1 | 50 | 16 | 0.36 | 0 | 0 | 0 | 0 |
| `w1_n50_fixed_d` | W1 | 50 | 2517 | **55.93** | 0 | **0** | **0** | **0** |
| `w1_n100_base` | W1 | 100 | 1 | 0.02 | 0 | 0 | 0 | 0 |
| `w1_n100_fixed_d` | W1 | 100 | 2222 | **49.38** | 4 | **0** | **0** | **0** |
| `w2_n50_base` | W2 | 50 | 13 | 0.29 | 0 | 0 | 0 | 0 |
| `w2_n50_fixed` | W2 | 50 | 2122 | **47.16** | 0 | **0** | **0** | **0** |
| `w2_n100_base` | W2 | 100 | 2 | 0.04 | 0 | 0 | 0 | 0 |
| `w2_n100_fixed` | W2 | 100 | 2032 | **45.16** | 0 | **0** | **0** | **0** |

**Fix chain — each step removes exactly one layer**

| Step | Layer | Unit | 409 | 503 | 10048 | tf | cps | Residual after this step |
|---|---|---|---|---|---|---|---|---|
| S1 | capacity derived from declared N (no headroom) | `w1_n50_fixed` | **45** | 0 | 0 | 45 | 37.27 | capacity 409s remain (45) |
| S2 | per-shard `/healthz` readiness (`wait_ready`) | `w1_n50_fixed_b` | **36** | 0 | 0 | 36 | 41.69 | readiness shrinks 409, still 36 |
| S3 | **+1 headroom** | `w1_n50_fixed_c` | **0** | 0 | 0 | 0 | 49.16 | N=50 clean |
| S3 | `+1 headroom` (N=100, event channel unfixed) | `w1_n100_fixed_c` | 0 | **196** | 0 | 315 | 45.76 | residual moves to 503 at N=100 |
| S4 | event channel thread-local keep-alive + bounded reconnect | `w1_n100_fixed_d` | **0** | **0** | **0** | 4 | 49.38 | **0/0/0** (4 business terminal only) |

- No single step explains the whole drop: S1/S2 attack capacity+readiness, S3 adds slot-release headroom, S4 fixes the shard→gateway write channel. The residual simply **moves to the next unfixed layer** until S4.
- S1 also carries **3 probe-side `TimeoutError` lines** (`transient_exhausted=true`, not capacity 409); they are zero from S2 onward and are disclosed rather than folded into the 409 column.
- **+1 headroom is not a relaxed criterion.** `target_sessions_per_shard` stays 16; the extra shard is a **capacity reservation for in-flight session slots that are released slightly after a turn reaches terminal**. It does not change any acceptance threshold.

**Derived shard capacity**

| N | n_shards | capacity | target/shard | `derived_from_n` | headroom |
|---|---|---|---|---|---|
| 50 | 5 | 80 | 16 | true (`ceil(50/16)+1 = 5`) | +1 |
| 100 | 8 | 128 | 16 | true (`ceil(100/16)+1 = 8`) | +1 |

**D-T2 probe reuse (red-first, `full/fix_dt2/redfirst_keepalive.json`)**

| Case | Outcome |
|---|---|
| no reuse (`EUREKA_PROBE_NO_REUSE=1`), 100 req / 8 threads | **RED**: 100 requests open 100 TCP connections → keep-alive predicate fails (`red_ok=true`) |
| reuse, same load | **GREEN**: 100 requests / 8 connections / 92 reuse hits, 0 WinError 10048 (`green_ok=true`) |
| server abrupt close, 40 requests | 40/40 ok, 39 reconnects, `transient_exhausted=0` |
| inject 10048 on first 2 connects | 3/3 ok via 2 transient retries, 0 product failure |
| 10048 never recovers | raises with `transient_exhausted=true` (bounded, tagged) |
| SSE stream | event + heartbeat read, post-SSE request still ok (pool not stuck) |

**N=20 smoke (5 s window; excluded from the E2b judgement)**: W1 **64.2 cps**, W2 **30.2 cps**, 0 errors.

**Kitchen-sink verification**: `239 passed` on the module suite, including the new `aep/test_capacity.py` (8) and `metrics/test_keepalive.py` (5); AEP invariants **18/18** (9 fixed + 9 adaptive) unchanged.

**Reading rules for this section**

1. **`baseline_collapsed` still holds**: after-fix baselines are **0.02–0.36 cps** (W1 0.36 / 0.02; W2 0.29 / 0.04) and N=100 baselines complete only **1–2 turns**. Any cps ratio (e.g. 55.93 / 0.36 ≈ 155×) is a **denominator-flagged lower bound**, never a throughput-scaling or extensibility claim.
2. **N=50 and N=100 are capacity points** — the same caveat as §3.1–§3.5. No cross-N curve.
3. **What was fixed is the capacity/readiness error path and the probe instrument**, not a claim about model or semantic quality.
4. **Figures**: `charts/fig11_p1_dt2_fix.png` (fix-chain staircase: 409/503/tf/cps) and `charts/fig12_lfl3_capacity.png` (4 cells cps, twin axis shards). **`fig8` is kept as historical/pre-fix** and is labelled as such.

---


## 4. Ablation — A0 `fixed` vs `adaptive` (AEP contribution, same N=20 / same load)

| Item | fixed | adaptive | note |
|---|---|---|---|
| AEP invariants | 9/9 PASS | 9/9 PASS | **equivalent on invariants** |
| bundle elapsed | 8.99 s | 9.734 s | Δ = +0.744 s, **n=1 — no perf claim** |
| AEP-5 drain latency (2 calls) | 72.4 / 44.3 ms | 33.4 / 30.1 ms | lower, but **n=1 — not a claim** |
| AEP-4 shard bound | min 2 / max 2 | **min 1** / max 2 | adaptive relaxes floor, still in bounds |
| readmodel / cold start | **UNMEASURED** | **UNMEASURED** | no evidence either way |

**Result**: `EQUIVALENT_ON_INVARIANTS`. Adaptive AEP adds **no new invariant outcome** at the same N/load, and this run shows **no performance benefit** (if anything +0.74 s). readmodel/cold are `UNMEASURED`, not "equivalent". Full data: `e2b/stats/e2b_ablation.json`.

---

## 5. Methods

- **Baseline isolation**: pristine `opencode` 1.19.0 installed under npm global, binary hardlinks verified outside the dev tree (`dev_tree_used=false`); sha256 pinned in `threshold_manifest.json` / `baseline_reference.json`.
- **Unified completion (v2)**: a turn counts as completed only when the assistant message exists **and** reached a terminal state (`state == terminal` for treatment; baseline legacy rule `state != busy AND message_count >= 2`). `completed_turns/s` is the closed-loop throughput; `effective_events_per_s` is the design primary for W1:M2.
- **Blocked ordering**: prereg → baseline → manifest freeze → treatment (mtime gate G0 verified). Treatment never ran before the baseline-derived thresholds were frozen.
- **AR1 streaming-cancel fix**: the E2 W2:M1 result (2032.5 ms) was dominated by cancel/stop not propagating on the streaming path. After the AR1 fix the W2:M1 p50 is **223.0 ms** — a **9.11×** improvement over E2, and 1.75× over the pristine baseline. This is why E2b re-runs treatment as `treatment_v2`.
- **N scale, round 2 (like-for-like)**: the auto-shard capacity fix (`n_shards = max(2, ceil(N/16)+1)`, cap 16; `target_sessions_per_shard=16`) removed the `n_shards=2` `EUREKA_SHARD_DOWN` bottleneck. `e2b/scale_lfl/lfl_{w1,w2}_n{50,100}_{base,fixed}` re-ran the same `M2LOOP` metric with **identical** `--steady-ms 45000 --warmup-ms 1000 --drain-ms 8000 --poll-ms 200 --max-api-calls 3000`, one rep per cell, writing `shard_capacity.json` per run. No N threshold exists in the frozen manifest → capacity points only (§3.4). The first sweep `e2b/scale/**` is **SUPERSEDED_WINDOW_MISMATCH** and is not judged.
- **Evidence hygiene**: judged inputs are exactly the whitelist in §0.3. Pre-AR1 `e2b/treatment/*` and E2-era `e2/treatment/*` are excluded. Statistics are reproducible from `e2b/stats/e2b_stats.py` (seed 20261111).
- **Model policy**: `deepseek-flash` only; `v4pro_hits_allowed = 0` (no other model id appears in this report).

---

## 6. Figures (all redrawn; v1 cps-only axes fixed)

| Fig | File | Content |
|---|---|---|
| 1 | `charts/fig1_four_metrics_two_workloads.png` | Four metrics × two workloads. **W1:M2 dual axis**: effective_events/s (left, primary) + completed_turns/s (right, secondary, labelled). **W2:M2 = cps axis only** (W2 effective ratio noted in text, kept in tables). M3/M4 shown W1-only; W2 cells marked N/A. |
| 2 | `charts/fig2_n_sweep.png` | **SUPERSEDED_WINDOW_MISMATCH** (watermarked). Real first-sweep N points (20/50/100) × W1/W2 × both arms, retained for traceability; not judged. Use fig9 for the like-for-like round. |
| 3 | `charts/fig3_latency_distributions.png` | M1 latency per workload: recorded samples + p50/p95 markers; "5 of 20 / 5 of 10" captioned. |
| 4 | `charts/fig4_forest_ci.png` | Bootstrap 95% CI forest of treatment/baseline ratios (log scale); latency <1 faster, throughput >1 better; **W1 effective + W1/W2 cps** (W2 effective is tabulated, not forested; N=50/100 have n=1 → no CI). |
| 5 | `charts/fig5_equivalence_matrix.png` | Equivalence / invariant matrix: SEM fields (green equal / amber registered deviation), AEP 9 invariants, M4 checks. |
| 6 | `charts/fig6_queue_resources.png` | Queue depth max (W1/W2), harness child peak RSS (arch-different, not M3), M4 recovery time. |
| 7 | `charts/fig7_ablation_aep.png` | A0 ablation: fixed vs adaptive AEP invariants + bundle elapsed. |
| 8 | `charts/fig8_scale_capacity.png` | **PRE-FIX (historical; kept for traceability, superseded by fig11/fig12)**: dual axis — A0 cps (left, log) + real `n_shards` (right); **Tier A vs Tier B colours**; each Tier A point labels `covers_n`, shards and capacity; Tier B STALL shown as UNDECIDABLE (never 0). Baselines collapse; ratios are denominator-flagged. |
| 9 | `charts/fig9_lfl_n_scale.png` | Like-for-like N scale only (`e2b/scale_lfl/**`). W1/W2 fixed vs baseline cps on a log axis, with `baseline_collapsed` / `baseline_floor` flags and same-N ratio labels. Old `e2b/scale/**` is excluded. |
| 10 | `charts/fig10_shard_fix.png` | **New**: blocking `EUREKA_SHARD_DOWN` 200 → 0 (prev per-case HTTP errors vs current blocking cases) + residual failure composition stacked by tier (transient 409 / 503 / client 10048 / other; blocking = 0). |
| 11 | `charts/fig11_p1_dt2_fix.png` | **New**: P1+D-T2 fix-chain staircase — 409 / 503 / turns_failed (left) and fixed-arm cps (right) across before → S1 → S2 → S3 → S4; shows each layer removing one residual and the final 0/0/0. |
| 12 | `charts/fig12_lfl3_capacity.png` | **New**: 4 capacity cells (`scale_lfl3`, W1/W2 × N=50/100) baseline vs A0 cps on a log axis with a twin `n_shards` axis and the `409/503/10048 = 0/0/0` stamp per fixed arm. |

---

## 7. Boundaries and counterexamples (read before quoting any number)

1. **N=50/100 are capacity points, not a scaling curve.** The round-2 like-for-like cells (§3.4) share identical 45 s params, but all baselines still collapse (< 1.0 cps), so their ratios are denominator-flagged. The first sweep (`e2b/scale/**`) is **SUPERSEDED_WINDOW_MISMATCH**. No extrapolation to a curve, no "infinite speedup", no exceed claim. G9 = `CAPACITY_FIXED_VERIFIED` (fixed-arm capacity 409/503/10048 = 0/0/0 at N=50 and N=100; `derived_from_n` +1 headroom; AEP 18/18; D-T2 red-first; 239 passed); G9a/G9b = `NO EXCEED CONCLUSION`.
2. **n = 3 (M2) / n = 5 recorded (M1) / n = 1 (N=50/100).** Very low power. No p-values, no Holm, no CI at N=50/100. Cliff's δ at n=3 is direction-only; CIs are indicative.
3. **Fake provider is not a semantic proxy.** W1 uses a fake provider to exercise the kernel architecture. It says nothing about model quality or semantic correctness; only W2 (real `deepseek-flash`) + SEM speak to the product path.
4. **M3 baseline has negative noise.** Baseline N=100 memory is −0.706 MB/session. That is measurement noise in an RSS-delta probe, **not** a memory saving. Do not present the N=100 delta (0.766 MB) as an improvement.
5. **AEP headroom is limited.** Both fixed and adaptive pass 9/9 at N=20; adaptive shows no invariant gain and no performance gain (n=1). readmodel/cold are `UNMEASURED`. There is no evidence here that adaptive AEP is better.
6. **W2:M1 has a p95 tail.** p50 223.0 ms but p95 **279.9 ms** (p95/p50 ≈ 1.26), and recorded samples span 214–292 ms. The headline is a p50; the tail is real and should be quoted with it.
7. **M2 has two different quantities.** cps (1.13→44.1 / 1.8→23.2 at N=20) and effective_events/s (25.3→132.2 / 26.3→116.0) are **not interchangeable**. The frozen manifest gates on cps; the design primary is effective_events/s. The 38.9× headline is cps; the 5.2× figure is effective events.
8. **Harness RSS ≠ per-session memory.** Fig 6's child peak RSS (~1 GB baseline vs ~140 MB fixed) reflects different process architectures (full opencode vs A0 shards), not the controlled M3 per-session metric. Do not use it as a memory claim.
9. **SEM is equivalence-with-registered-deviations**, not byte-identical output. Text/terminal/event-vocabulary differences are registered; the tool prompt is not equivalent because baseline lacks `f701_echo`. Baseline SEM is the **E2 pristine** run (E2b's own baseline SEM was BLOCKED with no data).
10. **Fixed-arm turn failures are not zero.** The brief's `turns_failed=0` holds for baselines only; round-2 fixed cells carry 78 / 209 (W1 N=50/100) and 73 / 260 (W2 N=50/100). All cases still PASS with `in_flight_at_end=0`; the counts are disclosed, not used as a denominator. First-sweep W2 runs were additionally harness-degraded (312 / 2224).
11. **Tier B is partially UNDECIDABLE.** Under a real 15 s warmup, `w2_n50_fixed` (both reps) and both Tier B baselines hit `wall_stall:no-progress` (30 s) → 4 UNDECIDABLE units. Tier B has **no** A0-vs-baseline ratio and its W2 N=50 capacity is unknown. This is a measurement limit (instrument/warmup), not a product defect and not evidence for either red or green.
12. **The capacity fix is about blocking shard-down, not speed.** Residual error lines are client `WinError 10048` (probe urllib port exhaustion, D-T2 instrument), `EUREKA_NOT_READY` 503 (startup window) and transient 409 `EUREKA_SHARD_DOWN`; `blocking_shard_down = 0`. Do not read the fix as a throughput improvement.
13. **§3.6 fixes the residual capacity/readiness errors, not an extensibility claim.** After P1 + D-T2, the fixed arm's capacity 409/503/10048 are **0/0/0** at N=50 and N=100, but the four baselines still collapse (0.02–0.36 cps; N=100 completes 1–2 turns). Any §3.6 cps ratio is a **lower bound**, and N=50/100 stay **capacity points**. `fig8` is historical/pre-fix and must not be quoted as the post-fix state.
14. **`+1 headroom` is a reservation, not a relaxed gate.** `target_sessions_per_shard` remains 16; the extra shard covers in-flight session slots whose release lags the terminal transition. No acceptance threshold changed.
15. **The D-T2 fix changes the instrument, not the product.** Keep-alive removes client-side `WinError 10048` (ephemeral port exhaustion). It does not change server-side queueing semantics; the throughput gain comes from the probe no longer exhausting local ports.

---

## 8. Not claimed (explicit)

- **Not** a "world-class" or SOTA claim.
- **Not** a claim that the new kernel can replace the old core.
- **Not** a FULL-spec pass.
- **Not** a cross-workload composite (W1 and W2 are never merged into one number).
- **Not** a claim that the N=50/100 ratios are extensibility gains, or that the baseline collapse means "unbounded speedup".
- **Not** a claim that adaptive AEP improves performance or memory.
- **Not** a semantic-correctness claim for W1 (fake provider).

---

## 9. Reproduction

```powershell
# statistics (writes e2b_stats.json + e2b_ablation.json)
python e2b\stats\e2b_stats.py

# charts (reads e2b_stats.json + raw evidence, writes charts/*.png incl. fig8)
python e2b\report\make_e2b_charts.py

# self-check (numbers re-derived from raw evidence + charts + superseded hygiene)
python e2b\report\e2b_selfcheck.py

# P1/D-T2 red-first proofs (2 mutations must each turn the self-check RED)
python e2b\report\e2b_p1_dt2_redproof.py
```

All exit 0. All numeric values in this report are read from `e2b/stats/e2b_stats.json` / `e2b_ablation.json`, which in turn read only the frozen E2b JSONs listed in §0.3.

---

## 10. Self-check (numbers traced back to source)

| Claim | Source field | Verified |
|---|---|---|
| W1 M1 380.0 → 95.5 | `baseline/M1_w1/M1.baseline.json.value`, `treatment_v2/M1_w1/M1.fixed.json.value` | ✅ |
| W2 M1 390.5 → 223.0 | `baseline/M1_w2/...value`, `treatment_v2/M1_w2/...value` | ✅ |
| W1 M2 cps 44.0/40.2/48.0 | `treatment_v2/fake_loop_r*/M2LOOP.fixed.json.evidence.detail.completed_turns_per_s` | ✅ |
| W1 M2 effective 132.0/120.6/144.0 | `...evidence.detail.effective_per_s` | ✅ |
| W2 M2 cps 23.4/23.6/22.6 | `treatment_v2/real_loop_r*/M2LOOP.fixed.json` | ✅ |
| M3 0.286/0.117/0.060 | `treatment_v2/M3/M3.fixed.json.value` | ✅ |
| M4 2/4, 47 ms | `treatment_v2/M4/M4.fixed.json.value` + `.evidence.detail.recovery.elapsed_ms` | ✅ |
| AEP 9/9 both | `treatment_v2/aep_{fixed,adaptive}/AEP.*.json.value` | ✅ |
| SEM 3/3 | `sem_compare_r{1,2,3}.json.owner_conclusion.sem` | ✅ |
| N=20 cps 38.9× / 12.9× | `metrics.M2.workloads.{W1,W2}.ratio.completed_turns_per_s_cps` | ✅ |
| W1 N=50 63.1× (0.533 → 33.67) | `scale/w1_n50_base_b` + `scale/w1_n50_fixed` `.evidence.detail.completed_turns_per_s` | ✅ |
| W1 N=100 baseline collapsed (0.0167 cps) | `scale/w1_n100_base` `.evidence.detail.completed_turns_per_s` | ✅ |
| W2 N=50 9.5× / N=100 78× | `scale/w2_n50_*`, `scale/w2_n100_*` `.evidence.detail` | ✅ |
| N=50/100 n=1 (no CI) | `reps=1` in `metrics.N_SCALE.workloads.*.cells` | ✅ |
| superseded = `e2b/treatment/*` + `e2/treatment/*` | `e2b_stats.json → superseded[0..1]` | ✅ |
| SEM baseline reused from E2 | `e2b_stats.json → sem_source`; `e2b/baseline/sem_r*/case/*/result.json.status=BLOCKED` | ✅ |
| M4 `shared_pids` = D-T2 candidate | `e2b_stats.json → data_quality[0]`; `treatment_v2/M4/M4.fixed.json.selfcheck` | ✅ |
| N=50/100 STALL cells excluded | `e2b_stats.json → superseded` / `n_scale.superseded_cells` | ✅ |
| LFL 8 cells: cps/turns/turns_failed | `metrics.N_SCALE_LFL.workloads.*.cells[*].{baseline,treatment}` ← `scale_lfl/*/M2LOOP.*.json.evidence.detail` | ✅ |
| LFL shards/capacity/covers_n | `metrics.N_SCALE_LFL.workloads.*.cells[*].{n_shards,capacity,covers_n}` ← `scale_lfl/*/shard_capacity.json` | ✅ |
| LFL ratios 67.4×/157.8×, 56.6×/408× (denominator-flagged) | `metrics.N_SCALE_LFL.workloads.*.cells[*].ratio` + `denominator_floor_or_collapsed` | ✅ |
| LFL shard fix (5/8 shards; shard_down blocking=0) | `metrics.N_SCALE_LFL.shard_fix` ← `shard_capacity.json` + `evidence.detail.errors` | ✅ |
| AEP after scale 9/9 at 5 shards | `metrics.N_SCALE_LFL.aep_after_scale` ← `scale_lfl/aep_fixed_n50/AEP.fixed.json.value` | ✅ |
| Old `e2b/scale/**` superseded | `e2b_stats.json → superseded` + `metrics.N_SCALE.status=SUPERSEDED_WINDOW_MISMATCH` | ✅ |
| P1 before 409/503 315/151 (N=50), 18/321 (N=100) | `metrics.P1_DT2_FIX_LFL.before.N{50,100}.{409,503}` ← stdout scan of `full/regress/capacity/evidence/{B3/b3_r1,B4/b4_r1}/stdout.log` | ✅ |
| P1 before 10048 45/73 (list, cap 200); 135/220 (stdout) | `...before.N*.{10048,10048_stdout_full}` ← `summary.json.error_composition` + stdout scan | ✅ |
| P1 after 0/0/0 at N=50 and N=100 | `...after.*.fixed.errors.{409,503,10048}` ← `e2b/scale_lfl3/*/M2LOOP.fixed.json.evidence.detail.errors` | ✅ |
| Fix chain residuals 45 → 36 → 0/196 → 0 | `...fix_chain[*].residual` ← `scale_lfl3/{w1_n50_fixed,w1_n50_fixed_b,w1_n100_fixed_c,w1_n100_fixed_d}` | ✅ |
| Derived shard capacity 5/80, 8/128, +1 headroom | `...shard_capacity.N{50,100}` ← `scale_lfl3/*/shard_capacity.json` | ✅ |
| D-T2 red-first red_ok + green_ok | `...probe_reuse.{red_ok,green_ok}` ← `full/fix_dt2/redfirst_keepalive.json` | ✅ |
| 239 passed / AEP 18/18 | `...capability_fix` ← `full/fix_p1/P1_CHANGE.md` §3.1 | ✅ |


**Baseline abort disclosure (SOFT-R4-2)**: the pristine baseline's `outcomes.aborted` are **88 / 192 / 94 / 97** (W1 N=50 / W1 N=100 / W2 N=50 / W2 N=100) — i.e. the baseline also aborts most attempts; `turns_failed=0` for baseline reflects the counting rule (aborted != failed), not baseline health. Baseline collapse is therefore both throughput- and abort-driven.

**SOFT-R5-2 更正（2026-11-12）**：baseline `outcomes.aborted` 口径已更新为 like-for-like 复测值 **86 / 200 / 88 / 199**（W1 N=50 / W1 N=100 / W2 N=50 / W2 N=100）；旧值 88/192/94/97 属 `scale_lfl` 前序轮，仅作历史口径。
