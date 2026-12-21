# E3-tripleprime CPU profile / trace analysis (renderer)

- primary verdict: **BLOCKED(panel_not_opened)** (panel gate requirement #3 failed; instrument/readiness cause)
- profile-only sub-result (secondary, NOT a localization): **PROFILE_NO_OVERLAP**
- boot_count: 1 ; stop_reason: window_45s_complete ; observe: 25.04s / capture window 45.3s of 45.0s ; capture_span: 56.3s
- ready_gate: ok=True attempts=1 successes=1 timeouts=0 elapsed=0.01s (budget 45.0s) — **false-ready**:
  `evaluate('1+1')` answered in 0.01 s while the eureka UI was still unmounted
  (`pre_click.madoka_present=0, trigger=0, shell=0`).
- instrument: profiler_before_panel=True ; t_prof=1794793120.572 ; t_first_panel_action=1794793120.708 (read_markers) -> Δ=+0.136 s
- panel_open_verified: False (root=0 shell=0 nodes=0 old_testid=0; trigger never present -> no click dispatched)
- capture artifacts: `profile/renderer_main.cpuprofile` = 6,398,931 B (13,610 nodes / 38,493 samples);
  `trace/` **empty** — Tracing.start OK (ReturnAsStream), Tracing.end accepted,
  `Tracing.tracingComplete` lost (TimeoutError 10 s).

## Metrics

| metric | cpuprofile | trace |
|---|---|---|
| present | True | False |
| busy_ratio | 0.2747 | None |
| long_task_count | 68 | None |
| long_task_total_s | 7.9 | None |
| long_task_max_s | 0.644 | None |
| long_task_ratio_window | 0.1403 | None |
| task_event_name | - | None |

## Degradation window

- eval timeouts: 1 ; max consecutive: 1 (single evaluate timeout is NOT a confirmed same-window event)
- http timeouts: 0 ; max consecutive: 0
- cpu>100 samples: 23 ; span: 22.97s (DUT-side signal only — **not** localization evidence)
- confirmed_degradation: True ; total: 24.6s
- overlap with long tasks: 3.22s ; triple(eval+cpu+http3) window: 0s
- long-task ∩ degradation sits inside 1794793156.718 … 1794793164.423

## Panel failure chain (requirement #3)

| segment | cap_s | elapsed_s | attempts | ok | note |
|---|---|---|---|---|---|
| read_markers | 5.0 | 0.02 | 1 | true | all markers 0 (`trigger/shell/panel_root/nodes/madoka_present=0`), hash `#/agents` |
| route_agents | 4.0 | 0.0 | 1 | true | hash already `#/agents` |
| trigger_present | 6.0 | 6.07 | 12 | **false** | `[data-cluster-tree-trigger]` never appeared |
| panel_open | 12.0 | 14.03 | 8 | **false** | 3 × 5 s `Runtime.evaluate` TimeoutError |

- panel block total: **20.15 s** (≤25 s); max wait segment 20 s; heartbeat per attempt
  (`panel_wait` / `wait_beat`) — the adapter did **not** STALL (heartbeat fix effective).
- `[data-cluster-tree-panel]` hits = 0; no trigger click was dispatched (rect=None).

## Top hot stacks (self time, cpuprofile)

| # | function | self_ms | self_ratio |
|---|---|---|---|
| 1 | (program) | 9763.51 | 0.6378 |
| 2 | http://127.0.0.1:5230/src/services/soundscape/bridge.ts | 677.89 | 0.0443 |
| 3 | insertBefore | 382.65 | 0.025 |
| 4 | exports.createElement | 344.38 | 0.0225 |
| 5 | (garbage collector) | 340.78 | 0.0223 |
| 6 | exports.useRef | 215.22 | 0.0141 |
| 7 | checkScrollability | 152.99 | 0.01 |
| 8 | detectMutations | 143.74 | 0.0094 |
| 9 | trackProperties | 127.9 | 0.0084 |
| 10 | logComponentEffect | 125.23 | 0.0082 |

## Long tasks (top 10)

- [1794793157.182->1794793157.826] 0.644s (cpuprofile)
- [1794793156.718->1794793157.06] 0.342s (cpuprofile)
- [1794793157.826->1794793158.101] 0.275s (cpuprofile)
- [1794793169.51->1794793169.769] 0.259s (cpuprofile)
- [1794793170.873->1794793171.104] 0.231s (cpuprofile)
- [1794793168.125->1794793168.355] 0.230s (cpuprofile)
- [1794793170.141->1794793170.361] 0.220s (cpuprofile)
- [1794793170.59->1794793170.791] 0.201s (cpuprofile)
- [1794793164.113->1794793164.3] 0.187s (cpuprofile)
- [1794793163.173->1794793163.34] 0.167s (cpuprofile)

## Verdict detail

- BLOCKED(panel_not_opened): `[data-cluster-tree-trigger]` absent and
  `[data-cluster-tree-panel]` never hit; the panel gate did not run to verification.
- Profile-only: PROFILE_NO_OVERLAP — long-task ratio 0.140 <= 0.60 (overlap 3.22 s exists,
  but the >60 % main-thread-long-task signature is absent in this window).
- UNDECIDABLE(no_profiler) does not apply (cpuprofile captured).
- BLOCKED is not PASS; CPU>100 % is a DUT signal, not a localization.

## Limits

- cpu_profile_target: renderer page target (electron renderer main thread). Electron MAIN process is not profiled via page CDP; main-process cost is only reflected in per-PID CPU samples.
- profile_presence_required: PROFILE_LOCALIZED / NO_OVERLAP require a captured cpuprofile OR a renderer-main trace; absent -> UNDECIDABLE(no_profiler).
- instrument_order: profiler/tracing started before any madoka/route/panel action (see instrument_order.json; written at capture start with an empty panel_action_log).
- heartbeat: every bounded wait emits PROGRESS (wait_beat <=2s inside each evaluate, panel_wait per attempt, run_observe per tick, flush_beat during capture flush); _stall_judge aborts at >30s without a heartbeat BEFORE the adapter watchdog fires.
- stop_rule: eval>=3 consecutive timeouts OR http>=3 consecutive timeouts OR stall 30s preempts the full 45s window; capture is flushed first.
- trace: `Tracing.tracingComplete` lost (10 s); no trace.json — trace-based metrics unavailable.

_This is triage, NOT a product red/green. F701-a not closed; R14 not run._
