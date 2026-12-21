# E3″ CPU profile / trace analysis (renderer) — instrument-first attempt

- **verdict: BLOCKED(instrument_stall)** — no cpuprofile / no trace captured.
  The "no capture" condition also satisfies `UNDECIDABLE(no_profiler)`; primary is
  `BLOCKED` because the **probe itself failed** (missing heartbeat → F40 adapter STALL 30s).
- boot_count: **1** ; retries: **0** ; stop: adapter **STALL(no heartbeat 30.0 s)** after
  `run_ready_done`.
- capture_span: n/a (no capture). run wall 31.46 s ; boot 24.843 s ; cleanup 1.064 s ;
  whole 57.416 s (≤300).
- ready_gate: ok=**True** attempts=**1** successes=**1** timeouts=**0** elapsed=**0.01 s**
  (budget 45 s) — the renderer answered `evaluate('1+1')` immediately.
- instrument: profiler/tracing started at **t_prof=1794760006.677** (trace 1794760006.767)
  **before** the readiness gate and **before** any madoka/route/panel action. The final
  `profiler_before_panel` field is `null` because the probe was killed before it could emit
  the final order record; the capture-start snapshot + run_meta establish the order
  (`capture_start 06.677 < ready_done 06.781 < panel sequence`).

## Metrics

| metric | cpuprofile | trace |
|---|---|---|
| present | **False** | **False** |
| busy_ratio | None | None |
| long_task_count | None | None |
| long_task_total_s | None | None |
| long_task_max_s | None | None |
| long_task_ratio_window | None | None |
| task_event_name | - | None |

## Degradation window (from DUT-side CPU samples only)

- eval timeouts: 0 ; max consecutive: 0
- http timeouts: 0 ; max consecutive: 0
- cpu>100% samples: **28** / 31 ; span **27.91 s** (mean 163.55 %, peak 449.5 %)
- confirmed_degradation: **True** (by `cpu>100% span ≥ 5 s`)
- overlap with long tasks: **n/a** (no profile/trace → cannot compute)
- triple (eval+cpu+http3) window: 0 s (no http/eval timeouts)

## Top hot stacks (self time, cpuprofile)

_no hot stacks (profile absent)_

## Long tasks (top 10)

_none ≥50ms — no profile/trace; the 30 s CPU>100% span is a DUT-side observation only_

## Why we cannot localize

`PROFILE_LOCALIZED` requires a captured cpuprofile (or renderer-main trace) with
main-thread long-task share >60 % **and** same-window degradation. We captured **neither**
profile nor trace, so the long-task share is uncomputable. The sustained CPU>100 % (mean
163 %, peak 449 %) is **consistent with** a cold-start CPU storm but **cannot be attributed**
without a profile; per the contract this must not be reported as `PROFILE_LOCALIZED`.

## Instrument defect (binding cause)

The run reached `run_ready_done` (page responsive) and then entered the panel sequence.
The panel-sequence block (read_markers → madoka engage wait → route → trigger wait → click →
verify) performs **no `progress()` heartbeat**; with a bounded 45 s madoka-engage wait and a
**30 s adapter stall window**, the adapter declared `STALL` and killed the probe tree before
`Profiler.stop` / `Tracing.end`. The same watchdog would fire whenever the panel sequence
takes >30 s, independent of a DUT freeze. This is a probe/instrument defect (D-T2 missing
heartbeat; D-T4 load-sensitive), not a product judgement.

Fix for a separately-authorized attempt (E3‴): emit `progress()` inside every panel wait
iteration and keep each wait < adapter stall; do not retry this round (single boot consumed).

## Verdict detail

- `BLOCKED(instrument_stall): no cpuprofile / no trace; probe killed by adapter STALL 30 s before flush; binding cause = missing panel-sequence heartbeat`

## Limits

- cpu_profile_target: electron **renderer page** target; the electron **main** process is not
  profiled via page CDP (main-process cost only via per-PID CPU samples).
- profile_presence_required: `PROFILE_LOCALIZED` / `PROFILE_NO_OVERLAP` require a captured
  cpuprofile OR renderer-main trace; absent → no localization.
- instrument_order: profiler/tracing started before any madoka/route/panel action.
- stop_rule: the adapter STALL(30 s) preempted the full window; cleanup then ran.

_This is triage, NOT a product red/green. F701-a not closed; R14 not run._
