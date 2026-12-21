# F701-a · E3″ — instrument-first CPU profile/trace attempt (ONE boot, no retry)

> Role: **F701-a E3″ experiment leaf** (this round's only live), reporting to **F701-a-PL**.
> Date: 2026-11-16 · offset **57** (vite 5230 / cdp 9390 / api 23390) · **single boot, no retry**.
> Write surface: `test_reports/f701a/p0/e3pp_20261116/**` + `OFFSET_REGISTRY.md` (append).
> This is a **triage** result, NOT a product red/green. **F701-a not closed; R14 not run.**

---

## 0. One-liner

E3″ fixed the E3′ ordering bug (Profiler/Tracing now start **immediately on CDP connect,
before any madoka/route/panel action**; soft ≥45 s readiness gate) and the renderer answered
`evaluate('1+1')` on the **first** attempt. But the **panel-sequence wait block emitted no
progress heartbeat**, so the F40 adapter's **30 s stall watchdog killed the case at 31.46 s**
before `Profiler.stop`/`Tracing.end` could flush. **No cpuprofile, no trace.**

⇒ **`BLOCKED(instrument_stall)`** (no capture; the `no_profiler` condition also holds;
binding cause = probe defect D-T2 missing heartbeat). DUT-side CPU was **>100 % for 28/31
samples (mean 163.55 %, peak 449.5 %)** over the ~30 s post-ready window — an *observation*
consistent with a cold-start CPU storm, **not** a localization. **No retry** (single boot
consumed per contract). Cleanup PASS.

---

## 1. Single-boot / retry accounting

| item | value |
|---|---|
| boot count | **1** (`dev/boot.json` `boot_count=1`; one `start_dev.py --no-kill`) |
| retries | **none** (run stalled once → reported; no second boot / no re-run) |
| boot | preclean PASS → boot **PASS** (`elapsed_s=24.3` internal / 24.843 adapter; three-source match=True) |
| run | single `run` case → adapter **STALL** at 31.46 s (probe killed by watchdog) |
| registry | one **IN USE** + one **RELEASED** (append-only, offset 57) |

---

## 2. Wall actuals (adapter `f40/summary.json`, whole=300 approved)

| case | wall (s) | status |
|---|---|---|
| e3pp_preclean | 0.540 | PASS |
| e3pp_boot | 24.843 | PASS (boot.json elapsed 24.3) |
| e3pp_run | 31.46 | **STALL** (`stall_no_heartbeat:30.0s`) |
| e3pp_cleanup | 1.064 | PASS |
| e3pp_selftest | 0.526 | PASS |
| whole (live trio) | 57.416 | ≤300 |

- **Stop rule: triggered** by the F40 adapter's stall watchdog (no heartbeat 30.0 s) right
  after `run_ready_done`. Per the contract → stop (capture could not be flushed; cleanup run).
- Run wall 31.46 s ≤ case budget; the stop was the 30 s **stall**, not the 110 s case wall.
- Internal case budget `CASE_WALL_S=110`, `STOP_MARGIN_S=25`; the probe never reached its own
  observation/deadline path because the adapter killed it first.

---

## 3. Profile / trace captured?

**No.** `profile/` and `trace/` are empty. Reason chain (from `dev/run_meta.json`,
`f40/e3pp_run/progress.txt`, `dev/cpu_samples.json`):

1. CDP connect (page target under vite 5230).
2. **Instrument start (the E3″ fix):** `Profiler.enable` → `Profiler.setSamplingInterval(1000)`
   → `Profiler.start` at **t_prof=1794760006.677**; `Tracing.start` (ReturnAsStream) at
   **1794760006.767** — **before any madoka/route/panel action**.
3. **Soft readiness gate:** `evaluate('1+1')` succeeded on **attempt 1** (0.002 s); ready_done
   at 1794760006.781.
4. CPU sampler ran from instrument start (31 samples, 30 s span).
5. Panel sequence began (read_markers → madoka engage wait …). This block emits **no
   `progress()` heartbeat**. At ~30 s with no heartbeat the adapter declared **STALL** and
   killed the probe tree.
6. `Profiler.stop` / `Tracing.end` were **never reached** ⇒ no `.cpuprofile`, no trace.

`instrument_order.json` = the **capture-start snapshot** (t_prof set, `panel_action_log`
empty) because the probe was killed before emitting the final order record. Ordering is still
provable from `run_meta.json` + `progress.txt`:
`capture_start 06.677 < ready_done 06.781 < panel sequence`. See
`instrument_order_annotated.json`.

---

## 4. Main-thread busy / long tasks / hot stacks

**Unavailable** — no cpuprofile and no trace. Long-task ratio, long-task count/max, and hot
stacks are **not computable** from this run.

DUT-side CPU sampler (not a profile, reported for context only):

- 31 one-second samples over ~30 s; **28/31 samples >100 %**; **mean 163.55 %**, **peak 449.5 %**;
  DUT (electron family) RSS max **1805 MB**.
- This is a real post-ready high-CPU window, but with **no profile** it cannot be attributed to
  a main-thread long-task share.

---

## 5. Same-window evidence (time intersection)

- **Profile/trace ∩ degradation: not computable** (no profile/trace).
- DUT CPU>100 % span = **27.91 s** (28 samples) — this is a DUT-side degradation signal but
  **has no profile counterpart**, so it is **not** a localization.
- Evaluate/http series: 1 evaluate (ready gate, ok), 0 http samples (observe never reached);
  no evaluate-timeout / http-consecutive window.

---

## 6. Conclusion (one verdict) + limitation

```
E3_DOUBLEPRIME = BLOCKED(instrument_stall)
```

- Limitation (explicit): no cpuprofile and no renderer-main trace ⇒ the H8/P0 question
  (main-thread long-task share >60 % co-occurring with evaluate-timeout ∧ HTTP-3-consecutive
  ∧ CPU>100 %) is **not answerable from this run**.
- The sustained DUT CPU>100 % (mean 163 %, peak 449 %) is **consistent with** (not evidence
  for) the cold-start CPU-storm family; it **must not** be written as `PROFILE_LOCALIZED`.
- The `no profile/trace captured` condition also satisfies `UNDECIDABLE(no_profiler)`; primary
  classification is `BLOCKED` because the **probe itself failed** (binding cause).
- **BLOCKED is not written as PASS.**

---

## 7. Three-source / shared / registry / cleanup / boot count

- **Three-source**: `runtime_ports_dev-57.json` = `{vite:5230, cdp:9390, api:23390}`, tag
  `dev-57`, offset 57, pid **4624**; actual LISTEN owners = vite 21444 (node) / cdp 4624
  (electron) / api 4624 (electron) ⇒ `match=True`.
- **Ports FREE (pre)**: 5230/9390/23390 all FREE before boot.
- **Shared owners unchanged** (before = after): kernel **4096=13844**, bridge **8770=13364**,
  human Cherry **23333=27940** (read-only attach; never restarted/stopped/replaced).
- **Registry**: `E3-doubleprime … IN USE` (00:26:21) then `RELEASED` (00:27:18), exact PIDs.
- **Cleanup**: `dev/cleanup.json status=PASS`; `ports_still_listening={}`;
  `shared_owners_unchanged=true`; kill = launcher `30736 /T /F` + main `4624 /T /F`
  (self-started PIDs only, **not by name**; `bridge_pre_existed=True`); both PIDs dead after.
  Post-cleanup 5230/9390/23390 FREE; shared 4096(13844)/8770(13364)/23333(27940) unchanged.
- **Boot count = 1.**

---

## 8. Instrument self-check + red-first (verbatim)

### 8.1 Red-first (offline, through the F40 adapter; `selftest/selftest.json`, **14/14 PASS**)

```
SELFTEST GREEN_busy70_same_window_localized                   PASS
SELFTEST RED_no_profile_never_localized                       PASS
SELFTEST RED_single_eval_timeout_not_localized                PASS
SELFTEST RED_high_ratio_no_degradation_no_overlap             PASS
SELFTEST GREEN_trace_only_counts_as_profile_evidence          PASS
SELFTEST GREEN_trace_metrics_30of45                           PASS
SELFTEST GREEN_interval_algebra                               PASS
SELFTEST GREEN_hot_stack_top_is_busy                         PASS
SELFTEST RED_sparse_sampling_flagged                          PASS
SELFTEST RED_profiler_after_panel_not_qualified               PASS
SELFTEST GREEN_profiler_before_panel_qualified                PASS
SELFTEST GREEN_no_panel_action_trivially_qualified            PASS
SELFTEST RED_no_profiler_start_not_qualified                  PASS
ARTIFACT_STATUS PASS
```

Required red-first items:

- **「无 profile 仍判 LOCALIZED」must be red** → `RED_no_profile_never_localized` PASS
  (no cpuprofile AND no trace ⇒ `UNDECIDABLE(no_profiler)`, never LOCALIZED).
- **「单次 evaluate 超时即判同窗」must be red** → `RED_single_eval_timeout_not_localized` PASS
  (a single evaluate timeout ⇒ `confirmed_degradation=false` ⇒ NO_OVERLAP/not-localized).
- **「profile 起点晚于 panel 仍算合格器械」must be red (new)** →
  `RED_profiler_after_panel_not_qualified` PASS (`_instrument_qualified` returns False when
  `t_profiler_start > t_first_panel_action`).
- **合成样本（busy 70 % + 同窗降级）→ LOCALIZED GREEN** →
  `GREEN_busy70_same_window_localized` PASS (`PROFILE_LOCALIZED`, ratio 0.70, overlap 31.5 s).

### 8.2 Live instrument self-check

- The probe **did not fabricate** a verdict: with no profile/trace it did **not** produce
  LOCALIZED; the run is classified `BLOCKED(instrument_stall)` and no localization is claimed.
- The E3″ **ordering fix worked**: profiler/tracing started at 06.677/06.767, before the
  readiness gate (06.781) and before any panel action.
- **Instrument defect found (D-T2 missing heartbeat + D-T4 load-sensitive):** the panel
  sequence (read_markers / madoka engage wait / route / trigger / click / verify) has no
  `progress()` heartbeat; with a bounded 45 s madoka-engage wait and a 30 s adapter stall, the
  adapter kills the probe before flush. Fix for a **separately authorized** attempt:
  emit `progress()` inside every panel wait iteration and keep each wait < adapter stall.
  **Not applied live this round** (single boot consumed; no retry).

---

## 9. task_id chain

| role | task_id | status |
|---|---|---|
| this leaf (F701-a E3″) | **当前不可判定** (launched by PL; this session cannot see the launcher-returned `task_id`) | — |
| no subagents launched | — | — |

---

## 10. Boundary statement

- Wrote only `test_reports/f701a/p0/e3pp_20261116/**` and `test_reports/instances/OFFSET_REGISTRY.md` (append).
- **Did not modify** product code / contracts / `public/**` / `.eureka/.anchors/**` /
  `current-note.md` / main anchors.
- **Did not** restart/stop/replace shared kernel **4096(13844)**, shared bridge **8770(13364)**,
  human Cherry **23333(27940)**; **did not kill by name**.
- Ran **one** boot, **no retry**. **F701-a is not closed. R14 not run.**
- `BLOCKED` / `UNDECIDABLE` is **not** written as PASS. The adapter's per-case `STALL` for
  `e3pp_run` is the **adapter watchdog on the probe** (missing heartbeat), not a product red.

---

## 11. Evidence index (`test_reports/f701a/p0/e3pp_20261116/**`)

- Script: `e3pp_arm.py`.
- Preflight (three-source): `preflight.json` (copied) / `dev/preflight.json`.
- Boot: `dev/boot.json`; cleanup: `dev/cleanup.json`.
- Run meta: `dev/run_meta.json`; result: `result.json`.
- Samples: `evaluate_samples.json`, `http_samples.json`, `cpu_samples.json` (+ `dev/` copies).
- Instrument order: `instrument_order.json` (raw capture-start snapshot) +
  `instrument_order_annotated.json`.
- Adapter nine-piece per case: `f40/e3pp_{boot,run,cleanup}/` (+ `f40/summary.json`,
  `adapter_summary.json`) and top-level copies `time_wall.json`, `resources.json`,
  `orphans.json`, `stdout.log`, `stderr.log`, `progress.txt`, `cmd.json`, `time_wall_all.json`.
- Selftest: `selftest/selftest.json` + `f40_selftest/`.
- `profile/` and `trace/` are empty (no capture — see §3).
