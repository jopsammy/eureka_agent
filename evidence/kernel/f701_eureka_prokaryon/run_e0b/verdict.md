# E0b Verdict — Independent Judgement (E0B-VERDICT) · RE-JUDGE (final arm re-run)

> Independent judge: **E0B-VERDICT** (not A0-REWORK implementer, not E0B-ANALYSIS, not E0B-METER).
> Mechanical computation only; **no evidence / threshold / analysis altered**. Old E0 verdict untouched.
> Judged treatment = **final** arm (run after manifest). `run_e0b/_superseded/**` excluded.

## Result

| Field | Value |
|---|---|
| `result` | **`met`** |
| mechanical basis | all four metrics pass |
| `certification.certifiable_as_preregistered` | ✅ **true** (timing gate holds) |

## Per-metric

| # | Metric | Raw (fixed vs base / threshold) | Pass |
|---|---|---|---|
| M1 | A_main_kernel | p50 31.5ms / 409.0ms = **0.077017** ≤ 0.900728 (≤368.398ms) | ✅ |
| M2 | throughput_queue (N=20, `completed_sessions_per_s`) | 17.2 / 0.3 = **57.33** ≥ 1.333; queue 20 ≤ 40 | ✅ |
| M3 | memory_per_session | N=1 2.695≤8.811, N=10 0.548≤1.2777, N=100 0.0566≤1.1002 | ✅ |
| M4 | crash_recovery | affected 1.0 ≤ 1.0; fail_closed=true; recovery_bounded=true (inherited E0, fixture_limited) | ✅ |

- M2 real primary = `final_real_n20_r1/r2` (17.6, 16.8 → 17.2 cps; queue 20; billable 88/84; turns_failed 0; capped=False).
- M2 fake analog = `final_fake_n20_r1/r2` (40.6, 38.4 → 39.5 cps; queue 15/17) — passes identically.
- M4 has **no E0b probe**; inherited from `threshold_manifest.json#/metrics/crash_recovery.baseline` (E0 fixture_limited).

## N=100 (single line, not judged)

| Arm | N=100 |
|---|---|
| baseline | **BLOCKED** — completed=0, queue=100 (live `baseline/fake_n100_r1` absent; attempts in `_superseded/fake_r1|r2`) |
| A0 final fake | **44.8 cps**, queue 39 (`final_fake_n100_r1`) |
| **M2 @ N=100** | **UNDECIDABLE** |

`scope_basis = N=20`. A0 N=100 number registered only; must not substitute baseline.

## Timing gate (recomputed from real `time_wall.json`)

| Item | Value |
|---|---|
| baseline.start | `2026-11-10T14:38:02Z` |
| baseline.end | `2026-11-10T14:50:29Z` (1794322229000) |
| manifest.mtime | `2026-11-10T14:50:49.684Z` (1794322249684) |
| final_fixed.start | `2026-11-10T15:16:16Z` (1794323776000) |
| final_fixed.end | `2026-11-10T15:17:40Z` (1794323860000) |
| final_adaptive.start | `null` (no adaptive arm; `secondary_ok=null`) |
| baseline.end < manifest | **true** |
| manifest < final_fixed.start | **true** |
| **primary_ok** | **true** |

The manifest (14:50:49Z) was materialized **after** baseline and **before** the final treatment arm (15:16:16Z). Pre-registration ordering satisfied.

## Certification

```
certification.timing_gate_ok = true
certification.certifiable_as_preregistered = true
certification.result_if_timing_gate_enforced = "met"
```

## Integrity

- `superseded_excluded = ["run_e0b/_superseded/**"]`.
- 12 input files hashed (`evidence_sha256`); `evidence_unchanged = true`.
- Old E0 verdict `run_0/verdict.json` sha256 = `d75b7917cb1a93a8e87ccfda35423db5e43b1d74e1ff97d6063ad22c7313d41c` — unchanged.
- `red_green_side_by_side = true` (shared `metrics/redfirst.py`).

## Delta vs previous round (gate=false)

1. M2 fixed evidence → `final_*` reruns (after manifest); **M2 cps mean still 17.2, queue 20** → pass unchanged.
2. `timing_gate.primary_ok`: **false → true**; `certification.certifiable_as_preregistered`: **false → true**.
3. `result` unchanged: **met** (previous was mechanical met but uncertified).
4. M1 / M3 / M4 values unchanged.

## Files

- `run_e0b/verdict.json` — machine-readable verdict
- `run_e0b/verdict.md` — this file
- `run_e0b/verdict_selfcheck.py` — independent Decimal recomputation + hash/timing checks
