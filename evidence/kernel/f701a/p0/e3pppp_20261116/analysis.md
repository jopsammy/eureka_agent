# E3-quadrupleprime CPU profile / trace analysis (renderer)

- verdict: **BLOCKED(panel_not_opened)**
- boot_count: 1 ; stop_reason: window_45s_complete ; observe: 15.0s / capture window 47.4s of 45.0s ; capture_span: 68.71s
- ui_mount: ready=True elapsed=7.49s attempts=13 predicate=`madoka_present>=1 AND trigger>=1 AND shell>=1` stop=None
- ui_mount_last_markers: madoka_present=1 trigger=1 shell=2 panel_shell=0 hash=#/agents
- ui_mount_actions: []
- panel_mounted=False ; panel_open_verified=False ; dom_changed=False (total_nodes 721->721, panel_root 0->0)
- panel_post_real_action: {"attempted": false, "dispatched": false, "kind": null}
- instrument: profiler_before_panel=True ; t_prof=1794794221.382 ; t_first_panel_action=1794794231.067 (read_markers)
- trace_wait: budget=20.0s elapsed=20.01s absent=['tracingComplete_lost_after_20.0s']
- panel_open_verified: False (shell_real=0 root=0 nodes=0 old_testid=0)

## Metrics

| metric | cpuprofile | trace |
|---|---|---|
| present | True | False |
| busy_ratio | 0.2764 | None |
| long_task_count | 45 | None |
| long_task_total_s | 7.411 | None |
| long_task_max_s | 0.666 | None |
| long_task_ratio_window | 0.1079 | None |
| task_event_name | - | None |

## Degradation window

- eval timeouts: 0 ; max consecutive: 0
- http timeouts: 0 ; max consecutive: 0
- cpu>100 samples: 26 ; span: 25.92s
- confirmed_degradation: True ; total: 25.92s
- overlap with long tasks: 7.39s ; triple(eval+cpu+http3) window: 0s

## Top hot stacks (self time, cpuprofile)

| # | function | self_ms | self_ratio |
|---|---|---|---|
| 1 | (program) | 13684.83 | 0.7307 |
| 2 | j | 515.62 | 0.0275 |
| 3 | insertBefore | 376.37 | 0.0201 |
| 4 | exports.createElement | 282.91 | 0.0151 |
| 5 | (garbage collector) | 254.44 | 0.0136 |
| 6 | exports.useRef | 219.55 | 0.0117 |
| 7 | logComponentEffect | 210.21 | 0.0112 |
| 8 | detectMutations | 147.48 | 0.0079 |
| 9 | exports.jsxDEV | 143.03 | 0.0076 |
| 10 | trackProperties | 130.01 | 0.0069 |

## Long tasks (top 10)

- [1794794236.543->1794794237.209] 0.666s (cpuprofile)
- [1794794226.774->1794794227.422] 0.648s (cpuprofile)
- [1794794250.163->1794794250.664] 0.501s (cpuprofile)
- [1794794227.664->1794794228.147] 0.483s (cpuprofile)
- [1794794249.754->1794794250.114] 0.360s (cpuprofile)
- [1794794249.018->1794794249.369] 0.351s (cpuprofile)
- [1794794228.87->1794794229.195] 0.325s (cpuprofile)
- [1794794228.147->1794794228.434] 0.287s (cpuprofile)
- [1794794237.437->1794794237.723] 0.286s (cpuprofile)
- [1794794249.369->1794794249.652] 0.283s (cpuprofile)

## Verdict detail

- PROFILE_NO_OVERLAP: long-task ratio 0.108 <= 0.60

## Limits

- cpu_profile_target: renderer page target (electron renderer main thread). Electron MAIN process is not profiled via page CDP; main-process cost is only reflected in per-PID CPU samples.
- profile_presence_required: PROFILE_LOCALIZED / NO_OVERLAP require a captured cpuprofile OR a renderer-main trace; absent -> UNDECIDABLE(no_profiler).
- ui_mount_gate: real DOM predicate madoka_present>=1 AND trigger>=1 AND shell>=1 (#root childElementCount>0); evaluate('1+1') and the route hash are NOT readiness predicates; total mount wait <=20s then BLOCKED(ui_mount_not_ready).
- instrument_order: profiler/tracing started before any madoka/route/panel action (see instrument_order.json; written at capture start with an empty panel_action_log).
- trace_wait: Tracing.tracingComplete waited >=20s with heartbeat; absent -> trace_absent(reason) and no trace-based metrics.
- heartbeat: every bounded wait emits PROGRESS (wait_beat <=2s inside each evaluate, panel_wait per attempt, ui_mount_wait per attempt, run_observe per 5s tick, flush_beat during capture flush).
- stop_rule: eval>=3 consecutive timeouts OR http>=3 consecutive timeouts OR stall 30s preempts the full 45s window; capture is flushed first.
- panel_required_for_localization: no panel -> no localization: CPU>100% is a DUT-side degradation signal only.

_This is triage, NOT a product red/green. F701-a not closed; R14 not run._

## Annotation (E3-quadrupleprime, 2026-11-16)

- Machine verdict = **BLOCKED(panel_not_opened)**; contract-faithful annotation =
  **BLOCKED(eval_3_consecutive_timeouts_panel)** (see `result_annotated.json`).
- The `PROFILE_NO_OVERLAP` above is the **profile-only secondary metric** (ratio 0.1079).
  It is **NOT a localization** — the panel never mounted, so `PROFILE_LOCALIZED` cannot be
  claimed and CPU>100 % is not localization evidence.
- No trace: `Tracing.tracingComplete` was waited **20.0 s** (heartbeat) and lost →
  `trace_absent(tracingComplete_lost_after_20.0s)`.
- Instrument defects exposed: stop-rule counter scoped to `wait_markers` (3 consecutive
  singleton evaluates not counted); single-shot trigger-rect read aborted the click without
  retry; panel-phase evaluate errors/samples not persisted (evidence gap).

